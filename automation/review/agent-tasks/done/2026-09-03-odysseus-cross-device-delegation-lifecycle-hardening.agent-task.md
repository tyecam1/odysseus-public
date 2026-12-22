---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-09-03-odysseus-cross-device-delegation-lifecycle-hardening
title: "Harden Odysseus cross-device delegation and execution observation"
status: "done"
priority: high
task_type: implementation
created_by: gpt-5.6-sol
created_at: 2026-09-03T02:00:00+01:00
updated_at: 2026-10-03T19:00:00+01:00
executor: codex_subscription
execution_mode: review-first
architecture: single
architecture_rationale: "This is one lifecycle-contract defect spanning an existing Odysseus execution path. One implementation owner should preserve the current routing, ParkLease, LogicalSession and EstateExecution authorities rather than creating another queue or orchestration layer."
single_agent_baseline: "One Codex implementation worker can audit the existing dispatch, status, session and laptop-client surfaces, implement the smallest coherent fix, and run deterministic regression tests."
execution_host: compute-box
context_budget: medium
coordination_reason: "Do not parallelise implementation across session, CLI and execution-state owners because the defect is primarily an authority-boundary and lifecycle-semantics problem. Use independent verification only after the implementation is coherent."
requires_remote_compute: true
requires_local_model: false
requires_zotero: false
requires_mcp: false
requires_web: false
verification_route: V2_HUMAN_VERIFIED
risk_level: high
approval_required: true
approval: {status: "approved", approved_by: "Tye", approved_at: "2026-11-29T12:17:39+00:00", scope_sha256: "e106e15ae4b54e726e43bb80d081d5eb82c58f96f91adad5eb7326ebf7c88cb3"}
source_traceability_required: true
repo: tyecam1/odysseus
branch: ""
allowed_paths:
  - src/estate_router.py
  - routes/estate_routing_routes.py
  - scripts/agent
  - companion/laptop_client/aoteru.py
  - tests/test_agent_cli_session_lifecycle.py
  - tests/test_laptop_client.py
  - automation/review/cross-device-session-outcomes/**
denied_paths:
  - 03-concept/**
  - 07-standards/**
  - 01-research-plan/**
  - 02-library/00-papers/**
  - 02-library/01-annotations/**
  - 02-library/02-evidence/**
  - 00-dashboards/**
  - config/models.yaml
  - config/estate.yaml
inputs:
  - src/estate_router.py
  - routes/estate_routing_routes.py
  - scripts/agent
  - companion/laptop_client/aoteru.py
  - docs/aoteru-model-host-routing-contract.md
  - September 2026 acceptance incident: lease a66e12fd-cc6d-4c3f-bd47-e79027b5ab7e and executions af70beb7-85a0-47df-b21f-8c55ee3b444b, d29bc33d-aeee..., da4feb52-4578..., 6d04670b-b41a-4799-a16a-9244fc64950c
  - automation/review/agent-tasks/blocked/2026-06-19-odysseus-remote-compute-dispatch-guard.agent-task.md
outputs:
  - explicit bounded outcomes for held, refused, disconnected and unresponsive remote sessions
  - regression tests for each of the four cases
  - automation/review/cross-device-session-outcomes/README.md
result_path: "automation/review/cross-device-session-outcomes/README.md"
review_report_path: ""
handoff_model: gpt-5.6-sol-independent-review
operator_decision_path: ""
supersedes: []
duplicates: []
notes: "Do not solve this by extending timeouts, adding another task queue, or making Claude Remote Control authoritative for work state. PR #33 admission control is not currently shown defective: the four observed paid executions were sequential and non-overlapping. The defect is the operational ability to use a dispatch command as a pseudo-poll, plus a monitor lifecycle that can remain unresolved after authoritative execution has terminated."
verification_evidence:
  - result: "pass"
    commit_sha: "b63a0d61d2a032b279f41f7556f721fe4c49e740"
    ref: "lab run_suite_sharded for odysseus#460, whose head is this commit, merged onto dev 26fd537f: 11556 passed, 0 failed, secret scan clean"
    verified_by: "controller (claude-opus-5-6 session), 2026-12-22"
review_evidence:
  - ref: "sol-pr460-b63a0d61-20261222"
    reviewer_provider: "gpt-6.2-sol"
    commit_sha: "b63a0d61d2a032b279f41f7556f721fe4c49e740"
    execution_id: "ea360341-e1e1-4005-a880-b8192bab2f6a"
    verdict: "CHANGES_REQUIRED"
    summary: "Sol on PR #460: two P1 (a working session could be ended after 30 silent minutes; one owner could end another owner's session by reading), two P2 on test timestamps and the README, one P3."
  - ref: "opus-acceptance-cross-device-20261222"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "b63a0d61d2a032b279f41f7556f721fe4c49e740"
    execution_id: "ea360341-e1e1-4005-a880-b8192bab2f6a"
    verdict: "approve"
    summary: "ACCEPT. Both P1 rejected against the code: nothing writes active sessions with a session id today, sessions have no owner column, and executions are untouched. The live run was not performed; the 22 December plan does not require it."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-22, under AGENTS.md Decision authority"
    execution_id: "ea360341-e1e1-4005-a880-b8192bab2f6a"
    commit_sha: "b63a0d61d2a032b279f41f7556f721fe4c49e740"
    merge_sha: "80a4814cf88af7a1c8ead56af7d13778b16c4b42"
    ref: "PR #460. Refused, held, disconnected and silent sessions now end explicitly; the other criteria were met by earlier work and checked against its tests (u16, u18, u21, u40). Lab suite green. Writer: claude-sonnet-5-6, the first completed write of the Claude lane. The owner approved the card by phone on 2026-12-22 for the version that was dispatched. Follow-ups: a test with an old created_at and a fresh updated_at; the README should say that an unrecognised peer_state also becomes no_response."
---

## Plan (22 December 2026; replaces the 26 November draft; step 0 is to verify it against HEAD)
**Goal.** A lost, refused, disconnected or silent remote session always ends in an explicit, bounded outcome.
**Already delivered, do not redo:** `am execution <id> --wait N` over `GET /api/estate/run/{id}`, and the separation of dispatch from observation (see the programme disposition below). Only required work item 5 and the session half of item 8 remain.
**Steps:**
0. Check the symbols below against HEAD. If the remainder is already delivered, write that in the result file and change no code.
1. List every status a `LogicalSession` row can take and where it is written: `cmd_claude` and `_reconcile_stale_sessions` in `scripts/agent`, and `reconcile_stale_sessions` in `src/estate_router.py`. At drafting these write only `failed`, and a row with a `claude_session_id` has no time bound. State which of held, refused, disconnected and no-response has no bounded outcome today.
2. Add one failing test for each gap found.
3. Fix each gap in the existing reconciliation functions. Do not add a table, queue, lease or background process.
4. Test that a session's reachability never changes or stands in for `EstateExecution` state.
5. Return recent non-active outcomes from `active_logical_sessions` in `src/estate_router.py`, in a field separate from the active sessions, and show them in the laptop client's `where` command.
6. Record the audit, the tests and anything left open in `automation/review/cross-device-session-outcomes/README.md`.
**Done when:** each of the four cases has a passing test with a stated time bound, and the existing session and client tests still pass.
**Stops:** a schema change in `core/database.py`, or any path outside `allowed_paths`, is reported in the result file and not made.

---

# Harden Odysseus cross-device delegation and execution observation

## Objective

Eliminate ambiguous and indefinite waiting in cross-device delegation while preserving the existing authority chain:

`conversation/session -> Odysseus routing -> ParkLease -> EstateExecution`

Claude Remote Control and cross-session messaging are transport/coordination surfaces only. They must not become execution-state authority.

## Ground truth

The September 2026 acceptance run produced four real Codex executions under one ParkLease. Database chronology showed each new execution was submitted only after the preceding execution had finished. No two executions were simultaneously `accepted` or `running`.

Therefore:

- the existing one-non-terminal-execution-per-active-lease admission invariant is not disproven;
- repeated `aoteru ask` calls were incorrectly used as polling;
- while an execution is non-terminal, `ask` may reuse it;
- once it becomes terminal, another `ask` is a legitimate fresh dispatch;
- a polling loop built from `ask` can therefore chain sequential paid executions indefinitely;
- the conversational monitor can remain open even after EstateExecution and OS process state are terminal.

Do not misclassify this as objective-level idempotency or as evidence of concurrent-write admission failure.

## Required work

1. Audit the existing HTTP, CLI, laptop-client and session surfaces before changing code. Reuse the authoritative `GET /api/estate/run/{execution_id}` / `get_estate_execution()` lifecycle rather than creating parallel state.
2. Add a first-class authenticated read-only CLI/client command for inspecting an existing execution by `execution_id`, with an optional bounded wait-to-terminal mode.
3. Make dispatch and observation operationally distinct. `aoteru ask` must never be documented, wrapped or internally reused as a polling mechanism.
4. Ensure every accepted/running implementation response exposes the execution ID and the canonical next status action clearly enough that an agent can continue without redispatching.
5. Audit `LogicalSession` and Remote Control integration. Keep session identity/reachability separate from EstateExecution state and ensure held, refused, disconnected or non-responsive remote peers resolve to explicit bounded outcomes rather than indefinite monitors.
6. Preserve ParkLease as the only repo-write authority and EstateExecution as the only durable implementation-execution lifecycle authority.
7. Reconcile with the existing remote-compute dispatch/liveness work. Extend existing diagnostics/liveness where appropriate instead of creating duplicate mechanisms.
8. Add deterministic regression coverage for the September incident and for cross-device/session failure modes that can be simulated without paid inference.

## Acceptance criteria

A clean bounded integration test must prove all of the following:

- one implementation dispatch creates execution `E`;
- one deliberate duplicate dispatch while `E` is non-terminal returns the same `E` and creates no second worker;
- zero further dispatch calls are required to observe `E`;
- the read-only status/wait surface observes `E` through its real persisted lifecycle to a terminal state;
- a new dispatch after `E` is terminal creates a new execution and is reported as a new dispatch, not a reused in-flight execution;
- the September polling pattern cannot accidentally create sequential paid executions when using the documented/client-supported status workflow;
- remote-session loss, refusal, disconnection or non-response reaches an explicit bounded terminal/communication outcome rather than an indefinite monitor;
- session reachability does not overwrite or substitute for persisted EstateExecution state;
- no overlapping non-terminal implementation executions are possible under one active lease;
- no new queue, lease authority, session authority or competing lifecycle store is introduced;
- existing routing, lease, execution and regression suites pass.

## Verification

Use a fresh lease and a bounded no-value acceptance objective. Capture request/response timestamps, execution IDs, persisted lifecycle transitions, worker PID/process group and lease history so dispatch creation and reuse can be distinguished exactly.

Do not use repeated dispatch calls as observation. Do not spend paid calls merely to exercise polling behaviour that can be tested deterministically.

## Programme disposition (2026-10-03, convergence Phase 9 reconciliation)

**State: partly delivered; the remainder is Remote Control and LogicalSession handling**

Re-grounded against `dev` on 2026-10-03. **Delivered** (multihost Stage 6, plan section 6): a first-class read-only observation command, `aoteru execution <id> --wait N` (GET only, bounded 0 to 60 s, "cannot start another run"),
backed by `GET /api/estate/run/{id}?wait=N`; accepted and running responses expose the execution ID and the next status action; dispatch and observation are distinct; ParkLease stays the only write authority and `EstateExecution`
the only lifecycle authority (no new queue, lease or store). Deterministic coverage includes `test_u16_duplicate_dispatch_reuses_in_flight_execution`, `test_u18_status_observation_without_redispatch` and
`test_6e_f2_wait_zero_makes_no_worker_call_and_returns_the_snapshot` in `tests/test_estate_stage6_control.py`, plus the lease and joined suites. **Not delivered:** required work item 5 and the session half of item 8
(`LogicalSession` and Remote Control: held, refused, disconnected or non-responsive peers resolving to explicit bounded outcomes), which the multihost plan lists as a non-goal and leaves to this task. Remaining acceptance
criterion: "remote-session loss, refusal, disconnection or non-response reaches an explicit bounded outcome" and "session reachability does not substitute for persisted `EstateExecution` state". Decision: keep `ready`, narrowed to
that remainder. It is not named in the convergence programme's closeout bullets, none of which depends on it, so it does not block closeout. No work in this programme is attributed to it. It stays where it is, with the Odysseus queue as owner.
