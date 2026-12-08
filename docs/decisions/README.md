# Decision records

Each file records one decision: the context, what was decided, the options considered and the consequences. Records are numbered in the order they were written and never renumbered. A changed decision gets a new record, and the old one's Status points to it. New records start from [template.md](template.md).

Some records were written after the decision was made. Their Date is the date of the decision, and they say when they were recorded. Where the reason for a choice was never written down, the record says "rationale not recorded" instead of guessing.

| # | Decision | Status |
|---|---|---|
| [0001](0001-stack.md) | Stack | Accepted |
| [0002](0002-uv-for-python-and-dependencies.md) | uv for Python and dependencies | Accepted |
| [0003](0003-application-tracker-data-model.md) | Application tracker data model | Accepted; partly superseded by 0004, `role_track` changed by 0024 |
| [0004](0004-database-as-source-of-truth.md) | Database as source of truth, with migrations and JSON backups | Accepted |
| [0005](0005-form-security-on-a-localhost-app.md) | Form security on a localhost app | Accepted |
| [0006](0006-companies-without-applications.md) | Companies without applications are removed | Accepted |
| [0007](0007-core-and-modules.md) | Core + modules | Accepted |
| [0008](0008-agent-harness.md) | Agent harness | Accepted |
| [0009](0009-interested-stage.md) | Saved jobs: the "interested" stage | Accepted |
| 0010 | Reserved for the read-only email brief | Not written yet |
| [0011](0011-inbox-writes-stay-in-the-inbox.md) | Inbox approvals write only inbox data | Accepted |
| [0012](0012-display-names-are-not-module-names.md) | Display names are not module names | Accepted; display name changed by 0023 |
| [0013](0013-spoken-brief-with-elevenlabs.md) | A text brief from module contributions, read aloud by ElevenLabs (opt-in) | Accepted; partly changed by 0014 |
| [0014](0014-morning-brief.md) | The morning brief: a short spoken script | Accepted |
| [0015](0015-todo-module.md) | To do, module #3, and the one free-text exception in the brief | Accepted |
| [0016](0016-shell-and-module-system.md) | The shell: a rail, a Home of cards, and modules that declare them | Accepted |
| [0017](0017-scratchpad.md) | Scratchpad: pages by day, stored as layers | Accepted |
| [0018](0018-remove-with-undo.md) | Remove with Undo | Accepted |
| [0019](0019-the-agent-proposes-the-user-decides.md) | The agent proposes; the user decides | Accepted |
| [0020](0020-local-only-runtime.md) | Local-only runtime | Accepted |
| [0021](0021-brief-audio-from-a-today-pointer.md) | Brief audio is played from a pointer to today's cached file | Accepted; not built yet |
| [0022](0022-how-ai-written-code-is-checked.md) | How AI-written code is checked | Accepted |
| [0023](0023-job-explorer-display-name.md) | Job Explorer is the display name of `job_search` | Accepted |
| [0024](0024-free-text-category.md) | An application's category is optional free text | Accepted |

Design details behind a record live in [docs/design/](../design/). [THREAT_MODEL.md](../../THREAT_MODEL.md) maps each safety rule to the code and test that enforce it.
