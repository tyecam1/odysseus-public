# Read-only work goes to GLM first: result

Card: `automation/review/agent-tasks/ready/2026-12-22-read-only-work-goes-to-glm-first.agent-task.md`.
Status: implemented and tested in the worktree. Not reviewed, merged or deployed. No live GLM dispatch was made.

## Read this first: no card in today's queue is affected

The plan applies the new order only to a card that names no provider. `/lazyUsage` dispatches Odysseus cards from
`ready` only (`inbox` and `blocked` are never dispatched), and all 24 `ready` cards name one in `executor`:
`claude_subscription` 10, `codex` 8, `codex_subscription` 5, `glm_flash` 1.

So the order applies only to a future card whose `executor` is absent, empty or `policy-selected`. The goal, keeping
Codex for writing and judgement, is **not yet met for the current queue**.

Widening it is a routing decision that this change does not make. The narrowest option is to disregard `executor` for
reconnaissance only, because a reconnaissance re-reads the repository and does not execute the card. The code already
treats a card's host and tool requirements that way. That needs a changed rule in the card, one condition in
`_assess` and its tests.

## Facts confirmed at HEAD (step 0)

All held: `default_paid_provider: codex` applied by `estate_router._resolve_paid_provider`; `_assess` moved a
read-only card to GLM only when Codex was out of usage; the lab qualifies `glm` and `glm-flash`; `run_task` refuses
implementation on both; `execute_claude` has no tools; `_reviewer_allowed` accepts every card that is not a review.

## Order before and after

| Card | Before | After |
| --- | --- | --- |
| Odysseus reconnaissance or non-writing evidence, no provider named | Codex; GLM only when Codex is out of usage | GLM; Codex when GLM cannot take it |
| The same, provider named | Codex; GLM only when Codex is out of usage | unchanged |
| Evidence that requires web, MCP, Zotero, local model or GPU | Codex; GLM only when Codex is out of usage | unchanged |
| Write | Codex; Claude write fallback | unchanged |
| Review card | reviewer attestation rule | unchanged |
| Other repository | Codex; GLM only when Codex is out of usage | unchanged |
| Coordinator lanes | `lazy_usage_coordinator` | unchanged |

The one existing exception stays: in a parallel run, self-contained `claude_subscription` evidence goes to Claude.

GLM takes a card only when it is qualified on the host, its health allows a dispatch, no stated usage window holds it,
`_reviewer_allowed` accepts it, the host meets the card's needs (evidence only) and the worker reports the launcher
available. If neither provider qualifies, the card gets the same blocker as before.

## Changes

- `config/routing.yaml`: `lazy_usage_read_order`.
- `src/lazy_usage_runtime.py`: `_read_order`, `_names_provider`, `_glm_ready`, `_first_read_provider`, and four lines
  in `_assess`. The tool list of the Claude write fallback is now the shared `TOOL_REQUIREMENTS`, with no change there.
- `docs/aoteru-model-host-routing-contract.md`: the paragraph that states the order.
- `tests/test_glm_first_reading.py`: new. `tests/test_lazy_usage_runtime.py` is unchanged.

## Choices beyond the plan's wording

- Only `glm` and `codex` may be listed. Any other name makes that entry malformed, so Claude (no repository access)
  and GLM-Flash (mechanical only) cannot be configured in. Only `reconnaissance` and `evidence` are read from the
  entry, so configuration cannot add writes or reviews.
- An unknown `executor` value counts as a named provider.
- Evidence that needs a tool the GLM reader (Read, Grep, Glob) lacks is not offered to GLM first.
- Selection also checks the worker's GLM availability, the gate `run_task` and preflight already apply. The router
  checks it too. Without the repeat, one test in `tests/test_lazy_usage_coordinator.py`, whose stub qualifies GLM but
  does not report it available, fails at preflight.

## Limits

- GLM has no provider-stated usage reading: `provider_usage.dispatch_block` covers Codex only. A spent GLM allowance is
  seen through provider health after a call is refused. The test for "outside its usage window" stubs the check.
- A GLM failure that is not a quota, rate or sign-in error does not mark GLM unhealthy. The same card can go to GLM
  again after the usual failure backoff.

## Authority and privacy

No write or review authority moves. A GLM read result settles as before: it leaves the owner's approval or acceptance
open, and review evidence still comes only from the card. The order is limited to Odysseus, a public repository whose
read-only cards already reach GLM when Codex is out of usage.

## Tests

| Run | Result |
| --- | --- |
| `tests/test_lazy_usage_runtime.py` before the change | 198 passed |
| `tests/test_glm_first_reading.py`, `tests/test_lazy_usage_runtime.py` (the card's files), final code | 257 passed |
| All `tests/test_lazy_usage_*.py`, the new file, `test_glm_readonly_provider.py`, `test_glm_account_limit.py` | 776 passed |
| 13 other files that import the module or read the routing config | 1012 passed, 46 failed, 1 xfailed |

The 46 failures (45 in `tests/test_owner_inbox.py`, 1 in `tests/test_owner_decisions.py`) are the same test names on an
untouched copy of HEAD, so this change did not cause them. The last two runs go beyond step 8, which names only the
card's files; they found the coordinator test case above. The full suite was not run.
