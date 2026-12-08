# 0024. An application's category is optional free text
**Status:** Accepted (changes the `role_track` field set by [ADR 0003](0003-application-tracker-data-model.md))
**Date:** 2026-12-08

## Context
ADR 0003 gave each application a `role_track` from a fixed list of three values. The list doesn't fit most roles, and nothing in the app counts by it: no stat, chart, brief line or query groups applications by track. The repo wording rules (CLAUDE.md) ask for plain product descriptions.

## Decision
- **Free text:** `role_track` is optional free text, trimmed, at most 40 characters. A blank is stored as NULL and shown as "—". The forms show it as **Category**, with an example hint ("e.g. Platform or Data").
- **Field name unchanged:** the column and the backup JSON field stay `role_track`, so backups made before this change still import without a translation step.
- **Existing values become labels:** migration `job_search` 0003 maps the three stored values `support`, `fde` and `other` to `Support`, `FDE` and `Other`, keeping every row. The importer maps the same three values the same way when it reads a backup (see the trade-off below).
- **Downgrade refuses rather than lose data:** it maps the three labels back and refuses, changing nothing, while any other text or a blank category is stored, because the old column holds only the three values and isn't nullable.
- **Tested by** `tests/test_migrations.py::test_migration_0003_turns_tracks_into_labels`, `::test_downgrade_0003_maps_labels_back_and_refuses_other_text`; `tests/test_importer.py::test_old_backups_with_fixed_tracks_still_import`; `tests/test_models.py::test_role_track_over_40_characters_is_rejected`; `tests/test_application_form.py::test_category_is_optional_trimmed_and_blank_shows_a_dash`; `tests/test_export.py::test_blank_category_round_trips_through_a_backup`; `tests/test_saved_jobs_ui.py::test_save_a_job_category_is_optional`.

## Options considered
- **A new fixed list (for example Engineering, Data, Design, Product, Operations, Other):** consistent, but still a list someone has to pick and maintain; the owner chose free text.
- **Clearing the stored values to blank:** loses information the owner entered; the owner chose to keep them as labels.
- **Renaming the field to `category`:** not chosen; the owner kept `role_track` so older backups import as they are.

## Consequences
- Good: a category fits any role, and nothing about the app's wording ties it to one kind of work.
- Good: older backups and the owner's stored values carry over unchanged in meaning.
- Trade-off: free text can drift ("Data" vs "data"); nothing groups by category, so it costs nothing today. A suggestions list is left for later.
- Trade-off: the field's code name (`role_track`) and its label (Category) differ, as module names already do (ADR 0012).
- Trade-off: the importer can't tell an older backup from a newer one, so it maps the three lowercase words `support`, `fde` and `other` to their labels in any backup. A category typed as exactly one of those lowercase words comes back capitalized after a restore.
