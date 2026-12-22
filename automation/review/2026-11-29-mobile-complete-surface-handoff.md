# Mobile owner inbox handoff

On 2026-12-02 the lab worktree was based on `4aaaec273c7cb5fca701d9b69b9140feea5c97ab`. The estate database confirmed that execution `f452d77f-4130-491e-8e45-aae2905fd3bc` was running the owning task under active lease `535824f7-f64a-4140-9f4d-acf3a21c36d1`. This is the parser slice permitted by the card’s ordering exception. The three fix-round PRs remain open with review holds. [Owning task](agent-tasks/ready/2026-11-29-mobile-complete-owner-surface.agent-task.md) · [Initialiser](../../docs/initialising-prompts/estate-queue-priority-execution-v2.md) · [PR #349](https://github.com/tyecam1/odysseus/pull/349) · [PR #350](https://github.com/tyecam1/odysseus/pull/350) · [PR #351](https://github.com/tyecam1/odysseus/pull/351)

## Parser and acknowledgement behaviour

- `approve O1-O8` expands to eight explicit labels. A missing, duplicate, stale or protected approval target refuses the batch before any action. The existing comma syntax accepts `approve P1,P3` and leaves P2 open.
- `approve 07: odysseus staged` resolves O7 and checks the supplied title against the displayed name or card line. A protected approval still requires the delivered confirmation and a subsequent reply.
- `@0049:3 O1` requests details using O1 on the current topic. The copied reference carries no decision verb.
- An unparsed reply gets examples of the accepted formats. Periodic recovery for unhandled entries in the retained log uses the same formats. It honours the acknowledgement cap, leaves an armed confirmation’s topic alone, retries failed sends, and appends evidence when the transport accepts an acknowledgement. Historical recovery never submits a decision.

## Verification and outstanding evidence

- The lab worktree passed 456 tests across `tests/test_owner_inbox.py`, `tests/test_owner_inbox_runtime.py` and `tests/test_owner_ledger.py` with umask `022`. `git diff --check` passed.
- The broader alert and checklist run passed 187 tests. Three alert transport fixtures could not create loopback HTTP sockets in this sandbox. The existing owner-decisions route test timed out in Starlette’s test client, and a minimal FastAPI test client request reproduced the timeout without the repository code.
- The inbox tests exercise the three reported forms, the comma list, a protected or invalid range, a mismatched title, topic isolation and a nine-entry historical replay. The replay uses synthetic inputs and an injected phone transport. It produced an acknowledgement for each entry and applied no decisions.
- The host-local evidence file held no entries dated November 29. Its state snapshot showed O2, O3 and O6 as `withdrawn`. Live acknowledgements for the nine reported messages and deployed reconciliation still needed evidence.
- The canonical preflight admitted deterministic tests on `hz2-workstation`. GLM-Flash was unqualified there, the Codex review route reported `provider codex: unknown: launch outcome not recorded`, and the registered Claude read-only launcher supports only Sonnet and Opus. V3 independent verification remains owed.
- HEAD still gathers only `owner_approval` debts for inbox candidates. The ledger’s active decision kinds are approval, decline, defer and escalate. Acceptance posting, S-labelled controller execution and outcome records, credential-gate decision posting, and reconciliation of valid in-card approvals remain behind the fix rounds.

The parser changes await governed finalisation, independent review, merge and deployment. The owning card stays `ready`. Acceptance or S-item live proof and a green lab suite on the owning task’s delivery commit remain pending.

## 2026-12-22 follow-up on the two Opus review conditions

PR #359 merged the original parser slice. The owning card’s 2026-12-21 `NOT YET` decision limits this follow-up to the two outstanding conditions from the 2026-12-02 review.

- A partial batch reply lists every applied and failed label in full before the reply examples, including failures that return no text. It identifies stale labels as no longer waiting. The offline regression checks the delivered reply for an eight-item batch with five-digit label numbers and verifies that failed items stay open.
- A refused or timed-out format acknowledgement spends a persisted `format_ack_tries` attempt on the log entry. At `MAX_TRIES`, recovery skips that entry. Earlier model review attempts have their own counter so older entries can still receive the format acknowledgement. Only delivered acknowledgements use the review pass’s posting allowance. The offline regression checks that later acknowledgements and model review continue in the same pass, failed sends stay unacknowledged, and the retry limit survives a state reload.
- Both regressions failed before the fixes. The focused run passed 480 tests across `tests/test_owner_inbox.py`, `tests/test_owner_inbox_runtime.py` and `tests/test_owner_ledger.py`. The new regressions use injected transport and model responses. `git diff --check` passed.

Independent Sol verification and Opus adjudication are pending on the finalised revision. Estate preflight admitted deterministic checks on `hz2-workstation` and declined a fresh Codex review with `launch outcome not recorded`. The owning task remains `ready` under the recorded `NOT YET` decision. Deployment and live acknowledgement evidence remain pending.

## Offline follow-up under the 2026-12-22 NOT YET decision

Plan steps 2 and 3 are retired. The repository's Decision authority assigns merge, acceptance and superseding decisions to the governed verification and adjudication chain. The phone remains available for protected owner approvals, including credential gates. [AGENTS.md](../../AGENTS.md#decision-authority-one-chain-for-merge-acceptance-and-closure-operator-2026-12-02)

`withdrawn` is the settled inbox state when a valid embedded approval resolves an open item. Each cycle reads current card evidence before processing replies. Subsequent cycles leave the settled item and decision records unchanged.

| Step 6 requirement | Offline evidence |
| --- | --- |
| Range and comma-list forms | `test_phone_approval_range_expands_to_eight_named_requests` and `test_phone_comma_list_skips_unlisted_requests` in [test_owner_inbox.py](../../tests/test_owner_inbox.py) |
| Label and title form | `test_title_with_phone_zero_needs_exact_title_and_preserves_protected_confirmation` in [test_owner_inbox.py](../../tests/test_owner_inbox.py) |
| Message-reference form | `test_reference_label_asks_for_details_and_does_not_confirm_a_protected_request` in [test_owner_inbox.py](../../tests/test_owner_inbox.py) |
| Batch with a protected item | `test_range_with_protected_missing_or_invalid_label_refuses_entire_batch` in [test_owner_inbox.py](../../tests/test_owner_inbox.py) |
| Acceptance posting eligibility | Retired with step 2 under Decision authority. |
| S-execution ledger binding | Retired with step 3 under Decision authority. |
| Credential approval posting and confirmation (step 4) | `test_credential_debt_reaches_the_phone_and_needs_fresh_confirmation` covers a labelled protected item while advisor delegation is active and a ledger approval only after the confirmation reply. [test_owner_inbox_runtime.py](../../tests/test_owner_inbox_runtime.py) |
| Reconciliation idempotence (step 5) | `test_a_valid_embedded_approval_withdraws_an_open_item_once` binds the approval to the scope, gate class and revision. It checks next-cycle withdrawal without a reply and no repeated action in later cycles. [test_owner_inbox_runtime.py](../../tests/test_owner_inbox_runtime.py) |

`test_batch_audit_and_acknowledgement_distinguish_stale_actions` reproduced the all-stale audit error and the mixed acknowledgement before the fix. All-stale batches now record `stale` in both logs. Mixed acknowledgements list only successful labels under “Applied” and report stale labels as no longer waiting. The synthetic acknowledgement replay remains covered by `test_historical_phone_formats_are_acknowledged_without_replay_or_model`. All added tests use an injected phone transport and local fixtures. [test_owner_inbox.py](../../tests/test_owner_inbox.py)

The focused run passed 517 tests across `tests/test_owner_inbox.py`, `tests/test_owner_inbox_runtime.py` and `tests/test_owner_ledger.py`. `git diff --check` passed. Implementation used Codex (GPT-6) under `estate-queue-priority-execution@v2`. Estate execution `e15fe144-5865-4bf7-ad47-25c81db18edf` identified the active `codex-write` lane on the leased worktree. The worker can attest the exact model identifier in the execution receipt.

Independent Sol verification and Opus adjudication for this revision remain open. The sandbox's estate client had no backend configured and the lab HTTP endpoint was unreachable from the worker. Merge, deployment, the live proof for the remaining approval path, and live acknowledgements for the nine historical messages remain open. The owning card retains its recorded `ready` and `NOT YET` status.
