# 0023. Job Explorer is the display name of `job_search`
**Status:** Accepted (changes the display name set by [ADR 0012](0012-display-names-are-not-module-names.md) and decision D5 in [docs/design/ui-shell-plan.md](../design/ui-shell-plan.md))
**Date:** 2026-12-07

## Context
ADR 0012 split each module's stable code name from its display name, which is wording. Module #1's display name was "Career Radar", and its descriptions didn't say plainly what the module holds. The repo wording rules (CLAUDE.md) ask for plain product descriptions.

## Decision
- The display name of `job_search` is **Job Explorer** everywhere it's shown: the rail, the Home card, page headings and titles, the README and the current docs.
- It's described by what it holds: saved roles and applications, their stages, a pipeline chart and stats.
- The code name `job_search` doesn't change, so folders, templates, `BRAIN_DOCK_MODULES`, migrations and saved Home layouts (keyed on the card id `job_search`) are untouched.
- Dated records stay as written: earlier ADRs, the design plans in docs/design/ and CHANGELOG.md keep the old name, because they describe what was true then.

## Options considered
- **"Job explorer" on the card and page, "Jobs" in the rail** (D5 B): not chosen; the owner picked one name everywhere (rationale not recorded).
- **Rewriting every earlier record with the new name:** not chosen; records are never rewritten, and a changed decision gets a new record ([docs/decisions/README.md](README.md)).

## Consequences
- Good: a wording-only change; no migration and no change to stored data.
- Trade-off: older ADRs and plans use the old name; this record and ADR 0012's status line link the two.
