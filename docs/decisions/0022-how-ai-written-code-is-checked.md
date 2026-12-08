# 0022. How AI-written code is checked
**Status:** Accepted
**Date:** 2026-10-22 (CI added); the independent reviewer joined on 2026-11-01. Recorded 2026-12-07.

## Context
Brain Dock's code is written by Claude Code, an AI pair programmer. The owner makes the decisions and owns the reviews and the tests (CLAUDE.md, "Working with me"). An AI agent can report work as done or tests as passing when they aren't, so its reports are treated as claims to verify, not as facts. A test written by the same author as the code can also pass without proving anything. So each step needs a check that doesn't depend on the author's own report.

## Decision
Every change passes the same checks before it reaches `main`.
- **Written rules.** [CLAUDE.md](../../CLAUDE.md) holds the working rules, the privacy rules and the commands, and it's read at the start of every session. Repeatable routines are skills in `.claude/skills/`.
- **A plan with its test IDs first.** A change touching more than two files starts with a short plan, and nothing is built until the owner approves it. Every check a plan promises has a test ID in that plan. Plans live in [docs/design/](../design/).
- **Tests that can fail.** Every piece of logic gets a pytest test. A new test must be able to fail: it's broken on purpose once (the code is broken and the test goes red), then rerun green after the code is restored. A report must show the test count above 0 and the right target.
- **An independent reviewer.** A separate reviewer agent (`.claude/agents/reviewer.md`) checks plans before approval, PRs before merge, and anything hard to undo. It didn't write the work, can't edit files, and needs evidence (a file and line, or a command and its output) for every issue. At most two review rounds; a disagreement goes to the owner.
- **CI as the gate.** GitHub Actions runs lint, formatting and the unit tests, the README quick start on a fresh clone, and the app with each module turned off. Branch protection on `main` requires those three jobs, also for admins. The browser tests (Playwright on WebKit) run on every PR but aren't a required check yet. Actions are pinned to commit SHAs.
- **The owner merges.** The AI opens branches and PRs; merging, pushing to `main` and anything hard to undo need the owner's OK. After every merge, `main`'s own CI run is checked, because a green PR isn't proof that `main` is green.

## Options considered
- **Trust the agent's own report:** rejected; see Context.
- **Line-by-line manual review of every change as the main control:** rejected. It's slow on large diffs, and it checks how the code reads, not how it behaves.
- **Evidence-based checks (chosen):** a plan with its test IDs first, tests shown to fail when the code is broken, CI on every PR, and an independent second review for larger changes.

## Consequences
- Good: every claim in a PR (tests pass, a rule is enforced) can be checked from the plan's test IDs, the CI run and the review.
- Good: the merged PRs and [docs/design/](../design/) show the process step by step.
- Trade-off: slower than letting the AI merge its own work; each slice carries a plan, break tests and a review.
- Trade-off: the browser tests can still go red on `main` without blocking a merge until they become a required check.
