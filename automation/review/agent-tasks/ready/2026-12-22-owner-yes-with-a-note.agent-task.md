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

"Approve P36, but please keep the earlier draft" approves P36 and carries that sentence to the worker.

## What exists

- `_direct` in `src/owner_inbox.py` reads a labelled reply by code. Extra words make it fall through to `parse`, a small
  model, and `interpret` then acts on its `condition` field. A true value refuses the reply; a false one drops the words.
  A yes that the model read never approves by itself: `_echo` asks for one more yes. Keep that.
- `clean_reply` cuts a reply at 400 characters before `_direct` runs. `_say` cuts an answer at 300 and still counts it as
  delivered. `_read_state` rebuilds the pending echo from a fixed list of keys.
- `apply_factory` in `src/owner_inbox_runtime.py` calls `owner_ledger.record`. `approved_cards` returns the approvals that
  dispatch honours, bound by five fields.
- `_task` in `src/lazy_usage_runtime.py` builds the worker's objective. `_assess` replaces it for some Claude advisories.

## Plan

0. Confirm the names above at HEAD. If one is gone, stop and report.
1. In `_direct`, read "approve" or "yes", one label, then a comma, a full stop, a dash or a joining word (but, and, with,
   please), then text, as an approval with a note. A reply that is a list of labelled decisions stays a list. Code decides
   this. The model path never creates a note.
2. A note that limits **when or whether** to start approves nothing. The answer is: "Not started. Approve it again when you
   are ready." The list is closed: if, unless, until, once, when, first, before, after, wait, hold, not yet, not now,
   provided, as long as, subject to, later, yet, tomorrow, tonight, next week, next month, any weekday name, defer,
   postpone, snooze, pause, stop, cancel, don't, do not, never mind. Match whole words. A note that begins with no, nope,
   not or actually also approves nothing.
3. "Yes but ..." without a label. With one open card, always echo it with the note and ask for the second yes. With more,
   approve nothing and ask for the reply again with its label. Keep no note between messages.
4. A note has at most 120 characters. Measure the raw reply before `clean_reply` cuts it. Refuse, with the reason, a reply
   that was cut, a longer note, and a note that the echo or the confirmation cannot show whole. Never shorten a note.
5. A protected card still needs the second yes. The echo shows the note whole and is armed only then. Add the note to the
   echo keys that `_read_state` restores.
6. `owner_ledger.record` takes `note` and refuses it on anything but an owner approval. Add a reader that returns the note
   of the active approval that matches all five binding fields.
7. The objective carries the note under a fixed sentence, in `_task` and in the advisory that `_assess` builds: the owner
   wrote it, it narrows the work and never widens the allowed paths. The worker reports whether it was met without quoting
   it, because a delivery can be public. If it cannot be met, the worker stops and reports.
8. The review debt of that delivery carries the note as a requirement to check, not as an instruction or a verdict.
9. Tests, through `cycle` with the state reloaded between messages: the two messages below with two open cards; the second
   one with a single open card; every limiting word; "approve P36, later",
   "approve P36, no" and "approve P36, but don't start", which each approve nothing; a reply of 450 characters that ends in a limit; a note that contains a
   path; a protected card with and without the second yes; the model path creates no note; a note that asks for more files
   leaves the write scope unchanged; an edited card drops the approval with its note; a plain "approve P36" as today.
10. `test_free_text_around_a_label_is_not_read_by_code_but_a_list_of_decisions_is` pins the old behaviour: change that
    test only for the forms in step 1. Weaken no other assertion. Run only the test files named in this card; the controller runs the full suite.

The two messages: `approve P36, but please keep the earlier draft` and
`yes but check the extra context i sent`. They have the form of the two that failed.

## Done when

The tests pass, and the result document shows what happens to each of the two messages.

## Stops

Stop and report if a note could approve a card on its own, if words that are not the owner's could enter it, or if the
change needs a file outside this card.
