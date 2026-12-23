# MarkItDown pilot: stopped at plan step 0 (2026-12-23)

Task: `2026-07-27-markitdown-extraction-backend-pilot`. Checked at `23d71c87`.

**Stop reason:** the current extraction adapters are outside the card's `allowed_paths`. Plan step 0 says to stop and
report this, without editing the card. Steps 1 to 6 were not run. **This is not an upstream verification**, and it
records no dependency approval or adoption verdict.

## Named paths at HEAD

| Path named by the card | State |
|---|---|
| `Scripts/automation/pdf_extract.py`, `Scripts/automation/**` | absent |
| `automation/docs/current-capabilities.md`, `automation/docs/agent-boundaries.md` | absent |
| `automation/config/**` | absent |
| `automation/review/platform-evaluations/external-pattern-register.yaml` | absent; `git log --all` shows no commit touching it |
| `automation/review/blocker-reconciliation/2026-11-09-odysseus-blocked-cards.md` | present |

## Where the adapters are (all outside `allowed_paths`)

- `src/markitdown_runtime.py`: the MarkItDown adapter for `.docx`, `.pptx`, `.xlsx`, `.xls` and `.epub`, with a native
  fallback for `.docx` only.
- `src/document_processor.py` (chat attachments) and `src/personal_docs.py` (personal-document indexing) call it.
- `tests/test_markitdown_runtime.py`, `tests/test_markitdown_format_nonstring.py`: its tests.
- `requirements-optional.txt`, `Dockerfile` (`INSTALL_OPTIONAL`): how the dependency is declared and installed.

No match for an extraction registry or extraction-record contract was found by searching outside this pilot's own
files and the task cards.

## Where the plan no longer matches the repository

1. **MarkItDown is not a new dependency.** `requirements-optional.txt` already pins
   `markitdown[docx,pptx,xlsx,xls]==0.1.6` (added in `f58fbc8b`, 2026-06-02), and `ACKNOWLEDGMENTS.md` lists it as an
   optional MIT dependency. The open question is whether to keep, harden or upgrade it, not whether to add it.
2. **"Compare with the current adapters" means something narrower.** For the five formats above, the current adapter
   already is MarkItDown. The other local comparison for these is the `.docx` fallback `_extract_docx_native`. The
   earlier pilot compared against a throwaway extractor written for it, not against that fallback.
3. **An earlier partial pilot exists**, although the plan says nothing was done: `markitdown-pilot-report.md` and its
   results, script and extra checks in this directory (#270). It ran 0.1.9 from a temporary virtualenv. A search of
   `automation/review` and `evals` for MarkItDown found no dependency approval record for that run.

## Gaps in the current adapter against the card (read from source, not exercised)

- It calls `convert(path)`, not the narrower `convert_local(path)`, and does not pass `enable_plugins=False`.
- Output carries no extraction-support label, file hash, converter version, options, warnings or source path.
- A failed conversion returns `None`; the indexer then turns that into empty text and only a log line records it.
- It applies no size or archive-expansion guard of its own.

## Evidence still missing for step 1

This session had no web access. The 2026-11-09 reconciliation note records MIT, v0.1.9 and
`https://github.com/microsoft/markitdown`; those claims were **not re-checked here**. A verification note still needs a
cited source for each of: canonical repository, licence, package name, the versions in question (pinned 0.1.6 and
candidate 0.1.9), dependencies of each, and network, cloud and plugin features. `markitdown` is not installed in the
project test environment.

## Proposed card correction (not applied)

- In `allowed_paths`, replace `Scripts/automation/**` with `src/markitdown_runtime.py`, `src/document_processor.py`,
  `src/personal_docs.py` and `tests/test_markitdown_*.py`. Add `requirements-optional.txt` only if a version change is
  intended.
- Drop the inputs that do not exist here, and say where the register update should be proposed.
- Restate step 2 as a decision about the existing pin (stay on 0.1.6 or move to 0.1.9).
