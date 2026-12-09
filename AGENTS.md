# AGENTS.md

Instructions for Codex, Cursor, Claude and any other AI agent working in this repository.

## Read first

1. `docs/decisions/OWNER_DECISIONS_2026-12-09.md`: the owner's 2026-12-09 decisions for
   all six Logos-family repos (solo mode, agent conventions, source intake, Scripture
   graph and chunking, governance, theological anthropology baseline).
2. `README.md`, `GOVERNANCE.md` and `CONTRIBUTING.md`.

## Working conventions (family-wide, from the decision record)

- Start from live `origin/main`; stop and report if the working tree is dirty or diverged.
- Write a handoff to `.ai/handoffs/<task_id>/handoff.md` for every task, so any agent in
  any tool can resume from that file alone.
- Branch: `<agent>/<task_id>-<slug>` (for example `codex/t720-...`). Human-only work keeps
  the plain feat, fix and docs prefixes.
- End each agent commit with `Agent: <agent> (<model>)` and `Task: <task_id>` trailers.
- Pick task IDs well clear of the next free number; check open PRs and branches first.
- Solo mode: the owner is the only contributor and may merge once checks pass.
