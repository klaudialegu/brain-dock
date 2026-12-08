"""Render the architecture diagrams: docs/diagrams/<name>.toml -> <name>-light.svg and
<name>-dark.svg. Style rules: docs/design/diagram-style.md.

    uv run python scripts/render_diagrams.py          # write the SVGs
    uv run python scripts/render_diagrams.py --check  # exit 1 if a committed SVG is stale

Standard library only, and deterministic: the same source always gives the same bytes, so
a test can compare the committed SVGs with a fresh render.
"""

import sys
import tomllib
from dataclasses import dataclass
from html import escape
from itertools import pairwise
from pathlib import Path

from brain_dock.core.palette import CARD, INK, MUTED, PALETTE, PAPER, RING

REPO = Path(__file__).resolve().parents[1]
DIAGRAMS = REPO / "docs" / "diagrams"
GRID = 8
FONT = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
LABEL_SIZE, SUB_SIZE, SMALL_SIZE = 16, 13, 12
# Average glyph widths, on the wide side so a label that passes fits in any fallback font.
LABEL_CHAR, SUB_CHAR = 9.4, 7.3
LEGEND_CHAR = 6.5  # legend spacing only; nothing has to fit inside it
ASCENT, LABEL_STEP, SUB_STEP, DESCENT = 13, 20, 18, 3  # text block metrics, px
PAD_X = 14
HEAD = 6  # arrowhead length


def _mix(fg: str, bg: str, alpha: float) -> str:
    f = [int(fg[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i : i + 2], 16) for i in (1, 3, 5)]
    mixed = (round(alpha * x + (1 - alpha) * y) for x, y in zip(f, b, strict=True))
    return "#" + "".join(f"{v:02X}" for v in mixed)


TINT_LIGHT, TINT_DARK = 0.35, 0.16

# Light: the app's own tokens (palette.py). Frames are the ring color at half strength.
LIGHT = {
    "background": PAPER,
    "frame": _mix(RING, PAPER, 0.5),
    "card": CARD,
    "text": INK,
    "muted": MUTED,
    "gray": MUTED,
    "sage": PALETTE["sage"].ink,
    "lavender": PALETTE["lavender"].ink,
    # Accent boxes are filled with a light tint of their accent, light enough that the
    # accent border keeps 3:1 against it.
    "sage_fill": _mix(PALETTE["sage"].tint, CARD, TINT_LIGHT),
    "lavender_fill": _mix(PALETTE["lavender"].tint, CARD, TINT_LIGHT),
}
# Dark: the app has no dark theme, so this set is derived from the same tokens: ink becomes
# the background, paper the text, and the two accent hues are lightened to pass contrast.
DARK_BACKGROUND = INK
DARK = {
    "background": DARK_BACKGROUND,
    "frame": _mix(PAPER, DARK_BACKGROUND, 0.05),
    "card": _mix(PAPER, DARK_BACKGROUND, 0.09),
    "text": PAPER,
    "muted": "#ABA59B",
    "gray": "#ABA59B",
    "sage": "#74C392",
    "lavender": "#B4A7EC",
    "sage_fill": _mix("#74C392", DARK_BACKGROUND, TINT_DARK),
    "lavender_fill": _mix("#B4A7EC", DARK_BACKGROUND, TINT_DARK),
}
THEMES = {"light": LIGHT, "dark": DARK}
ACCENTS = ("sage", "lavender")


@dataclass(frozen=True)
class Box:
    id: str
    label: str
    sub: tuple[str, ...]
    x: int  # left
    y: int  # top
    w: int
    h: int
    color: str  # gray, sage or lavender
    planned: bool

    @property
    def cx(self) -> int:
        return self.x + self.w // 2

    @property
    def cy(self) -> int:
        return self.y + self.h // 2


@dataclass(frozen=True)
class Arrow:
    points: tuple[tuple[int, int], ...]
    color: str
    planned: bool
    label: str


@dataclass(frozen=True)
class Diagram:
    name: str
    title: str
    desc: str
    width: int
    height: int
    boxes: tuple[Box, ...]
    arrows: tuple[Arrow, ...]
    frames: tuple[tuple[str, int, int, int, int], ...]  # label, x, y, w, h
    legend: tuple[tuple[str, str], ...]  # (color or "planned", text)
    legend_y: int


def load(path: Path) -> Diagram:
    src = tomllib.loads(path.read_text())
    cols, rows = src["columns"], src["rows"]
    w, h = src["box_width"], src["box_height"]
    boxes = {}
    for b in src["box"]:
        boxes[b["id"]] = Box(
            b["id"],
            b["label"],
            tuple(b.get("sub", [])),
            cols[b["col"]] - w // 2,
            rows[b["row"]] - h // 2,
            w,
            h,
            b.get("color", "gray"),
            b.get("planned", False),
        )
    arrows = tuple(_arrow(a, boxes, src.get("row_gap", 0)) for a in src.get("arrow", []))
    frames = []
    for f in src.get("frame", []):
        members = [boxes[i] for i in f["boxes"]]
        left = min(b.x for b in members) - 24
        top = min(b.y for b in members) - 40
        right = max(b.x + b.w for b in members) + 24
        bottom = max(b.y + b.h for b in members) + 24
        frames.append((f["label"], left, top, right - left, bottom - top))
    bottom = max([b.y + b.h for b in boxes.values()] + [f[2] + f[4] for f in frames])
    legend_y = bottom + 40
    return Diagram(
        path.stem,
        src["title"],
        src["desc"],
        src["width"],
        legend_y + 32,
        tuple(boxes.values()),
        arrows,
        tuple(frames),
        tuple((i["color"], i["text"]) for i in src["legend"]),
        legend_y,
    )


def _arrow(a: dict, boxes: dict[str, Box], row_gap: int) -> Arrow:
    s, t = boxes[a["from"]], boxes[a["to"]]
    start, end = a.get("start", "bottom"), a.get("end", "top")
    so, eo, lane = a.get("start_offset", 0), a.get("end_offset", 0), a.get("lane", 0)
    sp = {
        "bottom": (s.cx + so, s.y + s.h),
        "top": (s.cx + so, s.y),
        "right": (s.x + s.w, s.cy + so),
        "left": (s.x, s.cy + so),
    }[start]
    ep = {"top": (t.cx + eo, t.y), "left": (t.x, t.cy + eo)}[end]
    (sx, sy), (ex, ey) = sp, ep
    vertical_start = start in ("bottom", "top")
    if end == "top":
        if vertical_start:
            if sx == ex:
                pts = [sp, ep]
            else:  # down (or up), across, down
                lane_y = ey - a.get("lane_gap", row_gap // 2) + lane
                pts = [sp, (sx, lane_y), (ex, lane_y), ep]
        else:  # across, then down
            pts = [sp, (ex, sy), ep]
    else:  # end == "left": the head points right
        if vertical_start:
            pts = [sp, (sx, ey), ep]
        elif sy == ey:
            pts = [sp, ep]
        else:  # across, down, across
            mid = (sx + ex) // 2 + lane
            pts = [sp, (mid, sy), (mid, ey), ep]
    return Arrow(tuple(pts), a.get("color", "gray"), a.get("planned", False), a.get("label", ""))


def fill(color: str, c: dict) -> str:
    return c[f"{color}_fill"] if color in ACCENTS else c["card"]


def text_height(sub_lines: int) -> int:
    """Height of a box's text block: the label, then its detail lines."""
    if not sub_lines:
        return ASCENT + DESCENT
    return ASCENT + LABEL_STEP + SUB_STEP * (sub_lines - 1) + DESCENT


def _f(n: float) -> str:
    return f"{n:.1f}".rstrip("0").rstrip(".")


def render(d: Diagram, theme: str) -> str:
    c = THEMES[theme]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{d.width}" height="{d.height}" viewBox="0 0 {d.width} {d.height}" '
        f'role="img" aria-labelledby="{d.name}-title {d.name}-desc">',
        f'<title id="{d.name}-title">{escape(d.title)}</title>',
        f'<desc id="{d.name}-desc">{escape(d.desc)}</desc>',
        f'<rect width="{d.width}" height="{d.height}" fill="{c["background"]}"/>',
        f'<g font-family="{FONT}">',
    ]
    for label, x, y, w, h in d.frames:
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{c["frame"]}"/>')
        out.append(
            f'<text x="{x + 16}" y="{y + 22}" font-size="{SMALL_SIZE}" '
            f'fill="{c["muted"]}">{escape(label)}</text>'
        )
    for arrow in d.arrows:
        out.extend(_draw_arrow(arrow, c))
    for b in d.boxes:
        dash = ' stroke-dasharray="5 4"' if b.planned else ""
        out.append(
            f'<rect x="{b.x}" y="{b.y}" width="{b.w}" height="{b.h}" rx="10" '
            f'fill="{fill(b.color, c)}" stroke="{c[b.color]}" stroke-width="1"{dash}/>'
        )
        top = b.cy - text_height(len(b.sub)) // 2 + ASCENT
        out.append(
            f'<text x="{b.x + PAD_X}" y="{top}" font-size="{LABEL_SIZE}" font-weight="600" '
            f'fill="{c["text"]}">{escape(b.label)}</text>'
        )
        for i, sub in enumerate(b.sub, start=1):
            out.append(
                f'<text x="{b.x + PAD_X}" y="{top + LABEL_STEP + (i - 1) * SUB_STEP}" '
                f'font-size="{_f(SUB_SIZE)}" '
                f'fill="{c["muted"]}">{escape(sub)}</text>'
            )
    x = 24
    for color, text in d.legend:
        y = d.legend_y
        if color == "planned":
            out.append(
                f'<rect x="{x}" y="{y - 9}" width="22" height="12" rx="3" fill="none" '
                f'stroke="{c["gray"]}" stroke-width="1" stroke-dasharray="4 3"/>'
            )
        else:
            out.append(
                f'<rect x="{x}" y="{y - 9}" width="22" height="12" rx="3" '
                f'fill="{fill(color, c)}" stroke="{c[color]}" stroke-width="1"/>'
            )
        out.append(
            f'<text x="{x + 30}" y="{y + 1}" font-size="{SMALL_SIZE}" '
            f'fill="{c["muted"]}">{escape(text)}</text>'
        )
        x += 30 + round(len(text) * LEGEND_CHAR) + 32
    out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _draw_arrow(a: Arrow, c: dict) -> list[str]:
    pts = list(a.points)
    (px, py), (ex, ey) = pts[-2], pts[-1]
    dx, dy = (ex > px) - (ex < px), (ey > py) - (ey < py)
    base = (ex - dx * HEAD, ey - dy * HEAD)
    line = [*pts[:-1], base]
    d = "M" + " L".join(f"{x} {y}" for x, y in line)
    dash = ' stroke-dasharray="5 4"' if a.planned else ""
    color = c[a.color]
    out = [f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1"{dash}/>']
    if dy:  # pointing down
        head = f"{ex - 4} {ey - dy * HEAD} L{ex + 4} {ey - dy * HEAD} L{ex} {ey}"
    else:  # pointing right
        head = f"{ex - dx * HEAD} {ey - 4} L{ex - dx * HEAD} {ey + 4} L{ex} {ey}"
    out.append(f'<path d="M{head} Z" fill="{color}"/>')
    if a.label:
        (x1, y1), (x2, y2) = max(
            pairwise(pts), key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1])
        )
        if y1 == y2:  # horizontal: above the line, centered
            mx = (x1 + x2) // 2
            out.append(
                f'<text x="{mx}" y="{y1 - 6}" font-size="{SMALL_SIZE}" text-anchor="middle" '
                f'fill="{c["muted"]}">{escape(a.label)}</text>'
            )
        else:  # vertical: to the right, at the middle
            my = (y1 + y2) // 2
            out.append(
                f'<text x="{x1 + 8}" y="{my + 4}" font-size="{SMALL_SIZE}" '
                f'fill="{c["muted"]}">{escape(a.label)}</text>'
            )
    return out


def sources() -> list[Path]:
    return sorted(DIAGRAMS.glob("*.toml"))


def outputs() -> dict[Path, str]:
    result = {}
    for src in sources():
        diagram = load(src)
        for theme in THEMES:
            result[DIAGRAMS / f"{src.stem}-{theme}.svg"] = render(diagram, theme)
    return result


def main(argv: list[str]) -> int:
    stale = []
    for path, svg in outputs().items():
        if "--check" in argv:
            if not path.exists() or path.read_text() != svg:
                stale.append(path.name)
        else:
            path.write_text(svg)
    if stale:
        print("Stale diagrams (run scripts/render_diagrams.py):", ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
