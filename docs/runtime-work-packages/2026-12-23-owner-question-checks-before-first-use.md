# Tighten the owner question before the first card uses it: result

Card: `2026-12-23-owner-question-checks-before-first-use`. State: implemented and tested in a worktree. Not yet
independently verified, merged or deployed. The facts under "What exists" in the card held at the starting commit
(`fbd61464`).

## One full message with its new title

For a `financial` card that may write `docs/**`, with three denied paths, no earlier decision and the `owner_question`
block shown in `2026-12-23-a-card-carries-its-own-owner-question.md`. `tests/test_owner_question.py` asserts this text
exactly, with today fixed at 2026-12-23.

Title:

```text
O1 - Odysseus - money decision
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

1. A fact may hold only Latin letters (accented ones included), the digits 0 to 9, the space, the punctuation
   `. , ; : ! ? ' " ( ) [ ] - &`, curly quotes, dashes, the ellipsis, and `£ € $ %`.
2. A fact is also wrong when it holds a line label and a colon in any case, or a request label (`O`, `P`, `M` or `S`
   followed by digits). `owner_question(meta, today)` rejects an `answer_by` before `today`. `decision_context` passes
   it on; without it the UK date is read from the clock.
3. `scope_line` counts every folder it cannot name, and no longer reads only the first 200 paths.
4. `_scan` skips a card that cannot be read or hashed, with one log line naming it. Ledger and database errors are not
   caught there: a list cut short by one would withdraw open questions.
5. Every value of `OWNER_GATE_CLASSES` and `WIP_PROTECTED_GATES` has a phrase in `_GATE_PHRASE`.
6. The title of a card's own question ends in a kind of decision. A class with no listed kind still ends in
   "owner decision".

For a card without a block, no message loses a line. `SCOPE` changes where a folder is now counted, and `WHY YOU` changes
where a class now has its own phrase instead of "it is outside what agents may approve for themselves".

## Choices the card did not settle

- **Names the phone would strip are counted too.** `scope_line` had words for `AGENTS.md`, `app.py` or a folder name of
  20 characters or more, but the message filter removed the name afterwards, so the folder disappeared from the phone.
  Such a name is now counted, for example "documents and 2 more areas".
- **A card that has left its folder is passed over without a log line**, as before. It is not an unreadable card, and an
  old debt would otherwise log on every cycle. A card that stays unreadable logs once on every scan.
- `physical-safety` shares "physical work" in the title, since the card lists no separate kind. Its `WHY YOU` phrase is
  "it involves physical safety".
- `none` has a phrase because the card asks for every value. It is never shown.
- An accented letter written as a letter plus a separate accent mark is wrong. The usual single-character form passes.

## Existing tests changed

Assertions, for the new title words only:

- `test_the_exact_message_for_a_full_card_is_built_without_the_author_model`: "spends money" is now "money decision".
- `test_a_destructive_card_keeps_the_forced_undo_text`: "permanent deletion" is now "deletion decision".
- `test_every_owner_class_has_title_words`: the word limit is four instead of three.
- `test_a_cards_own_question_reaches_the_phone_without_a_model_and_needs_a_second_yes` (runtime): "login or key" is now
  "account decision".

Setup only, with the assertions unchanged. Both relied on a folder name that the phone would strip, which step 3 now
counts:

- `test_a_scope_text_that_cannot_be_sent_gives_todays_message` now substitutes an unsendable `scope_line` result
  instead of using `notes.md/**`.
- `test_a_message_too_long_for_one_screen_gives_todays_message_with_every_safeguard` uses 19-character folder names
  instead of 20, so that the message is still too long.

`tests/test_owner_question.py` also fixes today's date for all its tests, so its `answer_by` does not expire.

## Tests

`tests/test_owner_question.py`, `tests/test_owner_inbox.py` and `tests/test_owner_inbox_runtime.py`: 652 passed with
`umask 022` (561 passed before the change). Other test files were not run, including `tests/test_decision_context.py`,
which also covers `decision_context`; the controller runs the full suite.

## Limits to know

- Ordinary-looking text can now be wrong: `°`, `+`, `=`, `#`, `@`, `×`, and words such as "M2" or "S3" that read as
  request labels. The card is still asked about, with today's message, and the log names the field.
- A message already on the phone is not withdrawn when its `answer_by` passes. The date is checked when a message is
  built.
- While a card is skipped, its open question is withdrawn. It is asked again, under a new label, once the card reads.
- The advisor worker's recheck (`revalidate` in `advisor_step`) still hashes without this guard. The worker is not
  switched on, and it runs after replies and "stop" have been handled.
