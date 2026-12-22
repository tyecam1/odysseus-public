# Cross-device session outcomes

Task: `2026-09-03-odysseus-cross-device-delegation-lifecycle-hardening` (required work item 5 and the session half of
item 8). Written 22 December 2026 against `dev` at `ec5a9f57`. The change is implemented and tested in the task
worktree. It is **not** merged or deployed, and this file does not claim that the task is shipped.

## Audit before the change

A `LogicalSession` row has three documented statuses:

| status | written by |
|---|---|
| `active` | the column default only; no code on this head creates an `active` row |
| `failed` | `cmd_claude` (at creation), `_reconcile_stale_sessions` (`scripts/agent`), `reconcile_stale_sessions` (`src/estate_router.py`) |
| `closed` | nothing |

No code on this head writes `claude_session_id`, and none talks to Remote Control or a peer session. The two
reconcilers were copies of one rule: fail an `active` row with no `claude_session_id` 300 s after creation.

| case | bounded before this change? |
|---|---|
| held | No, once the row had a `claude_session_id`: it stayed `active` for ever |
| refused | At dispatch, yes (`failed` row, or a nonzero exit with no row). After a confirmed launch, no |
| disconnected | No, once the row had a `claude_session_id` |
| no response | No, once the row had a `claude_session_id` |

## Change

`reconcile_stale_sessions` is now the only rule; `scripts/agent` delegates to it. An `active` row becomes `failed`,
with `last_result.outcome`, `reason` and the earlier value under `previous`:

| case | how it is known | time bound |
|---|---|---|
| refused | `last_result.peer_state = "refused"` | the next read |
| held | `last_result.peer_state = "held"` | first read after the row's bound below |
| disconnected | `last_result.peer_state = "disconnected"` | first read after the row's bound below |
| no response | no recorded `peer_state` | first read after the row's bound below |

The row's bound is 300 s from creation without a `claude_session_id` (unchanged), and 1800 s from the last write to
the row (`updated_at`) with one. 1800 s is a default chosen here; it is one constant,
`_SESSION_CONTACT_TIMEOUT_SECONDS`.

- `cmd_claude`'s launch refusal now records `outcome: "refused"`.
- `active_logical_sessions` returns `active_sessions` and, separately, `recent_outcomes` (non-active rows written in
  the last 24 hours, newest first, at most 20). `GET /api/estate/sessions` keeps `active_sessions` and adds
  `recent_outcomes`. `am where` prints the response as it is, so it shows both; `agent claude where` uses the same
  function.
- No table, column, queue, lease or background process was added. Session reconciliation writes no
  `EstateExecution` row.

## Tests

- The four outcome tests failed before the fix (rows stayed `active`) and pass after it.
- `tests/test_agent_cli_session_lifecycle.py` and `tests/test_laptop_client.py`: 104 passed (89 before the change).
  Two existing tests now use a local 300 s constant because `scripts/agent` no longer defines its own.
- `tests/test_estate*.py` and `tests/test_park*.py`: 607 passed, 23 skipped.

New coverage: each case and its bound; rows inside the bound stay `active`; a session outcome leaves the
`EstateExecution` row identical, and a finished execution does not end a session; recent outcomes are separate and
age out; the CLI refusal; the route's two fields; the client's `where` output.

## Behaviour to know

- A confirmed `active` row that nothing has written for 1800 s is now failed at the next read, including any such row
  already in a live database. There is no session heartbeat, so a future native launch must write its row at least
  that often, or a healthy session will be reported as `no_response`. `claude_session_id` is kept for resume.
- Every write restarts the 1800 s, so a transport that records `held` again and again keeps the row `active`.
- Outcomes are applied when sessions are read (`where`, `GET /api/estate/sessions`, `agent claude` dispatch). A row
  nobody reads keeps its old status until then.

## Left open

- **Nothing writes `peer_state`.** There is no Remote Control or peer transport in this repository. Until one records
  it, a held or disconnected confirmed session ends as `no_response`. Whoever adds native remote launch must record
  `peer_state` and `claude_session_id`.
- An unreachable or unimplemented remote target in `agent claude` still exits nonzero without creating a row, so it
  does not appear in `recent_outcomes`.
- The `LogicalSession` docstring in `core/database.py` still describes only the 300 s rule. That file is outside this
  task's allowed paths and was not edited.
- The task card's live acceptance run (fresh lease, real worker, lifecycle capture) was not performed: this worker had
  no network and the change is covered by deterministic tests.
- Independent verification, review, merge and deployment are still to be done.
