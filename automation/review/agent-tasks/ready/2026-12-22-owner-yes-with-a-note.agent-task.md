---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-22-owner-yes-with-a-note
title: "A yes with a note is a real answer, and the note reaches the worker and the reviewer"
status: ready
priority: critical
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-22T23:55:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker extends the reply reader, the decision ledger and the dispatch text that already exist; an adversarial Opus security pass follows because the change records approvals."
single_agent_baseline: "One qualified worker changes the existing module and its tests. No new service, scheduler, router or queue."
execution_host: lab
context_budget: medium
requires_remote_compute: false
requires_local_model: false
requires_zotero: false
requires_mcp: false
requires_web: false
verification_route: V3_INDEPENDENT_MODEL_ADJUDICATION
risk_level: high
approval_required: false
source_traceability_required: true
repo: tyecam1/odysseus
branch: ""
allowed_paths:
  - src/owner_inbox.py
  - src/owner_inbox_runtime.py
  - src/owner_ledger.py
  - src/lazy_usage_runtime.py
  - tests/test_owner_inbox.py
  - tests/test_owner_inbox_runtime.py
  - tests/test_owner_ledger.py
  - tests/test_owner_yes_with_note.py
  - docs/runtime-work-packages/2026-12-22-owner-yes-with-a-note.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - src/owner_inbox.py
  - src/owner_inbox_runtime.py
  - src/owner_ledger.py
  - src/lazy_usage_runtime.py
outputs:
  - an approval that can carry one note in the owner's own words
  - the note in the worker's instructions and in the review debt
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-22-owner-yes-with-a-note.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-12-22-ask-the-owner-only-for-named-reasons
  - 2026-11-29-mobile-complete-owner-surface
notes: "On 2026-12-22 two answers of this kind failed: one lost its condition and the other was not understood. Approved in the Opus review of the same day as the second increment."
---

# A yes with a note

## Goal

"Approve P36, but please ensure the manuscript progress is not lost" approves P36 and carries that sentence to the worker.

## What exists

- `_direct` in `src/owner_inbox.py` reads a labelled reply by code. Extra words make it fall through to `parse`, a small
  model, and `interpret` then acts on its `condition` field. A true value refuses the reply; a false one drops the words.
- `_echo` asks for one more yes on a protected card. `apply_factory` in `src/owner_inbox_runtime.py` calls
  `owner_ledger.record`. `approved_cards` returns the approvals that dispatch honours.
- `_task` in `src/lazy_usage_runtime.py` builds the worker's objective.

## Plan

0. Confirm the names above at HEAD. If one is gone, stop and report.
1. In `_direct`, read "approve" or "yes", one label, then a joining word or a comma, then text, as an approval with a note.
   Code decides this, never the model. "No" and "later" with extra words act as they do today.
2. A note that limits **when or whether** to start (for example until, unless, only if, wait, after, before, not yet, hold)
   approves nothing. The card stays open and the answer says so: "Not started. I kept your note." One log entry keeps it.
3. "Yes but ..." without a label: with one open card, treat it as that card. With more, ask which one and keep the note until
   the owner's next message; a bare label then completes it. Any other message drops it.
4. A protected card still needs the second yes. The echo repeats the note.
5. `owner_ledger.record` takes `note`, one line of plain text, at most 500 characters. A longer one approves nothing and says
   why. Never shorten it. Add a reader that returns the note of the approval that matches a card's exact binding.
6. `_task` adds the note under a fixed sentence: it comes from the owner, it narrows the work and never widens the allowed
   paths, and the result must say how it was met. If the worker cannot meet it, it stops and reports.
7. The review debt of that delivery carries the same note, so the reviewer checks it.
8. Tests: both real messages of 22 December, word for word, with two open cards; each limiting word; an overlong note; a
   protected card with and without the second yes; a note that asks for more files leaves the write scope unchanged; an
   edited card drops the approval together with its note; a plain "approve P36" behaves as today.
9. Run only the test files named in this card. The controller runs the full suite.

The two messages: `approve P36, but please ensure the J1 manuscript progress is not lost` and
`yes but check the additional context i have supplied`.

## Done when

The tests pass, and the result document shows what happens to each of the two messages.

## Stops

Stop and report if a note could approve a card on its own, if words that are not the owner's could enter it, or if the
change needs a file outside this card.
