# 0019. The agent proposes; the user decides
**Status:** Accepted
**Date:** 2026-12-07 (it gathers into one rule what [ADR 0007](0007-core-and-modules.md) rule 4 and [ADR 0008](0008-agent-harness.md) already require)

## Context
Brain Dock holds personal data, and its agents read content written by other people. Today the one agent is the inbox triage: it reads emails (synthetic demo emails only, loaded by `uv run python -m brain_dock.modules.inbox.demo`) and proposes one kind of change, accepting a suggestion. It runs on plain-Python rules; no model is called yet (the live model client is planned, ADR 0008). Planned modules would read real email and a calendar and propose changes such as archiving an email or adding an event.

An email is text written by a stranger, and it can hold instructions aimed at a model (prompt injection). A rule stated only in a prompt can be ignored by the model, so it isn't a safety control.

## Decision
No action that changes data runs without the user's explicit approval. This is enforced in code, not in prompts.

**Enforced today** (code in `src/brain_dock/core/agents/`, tests under `tests/`):
- **Tools declare their effect:** `read`, `draft`, `write`, `outbound` or `delete` (`tools.py`). A run may call only the tools on its module's capability pass (`passes.py`).
- **A write only creates a proposal.** Calling a `write` tool during a run creates a pending approval and never runs the tool (`approvals.py`). Test: `test_capability_pass.py::test_write_tool_never_runs_inside_a_run`.
- **Only the user can run a proposal,** from the inbox page's Approve button (a form post with a CSRF token). No agent tool can approve, and approve is refused while a run is active. Tests: `test_approvals.py::test_an_agent_cannot_approve`; `test_inbox_triage.py::test_approve_is_refused_while_a_run_is_active`.
- **An approval runs at most once, with exactly the input that was proposed.** The input is stored with a keyed hash and checked again before the tool runs. Each approval covers one item. Tests: `test_approvals.py::test_approve_runs_the_tool_exactly_once`, `::test_a_changed_input_is_refused`.
- **Rejecting never runs the tool** and keeps a short reason code. Test: `test_approvals.py::test_reject_never_runs_the_tool_and_keeps_its_reason`.
- **No sending and no deleting.** `outbound` and `delete` effects are refused unless an Accepted ADR grants an exception, and there are none. Tests: `test_agent_tools.py::test_forbidden_effects_need_an_exception`; `test_capability_pass.py::test_a_forbidden_tool_never_runs_even_on_a_pass`.
- **Untrusted content is data.** Email text can reach a model only as redacted text through the gateway, and a run's network guard blocks every connection except the model API. Tests: `test_gateway.py::test_plain_strings_are_refused_and_audited`; `test_network_guard.py::test_dns_for_a_host_not_on_the_allowlist_is_refused`.
- **Every decision is logged locally:** who decided ("human"), the outcome and when, as keyed hashes with no message content. Tests: `test_approvals.py::test_decisions_are_audited_as_human`; `test_inbox_workflow.py::test_decisions_leave_no_content_or_thresholds_in_core_tables_audit_or_logs`.
- **Nothing runs a proposal automatically.** There is no scheduler; a pending approval waits until the user approves or rejects it.

**Decided, not built yet:**
- **Proposals expire after 24 hours** and are never run automatically. Today a pending approval doesn't expire.
- **Email actions offer only reversible changes** (archive, move to trash, label). Permanent delete and sending email are not offered. Email actions need write access to the mailbox, which the current privacy rule (read-only email access) doesn't allow, so they come with their own ADR and that rule change first.
- **Batch approval of a visible list.** Today each approval covers one item.
- **An end-to-end test with an injected email** that asks the agent to send data out comes with the model judge ([THREAT_MODEL.md](../../THREAT_MODEL.md), Known gaps).

## Options considered
- **A prompt-only rule ("ask before acting"):** rejected; a model can be talked out of it, so it can't be enforced.
- **Full autonomy with undo:** rejected; undo can't reverse a privacy leak or a sent message.
- **User-configured automatic rules** (for example, always archive newsletters): deferred. They would need their own record and stay opt-in.

## Consequences
- Good: if the model is fooled, the worst outcome is an unwanted suggestion that the user rejects.
- Good: the behaviour is easy to audit and to test; each rule above has a test that fails if it breaks.
- Trade-off: more clicks. Batch approval of a visible list (not built yet) keeps that manageable.
- Trade-off: no background automation.
