---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-23-misumi-does-not-keep-what-it-is-asked-not-to-keep
title: "Misumi does not keep what it is asked not to keep"
status: "done"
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
  - src/misumi_persona_state.py
  - src/misumi_routing_adaptation.py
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
verification_evidence:
  - result: "pass"
    commit_sha: "0785105415504d32e70a10f760fef327706689c4"
    ref: "lab run_suite_sharded for odysseus#474 at its merged head 5cd49fa0: 12070 passed, 0 failed, on dev 5d89c4c8; diff check and secret scan clean. The merged head 5cd49fa0 adds the review fixes to this delivery."
    verified_by: "controller (claude-opus-5-6 session), 2026-12-23"
review_evidence:
  - ref: "opus-pr474-5cd49fa0-20261223"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "0785105415504d32e70a10f760fef327706689c4"
    execution_id: "93ddd292-5069-44c7-beaa-98e8fc71e4aa"
    verdict: "approve"
    summary: "Opus on PR #474: SECURITY: CLEAR, MERGE: YES, card accepted. The verdicts are in the pull request's review record."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-23, under AGENTS.md Decision authority"
    execution_id: "93ddd292-5069-44c7-beaa-98e8fc71e4aa"
    commit_sha: "0785105415504d32e70a10f760fef327706689c4"
    merge_sha: "7fb9be8fb24acd4f98ebf97c2c274c7a74d0814d"
    ref: "PR #474, deployed to the lab 2026-12-23T08:44Z; the household host is still owed. Writer claude-sonnet-5-6. GLM-5.3 reviewed as same-family GLM while Codex was out of usage until 2026-12-27T14:48:27Z; one Sol check of the merged commit is owed."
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
   - a refusal (do not, don't, dont, never, no need to, rather you didn't, can you not, could you not, without) before any
     form of keep, save, store, remember, record, note, write down, log, memorise or memorize, in one clause, with only
     filler between (please, ever, you, to, want, need, have, bother, this, that, it, be, make a). "I don't eat nuts,
     remember that" does not match;
   - "forget" with this, that, it, what I said or I said, only as a command: not after don't, never, always, I or I'll;
   - "off the record", "just between us", "keep this between us", "between you and me", "keep this to yourself" and "this
     stays private".
   Normalise curly apostrophes, case and spaces.
2. Step 1 alone decides. A match saves nothing, even if the sentence also asks for a file. Without a match, everything
   saves as today. "Don't store the milk in the door" still matches; that costs one saved note.
3. `_apply_retention` uses it in place of the present pattern. Everything that pattern caught is still caught.
4. Check in the code every other place that stores something from the same turn as a memory (capsule, handoff, artifact,
   offer). Include persona-state and routing evidence (`may_capture`), which keep part of the prompt. Use the same function
   where the turn is available. Decide on the words, never on `retention_mode`. List any place left out, with the reason;
   the separate route that stores transcripts is one.
5. Do not change the conversation history or its retention setting, and delete nothing that was saved earlier. If the
   present reply would say that something was forgotten or deleted when it was not, report that; do not reword it here.
6. Tests: at least forty wordings that must save nothing, at least fifteen that must still save, the old pattern's wordings,
   and one test through the route for each of the three corpus cases. Must still save: "Don't forget that I prefer oat milk",
   "I don't eat nuts, remember that", "Never forget this: my name is Quill", and the file from "Make a checklist so I don't
   forget this". Update the corpus so that these cases are passes.
7. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests pass, the three cases pass, and the result document lists every place that stores a turn and whether it now obeys.

## Stops

Stop and report if a file outside this card must change, or if a stored conversation would be altered.
