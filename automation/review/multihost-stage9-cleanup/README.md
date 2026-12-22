# Multihost Stage 9: compatibility cleanup

Owning task: `automation/review/agent-tasks/ready/2026-09-23-odysseus-staged-implementation-loop.agent-task.md`.
Plan: `docs/aoteru-multihost-execution-implementation-plan.md`, Stage 9. Base: `ec5a9f57`. Date: 2026-12-22.

**State:** steps 0 to 6 are implemented and left uncommitted for the controller. Not merged and not deployed.
Two completion conditions are still open: the Sol adjudication and a full-suite run (see "Left open").

## What changed, with callers at the base commit

| Name | Callers found (`git grep`) | Outcome |
| --- | --- | --- |
| `verified` fallback in `host_static_state` | `host_reachable`, `eligible_hosts`, `estate_worker` (two write checks) | Fallback removed. No host in `config/estate.yaml` used the key; a test now asserts that. |
| `_codex_write_authority` | `delegation_preflight` only | Deleted. `delegation_preflight._write_authority` is `_lease_authority` plus `resolve_repo_path`, `is_live_checkout_path` and `verify_worktree`. |
| `execute_codex_write` | none in product code (tests) | Deleted. |
| `execute_codex_write_durable` | none in product code (tests) | Deleted. Writes go through `execute_write_via_worker`. |
| `resolve_alias(..., host_id=None)` | `resolve_route`, `routes/estate_routing_routes.py`, `scripts/agent` (two), `chatgpt_ingest` (two), `instagram_semantic` | `host_id` is required and the legacy branch is gone. An explicit `None` returns `resolved: False`. |
| `_ollama_model_live` | the legacy branch only | Deleted. |
| `experiment_priority_active`, `_EXPERIMENT_RESERVATION_PATH` | the legacy branch and `estate_worker._verb_health` | Moved into `src/estate_worker.py`. |

The operating handbook's "Normal use", "Experiment reservation" and "Host re-entry" sections are updated.
`_scope_violation` and worktree finalisation are unchanged.

## Behaviour differences

- `chatgpt_ingest` (two readers) and `instagram_semantic` pass `current_host_id()`. On a host that is not in
  `config/estate.yaml` they used to check the local Ollama; the alias now resolves `False` and they fail closed.
- Preflight's lease refusals now carry the write lane's wording (`requires an authoritative active lease`,
  `lacks an enforced branch or bound worktree`). No code matched the old text. The refused cases are the same;
  `test_write_authority_refuses_every_legacy_case` runs each one through the real gate.

## Tests

- Replacements: preflight refusal cases (including the two former router authority tests), no execution row on a
  lease denial through `execute_write_via_worker`, the `workspace-write` sandbox through the call the worker runner
  makes, the route watchdog against the write lane's `wait_timeout`, and the quota refusal through the write lane.
  The test that only proved the legacy name forwarded to the worker lane is deleted.
- The lazy-usage acceptance test now stubs the three filesystem checks instead of swapping in `_lease_authority`.

Runs with `python -m pytest ... -q -p no:cacheprovider`:

| Set | Result |
| --- | --- |
| Directly affected files and the plan's lifecycle baseline (22 files) | 778 passed, 1 skipped |
| Other test files that import the changed modules | 2281 passed, 46 failed, 23 skipped |
| Router, preflight and lazy-usage acceptance, rerun at the end | 127 passed |
| Live integration, PostgreSQL and worker-unit files | 22 skipped |

The 46 failures are all in `tests/test_owner_inbox.py` and `tests/test_owner_decisions.py`. Those two files also
give 46 failures on an untouched export of `ec5a9f57`, so they predate this change. Their cause was not examined.

## Left open

- **Sol adjudication: not performed.** In the implementation sandbox `codex login status` reports `Not logged in`,
  no backend is configured for the `aoteru` client, and commands have no network. No other model reviewed this
  change. Stage 9 should not be treated as complete until the adjudication in the task contract is recorded here.
  This changes a write-authority check, so the `AGENTS.md` decision chain applies to it.
- **Full suite: not run here.** The controller runs it. Expect the failures above unless fixed elsewhere.
- **Live PostgreSQL and systemd tests** were skipped, not passed.
- **Deployment:** each worker host picks up the moved reservation check when its checkout is updated.
- Comments or docstrings outside the allowed paths still use old names: `routes/estate_routing_routes.py`
  (`execute_codex_write`), `src/git_finalizer.py` (`execute_codex_write`), `src/gpu_admission.py`
  (`estate_router.experiment_priority_active`), and `core/database.py` (`execute_codex_write`).
  `src/estate_write_lane.py` mentions `_codex_write_authority` in a docstring.
- `_create_estate_execution`, `_update_estate_execution`, `_in_flight_execution_for_lease` and
  `_ConcurrentExecutionExists` in `src/estate_router.py` have no product caller. They are outside this stage's
  list and `tests/test_estate_stage6_pg.py` (outside the allowed paths) uses them.
