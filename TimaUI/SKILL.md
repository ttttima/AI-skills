---
name: timaui
description: >-
  TimaUI. Use when asked for a TimaUI video, or to make (or match) a silent, locked-off "design system flex" video: a dense bento grid of 20 to 30 polished
  UI cards (music player, clock, map route, chat, kanban, 2FA code, shade picker, timer, rings, notifications, pricing toggle,
  deploy button...) on a flat light or dark background where EVERY card animates continuously and independently with spring and
  expo easing. Strict palette: two fixed grey ramps plus ONE contrast color chosen for the app, used only within 10% lightness of itself. Rolling tabular digits, gliding knobs, sweeping rings, drawn checkmarks, FLIP-style stacks, light/dark
  crossfades. Staggered spring intro. 1440x1080 (4:3), 24 s, rendered deterministically at 120 fps (master) plus a 60 fps
  cut for X. Plain HTML/CSS/JS + Playwright + ffmpeg, no framework.
---
# TimaUI: bento UI motion grid (time-driven HTML, 120 fps)

**Style tags:** bento-cards, ui-mockup, clean-minimal, monochrome-plus-one, grotesk-led.

**Pick this when:** you want the viral "this model can actually design" style post: one static camera on a grid of
Dribbble-tier product widgets, everything alive at once, buttery motion, no voiceover, no cuts. Great for showing off
design taste, a component library, an app concept or a design system in 24 seconds.

**Don't pick it** for:
- camera pushes through one product flow: pastel-glow-ui-film;
- cursor-driven tool tours with stickers: figma-motion-launch;
- changelog / release cadence films: linear-releases;
- fast hard-cut screenshot collages: fast-collage-recolor-demo.

## Palette rule (never break it)
Every colour on screen is one of the 13 greys below or the app's ONE contrast colour. No white, no black, no second hue:
no green "online" dot, no red badge, no brand colours, no rainbow, no emoji or photos.

**1. Two grey ramps.** Fixed values, never edited, never extended.

| Light ramp | | Dark ramp | |
|---|---|---|---|
| `--charcoal-light` | `#595959` | `--onyx` | `#131316` |
| `--grey` | `#7f7f7f` | `--shadow-grey` | `#1c1c21` |
| `--silver` | `#a5a5a5` | `--shadow-grey-2` | `#26262c` |
| `--silver-2` | `#cccccc` | `--graphite` | `#2f3037` |
| `--white-smoke` | `#f2f2f2` | `--gunmetal` | `#393a41` |
| | | `--charcoal` | `#4b4c52` |
| | | `--charcoal-2` | `#5b5c62` |
| | | `--dim-grey` | `#6a6b70` |

(Both ramps have a "charcoal". The light one is `--charcoal-light` so it does not overwrite the dark one.)

**2. One contrast colour, with a 10% range.** Pick it once per app and set `--acc`. Its only other shades keep the same
hue and saturation and move HSL lightness by at most 10 points: `--acc-lo` (-10) to `--acc-hi` (+10). Both are derived from
`--acc`, so changing that one line recolours everything.
- The user named a colour, or their app has a brand colour: use it. Otherwise pick one that suits the app and say which.
- It must reach 3:1 on both `--white-smoke` and `--shadow-grey`, because light and dark cards share the frame. Test it with
  `python3 scripts/palette.py '#E5484D'`. If it fails, move its lightness until it passes and tell the user the new value.
- These pass: `#2F5BFF` blue (default), `#E5484D` red, `#D9480F` orange, `#0F8A5F` green, `#8B5CF6` violet, `#D6336C` pink, `#0E8296` teal.
- Use it for what is active, selected, moving or done. Everything else stays grey. When several things need telling apart
  (avatars, rings, app icons), use greys and the three accent shades.

**3. Widgets use roles, not ramp names,** so the same card works on either ramp:

| Role | Use | Light | Dark |
|---|---|---|---|
| `--stage` | page background | silver-2 | onyx |
| `--tray` | card | white-smoke | shadow-grey |
| `--raise` + `--line` | item or knob on a card, and its 1 px edge | white-smoke, silver-2 | shadow-grey-2, graphite |
| `--well` | recessed area (segmented control, kanban column, map) | silver-2 | onyx |
| `--track` | unfilled bar or ring, chip, incoming bubble | silver-2 | gunmetal |
| `--mark` | quiet shapes | silver | charcoal-2 |
| `--solid` | filled button or icon tile, not accent | onyx | charcoal |
| `--ink`, `--text`, `--faint` | main, secondary, struck-out text | onyx, charcoal-light, grey | white-smoke, silver, grey |
| `--acc-text` | accent-coloured text | acc-lo | acc-hi |
| `--on-acc` | text and icons on the accent | white-smoke | white-smoke |

Text on `--well` or `--track` uses `--ink` (or `--acc-text`); `--text` is too weak there.

**4. Transparency is only for shadows, halos, chart fades and motion crossfades** (`al()`, `sh()`, `mixc()`). Never use it to
invent a flat tint.

**5. Check it.** `python3 scripts/palette.py` must print `palette: ok` before you render. It fails on any colour value written
outside the PALETTE block, on a changed ramp value and on a contrast colour that is too light or too dark.

## How it differs from the nearest skills
| | **timaui** (this) | pastel-glow-ui-film | figma-motion-launch | fast-collage-recolor-demo |
|---|---|---|---|---|
| Camera | locked off, never moves | big pushes and pans | cuts + cursor moves | cuts |
| Motion | 24 cards animating at once, each on its own clock | one focus at a time | cursor-led | screenshot swaps |
| Cuts | none (intro springs in, then continuous) | scene windows | cuts | many |
| Format | 1440x1080, 120 fps master, 60 fps cut, 24 s, silent | 1920x1080, 50 fps | 1920x1080 | landscape |
| Tech | single index.html, pure `draw(t)` | Remotion | DOM/canvas | DOM |

## Visual spec (template defaults)
- **Stage:** 1024x768 CSS px, captured at device scale 2.8125 (2880x2160) and downscaled with Lanczos to 1440x1080. Crisp type.
- **Palette:** see the palette rule above. Contrast colour #2F5BFF by default; change `--acc` in the PALETTE block, nowhere else.
- **Theme:** `<html class="light">` is the default (silver-2 page, white-smoke cards); `<html class="dark">` flips the whole grid (onyx page, shadow-grey cards). Cards marked `'i'` in `L` are inverse: dark on the light grid, light on the dark grid.
- **Type:** Inter with `tnum`, `cv11`, `ss01`; 9 to 11 px labels, 16 to 36 px numerals, tracking slightly negative.
- **Grid:** 5 columns (x 22, 232, 392, 642, 802; widths 200, 150, 240, 150, 200), 10 px gaps, tray radius 22, inner card radius 14. Every column sums to 720 px of height.
- **Timeline:** 0 to ~1.6 s staggered spring intro (scale 0.86 to 1, opacity, content rises 6 px, delay by x and y). Then each card runs its own cycle (period 2.2 to 7.5 s, offsets spread 1.2 to 4.5 s) plus ambient motion (eq bars, sparkline scroll, car on route, timer, typing dots, pulse rings) so something is always moving.

## Architecture (template/)
```
index.html            everything: PALETTE block, roles, easing + timing helpers, roll() odometer digits, 24 widget functions W.<name>(t),
                      the layout table L = [[id, x, y, w, h, 'i'|''], ...] ('i' = inverse card) and draw(t) which re-renders the whole page for time t.
scripts/palette.py    palette rule check for index.html, or for one candidate contrast colour
scripts/render.py     parallel Playwright workers; frame i -> draw(i/fps) -> screenshot 2.8125x -> 1440x1080 PNG. --fps --seconds --workers
scripts/snap.py       stills at chosen seconds into out/ (fast review loop)
scripts/smoothness.py per-card frame-diff spike detector (finds snaps and cycle-wrap jumps)
scripts/encode.sh     frames -> out/grid_120.mp4 (120 fps master) + out/grid_60.mp4 (every 2nd frame, for X), ffprobe check
```
### Timing helpers (the whole motion language)
- `spring(p)`: damped spring FROM REST (zeta 0.55, ~12% overshoot), normalised so p=1 is exactly 1. Use for anything that travels: knobs, gliders, rings, digits, cards.
- `soft(p)`: critically damped, no overshoot, zero start velocity. Use for crossfades, colour/theme flips, stack pushes, resets.
- `expo(p)`: ease-out-expo. Use only for opacity reveals; it starts fast, so never for big colour areas.
- `io(p)`: quintic in-out for long travel (map car).
- `st(t,P,o)` -> `{k,l,pre}` cycle index and seconds-into-cycle; `st2` and `tw(t,P,o,vals,dur,ease)` tween value lists with the first change at `o`; `rollV(...)` rolls formatted numbers between list values.
- `roll(from,to,l,dur,stagger)`: per-digit odometer columns (tabular digits) with left-to-right stagger; non-digits crossfade.
### Colour helpers
- `A`, `LO`, `HI`, `ON`: the contrast colour, the two ends of its range, and what goes on top of it.
- `mixc(a,b,p)`: crossfade between two palette colours. `al(c,percent)`: see-through palette colour. `sh(y,blur,percent)`: onyx shadow.
- `shade(o)`: hex of the contrast colour at `o` lightness points, clamped to -10..10 (used by the shade picker card).

## Quick start
```bash
cp -r ~/.claude/skills/TimaUI/template my-grid && cd my-grid      # never build inside the skill folder
pip install playwright pillow numpy && python3 -m playwright install chromium   # or pass --chrome /usr/bin/google-chrome
python3 scripts/palette.py                                            # must print: palette: ok
python3 scripts/snap.py 0.6 3 7.5 12                                  # look at the intro and a few mid states
python3 scripts/render.py --fps 120 --seconds 24                      # 2880 frames, ~4 min on 6 workers / 8 cores
python3 scripts/smoothness.py frames                                  # expect BIG SPIKES near 0; inspect any that remain
bash scripts/encode.sh frames out                                     # out/grid_120.mp4 + out/grid_60.mp4
```

## Recipe
1. **Concept first.** Pick a fictional product or a mixed "design system" set and ONE contrast colour (palette rule, step 2). Set `--acc` and light or dark. Do not copy a reference app's widgets; vary the widget types (media, time, money, map, chat, tasks, controls, status).
2. **Layout.** Edit `L`. Keep 5 columns that each sum to 720 px; mix tall (180 to 240), medium (120 to 160) and thin (54 to 80) trays; 2 or 3 inverse cards (`'i'`), spread out; the rest plain.
3. **Widgets.** Each `W.name(t)` returns HTML for time t. Pure function of t: no `Math.random`, no Date, no CSS transitions/animations, no colour values (roles only). Reuse the helpers above.
4. **Make every state change continuous.** For each widget check the cycle wrap (end state at l=P must equal start state at l=0 of the next cycle) and the pre-start state (t < offset). Fade out then fade in rather than popping.
5. **Check the palette** with `palette.py`, **review stills** with `snap.py`, then render, then run `smoothness.py`. Fix any card with big spikes, re-render, re-check.
6. **Encode** with `encode.sh`. Post the 60 fps file to X (X plays at most 60 fps); keep the 120 fps master.

## Gotchas (all hit while building the reference)
- Springs that start with velocity (`1 - e^-at cos bt`) look like a jerk on frame 1 at 120 fps. Use the from-rest spring.
- Binary swaps hide in plain sight: a heart icon that switches fill at p>0.5, a label that swaps text, a progress fill removed when a state ends. Layer both states and crossfade opacity.
- `expo` on a large colour area (album art, theme flip) reads as a flash. Use `soft`.
- Values that wrap (`(t*k) % x`) jump; use monotonic values over the 24 s.
- Two widgets sharing a value (ring and its % label) must use the same cycle indexing (`st` vs `st2` differ by one).
- Digit-width changes (9% -> 10%) show as a tiny spike in the checker; that is fine.
- `.rc b{display:block}` must match nested spans, or the odometer prints 0123456789 inline.
- Accent shades come from CSS relative colour (`hsl(from var(--acc) ...)`), which needs a recent Chromium; the one Playwright installs is fine. `shade()` reads `--acc` as text, so write it as a 6-digit hex.
- Capture with `--disable-lcd-text` (both scripts do). Without it Windows smooths text with coloured fringes, which puts off-palette hues in the video.
- A picker or chart that needs many hues breaks the palette rule. Show shades of the contrast colour instead, as the shade picker card does.
- SVG map: match the viewBox aspect to the box or `slice` crops your route ends.

## Known limits
- Silent by design. Content is fictional sample data; brand marks are generic squares.
- Rendering is CPU bound (~0.5 s per 2880x2160 frame per worker). 120 fps x 24 s = 2880 frames.
- Text sizes are tuned for 1440x1080 viewing on a phone; for 1080x1920 vertical, rebuild `L` rather than scaling.

## Verified
- **Date:** 2026-12-23, with the two-ramp palette and contrast colour #2F5BFF, on Windows with Chrome.
- **Palette:** `palette.py` passes. In stills of light and dark with blue, light with orange and dark with green, at most 12 of 1.5 million pixels per frame were off the contrast colour's hue.
- **Motion:** full 24 s at 120 fps (2880 frames, light). 20 of 24 cards have no big spikes. The rest are intentional pops: crew avatars, chat bubbles, notifications and the deploy % counter. The version before the palette change spikes on the same cards (18 big spikes then, 23 now, measured side by side).
- **Not re-run after the palette change:** `encode.sh` (the script itself is unchanged) and a full-length dark render.
