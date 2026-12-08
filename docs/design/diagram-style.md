# Diagram style

The rules behind the diagrams in [docs/ARCHITECTURE.md](../ARCHITECTURE.md). Each diagram has a small source in [docs/diagrams/](../diagrams/) (`<name>.toml`), and `scripts/render_diagrams.py` draws it as `<name>-light.svg` and `<name>-dark.svg`. `tests/test_diagrams.py` checks the rules below (spacing is set in each source and isn't tested), and fails when a committed SVG doesn't match its source.

```sh
uv run python scripts/render_diagrams.py          # redraw after changing a source
uv run python scripts/render_diagrams.py --check  # exit 1 if a committed SVG is stale
```

## Colors
- **Light** uses the app's own tokens (`src/brain_dock/core/palette.py`):

  | Use | Token | Value |
  |---|---|---|
  | Background | `PAPER` | `#F8F5EF` |
  | Boxes | `CARD` | `#FFFEFB` |
  | Frames | `RING` at half strength on paper | `#F0ECE4` |
  | Labels | `INK` | `#1D1B18` |
  | Secondary text, gray strokes | `MUTED` | `#6B6862` |
  | Accent 1 | sage ink | `#4E9A6E` |
  | Accent 2 | lavender ink | `#8C7BD0` |
  | Accent box fill | the accent's palette tint, 35% on card | sage `#ECF5EC`, lavender `#F2ECF8` |

- **Dark** is derived, because the app has no dark theme: `INK` becomes the background, `PAPER` the text, boxes and frames are paper mixed into the background (9% and 5%), gray is `#ABA59B`, and the two accents are lightened to sage `#74C392` and lavender `#B4A7EC`. Accent boxes are filled with their accent at 16% on the background.
- **Color means one thing per diagram:** at most two accents plus gray, and a small legend explains each color used, plus dashes for planned parts.
- **Accent boxes are tinted:** a box in an accent color gets a light fill of that color as well as its border, so the meaning reads at a glance. Gray boxes stay plain.
- **Contrast** (checked in both themes): text 4.5:1 on every surface it sits on, tinted boxes included; box borders 3:1 against the box's own fill; arrows 3:1 against the background and the frames they cross. Each SVG paints its own background, so the numbers hold on any page.

## Shapes and lines
- **Boxes:** at most 10 per diagram, all the same height, rounded corners. A short bold label and up to two lines of smaller detail text.
- **Strokes:** 1 px for boxes and arrows. Frames have no stroke, only a fill and a small label.
- **Arrows:** right angles only, one head each, and the head always points down or right; a branch may step sideways on the way. Arrows never cross each other or run through a box.
- **Planned parts:** dashed boxes and dashed arrows. An arrow to or from a planned box is dashed too.

## Text
- Sentence case for labels, frame names, legend entries and arrow labels. Proper names keep their capitals (Job Explorer, ElevenLabs, SQLite, API).
- Short labels that fit the box with room to spare, measured with a wide average glyph width so they fit in any fallback font.
- Font stack: `Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif`. 16 px labels, 13 px detail lines, 12 px frames, legend and arrow labels.
- Current names only (Job Explorer, not earlier names).

## Layout
- Every box sits on an 8 px grid; columns and rows are listed in each source.
- Generous spacing: 40 px between rows, frames padded 24 px around their boxes.
- Each SVG is at most 880 px wide, so its text shows at full size on GitHub.

## On the page
- Each diagram is a `<picture>` with a `<source media="(prefers-color-scheme: dark)">` for the dark SVG and an `<img>` for the light SVG, so it follows the reader's theme.
- The alt text describes what the diagram shows, not just its name. Each SVG also carries a `<title>` and a `<desc>`.
- SVGs contain no scripts, links, external images or fonts.
