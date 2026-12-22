---
name: timaui
description: TimaUi - makes a silent, very smooth looping video of a monochrome bento grid of UI cards (player, chart, map, chat, kanban, dial, globe and more), every card animating on its own clock, in pure greys with a single accent colour. Use when the user says TimaUi, or wants a bento grid animation, an animated UI showcase, a UI motion loop for X, Instagram or a portfolio, or a black-and-white interface animation with one contrast colour. Not for building a working app or website.
---

# TimaUi

A 1440x1080, 24-second film of 22 small interfaces that all move at once. The camera never moves.
The whole picture is black, white and grey, and **one** accent colour marks what is live.

The film is one HTML page with a function `draw(t)` that sets every card for the time `t`. A script
opens the page, asks for each frame, and encodes the video, so no frame can be dropped or late.

## The palette rule

This rule comes before every other choice, including the user's brand colours.

1. **Greys only.** Every background, text, line and shadow has R = G = B. No warm or cool greys.
2. **One accent, or none.** One hue for the whole film. No second hue, no gradient between hues,
   no green for success or red for errors: show state with shape, fill or an icon.
3. **The accent means "live now".** At most one accented element in a card, and in about one card in
   five: here the player's progress, the chart's newest point, the route and the main button.
   Everything else that is selected or active is solid ink.
4. **It stays small:** under 5% of any frame. If everything is loud, nothing sticks out.
5. A see-through accent (a halo) is fine, because its hue does not change.

If the user names several colours, use the most important one as the accent and say so. If they name
none, keep `#ff4b1f`. Photos, logos and emoji bring in other colours: make them greyscale or draw
them as shapes in ink.

Colours are written only in the `TOKENS` block of `index.html`. Cards use the classes `.bg-ink`,
`.bg-fill`, `.bg-accent`, `.s` (stroke), `.f` (fill) or `var(--...)`. `timaui.py lint` checks the
source and the pixels of 16 frames.

## Steps

1. Copy `template/` out of the skill into the user's project and work on the copy.
2. Set up once: `pip install playwright pillow numpy`, `playwright install chromium`, and ffmpeg on PATH.
3. Ask only what cannot be guessed: what the film is for. Then fit the content (below).
4. `python timaui.py stills --at 0.6 4 9 16` and look at `stills/sheet.png`. Look for text that is
   cut off, cards that are empty at the same moment, and shapes that are missing.
5. `python timaui.py lint` until it says OK. Add `--theme dark` if that is the version being made.
6. `python timaui.py render out.mp4` (60 fps). A 3-second test first: `--seconds 3`.
7. `python timaui.py smooth out.mp4` lists sudden jumps card by card. Fix moving shapes that jump.
8. Give the user the video.

Opening `index.html` in a browser plays it live, which is the quickest way to try an edit.

| Option | Effect |
|---|---|
| `--accent 3ddc84` | another accent colour |
| `--accent none` | fully monochrome |
| `--theme dark` | dark version |
| `--loop` | no intro, so the end runs into the start |
| `--fps 120` | smoother master; takes twice as long. X plays 60 |

Pass the same `--accent` and `--theme` to `stills`, `lint` and `render`.

## Fitting it to the user

Change what the cards say before changing how they look. For a barber: the calendar is bookings, the
counter is haircuts, the chat is a client asking for Friday, the marquee lists services. Use short,
believable text in the user's language, with one name and one story across the cards. Inter's Latin
file is included; for Polish, Cyrillic or other scripts add that subset from
`@fontsource-variable/inter` as a second `@font-face` with its `unicode-range`.

**Layout.** `LAYOUT` is a 12 x 9 map with one letter per card. Each letter must form a full
rectangle. Mix sizes, never put two equal cards side by side along a whole row, and keep about three
inverted (`inv: 1`) cards far apart.

**A new card** goes in `CARDS` as `{ html, draw(t, $, $$) }`; `$` finds one element, `$$` finds all.
Add `inv: 1` for an inverted card, or `inv: "light"` for one that must be dark in both themes.
Give one idea per card, readable in a second. Put changing numbers in an element with class `n`.

## Motion rules

- **`draw(t)` depends on `t` and nothing else.** No CSS transitions or animations, timers, `Date`,
  `Math.random` or values kept from the last frame: frames are drawn out of order by several workers.
- **Periods divide 24** (2, 3, 4, 4.8, 6, 8, 12, 24), so the film closes. Use different ones, and
  different start times, so the cards never pulse together.
- **Use the helpers:** `track` glides between values on a loop, `seg` runs once from 0 to 1, `spring`
  is for things that appear, `wave` is noise that repeats, `dip` hides a text swap.
- **Leave a pause.** A glide takes 0.4 to 1.7 seconds and then holds. Constant movement is only for
  the chart, waveform, globe and marquee.
- **Start and stop at rest.** No linear moves except steady rotation, scrolling and progress.
- Move with `transform` and `opacity`, and keep `tabular-nums` so digits do not push each other.

## When something is wrong

- *An SVG shape is missing:* geometry must be an attribute. `set()` does this for `d`, `x`, `y`,
  `width`, `height`, `r`, `cx` and `cy`; use `setAttribute` for others, such as `transform`.
- *"Card X does not loop":* its period does not divide 24, or it counts from `t` without `mod`.
- *"A second colour":* an image, emoji or browser default (a link, a form control) got in.
- *Rendering is slow:* lower `--workers` if memory runs out; otherwise raise it.

The idea of a time-driven bento grid film comes from the free
[bento-ui-motion-grid](https://bento-ui-motion-skill.vercel.app/) skill. TimaUi's code, layout,
cards and palette rule are its own. Inter is under the SIL Open Font License (`template/fonts/`).
