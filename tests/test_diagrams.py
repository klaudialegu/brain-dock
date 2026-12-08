"""The architecture diagrams (docs/diagrams/, style rules in docs/design/diagram-style.md):
the committed SVGs match their sources, and every style rule holds."""

import importlib.util
import re
import xml.etree.ElementTree as ET
from itertools import combinations, pairwise

from brain_dock.core.db import REPO_ROOT
from brain_dock.core.palette import CARD, INK, MUTED, PALETTE, PAPER, RING

_spec = importlib.util.spec_from_file_location(
    "render_diagrams", REPO_ROOT / "scripts" / "render_diagrams.py"
)
rd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rd)

SVG = "{http://www.w3.org/2000/svg}"
SOURCES = rd.sources()
NAMES = [p.stem for p in SOURCES]
# Proper names and acronyms that keep their capitals in sentence-case labels.
PROPER = {"SQLite", "API", "ElevenLabs", "Open-Meteo", "Runna", "Job", "Explorer", "Inbox"}


def diagrams():
    return [rd.load(p) for p in SOURCES]


def _luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    high, low = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def segments(arrow):
    return list(pairwise(arrow.points))


def test_there_are_three_diagrams():
    assert NAMES == ["approvals", "data-flow", "overview"]


def test_committed_svgs_match_their_sources():
    """A changed source or renderer without a fresh render fails here (and so in CI)."""
    stale = [p.name for p, svg in rd.outputs().items() if not p.exists() or p.read_text() != svg]
    assert not stale, f"run scripts/render_diagrams.py: {stale}"


def test_each_source_has_a_light_and_a_dark_svg_and_no_strays():
    expected = {f"{n}-{t}.svg" for n in NAMES for t in ("light", "dark")}
    assert {p.name for p in rd.DIAGRAMS.glob("*.svg")} == expected


def test_at_most_ten_boxes_with_equal_heights():
    for d in diagrams():
        assert len(d.boxes) <= 10, d.name
        assert len({b.h for b in d.boxes}) == 1, d.name


def test_at_most_two_accents_plus_gray_and_every_color_in_the_legend():
    for d in diagrams():
        used = {b.color for b in d.boxes} | {a.color for a in d.arrows}
        assert used <= {"gray", *rd.ACCENTS}, d.name
        legend = {color for color, _ in d.legend}
        assert used - {"gray"} <= legend, d.name  # every accent is explained
        if any(b.planned for b in d.boxes) or any(a.planned for a in d.arrows):
            assert "planned" in legend, d.name


def _crosses(s1, s2) -> bool:
    """Axis-aligned segments touch or overlap anywhere."""
    (ax1, ay1), (ax2, ay2) = s1
    (bx1, by1), (bx2, by2) = s2
    return max(min(ax1, ax2), min(bx1, bx2)) <= min(max(ax1, ax2), max(bx1, bx2)) and max(
        min(ay1, ay2), min(by1, by2)
    ) <= min(max(ay1, ay2), max(by1, by2))


def _through_box(seg, box) -> bool:
    (x1, y1), (x2, y2) = seg
    return (
        min(x1, x2) < box.x + box.w
        and max(x1, x2) > box.x
        and min(y1, y2) < box.y + box.h
        and max(y1, y2) > box.y
    )


def test_arrows_are_right_angled_one_headed_and_never_cross():
    for d in diagrams():
        boxes = {(b.x, b.y): b for b in d.boxes}
        for arrow in d.arrows:
            for (x1, y1), (x2, y2) in segments(arrow):
                assert x1 == x2 or y1 == y2, (d.name, arrow.points)  # right angles only
        for a, b in combinations(d.arrows, 2):
            for s1 in segments(a):
                for s2 in segments(b):
                    assert not _crosses(s1, s2), (d.name, a.points, b.points)
        for arrow in d.arrows:  # no arrow runs through a box it doesn't start or end at
            ends = {arrow.points[0], arrow.points[-1]}
            for box in boxes.values():
                touches = any(
                    box.x <= x <= box.x + box.w and box.y <= y <= box.y + box.h for x, y in ends
                )
                if not touches:
                    assert not any(_through_box(s, box) for s in segments(arrow)), (
                        d.name,
                        box.id,
                    )
        for theme in rd.THEMES:  # one head each: one filled path per arrow
            root = ET.fromstring(rd.render(d, theme))
            heads = [p for p in root.iter(f"{SVG}path") if p.get("fill") != "none"]
            assert len(heads) == len(d.arrows), (d.name, theme)


def test_arrows_point_down_or_right():
    for d in diagrams():
        for arrow in d.arrows:
            (px, py), (ex, ey) = arrow.points[-2], arrow.points[-1]
            assert (ex == px and ey > py) or (ey == py and ex > px), (d.name, arrow.points)


def test_planned_parts_are_dashed():
    for d in diagrams():
        planned = {b.id for b in d.boxes if b.planned}
        for theme in rd.THEMES:
            root = ET.fromstring(rd.render(d, theme))
            rects = [r for r in root.iter(f"{SVG}rect") if r.get("stroke")]
            dashed_boxes = {
                (int(r.get("x")), int(r.get("y"))) for r in rects if r.get("stroke-dasharray")
            }
            planned_xy = {(b.x, b.y) for b in d.boxes if b.planned}
            solid_xy = {(b.x, b.y) for b in d.boxes if not b.planned}
            assert planned_xy <= dashed_boxes and not (solid_xy & dashed_boxes), d.name
            lines = [p for p in root.iter(f"{SVG}path") if p.get("fill") == "none"]
            dashed_lines = [p for p in lines if p.get("stroke-dasharray")]
            assert len(dashed_lines) == sum(a.planned for a in d.arrows), (d.name, theme)
        src = rd.tomllib.loads((rd.DIAGRAMS / f"{d.name}.toml").read_text())
        for a in src.get("arrow", []):  # an arrow to or from a planned box is planned
            if a["from"] in planned or a["to"] in planned:
                assert a.get("planned"), (d.name, a["from"], a["to"])


def test_labels_fit_their_boxes():
    for d in diagrams():
        for b in d.boxes:
            room = b.w - 2 * rd.PAD_X
            assert len(b.label) * rd.LABEL_CHAR <= room, (d.name, b.label)
            for sub in b.sub:
                assert len(sub) * rd.SUB_CHAR <= room, (d.name, sub)
            assert rd.text_height(len(b.sub)) + 2 * 12 <= b.h, (d.name, b.id)


def test_svgs_load_nothing_and_run_nothing():
    for path in rd.DIAGRAMS.glob("*.svg"):
        text = path.read_text()
        for banned in ("<script", "foreignObject", "href", "url(", "@import", "<image"):
            assert banned not in text, (path.name, banned)
        for element in ET.fromstring(text).iter():
            assert not any(name.lower().startswith("on") for name in element.attrib), path.name


def test_text_and_strokes_meet_contrast_in_both_themes():
    """Text 4.5:1 on every surface it sits on, including tinted boxes; box borders 3:1
    against the box's own fill; arrows 3:1 against the background and frames they cross."""
    for d in diagrams():
        for theme, c in rd.THEMES.items():
            for surface in ("frame", "background"):
                assert contrast(c["muted"], c[surface]) >= 4.5, (theme, surface)
            for color in {b.color for b in d.boxes}:
                box_fill = rd.fill(color, c)
                assert contrast(c["text"], box_fill) >= 4.5, (d.name, theme, color)
                assert contrast(c["muted"], box_fill) >= 4.5, (d.name, theme, color)
                assert contrast(c[color], box_fill) >= 3, (d.name, theme, color)
            for color in {a.color for a in d.arrows}:
                for surface in ("frame", "background"):
                    assert contrast(c[color], c[surface]) >= 3, (d.name, theme, color, surface)


PICTURE = re.compile(
    r'<picture>\s*<source media="\(prefers-color-scheme: dark\)" '
    r'srcset="diagrams/(?P<dark>[a-z-]+)-dark\.svg">\s*'
    r'<img src="diagrams/(?P<light>[a-z-]+)-light\.svg" alt="(?P<alt>[^"]*)"[^>]*>\s*</picture>'
)


def test_architecture_page_uses_picture_with_dark_source_and_alt_text():
    page = (REPO_ROOT / "docs" / "ARCHITECTURE.md").read_text()
    assert "```mermaid" not in page
    found = {m["light"]: m for m in PICTURE.finditer(page)}
    assert set(found) == set(NAMES)
    for name, m in found.items():
        assert m["dark"] == name
        assert len(m["alt"]) >= 80, name  # describes the diagram, not just names it


def test_light_colors_are_the_app_palette_tokens():
    """The light theme is the app's own palette; the dark theme starts from the same ink
    and paper. A palette change shows up here instead of drifting silently."""
    light = rd.LIGHT
    assert light["background"] == PAPER and light["card"] == CARD
    assert light["text"] == INK and light["muted"] == MUTED and light["gray"] == MUTED
    assert light["sage"] == PALETTE["sage"].ink
    assert light["lavender"] == PALETTE["lavender"].ink
    assert light["frame"] == rd._mix(RING, PAPER, 0.5)
    for accent in rd.ACCENTS:  # accent boxes: a light tint of the same palette color
        assert light[f"{accent}_fill"] == rd._mix(PALETTE[accent].tint, CARD, rd.TINT_LIGHT)
    assert rd.DARK["background"] == INK and rd.DARK["text"] == PAPER


def _sentence_case(text: str) -> bool:
    words = text.split()
    first = words[0]
    if not (first[0].isupper() or first[0].isdigit() or first in PROPER):
        return False
    return all(w in PROPER or not any(ch.isupper() for ch in w) for w in words[1:])


def test_labels_are_sentence_case():
    for d in diagrams():
        texts = [b.label for b in d.boxes] + [t for _, t in d.legend]
        texts += [label for label, *_ in d.frames] + [a.label for a in d.arrows if a.label]
        for text in texts:
            assert _sentence_case(text), (d.name, text)


def test_fits_880px_wide_with_1px_strokes():
    """Wider than 880 px and GitHub shrinks the text; everything stays inside the canvas."""
    for d in diagrams():
        assert d.width <= 880, d.name
        shapes = [(b.x, b.y, b.w, b.h) for b in d.boxes] + [f[1:] for f in d.frames]
        for x, y, w, h in shapes:
            assert x >= 0 and y >= 0 and x + w <= d.width and y + h <= d.height, d.name
        for theme in rd.THEMES:
            root = ET.fromstring(rd.render(d, theme))
            widths = {float(e.get("stroke-width")) for e in root.iter() if e.get("stroke-width")}
            assert widths and max(widths) <= 1, (d.name, theme, widths)


def test_boxes_sit_on_the_grid():
    for d in diagrams():
        for b in d.boxes:
            assert all(v % rd.GRID == 0 for v in (b.x, b.y, b.w, b.h)), (d.name, b.id)


def test_each_svg_has_a_title_a_desc_and_its_own_background():
    for name, theme in [(n, t) for n in NAMES for t in rd.THEMES]:
        root = ET.parse(rd.DIAGRAMS / f"{name}-{theme}.svg").getroot()
        assert root.find(f"{SVG}title").text.strip() and root.find(f"{SVG}desc").text.strip()
        first = root.find(f"{SVG}rect")
        assert first.get("width") == root.get("width") and first.get("height") == root.get("height")
        assert first.get("fill") == rd.THEMES[theme]["background"]
