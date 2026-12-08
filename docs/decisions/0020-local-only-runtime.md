# 0020. Local-only runtime
**Status:** Accepted
**Date:** 2026-10-19 (the local-first choice in [ADR 0001](0001-stack.md); recorded 2026-12-07)

## Context
Brain Dock is built for one user and holds personal data: today tasks, notes, saved roles and their stages, email triage results and settings; planned modules add email, a calendar and lists. Running locally keeps that data on the user's machine, avoids accounts and a server that would need securing, and keeps the attack surface small. The project's privacy rules (CLAUDE.md) say privacy comes first, data stays on the user's machine, and anything cloud or deployed uses fake data only. Earlier records apply this rule without stating it as a decision of its own: ADR 0001 picks SQLite as "one local file", ADR 0005 secures an app that listens on 127.0.0.1, and ADR 0008 rejects hosted agents because they would run off this machine.

## Decision
Brain Dock runs on the user's own computer, and its data stays there.
- **The web app listens on `127.0.0.1` only** (the documented run command). The Host allow-list, CSRF and Origin checks still apply if it's started another way ([ADR 0005](0005-form-security-on-a-localhost-app.md)). Tests: `test_application_form.py::test_unknown_host_is_refused`, `::test_every_post_route_checks_csrf`.
- **One SQLite file holds the data** (`data/brain_dock.db`, gitignored), and it's the source of truth ([ADR 0004](0004-database-as-source-of-truth.md)). Backups go to `data/backups/`, owner-only.
- **No accounts and no cloud.** Pages load nothing from other sites: the chart library and fonts are vendored, and the CSP blocks other origins. Test: `test_security_headers.py::test_every_response_has_the_policy`.
- **Outside services are opt-in and named.** Today that's the morning brief only (ElevenLabs, Open-Meteo and a Runna calendar feed), off by default and run from its own command, never from the web server ([ADR 0013](0013-spoken-brief-with-elevenlabs.md), [ADR 0014](0014-morning-brief.md)). Test: `test_voice.py::test_off_by_default_sends_nothing`. Each service has a row in [THREAT_MODEL.md](../../THREAT_MODEL.md) that says what it receives.
- **A new outside service or a new kind of personal data is asked about first,** with what data goes where, before it's built.

## Options considered
- **PostgreSQL:** needs a running server; SQLite is one local file that's easy to back up or delete (ADR 0001).
- **Hosted agents run by a provider:** they run the loop and tools off this machine (ADR 0008).
- **A hosted web app with accounts:** rejected. Accounts and a server to secure add risk and maintenance, with no benefit for a single user.

## Consequences
- Good: personal data never leaves the machine unless the user turns on a named, opt-in feature, and each of those is listed with what it sends.
- Good: no server to run, patch or pay for.
- Trade-off: one computer only; there's no sync between devices.
- Trade-off: backups are the user's job (`uv run python -m brain_dock.export`), and today they cover Career Radar only.
- Trade-off: binding to `127.0.0.1` is a documented command, not code (a Known gap in THREAT_MODEL.md).
