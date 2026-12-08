# 0021. Brief audio is played from a pointer to today's cached file
**Status:** Accepted; not built yet (UI shell PR 4)
**Date:** 2026-11-18 (decision D4, option A, in [docs/design/ui-shell-plan.md](../design/ui-shell-plan.md); recorded 2026-12-07)

## Context
The Play brief button in the header is display-only for now ([ADR 0016](0016-shell-and-module-system.md)). The spoken morning brief is made by a separate command, `uv run python -m brain_dock.voice`, which sends the masked script to ElevenLabs from its own process, inside the network guard ([ADR 0013](0013-spoken-brief-with-elevenlabs.md) point 7, [ADR 0014](0014-morning-brief.md) point 7). ADR 0013 notes that the guard covers a whole process, so playback in the web app needed its own design. Each generation costs credits (up to 420 characters), and the command caches the audio in `data/voice_cache/`.

## Decision
The web app only plays audio the command already made; it never generates any.
- After each successful morning brief, the voice command writes `data/voice_cache/today.json`, owner-only. It holds only the date and the audio file's name.
- `/brief/audio` reads that pointer and serves the file only when the date is today and the name is a bare cache file name (64 hex characters + `.mp3`) inside `data/voice_cache/`, with `Cache-Control: no-store`.
- The web server never rebuilds the script, reads the keychain or touches the network.
- With no file for today, the button says "No brief audio yet" and the brief page shows the command.
- THREAT_MODEL.md gets a row: the audio holds the greeting name and the workout name, and it's served on 127.0.0.1 only, from that one pointer.

Planned tests (from the plan): `test_brief_core.py::test_audio_is_todays_cached_file_only`, `::test_audio_pointer_outside_the_cache_is_refused`, `::test_voice_writes_the_today_pointer_owner_only`, `::test_no_audio_says_how_to_make_it`.

## Options considered
- **B: the button can also generate,** by starting the voice command as a separate process. The guard stays per process, and the daily and monthly caps are unchanged, but one click can cost up to 420 credits.

## Consequences
- Good: the web server keeps no outside connection at all; only the command talks to ElevenLabs.
- Good: playing the brief costs nothing, because it reuses the cached file.
- Good: the strict file-name check means a bad pointer can't make the server hand out any other file.
- Trade-off: the button plays nothing until the command has run that day.
