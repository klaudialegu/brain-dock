# Plan: designed SVG diagrams for docs/ARCHITECTURE.md
**Status:** requested on 2026-12-07; plan review 🟡, its fixes are folded in below. The owner approves the look from previews before merge.

Branch `docs/designed-diagrams`, from main after the README cleanup PR merged.

## Goal
Replace the three Mermaid diagrams in docs/ARCHITECTURE.md (system overview; data flow and trust boundaries; approval flow) with crisp, designed SVGs, generated from a small text source per diagram, in light and dark versions, with CI failing when a committed SVG doesn't match its source.

## Steps
1. **Style rules** in `docs/design/diagram-style.md`:
   - Colors come from the app's own tokens (`src/brain_dock/core/palette.py`, `src/brain_dock/static/app.css`): paper `#F8F5EF`, card `#FFFEFB`, ink `#1D1B18`, muted `#6B6862`, ring `#E9E3D8`, plus at most two accent inks per diagram (sage `#4E9A6E` and lavender `#8C7BD0`) and gray. The app has no dark theme, so the dark set is derived (dark paper, light ink, the same two accent hues lightened until they pass contrast) and written down in the style doc.
   - Color means one thing per diagram, explained in a small legend. Thin strokes (0.5 to 1 px). Right-angle arrows with one head that always points down or right (a branch may step sideways), never crossing. At most 10 boxes, equal heights, short sentence-case labels. Planned parts dashed. A fixed grid with generous spacing.
2. **Sources:** `docs/diagrams/overview.toml`, `data-flow.toml`, `approvals.toml`. Each lists boxes (id, label, grid column and row, role: neutral, accent 1, accent 2, planned), frames (for example "This computer", "Outside"), arrows (from, to, optional bend, optional short label) and a legend. Read with `tomllib` from the standard library. Uses current names (Job Explorer).
3. **Renderer:** `scripts/render_diagrams.py`, standard library only (no new dependency). It writes `docs/diagrams/<name>-light.svg` and `<name>-dark.svg`, deterministic byte for byte, with a `<title>` and `<desc>` in each SVG. Each SVG paints its own opaque background (paper in light, the derived dark paper in dark), and contrast is tested against that background. The ring color `#E9E3D8` is only used for frames' fill, never as a stroke that must pass 3:1. No scripts, no external references, system font stack (`Inter, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif`). `--check` exits non-zero when a committed SVG differs.
4. **Page:** docs/ARCHITECTURE.md shows each diagram with `<picture>`: a `<source media="(prefers-color-scheme: dark)">` for the dark SVG and an `<img>` for the light SVG, with descriptive alt text. The Mermaid blocks are removed; the text sections stay.
5. **Tests** (`tests/test_diagrams.py`; CI already runs pytest, so a stale SVG fails CI):
   - `::test_there_are_three_diagrams` (added while building: without it, an empty sources folder would let every other test pass)
   - `::test_committed_svgs_match_their_sources`
   - `::test_each_source_has_a_light_and_a_dark_svg_and_no_strays`
   - `::test_at_most_ten_boxes_with_equal_heights`
   - `::test_at_most_two_accents_plus_gray_and_every_color_in_the_legend`
   - `::test_arrows_are_right_angled_one_headed_and_never_cross`
   - `::test_arrows_point_down_or_right`
   - `::test_planned_parts_are_dashed`
   - `::test_labels_fit_their_boxes` (character budget per box width)
   - `::test_svgs_load_nothing_and_run_nothing` (no `<script>`, no `foreignObject`, no external `href`)
   - `::test_text_and_strokes_meet_contrast_in_both_themes` (text 4.5:1, strokes and accents 3:1)
   - `::test_architecture_page_uses_picture_with_dark_source_and_alt_text`
   - `::test_light_colors_are_the_app_palette_tokens` (imports INK, MUTED, PAPER, CARD and the sage and lavender inks from `brain_dock.core.palette`, so a palette change can't drift silently)
   - `::test_labels_are_sentence_case`
   - `::test_fits_880px_wide_with_1px_strokes` (added after the PR review)
   - `::test_boxes_sit_on_the_grid`
   - `::test_each_svg_has_a_title_a_desc_and_its_own_background`
   Each is broken once on purpose before merge. Test count: 821 → 838; no existing test removed or renamed.
6. **Checks and previews:** ruff; `uv run pytest`; the private-term grep on added lines; README/docs link check; renders of all three diagrams in light and dark (rendered locally in WebKit), plus the pushed branch's ARCHITECTURE.md on github.com in Safari in both themes, for the owner's approval before merge; /second-opinion on the PR; merge on green CI after the owner approves the look; check main's CI.

## Boxes per diagram (at most 10)
- **Overview (9):** browser; core; modules (Job Explorer, Inbox, To do, Scratchpad); planned modules (Lists, Calendar view, Email summaries); agent harness; SQLite database; morning brief command; outside services (ElevenLabs, Open-Meteo, Runna feed); model API (planned). Frames: This computer, Outside.
- **Data flow (10):** browser; web app; database; morning brief command (keys in the macOS keychain); agent harness; ElevenLabs; Open-Meteo; Runna feed; model API (planned); email provider (planned). The keychain joins the command's box (it was its own box in the Mermaid version), to stay within 10. Frames: This computer, Outside.
- **Approval flow (10):** agent run; read and draft tools; send or delete refused; pending approval; user decides; runs once with exact input; rejected; audit log; expires after 24 h (planned); email actions (planned).

## Not in this slice
- No change to the app's UI or palette. No new dependency. README changes one line: the architecture link says "three diagrams" instead of "one diagram".
- This plan is committed as docs/design/diagrams-plan.md.
