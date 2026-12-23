---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-23-owner-question-checks-before-first-use
title: "Tighten the owner question before the first card uses it"
status: "done"
priority: critical
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-23T09:00:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker tightens one validator, one scope line and one loop that already exist; an adversarial Opus pass follows because the message is what the owner approves."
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
  - tests/test_owner_inbox.py
  - tests/test_owner_inbox_runtime.py
  - docs/runtime-work-packages/2026-12-23-owner-question-checks-before-first-use.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - docs/runtime-work-packages/2026-12-23-a-card-carries-its-own-owner-question.md
  - src/owner_inbox.py
  - src/owner_inbox_runtime.py
  - src/lazy_usage_runtime.py
outputs:
  - stricter checks for the nine facts
  - a scope line that counts what it cannot name
  - a scan that one unreadable card cannot stop
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-23-owner-question-checks-before-first-use.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-12-23-a-card-carries-its-own-owner-question
notes: "Follow-ups of the Opus security pass on #475. They come before any card carries an owner_question block."
verification_evidence:
  - result: "pass"
    commit_sha: "d2c8950bd3638a0e00833d37a1e1ac87a597267c"
    ref: "lab run_suite_sharded for odysseus#477 at its merged head d2c8950b: 12234 passed, 0 failed, on dev fbd61464; diff check and secret scan clean."
    verified_by: "controller (claude-opus-5-6 session), 2026-12-23"
review_evidence:
  - ref: "opus-pr477-d2c8950b-20261223"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "d2c8950bd3638a0e00833d37a1e1ac87a597267c"
    execution_id: "6760cd30-66e2-40bd-92c4-18d545472db1"
    verdict: "approve"
    summary: "Opus on PR #477: SECURITY: CLEAR, MERGE: YES, card accepted. The verdicts are in the pull request's review record."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-23, under AGENTS.md Decision authority"
    execution_id: "6760cd30-66e2-40bd-92c4-18d545472db1"
    commit_sha: "d2c8950bd3638a0e00833d37a1e1ac87a597267c"
    merge_sha: "a6cfb194c4244b37f5bc7633d44d9f168c40a6da"
    ref: "PR #477, merged; deployment follows. Writer claude-sonnet-5-6. GLM-5.3 reviewed as same-family GLM while Codex was out of usage until 2026-12-27T14:48:27Z; one Sol check of the merged commit is owed."
---

# Tighten the owner question before the first card uses it

## What exists

- `owner_question` and `_field_ok` in `src/owner_inbox.py` check the nine facts. `_QUESTION_LABELS` rejects label words, and
  `_LABELS` is an older pattern of the same kind.
- `scope_line` names the folders that a card may change. A folder it has no words for is left out.
- `_GATE_PHRASE` holds the reason in words for `why_you`. Some values of `OWNER_GATE_CLASSES` have no entry.
- `_scan` in `src/owner_inbox_runtime.py` walks the cards. `card_facts` computes `card_revision` for each.

## Plan

0. Confirm these facts at HEAD. If one is wrong, stop and report.
1. A fact may hold letters, digits, spaces and ordinary punctuation of English text, accented Latin letters, and the pound, euro,
   dollar and percent signs. Anything else makes it wrong.
2. A fact is also wrong when it holds, in any case, one of the message's own line labels followed by a colon, or a request
   label such as O2 or P14. An `answer_by` before today is wrong. Today is the owner's UK date, passed in so that tests fix it.
3. `scope_line` never leaves a folder out: a folder without words is counted, for example "and 2 more areas". Keep its present
   text when every folder has words.
4. One card that cannot be read or hashed is skipped with one log line that names the card. The other cards, the replies and
   the word "stop" still work in the same cycle. The skipped card is offered again when it can be read.
5. Give every value of `OWNER_GATE_CLASSES` and `WIP_PROTECTED_GATES` a phrase in `_GATE_PHRASE`.
6. Change the title's last part to a kind of decision: "money decision", "account decision", "research decision", "security
   decision", "decision about other people", "deletion decision", "publishing decision", "physical work", "outside service
   decision", "contract decision". Keep the title within its limit. A card with no class or `none` keeps "owner approval". The
   three-word limit in the title test may rise to four.
7. Tests for each point, with the present messages unchanged for cards without a block, except where step 3 or 5 adds words, or
   step 6 changes the title.
   Update an existing assertion only for those words, and name each one in the result document.
8. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests pass, and the result document shows one full message with its new title.

## Stops

Stop and report if a message for a card without a block would lose a line, or if the change needs a file outside this card.
