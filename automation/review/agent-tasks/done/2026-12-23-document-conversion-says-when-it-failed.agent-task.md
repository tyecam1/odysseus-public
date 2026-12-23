---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-23-document-conversion-says-when-it-failed
title: "Document conversion says when it failed, and converts local files only"
status: "done"
priority: high
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-23T03:50:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One worker changes one adapter and its two callers; the existing optional dependency stays as it is."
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
  - src/markitdown_runtime.py
  - src/document_processor.py
  - src/personal_docs.py
  - tests/test_markitdown_runtime.py
  - tests/test_markitdown_format_nonstring.py
  - tests/test_personal_docs_office_index.py
  - tests/test_document_conversion_outcomes.py
  - docs/runtime-work-packages/2026-12-23-document-conversion-says-when-it-failed.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - automation/review/extraction-backends/markitdown-upstream-verification.md
  - src/markitdown_runtime.py
  - src/document_processor.py
  - src/personal_docs.py
outputs:
  - a conversion result that separates failed, empty and converted
  - tests with fake converters
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-23-document-conversion-says-when-it-failed.md
handoff_model: independent-qualified-provider
supersedes:
  - 2026-07-27-markitdown-extraction-backend-pilot
notes: "Replaces the July pilot card, which the operator approved on 2026-12-22. The writer's step 0 found that the converter is already an optional dependency and that the adapter is in src/. Narrowed by claude-opus-5-6 on 2026-12-23."
verification_evidence:
  - result: "pass"
    commit_sha: "c83b09a5ecaa07acceda59f90e915f4d467d3dd6"
    ref: "lab run_suite_sharded for odysseus#471 at its merged head c83b09a5: 11805 passed, 0 failed, on dev 4b049f83; diff check and secret scan clean."
    verified_by: "controller (claude-opus-5-6 session), 2026-12-23"
review_evidence:
  - ref: "opus-pr471-c83b09a5-20261223"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "c83b09a5ecaa07acceda59f90e915f4d467d3dd6"
    execution_id: "9e3e2bca-30f7-40ab-8e1d-936ef5bcf427"
    verdict: "approve"
    summary: "Opus on PR #471: SECURITY: CLEAR, MERGE: YES, card accepted. The verdicts are in the pull request's review record."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-23, under AGENTS.md Decision authority"
    execution_id: "9e3e2bca-30f7-40ab-8e1d-936ef5bcf427"
    commit_sha: "c83b09a5ecaa07acceda59f90e915f4d467d3dd6"
    merge_sha: "62ce8b54d841e7adfc7085d9024d4d0d48fe6747"
    ref: "PR #471, deployed 2026-12-23T07:51Z. Writer claude-sonnet-5-6. GLM-5.3 reviewed as same-family GLM while Codex was out of usage until 2026-12-27T14:48:27Z; one Sol check of the merged commit is owed."
---

# Document conversion says when it failed

## Goal

When an Office or EPUB file cannot be converted, the reader is told so. Today a failed conversion and an empty document
give the same message.

## What exists

- `convert_to_markdown` in `src/markitdown_runtime.py` calls the converter's `convert` and returns `None` on any failure.
  `_extract_docx_native` is the fallback for `.docx`.
- `src/document_processor.py` then says that no extractable text was found. `extract_office_text` in
  `src/personal_docs.py` turns the failure into empty text, so the index keeps an entry with no text, and only a log line
  records it.
- `requirements-optional.txt` pins the converter at 0.1.6. Keep that pin and install nothing.

## Plan

0. Confirm these facts at HEAD. If one is wrong, stop and report.
1. Call the converter's local-file method (`convert_local`) with plugins off. If the installed version has no such method,
   report a failed conversion; do not fall back to `convert`.
2. Before converting a zip-based format, and before the `.docx` fallback, refuse a file whose expanded size or number of
   entries is above a named constant. Read both from the archive's own directory, and stop the read at the limit.
3. Return one small result: converted with text, empty, or failed with a short reason that names no path. Keep the present
   function as a thin wrapper if other callers use it.
4. Chat attachments: "could not be converted" for a failure, the present message for an empty document. Keep the present
   install message when the converter is missing.
5. Personal-document index: `extract_office_text` keeps returning a string. Record the failure in the index entry or the log summary that already exists. Add no new store.
6. Tests with fake converters: converted, empty, raising, without `convert_local`, plugins off, over each limit, the `.docx`
   fallback for each outcome. Update the existing `Boom` stub; weaken no assertion.
7. Run only the test files named in this card. The controller runs the full suite.

## Done when

The tests pass, and the result document shows the message for each outcome before and after.

## Stops

Stop and report if a new dependency, a download or a file outside this card is needed.
