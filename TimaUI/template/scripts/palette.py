#!/usr/bin/env python3
"""Palette rule check: two fixed grey ramps + ONE contrast colour used within 10 lightness points.
Usage: python3 scripts/palette.py            check index.html (run from the template folder)
       python3 scripts/palette.py '#E5484D'  try a contrast colour before using it
Fails if a ramp value was changed, if a colour value is written outside the PALETTE block, or if the contrast colour is
below 3:1 on the lightest or darkest card."""
import colorsys, re, sys
RAMPS = {'charcoal-light': '#595959', 'grey': '#7f7f7f', 'silver': '#a5a5a5', 'silver-2': '#cccccc', 'white-smoke': '#f2f2f2',
         'onyx': '#131316', 'shadow-grey': '#1c1c21', 'shadow-grey-2': '#26262c', 'graphite': '#2f3037', 'gunmetal': '#393a41',
         'charcoal': '#4b4c52', 'charcoal-2': '#5b5c62', 'dim-grey': '#6a6b70'}
LITERAL = re.compile(r'''\#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|\b(?:rgb|hsl|hwb|lab|lch|oklab|oklch)a?\(
    |(?:fill|stroke|color|background|flood-color)\s*[:=]\s*["'`]?(?:white|black|gr[ae]y|silver|red|orange|yellow|green|blue|purple|pink|teal|cyan|magenta)\b''', re.I | re.X)
def rgb(h): return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
def lum(h): return sum(w * (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for w, c in zip((.2126, .7152, .0722), rgb(h)))
def contrast(a, b): x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)
def shade(h, d):
    hue, l, s = colorsys.rgb_to_hls(*rgb(h))
    return '#' + ''.join(f'{round(c * 255):02X}' for c in colorsys.hls_to_rgb(hue, min(1, max(0, l + d / 100)), s))
def check_accent(acc):
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', acc): return [f'contrast colour must be a 6-digit hex, got {acc}']
    on_light, on_dark = contrast(acc, RAMPS['white-smoke']), contrast(acc, RAMPS['shadow-grey'])
    print(f'contrast colour {acc}  range {shade(acc, -10)} .. {shade(acc, 10)}')
    print(f'  on white-smoke {on_light:.1f}:1   on shadow-grey {on_dark:.1f}:1   (both must be 3:1 or more)')
    return [f'too light for light cards ({on_light:.1f}:1), pick a darker shade'] * (on_light < 3) + \
           [f'too dark for dark cards ({on_dark:.1f}:1), pick a lighter shade'] * (on_dark < 3)
def check_page(src):
    m = re.search(r'/\* ==== PALETTE.*?END PALETTE ==== \*/', src, re.S)
    if not m: return ['PALETTE block not found']
    v = {k: x.strip() for k, x in re.findall(r'--([\w-]+):([^;]+);', m[0])}
    bad = [f'--{k} is {v.get(k)}, must be {x}' for k, x in RAMPS.items() if v.get(k, '').lower() != x]
    rest = src[:m.start()] + re.sub(r'[^\n]', '', m[0]) + src[m.end():]
    for n, line in enumerate(rest.split('\n'), 1):
        bad += [f'line {n}: colour value "{x[0]}" outside the PALETTE block, use a role token' for x in LITERAL.finditer(line)]
    return bad + check_accent(v.get('acc', 'nothing'))
if __name__ == '__main__':
    bad = check_accent(sys.argv[1]) if len(sys.argv) > 1 else check_page(open('index.html', encoding='utf-8').read())
    print('\n'.join('FAIL ' + b for b in bad) or 'palette: ok'); sys.exit(bool(bad))
