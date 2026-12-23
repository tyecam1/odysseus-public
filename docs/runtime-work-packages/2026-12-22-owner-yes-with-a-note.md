# A yes with a note

Owning card: `2026-12-22-owner-yes-with-a-note`. State: implemented and tested in a worktree. Not yet independently
verified, merged or deployed, so not shipped.

## The two messages

Shown with the labels P36 and P37.

### `approve P36, but please keep the earlier draft`

- Read by code. No model is called.
- Unprotected card: approved at once. The phone gets
  `Approved: <name> (P36). Agents can start it. Your note goes with it: "but please keep the earlier draft".`
- Protected card: nothing is approved yet. The phone gets
  `Understood: approve <name> [P36] (<card line>). With your note: "but please keep the earlier draft". Reply yes to confirm.`
  A `yes` after that echo arrives approves it with the note.
- The note is stored on the ledger approval. The worker's objective ends with the fixed sentence (the owner wrote it,
  it narrows the work, it never widens the allowed paths, report whether it was met without quoting it, stop and report
  if it cannot be met) and the note. The delivery's verification, review and acceptance debts carry it as
  `requirement_to_check`.

### `yes but check the extra context i sent`

- Two or more open cards: nothing is approved and no note is kept. The phone gets
  `I read a yes with a note, but more than one request is open (P36, P37), so nothing is approved. Send it again with the label, like: approve P36, but ...`
- One open card: it is echoed with the note, protected or not, and needs the second `yes`.
- The note refers to material that is not attached to it. The worker gets only the words, so if it cannot find that
  context it is told to stop and report.

## What approves nothing

| Reply | Answer |
|---|---|
| A note with a limiting word from the card's list, or starting no / nope / not / actually | `Not started. Approve it again when you are ready.` |
| A note with a question mark, or with a word that may mean no (no, nah, not, never, cannot, any ...n't, decline, reject, refuse, deny, wrong, mistake) | The note is shown back and nothing is approved until a second `yes`, on any card. |
| A reply cut at 400 characters | refused: too long and got cut |
| A note over 120 characters | refused: never shortened |
| A note with a path, link, file name or long code | refused: cannot be shown back whole |
| Another label or only numbers (`approve P36-37`, `approve P36 and P37, but ...`) | refused: looks like another decision |
| A note on a delegation request or a fix-round notice | refused: it cannot carry one |

A plain `approve P36`, a list of labelled decisions, and `approve P36, please` or `thanks` behave as a plain approval.
The model path never creates a note.

## Changes

- `src/owner_inbox.py`: reads the two forms from the uncut reply; the echo keeps the note across a reload.
- `src/owner_ledger.py`: `record(note=...)`, accepted only on an owner approval of a card revision; `approved_note`
  returns it only when all five binding fields match.
- `src/owner_inbox_runtime.py`: stores the note and confirms it back.
- `src/lazy_usage_runtime.py`: objective (both builders), dispatch checkpoint (serial and parallel) and review debts.
- `tests/test_owner_yes_with_note.py` is new. In `tests/test_owner_inbox.py` one test changed, only because
  `yes O1 but only the docs part` is now a note form; its two earlier assertions are kept.

## Limits of this increment

- The limiting-word list is closed and matches whole words, as the card says. Other forms of a listed word, such as
  `holding off`, `waiting` or `stops`, therefore approve and go to the worker as a note. `dont`, a curly apostrophe
  and `nevermind` are read as the listed words.
- The existing bulk-consent gate runs first, so a note containing `everything` or `anything` is refused with the bulk
  message.
- A fix round is a separate card with its own revision, so its objective does not carry the parent's note.
- A semicolon, colon or no punctuation before the text is not a note form. Those replies behave as before.

## Checks

Run with `umask 022`: under `0002` the existing tests write a group-writable routes file, which the inbox refuses, and
45 of them fail before any change.

- `tests/test_owner_yes_with_note.py`, `test_owner_inbox.py`, `test_owner_inbox_runtime.py`, `test_owner_ledger.py`:
  628 passed.
- Covering the runtime change, `tests/test_lazy_usage_*.py`, `test_owner_advisor_approvals.py`,
  `test_owner_decisions.py`, `test_owner_alerts.py`: 868 passed, 1 failed.
  `test_the_decisions_route_is_read_only_and_returns_the_ranked_cards` also fails on an unchanged export of the base
  commit.
- The full suite was not run.

The card asks for an adversarial Opus security pass because this change records approvals. It has not been done.
