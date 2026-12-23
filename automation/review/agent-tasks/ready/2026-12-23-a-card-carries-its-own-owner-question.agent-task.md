---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-23-a-card-carries-its-own-owner-question
title: "A card carries its own complete question to the owner, and code shows it word for word"
status: ready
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
notes: "Operator, 2026-12-22: the text they are given to decide is hard to interpret and lacks the needed data. Fourth increment of the Opus plan of that day, first half. The second half removes the old message path."
---

# A card carries its own question to the owner

## Goal

The owner reads one screen and can decide: what is asked, what yes changes, the main risk, whether it can be undone, what
Opus recommends, what no means and what it costs. Nothing on that screen is written by a model at sending time.

## What exists

- `_package` in `src/owner_inbox.py` calls an author model for each approval; `assemble` builds the message from its answer,
  and `fallback_fields` is used when it fails. `card_brief` and `why_you` add lines built by code.
- `decision_context` in `src/lazy_usage_runtime.py` hands a fixed list of card fields to the inbox.
- `gather` in `src/owner_inbox_runtime.py` turns `owner_approval` debts into candidates.

## Plan

0. Confirm the names above at HEAD. If one is gone, stop and report.
1. Define the block `owner_question` in the card's front matter, all values text:

   | Field | Most characters | Meaning |
   | --- | --- | --- |
   | `question` | 90 | one sentence that ends with a question mark |
   | `if_yes` | 130 | what happens |
   | `main_risk` | 110 | a real consequence, not a risk level |
   | `undo` | 80 | how and until when, or "Cannot be undone" |
   | `recommendation` | 3 to 9 | `yes`, `no` or `your call` |
   | `because` | 110 | the best reason for it |
   | `if_no` | 80 | what stays as it is |
   | `cost` | 80 | money, the owner's time, agent usage |
   | `answer_by` | 10 | an ISO date, or `none` |

2. One function `owner_question(meta)` returns the clean fields, or the list of what is wrong. A field is wrong when it is
   missing, empty, too long, has a line break or a control character, fails `outbound_ok`, or holds one of "TBC", "TODO",
   "unknown", "MISSING", "does not say". Never cut or clean a field to make it fit: `plain` must leave it unchanged.
3. `decision_context` passes the clean fields on. When the block is present but wrong, the card is not sent. It is listed as
   skipped with the reason `owner_question_incomplete` and the names of the wrong fields.
4. `_package`: when the clean fields are there, build the message by code and do not call the author model. Title, in
   ASCII because the sender drops anything else: `<label> - <repository in words> - <owner reason in two or three words>`. Body lines, in this order: the question; `YES:`; `RISK:`;
   `UNDO:`; `OPUS SAYS:` the recommendation and its reason; `NO:`; `COST:`; `BEFORE:`; `ANSWER BY:` only when it is a date;
   the reply line, which also says that a note may follow a yes. The whole message passes `fifteen_second_ok`; if it does
   not, the card is treated as incomplete. Do not raise `PACKAGE_FORMAT`: an open request keeps its present message.
5. `BEFORE:` comes from the owner ledger by code: the owner's last decision on the same task and its date, or "nothing
   found". It never quotes the owner.
6. A card without the block keeps today's message. Protected cards keep the second yes.
7. Tests: the exact message for one full card; the author model is not called for it; each wrong field, one by one, stops the
   sending and is named; a block of the wrong type; a card without the block is unchanged; `BEFORE:` with an approval, a
   decline and nothing; the second yes still applies to a protected card.
8. Run only the test files named in this card and `tests/test_owner_inbox.py`. The controller runs the full suite.

## Done when

The tests pass, and the result document shows one full message as the phone receives it.

## Stops

Stop and report if a field could reach the phone unchecked, if an approval could be recorded for a card whose question was
not shown whole, or if the change needs a file outside this card.
