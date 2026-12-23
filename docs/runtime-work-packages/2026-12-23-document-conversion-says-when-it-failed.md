# Document conversion says when it failed

Task: `2026-12-23-document-conversion-says-when-it-failed`. Base: `4b049f83`. State: implemented and tested with fake
converters; not reviewed, merged or deployed.

## What changed

- `src/markitdown_runtime.py`: `convert_document` returns converted, empty, or failed with a short reason that names no
  path. It calls only `convert_local`, with `enable_plugins=False`. An installed converter without that method is a
  failure. `convert_to_markdown` remains as a wrapper.
- Archive limits, checked from the archive's directory before anything is decompressed: 200 MiB declared expanded size
  (`MAX_ARCHIVE_EXPANDED_BYTES`), 10,000 entries (`MAX_ARCHIVE_ENTRIES`), and a 4 MiB directory
  (`MAX_ARCHIVE_DIRECTORY_BYTES`) so that an oversized directory is not loaded just to be counted.
- The limits apply to any file that is a zip by content, so an archive renamed to `.xls` is checked too. A `.docx`,
  `.pptx`, `.xlsx` or `.epub` that is not a readable archive is a failure.
- `src/document_processor.py`: chat attachments say "could not be converted" for a failure.
- `src/personal_docs.py`: a failed file's index entry has `conversion_error`, and the refresh log line counts them.
  `extract_office_text` still returns a string. No new store. The vector indexer in `src/rag_vector.py` does not take
  Office or EPUB files by default and was not changed.

## Chat message for each outcome

Produced by running the functions at `4b049f83` and the new ones against the same fake converters. The file is shown as
`report.docx`; the fake's text is `Hello`. "Over a limit" was forced by setting the entry limit to 0.

`INSTALL` stands for: "Office/EPUB document extraction requires markitdown. Install optional dependencies with
`pip install -r requirements-optional.txt`."

| Outcome | Before | After |
|---|---|---|
| Converted | `[Document content — …]: Hello` | unchanged |
| Empty | `— no extractable text found.` | unchanged |
| Converter raises | `— no extractable text found.` | `— could not be converted: the converter raised an error.` |
| No `convert_local` | converted through `convert` | `— could not be converted: the installed converter has no local-file method.` |
| Over a limit | converted | `— could not be converted: the archive has too many entries.` (or `the archive expands beyond the size limit`) |
| Not a readable archive | `— no extractable text found.` | `— could not be converted: the file is not a readable archive.` |
| No converter, `.docx` with text | content | unchanged |
| No converter, `.docx` empty | `— INSTALL` | unchanged |
| No converter, `.docx` unreadable | `— INSTALL` | unchanged |
| No converter, `.docx` over a limit | content | `— INSTALL` |
| No converter, other format | `— INSTALL` | unchanged |

**One judgement to check.** The card says to keep the install message when the converter is missing, so it is kept for
every no-text result in that state, including a `.docx` the fallback cannot read or refuses. The reason is still logged
and recorded in the index entry. If those two cases should say "could not be converted" instead, it is a small change in
`_process_office_document`.

## Tests

`python -m pytest tests/test_markitdown_runtime.py tests/test_markitdown_format_nonstring.py
tests/test_personal_docs_office_index.py tests/test_document_conversion_outcomes.py`: 40 passed, 1 skipped
(Python 3.12.13). The skip is the real `.docx` round trip, because `markitdown` is not installed. The full suite was not
run here.

The existing `Boom` stub now offers `convert_local` and is given a real archive, so it still tests a raising converter.
Its assertion is kept and one was added.

## Not verified or not covered

- `convert_local` and `enable_plugins` were not exercised against the pinned 0.1.6, only against fakes. If 0.1.6 lacked
  either, every conversion would report a failure.
- The limits read what the directory declares. Archives nested inside an archive are not inspected.
- The guard uses `zipfile._EndRecData`, a private standard-library function, so that it parses the same end record as
  `ZipFile`. It was tested on 3.12.13 only.
- `aoteru preflight` was not run: the command is not available in the worker's sandbox.
- No dependency was added or changed.
