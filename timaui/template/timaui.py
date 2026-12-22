#!/usr/bin/env python3
"""TimaUi tools. Works on Windows, macOS and Linux.

  python timaui.py lint                       greys + one accent (source and pixels), and the loop closes
  python timaui.py stills [--at 1 6 12]       PNG stills and a contact sheet to look at
  python timaui.py render out.mp4 [--fps 60] [--loop]
  python timaui.py smooth out.mp4             find jumps between frames, card by card

Shared options: --theme light|dark, --accent ff4b1f|none
Needs: pip install playwright pillow numpy; playwright install chromium; ffmpeg on PATH
"""
import argparse, colorsys, io, multiprocessing as mp, os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "index.html"
W, H = 1440, 1080
CHROMA = 14          # max(RGB) - min(RGB) above this counts as colour
HUE_TOL = 14         # degrees away from the accent's hue
MAX_SHARE = 5.0      # percent of the frame the accent may cover


def rgb(h):
    h = h.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(c):
    f = [v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]


def contrast(a, b):
    a, b = sorted((luminance(a), luminance(b)), reverse=True)
    return (a + .05) / (b + .05)


def tokens():
    src = PAGE.read_text(encoding="utf-8")
    m = re.search(r"/\* TOKENS.*?\*/(.*?)/\* END TOKENS \*/", src, re.S)
    if not m:
        sys.exit("index.html: the TOKENS block is missing")
    light, _, dark = m.group(1).partition('[data-theme="dark"]')
    grab = lambda s: dict(re.findall(r"(--[\w-]+):\s*([^;]+);", s))
    return src[:m.start()] + src[m.end():], grab(light), grab(dark)


class Page:
    """The template in a headless browser, driven one time value at a time."""
    def __init__(self, a, scale=1):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(args=["--disable-lcd-text", "--force-color-profile=srgb"])
        self.page = self.browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(f"{PAGE.as_uri()}?still&theme={a.theme}&accent={a.accent or ''}")
        self.page.evaluate("async () => { await timaui.ready }")
        self.check()

    def check(self):
        if self.errors:
            sys.exit("index.html failed: " + self.errors[0])

    def shot(self, t, intro=True, **kw):
        self.page.evaluate("([t, i]) => timaui.draw(t, i)", [t, intro])
        return self.page.screenshot(**kw)

    def close(self):
        self.browser.close()
        self.pw.stop()


def lint(a):
    import numpy as np
    from PIL import Image
    bad = []
    rest, light, dark = tokens()
    for name, block in (("light", light), ("dark", dark)):
        for k, v in block.items():
            if not re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", v.strip()):
                bad.append(f"{name} {k}: {v} must be a plain hex colour")
            elif k == "--accent":
                if name == "dark":
                    bad.append("dark: --accent is set twice; both themes share one accent")
            elif len(set(rgb(v))) != 1:
                bad.append(f"{name} {k}: {v} is tinted; greys need R = G = B")
    code = re.sub(r"url\(#[\w-]+\)|&#\w+;", "", rest)
    for m in re.finditer(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(\s*[\d.]", code):
        bad.append(f"colour written outside the token block: {m.group(0)}")
    for m in re.finditer(r"(?:color|background|fill|stroke)\s*[:=]\s*[\"']?(red|orange|yellow|green|blue|purple|pink|teal|cyan|magenta|white|black|gr[ae]y)\b", code, re.I):
        bad.append(f"named colour outside the token block: {m.group(1)}")

    none = a.accent == "none"
    accent = None if none else rgb(a.accent or light["--accent"])
    if accent:
        hue = colorsys.rgb_to_hsv(*[c / 255 for c in accent])[0] * 360
        if max(accent) - min(accent) < 60:
            bad.append("the accent is almost grey: pick a clearer colour or use --accent none")
        c = contrast(accent, rgb({**light, **(dark if a.theme == "dark" else {})}["--card"]))
        if c < 3:
            bad.append(f"accent contrast on a card is {c:.1f}:1; it needs 3:1")
    p, worst = Page(a), 0
    for t in [x * 24 / 16 + .37 for x in range(16)]:
        px = np.asarray(Image.open(io.BytesIO(p.shot(t))).convert("RGB")).astype(np.int16)
        mx, mn = px.max(2), px.min(2)
        col = (mx - mn) > CHROMA
        worst = max(worst, col.mean() * 100)
        if none and col.any():
            y, x = np.argwhere(col)[0]
            bad.append(f"t={t:.1f}s: colour at {x},{y} although the accent is off")
        elif col.any():
            r, g, b = (px[col][:, i].astype(float) for i in range(3))
            d, m = (mx - mn)[col].astype(float), mx[col]
            h = np.where(m == r, ((g - b) / d) % 6, np.where(m == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
            off = np.abs((h - hue + 180) % 360 - 180) > HUE_TOL
            if off.any():
                y, x = np.argwhere(col)[np.argmax(off)]
                bad.append(f"t={t:.1f}s: a second colour, {off.sum()} px, first at {x},{y}")
    # compare the cards' values, not pixels: antialiasing may differ between two equal frames
    ends = [p.page.evaluate("""t => { timaui.draw(t, false); return [...document.querySelectorAll('.card')].map(e =>
        [e.dataset.id, e.outerHTML.replace(/-?\\d+\\.?\\d*(e-?\\d+)?/g, n => (+n).toFixed(2).replace(/^-0\\.00$/, '0.00'))]) }""", t) for t in (0, 24)]
    for (name, x), (_, y) in zip(*ends):
        if x != y:
            bad.append(f"card {name} does not loop: it differs at t=0 and t=24, so its period does not divide 24")
    p.check()
    p.close()
    if worst > MAX_SHARE:
        bad.append(f"accent covers {worst:.1f}% of a frame; keep it under {MAX_SHARE:.0f}%")
    print("\n".join("FAIL " + b for b in dict.fromkeys(bad)) or f"OK   greys + {'no accent' if none else 'one accent'}, at most {worst:.1f}% of the frame; the loop closes")
    sys.exit(bool(bad))


def stills(a):
    from PIL import Image
    p, out, ims = Page(a), Path("stills"), []
    out.mkdir(exist_ok=True)
    for t in a.at:
        f = out / f"{t:05.2f}.png"
        p.shot(t, path=str(f))
        ims.append(Image.open(f).convert("RGB").resize((W // 2, H // 2)))
    p.check()
    p.close()
    sheet = Image.new("RGB", (W, H // 2 * ((len(ims) + 1) // 2)))
    for i, im in enumerate(ims):
        sheet.paste(im, (i % 2 * W // 2, i // 2 * H // 2))
    sheet.save(out / "sheet.png")
    print(out / "sheet.png")


def work(job):
    a, folder, frames = job
    p = Page(a, scale=2)
    for i in frames:
        p.shot(i / a.fps, not a.loop, path=f"{folder}/{i:06d}.jpg", type="jpeg", quality=96)
    p.check()
    p.close()


def render(a):
    n, t0 = round(a.seconds * a.fps), time.time()
    with tempfile.TemporaryDirectory() as d:
        # strided, so every worker gets the same mix of heavy and light frames
        jobs = [(a, d, range(k, n, a.workers)) for k in range(a.workers)]
        with mp.get_context("spawn").Pool(a.workers) as pool:
            pool.map(work, jobs)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", f"{d}/%06d.jpg",
                        "-vf", f"scale={W}:{H}:flags=lanczos:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-movflags", "+faststart", a.out], check=True)
    print(f"{a.out}: {n} frames at {a.fps} fps in {time.time() - t0:.0f}s")


def smooth(a):
    import numpy as np
    p = Page(a)
    p.page.evaluate("timaui.draw(12, false)")
    rects = p.page.evaluate("[...document.querySelectorAll('.card')].map(e => { const r = e.getBoundingClientRect(); return [e.dataset.id, r.x, r.y, r.right, r.bottom] })")
    # live text changes in steps by nature, so its area is left out (class n, q or now)
    text = p.page.evaluate("[...document.querySelectorAll('.n, .q, .now')].map(e => { const r = e.closest('.q') ? e.closest('.card').getBoundingClientRect() : e.getBoundingClientRect(); return [r.x - 24, r.y - 4, r.right + 24, r.bottom + 4] })")
    p.close()
    fps = eval_rate(a.video)
    w, h, s = W // 2, H // 2, .5
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", a.video, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    prev, rows = None, []
    while len(buf := ff.stdout.read(w * h)) == w * h:
        cur = np.frombuffer(buf, np.uint8).reshape(h, w).astype(np.int16)
        if prev is not None:
            d = np.abs(cur - prev)
            for x, y, X, Y in text:
                d[max(0, int(y * s)):int(Y * s), max(0, int(x * s)):int(X * s)] = 0
            rows.append([d[int(y * s):int(Y * s), int(x * s):int(X * s)].mean() for _, x, y, X, Y in rects])
        prev = cur
    d, found = np.array(rows), 0
    for k, (name, *_) in enumerate(rects):
        v = d[:, k]
        for i in range(3, len(v) - 3):
            near = np.median(np.r_[v[i - 3:i], v[i + 1:i + 4]])
            if v[i] > 1.2 and v[i] > 4 * near + .4:
                found += 1
                print(f"card {name}: jump of {v[i]:.1f} at {(i + 1) / fps:.2f}s (neighbours {near:.2f})")
    print(f"{found} jump(s) in {len(d) + 1} frames" + (". Look at each one: a moving shape that jumps is a bug." if found else ""))


def eval_rate(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", video], capture_output=True, text=True, check=True)
    a, b = r.stdout.strip().split("/")
    return int(a) / int(b)


if __name__ == "__main__":
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--theme", choices=["light", "dark"], default="light")
    shared.add_argument("--accent", type=lambda s: s.lstrip("#").lower(), help="six hex digits, or none")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lint", parents=[shared])
    q = sub.add_parser("stills", parents=[shared])
    q.add_argument("--at", type=float, nargs="+", default=[.6, 4, 9, 16])
    q = sub.add_parser("render", parents=[shared])
    q.add_argument("out")
    q.add_argument("--fps", type=int, default=60)
    q.add_argument("--seconds", type=float, default=24)
    q.add_argument("--loop", action="store_true", help="skip the intro, so the end joins the start")
    q.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 2) - 1)))
    q = sub.add_parser("smooth", parents=[shared])
    q.add_argument("video")
    a = ap.parse_args()
    if a.accent and a.accent != "none" and not re.fullmatch(r"[0-9a-f]{6}", a.accent):
        ap.error("--accent takes six hex digits, such as ff4b1f, or none")
    {"lint": lint, "stills": stills, "render": render, "smooth": smooth}[a.cmd](a)
