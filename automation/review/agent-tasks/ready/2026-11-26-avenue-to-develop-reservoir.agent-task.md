---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-11-26-avenue-to-develop-reservoir
title: "An avenue to develop: triage the inbox and generate unblocking work so agents are never idle"
status: ready
priority: high
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-11-26T01:30:00+00:00
executor: claude_subscription
execution_mode: implementation
architecture: single-plus-verifier
architecture_rationale: "One implementing worker with deterministic tests, then independent cross-family review."
single_agent_baseline: "One qualified worker implements and tests against live repository evidence."
execution_host: lab
context_budget: medium
requires_remote_compute: false
requires_local_model: false
requires_zotero: false
requires_mcp: false
requires_web: false
verification_route: V3_INDEPENDENT_MODEL_ADJUDICATION
risk_level: medium
approval_required: false
source_traceability_required: true
repo: tyecam1/odysseus
branch: ""
allowed_paths:
  - scripts/**
  - src/**
  - tests/**
  - docs/**
  - automation/review/**
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*token*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - docs/aoteru-model-host-routing-contract.md
result_path: docs/runtime-work-packages/2026-11-26-avenue-to-develop.md
verification_evidence:
  - result: "pass"
    commit_sha: "eda176992dc1008f51546ca032c71a31d640722e"
    ref: "lab /tmp/debtsuites-20261207/eda176992d.log: 11001 passed, 0 failed; published tree-identical as PR #349 head f1ef567e (tree 23f004e6), merged 927d2c2df2ef51236c6220d04a462407c1a08215"
    verified_by: "controller (claude-opus-5-5), 2026-12-07: full pytest suite on the lab in a throwaway worktree at exactly this commit"
  - result: "pass"
    commit_sha: "77e1bda6bc31f0b72fb1a277ea04aba295211fc5"
    ref: "lab run_suite for odysseus#437 (the delivery head merged onto dev f8aca4a2 in a throwaway worktree): 11358 passed, 0 failed, git diff --check pass"
    verified_by: "controller (claude-sonnet-5-5 session), 2026-12-22: full pytest suite on the lab at this commit merged onto dev"
review_evidence:
  - ref: "sol-pr349-f1ef567e-20261129"
    reviewer_provider: "gpt-6.2-sol"
    commit_sha: "eda176992dc1008f51546ca032c71a31d640722e"
    execution_id: "65be7f9b-22ae-4aeb-8078-fa39b09b4aac"
    verdict: "CHANGES_REQUIRED"
    summary: "Sol on PR #349 head f1ef567e (tree-identical to this commit), 2026-11-29: P1 the three-PR cap undercounts when a generated card is unreadable (reproduced live); P1 idle proposals never reach advisor intake; P2 the proposal id drops the blocker citation."
  - ref: "opus-acceptance-avenue-20261221"
    reviewer_provider: "claude-opus-5-5"
    commit_sha: "eda176992dc1008f51546ca032c71a31d640722e"
    execution_id: "65be7f9b-22ae-4aeb-8078-fa39b09b4aac"
    verdict: "NOT_YET"
    summary: "Opus acceptance decision 2026-12-21: NOT YET; the three-PR cap done-when criterion is unmet on dev."
  - ref: "sol-pr437-77e1bda6-20261222"
    reviewer_provider: "gpt-6.2-sol"
    commit_sha: "77e1bda6bc31f0b72fb1a277ea04aba295211fc5"
    execution_id: "88d4d3b2-252f-4962-a3a1-267fb9f21f33"
    verdict: "CHANGES_REQUIRED"
    summary: "Sol on PR #437 head 77e1bda6 (the unmerged lab delivery of this card's NOT YET fix round), 2026-12-22: 3 P1 (advisor intake can reach max_paid_calls and _budget_end can stage an ordinary checkpoint that adopts hints or renews the tranche; development_intake_ids is committed before the send, so a crash, an invalid response or a failed save suppresses the proposals for the activation; the id migration can re-propose a handled child that keeps its original id after its parent link changes, and an exact legacy id suppresses sibling blockers it never covered) and 3 P2 (intake precedence can shorten the provider wait from 900 to 300 seconds or keep an exhausted activation open; the advisor tests miss failed delivery and the paid-call boundary; the work-package document states unverified results as findings)."
  - ref: "opus-acceptance-avenue-20261222b"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "77e1bda6bc31f0b72fb1a277ea04aba295211fc5"
    execution_id: "88d4d3b2-252f-4962-a3a1-267fb9f21f33"
    verdict: "NOT_YET"
    summary: "Opus (claude-opus-5-6) 2026-12-22: NOT YET. The delivery is proposal-only, off by default and inside scope, and items 1 and 3 are correct, but idle intake can spin when the work-in-progress cap is full (the pre-emption loop ignores wip_denials), the actual model is not recorded, and the fail-closed hold keeps every Odysseus development proposal and self-generated card held (owner cards are unaffected) until a card without YAML frontmatter is repaired separately."
acceptance_decision:
  outcome: "not_yet"
  execution_id: "88d4d3b2-252f-4962-a3a1-267fb9f21f33"
  commit_sha: "77e1bda6bc31f0b72fb1a277ea04aba295211fc5"
  review_ref: "sol-pr437-77e1bda6-20261222"
  judge_ref: "opus-acceptance-avenue-20261222b"
  next_step: "Start from the unmerged delivery commit 77e1bda6bc31f0b72fb1a277ea04aba295211fc5 (odysseus#437), already in the lab repository's object store. If HEAD does not contain it, apply it to the working tree only: `git diff 77e1bda6bc31f0b72fb1a277ea04aba295211fc5^ 77e1bda6bc31f0b72fb1a277ea04aba295211fc5 | git apply`. Do not cherry-pick, commit, switch branch or fetch: the worker commits, and a moved HEAD fails finalisation. If the commit is missing or the patch does not apply, stop and report it. Then fix its defects with failing-first tests; add no other cap, deadline or scheduler and promote no triage proposal. (1) Paid-call boundary: advisor intake must not stage an ordinary checkpoint that adopts hints or renews the tranche when it reaches max_paid_calls (the _budget_end path); add a test at that boundary. (2) Record the intake ids only after the request is sent and its disposition persisted, or make a failed or invalid send retryable, so a crash, an invalid response or a failed save cannot suppress the proposals for the activation; add tests for failed delivery. (3) Idle intake with the operator work-in-progress cap full must not spin: in the pre-emption loop skip the refs recorded in the checkpoint's wip_denials, with a failing-first test (cap full, one dispatchable owner card, one gated card: exactly one advisor call); keep the provider-usage-window park at 900 seconds and do not shorten it to 300. After intake on an exhausted frontier, finish the activation as completed (authorised_work_exhausted) instead of parking on the generic recheck; add tests for the exhausted-frontier and usage-window cases. (4) Proposal ids: Sol reported two regressions from the id migration, a handled child that keeps its original id after its parent link changes can be proposed again, and an exact legacy id suppresses sibling blockers it never covered. Pin both with tests, and keep blocker-less ids unchanged. (5) Do not loosen the unreadable-card hold. Report in the result document that done/2026-10-02-ci-gate-hygiene.agent-task.md has no YAML frontmatter and, with the new hold, keeps every development proposal and self-generated card for the odysseus repository held (owner cards are unaffected) until it is repaired in a separate change. In the malformed-card test, assert that the fixture produces a card error and no queue or bucket warning, so that it fails on the old admission logic. (6) In the work-package document, present the dry-run, focused-test and full-suite figures as the writer's report, not as established findings, and record the attested model id of the delivery's execution (88d4d3b2: gpt-6.2-sol on codex, reasoning effort high) and of this next run from its terminal worker result; if a result is not readable from the sandbox, write 'not attested in the sandbox; controller to record' and never guess. Record the actual model."
  next_step_paths:
    - "src/lazy_usage_development.py"
    - "src/lazy_usage_runtime.py"
    - "src/lazy_usage_advisor.py"
    - "tests/test_lazy_usage_development.py"
    - "tests/test_lazy_usage_runtime.py"
    - "tests/test_lazy_usage_advisor.py"
    - "docs/runtime-work-packages/2026-11-26-avenue-to-develop.md"
---

## Plan (written 2026-11-26 by the controller; step 0 is to verify it against HEAD)
**Goal in one line.** When nothing is dispatchable, have the planner propose unblocking children first, then reservoir work, in a fixed order under guardrails, and triage the inbox read-only.
**Already done / do not redo:** src/lazy_usage_coordinator.py and src/lazy_usage_runtime.py already order by priority only. src/prompt_library.py already gates challenger prompts (`register_child`, `promote`). The sibling cards own the mechanisms (card hygiene, Zotero snapshot, mechanical verification); this card only creates and orders their children.
**Steps:**
0. Grep HEAD for the frontier builder, inbox buckets, `blocked_by`, skip reasons, de-duplication, PR records and the digest. Correct this plan.
1. Inbox triage (read-only): classify each inbox card as ready, needs a scope, duplicate, superseded or owner-class, using the existing checker and deterministic matching. Write proposals under automation/review/triage/<repo>/. Test: a fixture inbox hits every class; canonical hashes are unchanged.
2. Unblocking children: when the dispatchable set is empty, map each `blocked_by` or skip reason to a child (Zotero snapshot request, attestation backfill, card repair, host re-pin, failure diagnosis), ordered by parent priority. Test on a fully gated fixture.
3. Reservoir next, in this order: verification debt on merged work; flaky-test and documentation drift; challenger prompts through the prompt library; read-only retrospectives; preparation for owner-labour cards. Priority is the only ordering within a tier. Test the order.
4. Guardrails: refuse items that cite no blocker or metric; de-duplicate against existing cards; hold self-generated work for any repository that already has three unmerged self-generated PRs; internal repositories only. One test for each.
5. Pre-emption: owner-originated cards displace self-generated ones at the next advisor checkpoint, never mid-execution. Test.
6. A weekly digest line listing self-generated items, added through an existing digest extension point. Test the line.
7. Write docs/runtime-work-packages/2026-11-26-avenue-to-develop.md (findings, a read-only dry run over a copy of today's frontier, actual model). Run full pytest and stop.
**Done when:**
- A gated fixture queue yields unblocking candidates, then reservoir candidates, in the stated order.
- The three-PR cap holds and an uncited item is refused.
- Triage writes only under automation/review/triage/ (hash check).
- Full suite green.
**Risks and stops:**
- Never promote triage proposals here. The advisor tier accepts them, and each repository's propose/review/ratify path promotes them.
- If a sibling card is unmerged, emit its child as a proposal citing that card; do not implement it here.
- The three-PR cap comes from the card; add no other caps, deadlines or scheduler.
**Ordering note:** Can land first, emitting children as proposals only; full value follows the three sibling cards. Unblocks continuous agent work.

---

# An avenue to develop

## Why

On 2026-11-26 the frontier held 149 cards but only 47 were actionable and the last run found nothing feasible: 83 cards sit untriaged in the `inbox` buckets that no agent reads, and the rest were blocked on gates that the system itself could resolve. The owner's instruction: agents should always have an avenue to develop; they are ordered by priority only.

## Outcome

1. **Inbox triage**: a read-only pass that classifies each inbox card (ready as is / needs a scope / duplicate / superseded / owner-class) and writes proposals under `automation/review/triage/` for the advisor tier to accept; accepted ones are promoted through each repository's own propose/review/ratify path.
2. **Unblocking children**: when nothing is dispatchable, the planner derives work from `blocked_by` before anything else: a Zotero snapshot request, an attestation backfill, a card repair, a host re-pin, a failure diagnosis. (The sibling cards cover the mechanisms; this card makes the planner create and order them.)
3. **A reservoir, in this order when the ready queue is blocked**: verification debt on merged work; flaky-test and documentation drift fixes; challenger prompt versions through the prompt library (promote only if they beat the parent); read-only retrospectives that produce proposals; preparation that changes nothing for owner-labour cards (run sheets, analysis scripts).
4. **Guardrails**: internal repositories only through the normal PR lane; no new dependencies, accounts or integrations; each item cites the blocker or metric it improves and is de-duplicated against existing cards; at most three unmerged self-generated PRs per repository; owner-originated cards pre-empt at the next checkpoint; a weekly digest line lists what was self-generated.

## Verification

Tests on a fixture frontier: a fully gated queue yields unblocking and reservoir candidates in the stated order; the WIP cap holds; a self-generated item without a cited blocker is refused.

## Rules that apply to this card (owner standing rules, 2026-11-06 and 2026-11-26)

- Internal Odysseus work only, through the normal branch, test, independent-review and PR lane. Sol review first (labelled GLM only if Sol is unavailable). Merge decisions follow the owner's merge rule.
- No new accounts, credentials, API keys, paid services, third-party dependencies or external writes. If a stage needs one, stop and leave a precise owner debt (`protected_handoff`); never work around it.
- Priority order is the only ordering. Do not add deadlines, time-boxes or concurrency caps of your own.
- Never touch owner approval, delegation or card-approval code paths except where this card names them, and never widen what a model may approve.
- Record the actual model used in every verification record.

## Progress check (2026-12-07, Opus acceptance decision: NOT YET)

- Delivered so far: PR #349 merge 927d2c2df2ef51236c6220d04a462407c1a08215 (head f1ef567e = lab eda17699): ordered unblocking and reservoir fixtures, uncited refusal, triage hash-checked. The 2 Dec Opus MERGE was a harm-based merge decision, not an approving review; Sol's CHANGES_REQUIRED stands as the review verdict.
- Unmet done-when criteria: the three-PR cap holds (Sol P1, reproduced live: the cap undercounts and admits more work when a generated card's frontmatter is unreadable).
- Smallest next step (this is what the next dispatch of this card does): one fix-round PR with failing-first tests: an unreadable inventory makes the cap hold, not admit; idle proposals reach advisor intake (P1-2); the proposal id includes the blocker citation (P2). Then Sol, then Opus. The triage git-ignore follow-up is already done (PR #357).
