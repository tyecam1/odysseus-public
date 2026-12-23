# Ask the owner only for a named owner reason: result

Card: `2026-12-22-ask-the-owner-only-for-named-reasons`. State: implemented and tested in a worktree. Not yet
independently verified, merged or deployed.

## Rule

`owner_gate(meta)` returns `none`, `opus`, `owner` or `invalid`. A card with `opus` that can write only inside the advisor
floor (risk label not counted) needs no approval. Outside the floor it is not dispatched, carries one `opus_decision`
debt, and is unlocked by a valid approval of either source. `owner` and `invalid` behave as before. Every class in
`WIP_PROTECTED_GATES` and `OWNER_GATE_CLASSES` except `none` still gives `owner`.

## Functions changed

`src/lazy_usage_runtime.py`

| Function | Before |
| --- | --- |
| `owner_gate` (new) | None; each caller read `approval_required` itself. |
| `_approval_gated` (new) | None; `approval_required is True` meant gated. |
| `_awaits_opus` (new) | None. |
| `_sync_opus_gate` (new) | None. |
| `_classify` | Any `approval_required` card without a valid approval was a reconnaissance. |
| `_approval_gate_added` | True whenever the re-read card had `approval_required`. |
| `_reopen_owner_approval` | Opened an `owner_approval` debt for any `approval_required` card, whatever its class. |
| `_resolve_met_debts` | Cleared `owner_approval` on a valid approval; knew no `opus_decision`. |
| `_recent_blocker` | Knew no `opus_decision`. |
| `_assess` | Blockers came from static facts and recent history only; a classless gated card got a reconnaissance. |
| `_choose` | Only reopened owner approvals before assessing a card. |
| Settlement of a finished execution (debt block) | A passed reconnaissance of any gated card opened `owner_approval`. |
| `advance` | `needs_approval` and `dispatch_approval_required` came from `approval_required`. |

`src/owner_inbox_runtime.py`

| Function | Before |
| --- | --- |
| `advisor_floor` | Always required a `low` or `medium` risk label. Still does by default; `risk_label=False` skips it. |

`_approval_valid` and `_dispatch_approval_current` are unchanged. The owner ledger, reply parser and router are unchanged.

A review card held for Opus is not dispatched either. Before, review cards were never held by `approval_required`.

## Tests

New: `tests/test_owner_gate_reason.py`. Classless fixtures on the owner path now name `money` in the runtime, delivery
and coordinator tests; no assertion was changed. `tests/test_lazy_usage_reliability.py` picks up the delivery fixture.

Run on the changed source: the card's runtime, delivery, reliability, coordinator, owner-inbox-runtime and owner-inbox
files, plus `tests/test_owner_advisor_approvals.py` (not named by the card, run read-only). That run showed the 45
`tests/test_owner_inbox.py` failures also seen on an untouched copy of HEAD, and 20 failures from classless owner-path
fixtures. After the fixture edits the 20 pass on targeted reruns, as does the new file. The seven files were not rerun
together after those test-only edits.

## For the controller before deployment

- **Waiting questions.** An `owner_approval` debt recorded before this change is replaced or dropped only when a run
  next advances over its repository. Until then the phone can still show it. The inbox does not filter by class, because
  that would break `tests/test_owner_advisor_approvals.py`, which is outside this card.
- **Earlier owner "no".** The runtime does not read declines or deferrals, before or after this change. A classless card
  inside the floor that the owner declined on the phone now starts. Check for such cards, and give any that must stay
  with the owner a class.
- **Card classes.** As the card says, do not deploy until every ready card that needs the owner names a class.
- **Merge evaluator.** `src/merge_evaluator.py` still parks any pull request whose parent card has `approval_required`,
  classless or not. It is outside this card.
