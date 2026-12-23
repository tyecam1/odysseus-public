---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-22-ask-the-owner-only-for-named-reasons
title: "Ask the owner only for a named owner reason; everything else is decided by Opus or starts"
status: "done"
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
  - tests/test_lazy_usage_delivery.py
  - tests/test_lazy_usage_reliability.py
  - tests/test_lazy_usage_coordinator.py
  - tests/test_owner_inbox_runtime.py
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
  - scripts/agentic_context.py
outputs:
  - one function that says whether a card waits for the owner, for Opus, for nobody, or is malformed
  - tests through `advance` for every class and for the cards that stay blocked
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-22-ask-the-owner-only-for-named-reasons.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-11-29-mobile-complete-owner-surface
  - 2026-11-21-owner-communication-grapheneos-inbox-restricted-email
notes: "Operator, 2026-12-22: the approval text is hard to interpret, and how the system runs itself is a backend decision that is never put to the operator. Opus review the same day: 25 of 26 phone cards named no owner reason."
verification_evidence:
  - result: "pass"
    commit_sha: "d2860d2095cf0f03d498ef9245a5f908a6165a55"
    ref: "lab run_suite_sharded for odysseus#467 at its merged head 17de033b: 11662 passed, 0 failed, on dev ead4383d; diff check and secret scan clean. The merged head 17de033b adds the review fixes to this delivery."
    verified_by: "controller (claude-opus-5-6 session), 2026-12-23"
review_evidence:
  - ref: "opus-pr467-17de033b-20261223"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "d2860d2095cf0f03d498ef9245a5f908a6165a55"
    execution_id: "7d721e8c-0ec6-476f-a63f-6d28be7e6ced"
    verdict: "approve"
    summary: "Opus on PR #467: SECURITY: CLEAR, MERGE: YES; card accepted on PR #476 after the live pass."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-23, under AGENTS.md Decision authority"
    execution_id: "7d721e8c-0ec6-476f-a63f-6d28be7e6ced"
    commit_sha: "d2860d2095cf0f03d498ef9245a5f908a6165a55"
    merge_sha: "23d71c8795278ae0e7c9841433e17ab42bb2b0c7"
    ref: "PR #467, deployed 2026-12-23T03:06Z. Live pass read by the controller at 03:25Z: a run over all three repositories had advanced; the two open owner questions both named a reason (credential, research judgement), no owner question without a reason was left, and one card without a reason had moved to an Opus decision. Writer claude-sonnet-5-6. GLM-5.3 reviewed as same-family GLM while Codex was out of usage until 2026-12-27T14:48:27Z; one Sol check of the merged commit is owed."
---

# Ask the owner only for a named owner reason

## Goal

`approval_required: true` sends a card to the owner's phone even when the card names no reason that only the owner can
settle. After this change only a card with an `owner_gate_class` other than `none` reaches the owner.

## What exists

In `src/lazy_usage_runtime.py`:

- `_classify`, `_assess`, `_approval_valid`, `_reopen_owner_approval`, `_approval_gate_added` and
  `_dispatch_approval_current` read `approval_required`. `advance` checks it again before a dispatch.
- `_recent_blocker` and `_resolve_met_debts` know the debt gate `owner_approval`. A reconnaissance also records that debt.
- `WIP_PROTECTED_GATES` there and `OWNER_GATE_CLASSES` in `scripts/agentic_context.py` hold the class names in use, `none` among
  them. A class that is text but unknown goes to the owner today. A class that is not text blocks the card.

In `src/owner_inbox_runtime.py`: `advisor_floor` recognises a card that can write only documents, tests, evals and review
drafts, and `owner_approval` debts become phone messages.

## Plan

0. Confirm the names above at HEAD. If one is gone, stop and report.
1. Add `owner_gate(meta)`. When `approval_required` is not true it returns `none`. Otherwise: a class that is missing,
   empty or the word `none` gives `opus`; any other text gives `owner`; anything that is not text gives `invalid`.
2. `owner` and `invalid`: unchanged in every respect.
3. `opus` inside the advisor floor: the card runs as if `approval_required` were false. For this one test leave the risk
   label out, because a label is not a reason; `advisor_floor` keeps its present result for its other callers. Follow the
   card through every place named above, `advance` and `_approval_gate_added` included, or the run parks on it.
4. `opus` outside the floor: the card is not dispatched, for writing or for reconnaissance. It records one debt with gate
   `opus_decision`, which replaces an `owner_approval` debt for the same card. `_recent_blocker` holds the card while that
   debt is open and `_resolve_met_debts` clears it. The phone never shows it.
5. Opus settles an `opus_decision` debt through the approval block that a card can already carry; the controller records
   it. The block carries `owner_gate_class: null` when the card has no class. A valid approval of either source still unlocks a card of either kind. Add no other way to approve anything.
6. Leave the owner ledger, the reply parser and the router alone.
7. Tests, through `advance` where a dispatch is involved: every name in both lists except `none`, and one unknown name,
   still block and still reach the owner; a malformed class blocks and is not sent; a classless drafts-only card starts whatever
   its risk label; a classless card that can reach `src/` or `config/` neither starts nor is sent, on the first pass and
   the second; an approval that already exists still unlocks its card and clears its debt; an approval block on a card with
   an `opus_decision` debt clears that debt and the card then dispatches; a card that gains a class after
   selection is not dispatched.
8. Where an existing test uses a classless card for the owner path, give that card an owner class. Weaken no assertion.
9. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests above pass, and the result document lists each function changed and what it did before.

## Stops

- Stop and report if any class would lose its owner gate, or if the change needs a file outside this card.
- The controller does not deploy the change until every ready card that needs the owner before it starts names a class.

## Later steps, each its own delivery

A yes with a note that reaches the worker; approvals that survive harmless edits; a card format that refuses missing facts;
one private page that replaces typed replies.
