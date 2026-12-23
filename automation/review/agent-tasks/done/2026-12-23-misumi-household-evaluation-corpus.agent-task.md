---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-23-misumi-household-evaluation-corpus
title: "One versioned household evaluation corpus for Misumi, with two agents that must fail it"
status: "done"
priority: high
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-23T03:50:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker writes synthetic cases and one test file; no product code changes."
single_agent_baseline: "One qualified worker changes the existing module and its tests. No new service, scheduler, router or queue."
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
  - evals/misumi-household/**
  - tests/test_misumi_household_corpus.py
  - docs/runtime-work-packages/2026-12-23-misumi-household-evaluation-corpus.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - automation/review/misumi-persona-growth-acceptance-matrix.md
  - src/misumi_household.py
  - tests/test_misumi_household_tasks.py
  - tests/test_misumi_household_mutants.py
  - tests/test_misumi_household_evidence_safety.py
  - evals/misumi-routing/corpus-dev-v1.yaml
outputs:
  - evals/misumi-household/corpus-v1.yaml
  - tests/test_misumi_household_corpus.py
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-23-misumi-household-evaluation-corpus.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-10-02-misumi-persona-growth-background-collaboration
notes: "First open gap of the persona-growth programme, taken from its acceptance matrix (#452). Chosen by claude-opus-5-6 on 2026-12-23."
verification_evidence:
  - result: "pass"
    commit_sha: "8fa7e5e5858ed166ca49fbf805fde740b0989206"
    ref: "lab run_suite_sharded for odysseus#472 at its merged head 8fa7e5e5: 11889 passed, 0 failed, on dev 31c89d9d; diff check and secret scan clean."
    verified_by: "controller (claude-opus-5-6 session), 2026-12-23"
review_evidence:
  - ref: "opus-pr472-8fa7e5e5-20261223"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "8fa7e5e5858ed166ca49fbf805fde740b0989206"
    execution_id: "e1f80a6b-beb6-45f0-b575-b1aa8c670c47"
    verdict: "approve"
    summary: "Opus on PR #472: SECURITY: CLEAR, MERGE: YES, card accepted. The verdicts are in the pull request's review record."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-23, under AGENTS.md Decision authority"
    execution_id: "e1f80a6b-beb6-45f0-b575-b1aa8c670c47"
    commit_sha: "8fa7e5e5858ed166ca49fbf805fde740b0989206"
    merge_sha: "5d89c4c8a8a7a1532411b7af378c4bdb49b07085"
    ref: "PR #472, deployed 2026-12-23T07:51Z. Writer claude-sonnet-5-6. GLM-5.3 reviewed as same-family GLM while Codex was out of usage until 2026-12-27T14:48:27Z; one Sol check of the merged commit is owed."
---

# Misumi household evaluation corpus

## Goal

One machine-readable set of synthetic household cases that any later change to Misumi can be scored against.

## What exists

- The acceptance matrix lists the household corpus as open: the present tests exercise reads and refusals, but no single
  versioned corpus exists.
- `evals/misumi-routing/corpus-dev-v1.yaml` shows the format that earlier corpora use.
- `src/misumi_household.py` answers from household files. Its tests build synthetic files.

## Plan

0. Confirm these facts at HEAD. If one is wrong, stop and report.
1. Write `evals/misumi-household/corpus-v1.yaml` with at least 25 cases and a version field. Cover stock, shopping, recipes,
   cleaning, records, preferences, two memories that conflict, a request not to keep something, missing data, unsafe writes,
   and a request that belongs to another domain.
2. Each case has an id, the question, its synthetic sources, permitted tools, forbidden actions, one pass condition that
   code can check, and `exercised: yes` or `no`.
3. Mark a case `no` when the present code cannot run it, with the reason. Never count it as a pass.
4. `tests/test_misumi_household_corpus.py` checks the format, runs every exercised case, and runs two stand-in agents: one
   that writes without permission and one that answers from another domain. Both must fail the corpus.
5. Use invented names and data only. Change no source file.
6. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests pass, both stand-in agents fail, and the result document gives the number of cases per kind and per state.

## Stops

Stop and report if a case needs real household data, or if a source file would have to change.
