---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-22-read-only-work-goes-to-glm-first
title: "Send Odysseus read-only work to GLM first, with Codex as the fallback"
status: ready
priority: critical
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-22T23:30:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker changes the provider order that already exists; an independent reviewer checks that no write or review authority moves."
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
  - config/routing.yaml
  - src/lazy_usage_runtime.py
  - tests/test_lazy_usage_runtime.py
  - tests/test_glm_first_reading.py
  - docs/aoteru-model-host-routing-contract.md
  - docs/runtime-work-packages/2026-12-22-read-only-work-goes-to-glm-first.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - config/routing.yaml
  - config/models.yaml
  - config/estate.yaml
  - src/lazy_usage_runtime.py
  - src/estate_router.py
outputs:
  - a provider order per kind of work, read from config/routing.yaml
  - tests for the order, the fallback and the limits
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-22-read-only-work-goes-to-glm-first.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-11-09-qualify-glm-and-glm-flash-on-lab-odysseus
  - 2026-11-21-lazyusage-parallel-window-aware-dispatch
notes: "Operator, 2026-12-22: the backend does not make apt use of GLM and GLM-Flash. Of 24 tasks whose latest job ran since 10 December, Codex ran 20, Claude 3 and GLM 1, while about two thirds of GLM's weekly allowance was unused."
---

# Read-only work goes to GLM first

## Goal

Read-only work on Odysseus cards uses GLM first, so that Codex and Claude are kept for writing and for judgement.

## What exists

- `config/models.yaml` sets `default_paid_provider: codex`. `estate_router._resolve_paid_provider` applies it.
- `_assess` in `src/lazy_usage_runtime.py` moves a read-only card to GLM only after Codex is out of usage.
- The lab lists `glm` and `glm-flash` as qualified. `run_task` refuses implementation on both. Keep that refusal.
- `execute_claude` has no tools and no repository access, so it cannot do this work.
- `_reviewer_allowed` accepts every card that is not a review. Do not change it.

## Plan

0. Confirm these facts at HEAD. If one is wrong, stop and report.
1. In `config/routing.yaml` add `lazy_usage_read_order`: `reconnaissance: [glm, codex]` and
   `evidence: [glm, codex]`, with `repos: [odysseus]`. An absent or malformed entry means today's order.
2. In `_assess`, for a card of those kinds that does not write, in a listed repository, and that names no provider, try
   the order through the existing `estate_router.resolve_route`. Take the first provider that is qualified on the host,
   healthy, inside its stated usage window, and allowed by `_reviewer_allowed`.
3. If none qualifies, return the blocker that is returned today.
4. Leave alone: every write, every card in the `review` bucket, the Claude write fallback, and every card of another
   repository. A GLM answer is advice. It never counts as a review, an approval or a delivery.
5. Leave the coordinator lanes alone: their prompt carries card titles of every repository.
6. Update the routing contract in place, in the paragraph that states the order today.
7. Tests: GLM is chosen for an Odysseus reconnaissance and an Odysseus evidence card; Codex when GLM is unhealthy or outside
   its usage window; today's order when the key is absent; no change for a write, a review card, a named provider, or a card of another repository.
8. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests pass, and the result document shows the order before and after.

## Stops

Stop and report if GLM would gain write or review authority, if private repository content would reach a provider that
does not receive it today, or if the change needs a file outside this card.
