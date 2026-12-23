# A card carries its own question to the owner: result

Card: `2026-12-23-a-card-carries-its-own-owner-question`. State: implemented and tested in a worktree. Not yet
independently verified, merged or deployed. No existing card carries an `owner_question` block yet, so the phone shows
nothing new until one does.

## The block

```yaml
owner_question:
  question: "Should agents draft the order for a trial batch of gloves?"
  if_yes: "Agents write an order draft and a supplier comparison for you to check."
  main_risk: "The draft could name a glove that fails in the solvent you use."
  undo: "Delete the draft at any time before you send it"
  recommendation: yes
  because: "It is cheap and unblocks the glovebox work."
  if_no: "No draft is written and the glovebox work waits."
  cost: "No money; ten minutes of your reading."
  answer_by: 2026-12-31
```

## One full message as the phone receives it

For the block above on a `financial` card that may write `docs/**`, with three denied paths and no earlier decision.
`tests/test_owner_question.py` asserts this text exactly; no model writes any of it.

Title:

```text
O1 - Odysseus - spends money
```

Body:

```text
Should agents draft the order for a trial batch of gloves?
YES: Agents write an order draft and a supplier comparison for you to check.
RISK: The draft could name a glove that fails in the solvent you use.
UNDO: Delete the draft at any time before you send it
SCOPE: agents may change documents in the Odysseus repository; 3 protected areas stay off limits.
WHY YOU: Only you can decide this: it can spend money.
CARD SAYS: Yes - It is cheap and unblocks the glovebox work.
NO: No draft is written and the glovebox work waits.
COST: No money; ten minutes of your reading.
BEFORE: nothing found. Answer by 2026-12-31.
Reply: approve O1, no O1, later O1 or O1? A yes may add a note: approve O1, but ...
```

## What changed

- `src/owner_inbox.py`: `owner_question(meta)` validates the block and returns `(fields, [])` or `(None, wrong names)`.
  `question_message` builds the message. `_package` uses it for a clean block and does not call the author model.
- `src/lazy_usage_runtime.py`: `decision_context` adds `owner_question` or `owner_question_wrong`, only when the card
  has the block.
- `src/owner_inbox_runtime.py`: `before_line` builds `BEFORE:` from `ledger.listing` (owner rows only, any status).
- `PACKAGE_FORMAT` is unchanged. A card without the block gets the same message as before.

A wrong field, or a message that fails `fifteen_second_ok`, sends today's message and logs field names (never their
text) once per card revision. No question is held back.

## Choices the card did not settle

- A field is also wrong when it imitates a message label (for example `SCOPE:`), so a card cannot print a second,
  false safeguard line inside its own text.
- The banned words are matched as whole words in any case. A false match only sends today's message.
- `BEFORE:` says "no longer in force" for an approval that was revoked or superseded.
- `O1?` answers with the card title, as today's fallback does.

## Tests

`tests/test_owner_question.py` (new), `tests/test_owner_inbox_runtime.py`, `tests/test_owner_inbox.py` and
`tests/test_decision_context.py` pass with `umask 022`.

With the shell's default `umask 0002`, 45 tests in `tests/test_owner_inbox.py` fail on an untouched HEAD: their route
files are created group-writable and the code correctly refuses them. The full suite was not run.

## Limits to know before writing blocks

- **The field limits do not all fit on every card.** The seven written fields may total 590 characters. With a one-area
  scope there is room for 632. A high-risk card that writes `src/**` and `tests/**` has room for only 534, so
  full-length fields there send today's message. The second increment, which stops incomplete questions, needs to
  account for this.
- **`BEFORE:` searches the newest 200 owner ledger rows** (the maximum of `listing`, advisor rows included). An older
  decision reads as "nothing found". It matches the task reference, so a card moved between queue folders also reads as
  "nothing found".

## Found, not changed

`card_revision` sorts all front-matter keys. A mapping that mixes key types raises `TypeError` in the inbox scan, which
would stop every question in that cycle. In this block that happens if a bare `yes:` or `no:` is written as a key. This
predates the change and applies to any front-matter mapping; changing the revision function is outside this card.
