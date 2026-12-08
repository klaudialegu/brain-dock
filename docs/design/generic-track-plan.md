# Plan: a free-text Category instead of fixed tracks
**Status:** plan review 🟡, its fixes are folded in. Decisions by the owner on 2026-12-08: D1 A (optional free text), D2 A (existing values become labels), the label "Track" becomes "Category", a backup before migrating the real database, and leftover wording in the same slice.

Branch `feat/generic-track` from main.

**Why:** Job Explorer's applications carry a fixed "track" with three choices. The choices don't fit most roles, and nothing in the app counts by them (no stat, chart or query groups by track). A short free-text category fits any role.

## Decisions
- **D1 A:** `role_track` becomes optional free text, trimmed, at most 40 characters; blank is stored as NULL and shown as "—".
- **D2 A:** stored values become labels: `support` → `Support`, `fde` → `FDE`, `other` → `Other`. Nothing is lost.
- **Label:** the field is shown as **Category** (form label, table header, error messages). The column and the backup JSON field stay `role_track`, so old backups still import.

## Steps
1. **Model and migration:**
   - `src/brain_dock/modules/job_search/models.py`: `RoleTrack` is removed; `role_track: str | None` (max 40); one helper cleans the value (trim, blank → None, over 40 → ValueError) for add, save and edit.
   - `migrations/0003_free_text_track.py` (the `job_search` branch): batch mode turns the column into `VARCHAR(40)` NULL and maps the three old values to their labels. Downgrade maps the labels back and refuses (changing nothing) if any other text or a blank (NULL) Category is stored, since the old column holds only the three values and is NOT NULL.
2. **Code:** `schemas.py` (optional string, max 40, label "Category"), `queries.py`, `export.py` (writes the text or null), `importer.py` (reads text; the three old lowercase values from old backups map to their labels, the same as the migration).
3. **Pages:** `templates/partials/application_fields.html` and `templates/saved_form.html` get an optional text input "Category" instead of the dropdown; `templates/applications.html` shows the column "Category" with the text or "—".
4. **Data and wording:**
   - `demo/applications.json`: generic categories (Platform, Data, Design, Operations, Product, Reliability, Research).
   - Demo emails in `demo/inbox/`: the sender becomes "Role Alerts".
   - Tests' own data: support and FDE role titles become generic titles; track values become categories.
   - The old module wording in code comments and docstrings becomes "Job Explorer" (or the code name `job_search` where it names the package); CLAUDE.md's Gmail rule says "role alerts and messages about roles only".
   - THREAT_MODEL.md's "Anything typed into a form" row gains the Category field's test.
   - **ADR 0024** (free-text Category; the column stays `role_track` so old backups import); ADR 0003's Status line and its row in docs/decisions/README.md point to it.
5. **Tests** (`uv run pytest` 838 → 844; 12 IDs renamed or reworded, listed below; none removed without a replacement):
   - New: `tests/test_migrations.py::test_migration_0003_turns_tracks_into_labels` (stored `support`/`fde`/`other` rows become `Support`/`FDE`/`Other`, every row kept), `::test_downgrade_0003_maps_labels_back_and_refuses_other_text` (with a free-text row and a NULL row); `tests/test_importer.py::test_old_backups_with_fixed_tracks_still_import`; `tests/test_application_form.py::test_category_is_optional_trimmed_and_blank_shows_a_dash`; `tests/test_export.py::test_blank_category_round_trips_through_a_backup`; `tests/test_saved_jobs_ui.py::test_save_a_job_category_is_optional`.
   - Changed, same ID: `tests/test_application_form.py::test_typed_values_never_appear_in_logs` now marks the Category field too.
   - Changed, same ID: tests that used `SECRET` (15 characters) or `"x"` as an invalid track keep the Category field as the invalid input, now over 40 characters and containing `SECRET`, so the "a typed value is never repeated in an error" check stays on this field: `tests/test_application_form.py::test_error_messages_never_contain_typed_values` (still 3 messages), `tests/test_importer.py` (the two-problems test at line 143 and the real-file error test at lines 331-336).
   - Every new or changed test is broken once on purpose.
   - **Found while building (test helpers, no ID change):** the 0001-era fixture in `tests/test_migrations.py` stores the real old values (`fde`, `support`); `::test_migration_0002_keeps_every_row` compares every column but the category, which 0003 relabels on the way to head; new `upgrade_to()`/`downgrade()` helpers switch foreign keys off the way `migrate()` does, so batch mode can copy `application`; `tests/inbox_support.py`'s default title and `tests/test_inbox_role_key.py`'s base role use "Full Stack Engineer", so the case-and-hyphen check still has a hyphen to normalize.
6. **Checks:** ruff; `uv run pytest`; `uv run pytest e2e`; a rehearsal of the migration on copies of the real and the demo database, made with SQLite `.backup` into `data/rehearsal/` (gitignored, owner-only) and deleted after the rehearsal (prints counts per stored value only, never other columns); the private-term grep on added lines; /second-opinion on the PR; merge on green CI; check main's CI.
   - **After merge, the owner, in this order:** (1) on the current main, **before pulling the merge**, `uv run python -m brain_dock.export` (export refuses to run on a database that needs migrating, so it must run before the new migration arrives); (2) confirm the new file with `ls -l data/backups/`; (3) `git pull`; (4) `uv run python -m brain_dock.db`.

## Test IDs that change (before → after)
- `tests/test_application_form.py::test_invalid_input_is_rejected_with_a_field_message[change0-role_track-Track: Input should be]` → `[change0-role_track-Category: String should have at most 40 characters]` (an over-long category replaces the unknown-track case)
- `tests/test_edit_and_stages.py::test_edit_uses_the_same_validation[change1-Track: Input should be]` → `[change1-Category: String should have at most 40 characters]`
- `tests/test_importer.py::test_errors_name_entry_and_field_but_never_the_value[bad_entry0-entry 2, role_track: Input should be]` → `[bad_entry0-entry 2, role_track: String should have at most 40 characters]`
- `tests/test_models.py::test_unknown_role_track_is_rejected` → `::test_role_track_over_40_characters_is_rejected`
- `tests/test_models.py::test_all_stages_and_tracks` → `::test_all_stages`
- `tests/test_runs.py::test_keys_must_be_hashes_never_content[Senior Support Engineer at Acme]` → `[Senior Backend Engineer at Acme]`
- `tests/test_applications_page.py::test_applications_page_is_career_radar` → `::test_applications_page_is_job_explorer`
- `tests/test_applications_page.py::test_module_pages_title_career_radar[...]` (5 IDs: `/applications`, `/applications/new`, `/applications/saved/new`, `/applications/{id}/edit`, `/companies/{company_id}`) → `::test_module_pages_title_job_explorer[...]` (same 5 parameters)

The PR shows the real before/after `pytest --collect-only -q` diff.

## Not in this slice
- No stat, chart or filter by category.
- No suggestions list for categories (each is typed).
