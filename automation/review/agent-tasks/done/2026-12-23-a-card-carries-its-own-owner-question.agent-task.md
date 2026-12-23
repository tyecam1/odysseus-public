---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-23-a-card-carries-its-own-owner-question
title: "A card carries its own complete question to the owner, and code shows it word for word"
status: "done"
priority: critical
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-23T04:20:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker adds a checked block to the card and a second message builder beside the present one; an adversarial Opus pass follows because the message is what the owner approves."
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
  - src/lazy_usage_runtime.py
  - tests/test_owner_question.py
  - tests/test_owner_inbox_runtime.py
  - docs/runtime-work-packages/2026-12-23-a-card-carries-its-own-owner-question.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - src/owner_inbox.py
  - src/owner_inbox_runtime.py
  - src/lazy_usage_runtime.py
  - src/owner_ledger.py
outputs:
  - an `owner_question` block that a card can carry, with one validator
  - a message built by code from that block
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-23-a-card-carries-its-own-owner-question.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-12-22-ask-the-owner-only-for-named-reasons
  - 2026-12-22-owner-yes-with-a-note
notes: "Operator, 2026-12-22: the text they are given to decide is hard to interpret and lacks the needed data. Fourth increment of the Opus plan of that day, first half. The second half stops incomplete questions, with a repair route, and removes the old message path."
verification_evidence:
  - result: "pass"
    commit_sha: "56ece76cab7ea03d86031ea4a27afe161d3f7ad4"
    ref: "lab run_suite_sharded for odysseus#475 at its merged head 56ece76c: 11972 passed, 0 failed, on dev 5d89c4c8; diff check and secret scan clean."
    verified_by: "controller (claude-opus-5-6 session), 2026-12-23"
review_evidence:
  - ref: "opus-pr475-56ece76c-20261223"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "56ece76cab7ea03d86031ea4a27afe161d3f7ad4"
    execution_id: "74a62ed4-a615-4cbe-836f-f4228b265e6b"
    verdict: "approve"
    summary: "Opus on PR #475: SECURITY: CLEAR, MERGE: YES, card accepted. The verdicts are in the pull request's review record."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-23, under AGENTS.md Decision authority"
    execution_id: "74a62ed4-a615-4cbe-836f-f4228b265e6b"
    commit_sha: "56ece76cab7ea03d86031ea4a27afe161d3f7ad4"
    merge_sha: "7cc5c7a99db52b04613af26f56de38ba72b793a1"
    ref: "PR #475, merged; deployment follows. Writer claude-sonnet-5-6. GLM-5.3 reviewed as same-family GLM while Codex was out of usage until 2026-12-27T14:48:27Z; one Sol check of the merged commit is owed."
---

# A card carries its own question to the owner

## Goal

The owner reads one screen and can decide: what is asked, what yes changes, the main risk, whether it can be undone, what
agents may change, what is recommended, what no means and what it costs. No model writes that screen at sending time.

## What exists

- `_package` in `src/owner_inbox.py` calls an author model for each approval; `assemble` builds the message from its answer,
  and `fallback_fields` is used when it fails.
- `card_brief`, `scope_line` and `why_you` add lines built by code: where agents may write, why it reached the owner, and a
  forced "treat it as permanent" on destructive cards. Protected cards get no model advice. Keep all of these safeguards; the
  card's own recommendation, shown as `CARD SAYS`, is not model advice.
- `decision_context` in `src/lazy_usage_runtime.py` hands a fixed list of card fields to the inbox. Cards load through
  `yaml.safe_load`, so a bare `yes` is a boolean and a bare ISO date is a date. `card_revision` covers all front matter, so
  editing a question cancels its approval.

## Plan

0. Confirm the names above at HEAD. If one is gone, stop and report.
1. Define the block `owner_question` in the card's front matter:

   | Field | Most characters | Meaning |
   | --- | --- | --- |
   | `question` | 80 | one sentence that ends with a question mark |
   | `if_yes` | 110 | what happens |
   | `main_risk` | 100 | a real consequence, not a risk level |
   | `undo` | 70 | how and until when, or "Cannot be undone" |
   | `recommendation` | 9 | `yes`, `no` or `your call` |
   | `because` | 90 | the best reason for it |
   | `if_no` | 70 | what stays as it is |
   | `cost` | 70 | money, the owner's time, agent usage |
   | `answer_by` | 10 | an ISO date, or `none` |

2. One function `owner_question(meta)` returns the clean fields, or the names of the wrong ones. Accept YAML booleans for
   `recommendation` and YAML dates for `answer_by`, and turn them into text. A field is wrong when it is missing, empty, too
   long, has a line break or a control character, fails `outbound_ok`, is changed by `plain`, or holds "TBC", "TODO",
   "unknown", "MISSING" or "does not say". So is a question without its question mark, a recommendation outside the three
   values and an invalid date. Never cut or clean a field to make it fit.
3. `decision_context` passes on the clean fields, or the names of the wrong ones.
4. `_package`: with nine clean fields, build the message by code and do not call the author model. Title, in ASCII:
   `<label> - <repository in words> - <owner reason in two or three words>`, with words for every value of
   `OWNER_GATE_CLASSES` and `WIP_PROTECTED_GATES`. Body lines in this order: the question; `YES:`; `RISK:`; `UNDO:`; `SCOPE:`
   the full text of `scope_line`, never cut; `WHY YOU:` the full text of `why_you`, never cut; `CARD SAYS:` the
   recommendation and its reason; `NO:`; `COST:`; `BEFORE:`, with the answer date on the same line when there is one; the
   reply line, which also says that a note may follow a yes. It is `CARD SAYS`, not Opus: nothing here checks who wrote it.
5. A destructive card keeps the forced undo text, whatever its block says. A protected card keeps the second yes.
6. `BEFORE:` comes from the owner ledger by code: the owner's last decision on the same task and its date, or "nothing
   found". Read `listing()` up to its maximum, matched on the task reference, with owner rows only, revoked and superseded
   ones included, because an edit revokes an approval and this line exists to show repeats. It never quotes the owner.
7. When a field is wrong, or the whole message fails `fifteen_second_ok`, send today's message instead and log the names of
   the wrong fields once per card revision. No question is held back in this increment. Do not raise `PACKAGE_FORMAT`.
8. Tests: the exact message for one full card; the author model is not called for it; each wrong field, one by one, gives
   today's message and is named in the log; YAML booleans and dates; a block of the wrong type; a `**` scope is shown as the
   whole repository; a scope text that does not fit gives today's message; a path that governs the agents shows its
   `WHY YOU` warning; forced undo; every owner class has title words; `BEFORE:` with an approval, a revoked approval, a
   decline and nothing; the second yes; a card without the block is unchanged.
9. Run only the test files named in this card and `tests/test_owner_inbox.py`. The controller runs the full suite.

## Done when

The tests pass, and the result document shows one full message as the phone receives it.

## Stops

Stop and report if a field could reach the phone unchecked, if any code-built safeguard line would be lost, if a real owner
question could be held back unseen, or if the change needs a file outside this card.
