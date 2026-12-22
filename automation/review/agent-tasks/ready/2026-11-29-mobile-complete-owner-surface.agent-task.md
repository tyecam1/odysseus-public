---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-11-29-mobile-complete-owner-surface
title: "Make every human-only residue item solvable from the owner's phone (parser ranges, acceptance requests, S-labelled merge/supersede execution)"
status: ready
priority: high
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-11-29
updated_at: 2026-11-29
executor: codex
execution_mode: backend-integration-and-live-qualification
execution_host: lab
requires_remote_compute: true
requires_local_model: false
requires_zotero: false
requires_mcp: false
requires_web: false
verification_route: V3_INDEPENDENT_MODEL_ADJUDICATION
risk_level: medium
approval_required: false
source_traceability_required: true
repo: tyecam1/odysseus
branch: dev
related_tasks:
  - 2026-11-26-mechanical-verification-and-advisor-acceptance
  - 2026-11-26-claude-lane-credential-refresh-resilience
inputs:
  - src/owner_inbox.py
  - src/owner_inbox_runtime.py
  - src/owner_ledger.py
  - AGENTS.md
allowed_paths:
  - src/**
  - routes/**
  - tests/**
  - docs/**
  - automation/review/**
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*token*"
  - "**/*password*"
result_path: automation/review/2026-11-29-mobile-complete-surface-handoff.md
verification_evidence:
  - result: "pass"
    commit_sha: "76da90ade3f3ff7260e2903e7fbc6c5c4d07a44a"
    ref: "lab /tmp/debtsuites-20261207/76da90ade3.log: 11003 passed, 0 failed; published tree-identical as PR #359 head d48f7f4c (tree 050574c7), merged f3143f3d8c77e74f2a4812e673a60a930b92ee50"
    verified_by: "controller (claude-opus-5-5), 2026-12-07: full pytest suite on the lab in a throwaway worktree at exactly this commit"
  - result: "pass"
    commit_sha: "bbdfe66d6c97fb464db68cd16a815bef69a8922e"
    ref: "lab run_suite_sharded, 2026-12-22: this commit with odysseus#444 on dev ca0ae755, 11500 passed; its merge head 9327b52a (same added and removed lines) is on dev as 8b71d124, and the suite for #448 on top of that passed with 11493"
    verified_by: "controller (claude-opus-5-6 session), 2026-12-22"
review_evidence:
  - verdict: "approve"
    reviewer_provider: "claude-opus-5-5"
    ref: "Opus MERGE judgement of 2026-12-02 on PR #359 head d48f7f4c (tree-identical to lab 76da90ad), scoped to the parser slice (plan step 1 and ack recovery); it rebutted Sol's two P1s on the merits. Conditions owed: name the applied labels in partial-failure replies; count failed reminder sends as tries."
  - ref: "sol-pr359-d48f7f4c-20261202"
    reviewer_provider: "gpt-6.2-sol"
    commit_sha: "76da90ade3f3ff7260e2903e7fbc6c5c4d07a44a"
    execution_id: "f452d77f-4130-491e-8e45-aae2905fd3bc"
    verdict: "CHANGES_REQUIRED"
    summary: "Sol on PR #359 head d48f7f4c, tree-identical to this delivery commit, 2026-12-02: CHANGES_REQUIRED, 2 P1 + 2 P2; the Opus MERGE judgement rebutted the P1s for the parser slice and carried two conditions."
  - ref: "opus-acceptance-mobile-20261221"
    reviewer_provider: "claude-opus-5-5"
    commit_sha: "76da90ade3f3ff7260e2903e7fbc6c5c4d07a44a"
    execution_id: "f452d77f-4130-491e-8e45-aae2905fd3bc"
    verdict: "NOT_YET"
    summary: "Opus acceptance decision 2026-12-21: NOT YET. Parser slice merged (#359); step-6 tests for steps 2-5, the live proof and the live acks are unmet; the two 2026-12-02 review conditions are still open on dev."
  - ref: "sol-pr445-9327b52a-20261222"
    reviewer_provider: "gpt-6.2-sol"
    commit_sha: "bbdfe66d6c97fb464db68cd16a815bef69a8922e"
    execution_id: "82731278-d0bf-4848-84ef-643f70be25e4"
    verdict: "CHANGES_REQUIRED"
    summary: "Sol on PR #445 head 9327b52a, which is this commit updated from dev with both test sets kept: P1 an all-stale batch is logged as applied (log only), two P2 on repeated acknowledgements and counter persistence, one P3. Opus merged."
  - ref: "opus-acceptance-mobile-complete-ow-20261222"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "bbdfe66d6c97fb464db68cd16a815bef69a8922e"
    execution_id: "82731278-d0bf-4848-84ef-643f70be25e4"
    verdict: "NOT_YET"
    summary: "Opus acceptance decision 2026-12-22. NOT YET. Both review conditions are discharged. Plan steps 2 and 3 are retired by the 2 December decision rule. Tests for steps 4 and 5 and the live acknowledgements remain."
acceptance_decision:
  outcome: "not_yet"
  execution_id: "82731278-d0bf-4848-84ef-643f70be25e4"
  commit_sha: "bbdfe66d6c97fb464db68cd16a815bef69a8922e"
  review_ref: "sol-pr445-9327b52a-20261222"
  judge_ref: "opus-acceptance-mobile-complete-ow-20261222"
  next_step: "Finish the offline part. AGENTS.md 'Decision authority' says acceptance, merging and superseding are not asked of the owner, so plan steps 2 and 3 are retired: do not build them. (1) In src/owner_inbox.py a batch whose actions all return stale is logged as applied:multi. Log it as stale, and list only applied items for a mixed batch; write the failing test first. (2) Pin step 4: an owner_approval debt on a card with owner_gate_class credential becomes a labelled phone item, never goes to the advisor, and needs a fresh confirmation. (3) Pin step 5: an open item whose card gains a valid embedded approval (scope, gate class and revision) is withdrawn on the next cycle without an owner reply, and further cycles change nothing. Change other code only if one of these tests exposes a defect. (4) In the handoff, map each step-6 requirement to its test, state why steps 2 and 3 are retired and that withdrawn is the settled state, leave the live proof open, and record the model used. Run only the inbox and ledger tests."
  next_step_paths:
    - "src/owner_inbox.py"
    - "src/owner_inbox_runtime.py"
    - "tests/test_owner_inbox.py"
    - "tests/test_owner_inbox_runtime.py"
    - "automation/review/2026-11-29-mobile-complete-surface-handoff.md"
---

## Decision recorded 2026-12-22

Plan steps 2 and 3 are retired. `AGENTS.md` (Decision authority) says acceptance, merging and superseding are never asked of the owner, so the phone carries approvals only.

## Evidence (observed live 2026-11-29)

The owner's directive: all human-only residue must be solvable through mobile. Gaps
observed in the live inbox state and unhandled-message log (2026-11-29 ~14:4xZ):

1. The owner replied `approve O1-O8` on a phone topic; the labelled-reply parser did not
   understand the RANGE form, nor `approve 07: odysseus staged` (label+title form), nor
   `@0049:3 O1` (message-reference form). Nine owner messages sit unhandled. Range and
   title forms must parse; every unhandled owner message must at least ack with the
   exact accepted formats.
2. Acceptance requests (delivered work awaiting owner acceptance, e.g. the
   `delivered_pending_acceptance` and accepted-unproven cards) are never posted to the
   phone — the owner cannot accept what they never see.
3. Merge decisions on owner-gated repositories (e.g. obsidian-PhD PR #708, Sol-APPROVED)
   and supersede decisions (e.g. the prepared j1-gate1 payload resting on no delivery)
   have no phone path; the owner must use a laptop session or the GitHub app with no
   ledger record.
4. O2/O3/O6 were approved in-session (blocks on dev) while their inbox items still show
   `open` — re-adjudication must reconcile without hand-editing state.

Already mobile-solvable and NOT in scope: labelled per-item approvals (P1 pending),
PhD #708 via the GitHub mobile app (one tap, works today), daily checklist.

## Plan (written 2026-11-29 by the controller; step 0 is to verify it against HEAD)

**Goal in one line.** Close every mobile gap: parse what the owner actually types, post
acceptance/merge/supersede decisions as labelled items, execute approved merge/supersede
decisions via the controller, and reconcile session-approved items.

**Steps:**
0. Verify file/symbol claims against HEAD (reply-parser module and functions, ledger
   record shape, inbox candidate eligibility).
1. Reply parser: support ranges (`O1-O8`, `P1,P3`), `label: title` confirmation forms,
   and ack-unparsed with the exact accepted formats; all-or-nothing batch rule (a
   protected item in a range refuses the whole message) carries over from multi-decision.
2. Acceptance requests become inbox candidates: posted as labelled items per repo topic,
   ranked by due age; labelled `accept <label>` records an owner acceptance decision in
   the ledger bound to the card scope; the card edit itself stays a governed docs PR
   (controller path), never backend-written.
3. S-labelled execution items for owner-gated mechanical actions: merge a named PR,
   execute a named supersede payload. Owner labelled approval → controller executes →
   outcome recorded in the ledger with the executed ref. Destructive/credential actions
   stay excluded.
4. Credential-gate-class decisions (card #326 class) post as approval items when they
   reach a decision point, with options stated in the card context.
5. Reconciliation: on next adjudication, items whose cards carry valid `approval:` blocks
   flip `open` → `answered` without owner re-reply; no state hand-edits.
6. Tests: parser forms (range, title, reference, batch-with-protected), acceptance
   posting eligibility, S-execution ledger binding, reconciliation idempotence. No
   network in unit tests.
7. Live proof: one real acceptance request and one S-item posted; owner (or controller
   replay) resolves them; ledger entries recorded; O2/O3/O6 reconcile on their next
   adjudication.

**Done-when:** lab suite green on the delivery commit; step-6 tests pass; live proof
recorded; unhandled-message log shows acks for the nine historical messages' formats.

**Stops:** no advisor auto-approval (D1 still separate and owner-gated); no destructive,
financial or credential-bearing execution via S-items; acceptance never flips
verification/review debts — those stay owed; a failed merge/supersede execution records
the failure, never a silent success.

**Owner debts:** none to implement; the S-items themselves are owner decisions.

**Ordering:** behind the three fix-round cards (PRs #349-#351) and ahead of routine
recon; the parser fix (step 1) may land as its own small PR first.

## Progress check (2026-12-07, Opus acceptance decision: NOT YET)

- Delivered so far: PR #359 merge f3143f3d8c77e74f2a4812e673a60a930b92ee50 (head d48f7f4c = lab 76da90ad): parser slice (ranges, title, reference, ack formats), 456 inbox and ledger tests.
- Unmet done-when criteria: step-6 tests (acceptance-posting eligibility, S-execution ledger binding, reconciliation idempotence); the live proof; live acks for the nine historical messages (only a synthetic replay exists).
- Smallest next step: superseded by the 2026-12-21 acceptance_decision above (the two owed review conditions only); plan steps 2-5, the deploy, the step-7 live proof and the live acknowledgements are later increments.
