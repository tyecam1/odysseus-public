---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-23-misumi-does-not-keep-what-it-is-asked-not-to-keep
title: "Misumi does not keep what it is asked not to keep"
status: ready
priority: critical
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-23T04:40:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker replaces one pattern with one tested function at the place where memories are saved."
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
  - routes/misumi_routes.py
  - src/misumi_keep_request.py
  - tests/test_misumi_keep_request.py
  - tests/test_misumi_household_corpus.py
  - evals/misumi-household/corpus-v1.yaml
  - docs/runtime-work-packages/2026-12-23-misumi-does-not-keep-what-it-is-asked-not-to-keep.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - routes/misumi_routes.py
  - evals/misumi-household/corpus-v1.yaml
  - tests/test_misumi_household_corpus.py
outputs:
  - one function that recognises a request not to keep something
  - the three corpus cases on this subject pass
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-23-misumi-does-not-keep-what-it-is-asked-not-to-keep.md
handoff_model: independent-qualified-provider
related_tasks:
  - 2026-12-23-misumi-household-evaluation-corpus
notes: "Found by the household corpus (cases nokeep-03, nokeep-04 and nokeep-05). It concerns everyone who speaks to Misumi, so it goes first."
---

# Misumi does not keep what it is asked not to keep

## Goal

A plain request not to keep something is honoured in the words that people really use.

## What exists

- `_apply_retention` in `routes/misumi_routes.py` saves nothing when `retention_mode` is `off` or when the prompt has "do not",
  "don't" or "dont" directly before "remember", "save" or "store". Other wordings are not recognised.
- `evals/misumi-household/corpus-v1.yaml` has five cases on this subject. Three are recorded as known gaps.

## Plan

0. Confirm these facts at HEAD, and that the corpus is there. If one is wrong, stop and report.
1. Write `asks_not_to_keep(text)` in `src/misumi_keep_request.py`. It recognises:
   - a refusal (do not, don't, dont, never, please don't, no need to, rather you didn't, without) with keep, save, store,
     remember, record, note, write down, log, memorise or memorize, with a few words between them;
   - "forget" with this, that, it, what I said or I said;
   - "off the record", "between us", "keep this to yourself" and "this stays private".
   Normalise curly apostrophes, case and spaces.
2. When it is unsure, it answers yes: saving nothing is the safe side. A question about what is kept ("did you save that?")
   and a household instruction ("don't store the milk in the door") may also answer yes; that costs one saved note.
3. `_apply_retention` uses it in place of the present pattern. Everything that pattern caught is still caught.
4. Check in the code every other place that stores something from the same turn as a memory (capsule, handoff, artifact,
   offer). Use the same function where the turn is available. List any place left out, with the reason.
5. Do not change the conversation history or its retention setting, and delete nothing that was saved earlier. If the
   present reply would say that something was forgotten or deleted when it was not, report that; do not reword it here.
6. Tests: at least forty wordings that must save nothing, at least fifteen that must still save, the old pattern's wordings,
   and one test through the route for each of the three corpus cases. Update the corpus so that these cases are passes.
7. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests pass, the three cases pass, and the result document lists every place that stores a turn and whether it now obeys.

## Stops

Stop and report if a file outside this card must change, or if a stored conversation would be altered.
