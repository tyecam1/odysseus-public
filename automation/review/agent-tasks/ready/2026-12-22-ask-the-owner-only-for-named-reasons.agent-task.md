---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-22-ask-the-owner-only-for-named-reasons
title: "Ask the owner only for a named owner reason; everything else is decided by Opus or starts"
status: ready
priority: critical
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-22T23:30:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker changes the approval gate that already exists; an adversarial Opus security pass follows because the gate is approval authority."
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
  - src/lazy_usage_runtime.py
  - src/owner_inbox_runtime.py
  - tests/test_lazy_usage_runtime.py
  - tests/test_owner_inbox.py
  - tests/test_owner_gate_reason.py
  - docs/runtime-work-packages/2026-12-22-ask-the-owner-only-for-named-reasons.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - src/lazy_usage_runtime.py
  - src/owner_inbox_runtime.py
outputs:
  - one function that says whether a card waits for the owner, for Opus, or for nobody
  - tests for every class and for the cards that stay blocked
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-22-ask-the-owner-only-for-named-reasons.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-11-29-mobile-complete-owner-surface
  - 2026-11-21-owner-communication-grapheneos-inbox-restricted-email
notes: "Operator, 2026-12-22: the approval text is hard to interpret, and how the system runs itself is a backend decision that is never put to the operator. Opus review the same day: 25 of 26 phone cards named no owner reason."
---

# Ask the owner only for a named owner reason

## Goal

`approval_required: true` sends a card to the owner's phone even when the card names no reason that only the owner can
settle. After this change only a card with a recognised `owner_gate_class` reaches the owner.

## What exists

- `WIP_PROTECTED_GATES` in `src/lazy_usage_runtime.py` lists the recognised classes. `_classify`, `evaluate`,
  `_approval_valid`, `_reopen_owner_approval` and `_dispatch_approval_current` read `approval_required`.
- `advisor_floor` in `src/owner_inbox_runtime.py` already recognises a card that can write only documents, tests, evals
  and review drafts. `src/owner_inbox_runtime.py` turns `owner_approval` debts into phone messages.

## Plan

0. Confirm the names above at HEAD. If one is gone, stop and report.
1. Add `owner_gate(meta)` beside `WIP_PROTECTED_GATES`. It returns `owner` when `approval_required` is true and the class
   is recognised; `invalid` when a class is present but unknown or not text (blocked, as a malformed class is today);
   `opus` when `approval_required` is true and no class is given; otherwise `none`.
2. `owner`: unchanged in every respect.
3. `opus`: a card inside the advisor floor runs as if `approval_required` were false. Leave the risk label out of this one
   test: a label is not a reason. `advisor_floor` itself keeps its present result for its other callers.
4. `opus` outside the floor: not dispatched for writing. It records one debt with gate `opus_decision`, never
   `owner_approval`, so nothing goes to the phone. An existing `owner_approval` debt for it is replaced, not duplicated.
5. A valid approval that already exists (ledger or card block) still counts for both kinds.
6. Add no other way to approve anything. Do not touch the owner ledger, the reply parser or the router.
7. Tests: each class in `WIP_PROTECTED_GATES` still blocks and still asks; an unknown class blocks; a classless
   drafts-only card starts, whatever its risk label; a classless card that can reach `src/` or `config/` does not start and
   is not sent; an owner approval still unlocks its card; a card edited to gain a class after selection is not dispatched.
8. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests above pass, and the result document lists each function changed and what it did before.

## Stops

Stop and report if a recognised class would lose its owner gate anywhere, or if the change needs a file outside this card.

## Later steps, each its own delivery

A yes with a note that reaches the worker; approvals that survive harmless edits; a card format that refuses missing facts;
signed answers from the owner's phone; one private page that replaces typed replies.
