# Architecture

Brain Dock is a small core plus removable modules, running on the user's own computer ([ADR 0007](decisions/0007-core-and-modules.md), [ADR 0020](decisions/0020-local-only-runtime.md)). This page shows what exists today; anything planned is labelled "planned" and drawn with dashed lines.

```mermaid
flowchart LR
    user(("User"))

    subgraph mac["This computer: all data stays here"]
        browser["Browser"]

        subgraph app["Web app: FastAPI on 127.0.0.1 only"]
            core["Core<br/>Host allow-list, CSRF, CSP<br/>rail, Home, Settings, Brief card<br/>migrations"]
            subgraph mods["Modules, enabled in registry.py"]
                radar["Career Radar"]
                inbox["Inbox"]
                todo["To do"]
                pad["Scratchpad"]
            end
            approve{{"Approve or Reject<br/>the user, one item at a time"}}
        end

        subgraph harness["Agent harness: core/agents"]
            runner["Run: capability pass,<br/>network guard, kill switches"]
            gateway["LLM gateway<br/>redacted text only"]
            pending["Pending approvals"]
            audit["Audit log<br/>hash chain, no content"]
        end

        db[("SQLite<br/>data/brain_dock.db")]
        demo["Inbox demo command<br/>synthetic emails, demo.db"]
        voice["Voice command, opt-in<br/>brain_dock.voice"]
        cache[("data/voice_cache/")]
        keychain["macOS keychain"]

        lists["Lists (planned)"]
        calendar["Calendar view (planned)"]
        summaries["Email summaries (planned)<br/>read-only, ADR 0010"]
        actions["Email actions (planned)<br/>reversible only, ADR 0019"]
    end

    subgraph outside["Outside services: opt-in, morning brief only"]
        eleven["ElevenLabs<br/>gets the masked script"]
        meteo["Open-Meteo<br/>gets rounded coordinates"]
        runna["Runna calendar feed<br/>read-only"]
    end

    modelapi["Model API (planned)"]
    mailbox["Email provider (planned)"]

    user --> browser
    browser -- "form posts with CSRF token" --> core
    core --> mods
    mods --> db
    core --> db
    inbox -. "link to a prefilled form, ADR 0011" .-> radar

    demo --> runner
    runner -- "write tool call" --> pending
    runner --> audit
    runner --> gateway
    gateway -. "redacted text, planned" .-> modelapi
    pending --> approve
    browser --> approve
    approve -- "runs once, exact input" --> inbox
    approve --> audit

    voice -- "reads brief lines" --> db
    voice --> keychain
    voice --> cache
    voice --> eleven
    voice --> meteo
    voice --> runna

    summaries -.-> mailbox
    actions -.-> pending

    classDef planned stroke-dasharray: 5 5
    class lists,calendar,summaries,actions,modelapi,mailbox planned
```

## The parts

- **Core** (`src/brain_dock/core/`): security (Host allow-list, CSRF and Origin checks, a strict CSP; [ADR 0005](decisions/0005-form-security-on-a-localhost-app.md)), storage and migrations, the shell (rail, Home, Settings, the Brief card; [ADR 0016](decisions/0016-shell-and-module-system.md)), the one-time message bar, and the agent harness. The core never imports a module.
- **Modules** (`src/brain_dock/modules/`): Career Radar (`job_search`), Inbox, To do and Scratchpad. Each has a manifest, its own routes, tables, migrations and templates. Modules never import each other; `registry.py` is the only place that imports them, and `BRAIN_DOCK_MODULES` turns one off without touching its data.
- **Database:** one SQLite file, `data/brain_dock.db` (gitignored), the source of truth ([ADR 0004](decisions/0004-database-as-source-of-truth.md)). Demos and browser tests use separate databases.
- **Agent harness** (`src/brain_dock/core/agents/`, [ADR 0008](decisions/0008-agent-harness.md)): capability passes, a network guard, the LLM gateway, budgets, kill switches, pending approvals and a hash-chained audit log.
- **Commands:** `brain_dock.brief` prints the text brief and sends nothing. `brain_dock.voice` makes the spoken morning brief (opt-in). `brain_dock.export` writes backups. `brain_dock.modules.inbox.demo` runs the inbox agent on synthetic emails.

## Data flow

1. The browser talks only to the web app on `127.0.0.1`. Every form post carries a CSRF token.
2. Modules read and write their own tables in the one database. A module that needs another module's page links to it with a plain URL (for example, the inbox links to Career Radar's prefilled "Save a job" form; [ADR 0011](decisions/0011-inbox-writes-stay-in-the-inbox.md)).
3. **The inbox agent** runs today only from the demo command, on synthetic emails, with plain-Python rules. No model is called yet: the gateway exists, but the live model client is planned.
4. **The morning brief** is a separate command, not the web server. It reads each shown module's brief lines, the ElevenLabs key and the feed address from the keychain, and sends only what's listed below.

## Trust boundaries

- **This computer:** everything inside it, including the database, backups, the audit key and the voice cache. An attacker who already controls this machine is out of scope ([THREAT_MODEL.md](../THREAT_MODEL.md)).
- **The browser and the web app:** other sites open in the same browser are untrusted. The Host allow-list blocks DNS rebinding, and the CSRF and Origin checks block cross-site posts.
- **Agent runs:** email text is untrusted input. A run can use only its module's declared tools, can't reach the network except the model API, and can't send or delete anything.
- **The network:** crossed only by the opt-in morning brief, from its own process, under a network guard that allows one named host per request.

## What leaves this computer

| Where | What | When |
|---|---|---|
| ElevenLabs | The masked morning-brief script (at most 420 characters) | Only when the morning brief is turned on and its command runs |
| Open-Meteo | Coordinates rounded to about 10 km, and fixed settings | Same |
| Runna calendar feed | A read-only request; only today's workout is used | Same, if a feed address is stored |
| Model API | Redacted text only | **Planned**; nothing is sent today |

Nothing else leaves. Pages load nothing from other sites.

## Where approvals happen

- **Agent changes:** a write tool call becomes a pending approval. Only the user can run it, from the Approve button on the inbox page. It runs at most once, with exactly the input that was proposed, and the decision goes into the audit log ([ADR 0019](decisions/0019-the-agent-proposes-the-user-decides.md)).
- **Outside services:** the morning brief is off until the user turns it on in `config.toml`, and each new outside service is asked about before it's built ([ADR 0020](decisions/0020-local-only-runtime.md)).
- **Code changes:** plans, merges and anything hard to undo need the owner's OK ([ADR 0022](decisions/0022-how-ai-written-code-is-checked.md)).

## Planned

- **Lists:** a new module for general-purpose lists, such as a shopping list or a packing list. To do stays its own module.
- **Calendar view:** a new module. A calendar source is a new outside service, asked about first.
- **Email summaries:** read-only access to real email with a narrow query, with its own ADR (0010) first.
- **Email actions:** reversible changes only (archive, move to trash, label), each one a proposal the user approves. They need write access to the mailbox, which the current rules don't allow, so they come with their own ADR first ([ADR 0019](decisions/0019-the-agent-proposes-the-user-decides.md)).
- **The live model client** behind the gateway, with the model judge for the inbox.
