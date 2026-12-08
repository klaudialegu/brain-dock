# Architecture

Brain Dock is a small core plus removable modules, running on the user's own computer ([ADR 0007](decisions/0007-core-and-modules.md), [ADR 0020](decisions/0020-local-only-runtime.md)). This page shows what exists today in three diagrams, each answering one question. Planned parts are labelled "planned" and drawn with dashed lines. Each diagram is drawn from a small source in [docs/diagrams/](diagrams/) by `scripts/render_diagrams.py`, in a light and a dark version ([style rules](design/diagram-style.md)).

## 1. System overview

What runs where?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/overview-dark.svg">
  <img src="diagrams/overview-light.svg" alt="Brain Dock on one computer: the browser talks to the core on 127.0.0.1, the core serves the modules (Job Explorer, Inbox, To do, Scratchpad), and modules use the SQLite database and the agent harness. The opt-in morning brief command reads the database and is the only part that reaches outside services. Planned: more modules, and a model API behind the agent harness.">
</picture>

- **Core** (`src/brain_dock/core/`): security (Host allow-list, CSRF and Origin checks, a strict CSP; [ADR 0005](decisions/0005-form-security-on-a-localhost-app.md)), storage and migrations, the shell (rail, Home, Settings, the Brief card; [ADR 0016](decisions/0016-shell-and-module-system.md)), the one-time message bar, and the agent harness. The core never imports a module.
- **Modules** (`src/brain_dock/modules/`): Job Explorer (`job_search`), Inbox, To do and Scratchpad. Each has a manifest, its own routes, tables, migrations and templates. Modules never import each other; `registry.py` is the only place that imports them, and `BRAIN_DOCK_MODULES` turns one off without touching its data. A module that needs another module's page links to it with a plain URL (for example, the inbox links to Job Explorer's prefilled "Save a job" form; [ADR 0011](decisions/0011-inbox-writes-stay-in-the-inbox.md)).
- **Database:** one SQLite file, `data/brain_dock.db` (gitignored), the source of truth ([ADR 0004](decisions/0004-database-as-source-of-truth.md)). Demos and browser tests use separate databases.
- **Agent harness** (`src/brain_dock/core/agents/`, [ADR 0008](decisions/0008-agent-harness.md)): capability passes, a network guard, the LLM gateway, budgets, kill switches, pending approvals and a hash-chained audit log. The inbox agent runs today only from its demo command, on synthetic emails, with plain-Python rules. No model is called yet.
- **Commands:** `brain_dock.brief` prints the text brief and sends nothing. `brain_dock.voice` makes the spoken morning brief (opt-in). `brain_dock.export` writes backups. `brain_dock.modules.inbox.demo` runs the inbox agent on synthetic emails.

## 2. Data flow and trust boundaries

What leaves this computer, and from where?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/data-flow-dark.svg">
  <img src="diagrams/data-flow-light.svg" alt="Inside this computer: the browser posts to the web app with a CSRF token, the web app writes the database and starts agent runs. Only the opt-in morning brief command sends data out: a masked script to ElevenLabs, rounded coordinates to Open-Meteo, and a read-only fetch of the Runna feed. Planned: redacted text to a model API and read-only email access, both from the agent harness.">
</picture>

**Trust boundaries:**
- **This computer:** everything inside it, including the database, backups, the audit key and the voice cache. An attacker who already controls this machine is out of scope ([THREAT_MODEL.md](../THREAT_MODEL.md)).
- **The browser and the web app:** other sites open in the same browser are untrusted. The Host allow-list blocks DNS rebinding, and the CSRF and Origin checks block cross-site posts.
- **Agent runs:** email text is untrusted input. A run can use only its module's declared tools, can't reach the network except the model API, and can't send or delete anything.
- **The network:** today the web app sends nothing out. Only the opt-in morning brief crosses, from its own process, under a network guard that allows one named host per request.

**What leaves this computer:**

| Where | What | When |
|---|---|---|
| ElevenLabs | The masked morning-brief script (at most 420 characters) | Only when the morning brief is turned on and its command runs |
| Open-Meteo | Coordinates rounded to about 10 km, and fixed settings | Same |
| Runna calendar feed | A read-only request; only today's workout is used | Same, if a feed address is stored |
| Model API | Redacted text only | **Planned**; nothing is sent today |
| Email provider | A read-only query for email summaries | **Planned**, with its own ADR (0010) first |

Nothing else leaves. Pages load nothing from other sites.

## 3. Approval flow

Who decides when an agent wants to change something?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/approvals-dark.svg">
  <img src="diagrams/approvals-light.svg" alt="An agent run may call read and draft tools within its pass; send and delete tools are refused. A write tool call becomes a pending approval that nothing runs automatically. The user approves or rejects it on the inbox page: an approved change runs once with exactly the proposed input, a rejected one never runs, and both are recorded in the audit log. Planned: proposals expire after 24 hours, and email actions arrive in the same queue.">
</picture>

- **Built:** a write tool call becomes a pending approval and never runs inside the run. Only the user can run it, from the Approve button on the inbox page. It runs at most once, with exactly the input that was proposed. Rejecting never runs it. Every decision goes into the audit log, with no content. `outbound` and `delete` tools are refused ([ADR 0019](decisions/0019-the-agent-proposes-the-user-decides.md)).
- **Planned:** proposals expire after 24 hours, and email actions (archive, move to trash, label) arrive as proposals in the same queue.
- **Other approvals:** the morning brief is off until the user turns it on in `config.toml`, and each new outside service is asked about before it's built ([ADR 0020](decisions/0020-local-only-runtime.md)). For code, plans, merges and anything hard to undo need the owner's OK ([ADR 0022](decisions/0022-how-ai-written-code-is-checked.md)).

## Planned

- **Lists:** a new module for general-purpose lists, such as a shopping list or a packing list. To do stays its own module.
- **Calendar view:** a new module. A calendar source is a new outside service, asked about first.
- **Email summaries:** read-only access to real email with a narrow query, with its own ADR (0010) first.
- **Email actions:** reversible changes only (archive, move to trash, label), each one a proposal the user approves. They need write access to the mailbox, which the current rules don't allow, so they come with their own ADR first ([ADR 0019](decisions/0019-the-agent-proposes-the-user-decides.md)).
- **The live model client** behind the gateway, with the model judge for the inbox.
