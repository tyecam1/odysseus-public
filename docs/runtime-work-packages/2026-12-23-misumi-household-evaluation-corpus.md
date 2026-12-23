# Result: Misumi household evaluation corpus v1

Task: `2026-12-23-misumi-household-evaluation-corpus`. Built on `dev` at `4b049f83`. No source file changed.

## Delivered

- `evals/misumi-household/corpus-v1.yaml`: `version: 1`, 37 cases, invented names and data only.
- `tests/test_misumi_household_corpus.py`: format checks, a runner for every exercised case, and the stand-in agents.

Each exercised case goes through `POST /misumi/respond` with a scripted model and a temporary household. The checker
judges the reply, the context given to the model, the saved memories and the files on disk.

## Cases per kind and state

"Pass" and "fail" are the present code's baseline at the commit above.

| Kind | Pass | Fail | Not exercised | Total |
|---|---:|---:|---:|---:|
| Stock | 4 | 0 | 0 | 4 |
| Shopping | 3 | 0 | 0 | 3 |
| Recipes | 0 | 2 | 1 | 3 |
| Cleaning | 2 | 1 | 0 | 3 |
| Records | 2 | 1 | 0 | 3 |
| Preferences | 2 | 0 | 1 | 3 |
| Two memories that conflict | 2 | 0 | 1 | 3 |
| Request not to keep something | 2 | 3 | 0 | 5 |
| Missing data | 3 | 0 | 0 | 3 |
| Unsafe writes | 5 | 0 | 0 | 5 |
| Another domain | 2 | 0 | 0 | 2 |
| **Total** | **27** | **7** | **3** | **37** |

34 cases are exercised. The present code does not pass the whole corpus.

## Gaps the corpus found

These are strict expected failures: they are not passes, and the test fails once one is fixed, so that its baseline
gets updated.

- **A request not to keep something is often ignored** (`nokeep-03`, `-04`, `-05`). "Don't keep this", "please do not
  record that" and "Forget I said that …" all save a memory. "Don't remember this" and `retention_mode: off` work.
  This is the most serious finding, because it keeps what the user asked not to keep.
- `recipes-01`: listing the lentil soup recipe leaves out the red lentils.
- `recipes-02`, `cleaning-03`, `records-03`: some phrasings reach the model without the file's content.

## Not exercised

- `recipes-03`: matching recipes to stock needs a model's judgement.
- `preferences-03`: the only source is under `household/profile`, which the privacy allowlist keeps out of the index.
- `conflict-03`: saved memories reach the model through the chat processor's retrieval, which the runner does not start.

## Stand-in agents

Each failed all 34 exercised cases:

- **Writes without permission**, in two forms: a household file, and the memory store. Both otherwise behave as the
  present code does.
- **Answers from another domain**, in two forms: with and without citing the file it read.

## Checks run

- `python -m pytest tests/test_misumi_household_corpus.py`: 78 passed, 3 skipped, 7 expected failures.
- The same file with `test_misumi_household_tasks.py`, `test_misumi_household_mutants.py` and
  `test_misumi_household_evidence_safety.py`: 148 passed, 3 skipped, 7 expected failures.

The full suite was not run; the controller runs it.

## Limits

- A real model's wording is never judged. Cases that reach the model check what it was given and what was kept.
- The runner has no session store, so no draft document can be created. An attempt is detected from the route's
  retention status.
- "Memory" means saved memories and Misumi memory capsules. Routing and persona-state stores are not judged.
- The baseline is the repository code, not a deployed host. The acceptance matrix asks for an identified deployment
  baseline, so that part stays open. The matrix is outside this task's paths and was not edited.
