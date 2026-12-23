# Misumi does not keep what it is asked not to keep

Task `2026-12-23-misumi-does-not-keep-what-it-is-asked-not-to-keep`. Built on `5d89c4c8`. State at writing: implemented and
tested in the worktree. Not committed, independently verified, merged or deployed.

## Facts confirmed before the change

`_apply_retention` matched only "do not", "don't" or "dont" directly before "remember", "save" or "store". The corpus was
present with five cases on this subject, three of them recorded as known gaps.

## What changed

- `src/misumi_keep_request.py`: `asks_not_to_keep(text)`, deciding on the words of one turn.
- `routes/misumi_routes.py`: the function replaces the old pattern and also gates the other records listed below.
- `src/misumi_routing_adaptation.py`: the remembered auto route holds no words from such a turn.
- Corpus cases `nokeep-03`, `nokeep-04` and `nokeep-05` are now passes (corpus totals: 30 pass, 4 fail, 3 not exercised;
  the earlier corpus result document records 27 and 7 and was not edited).

## Every place that stores something from a turn

| Place | What it keeps | Obeys now |
| --- | --- | --- |
| Saved memory and its vector entry (`_apply_retention`) | memory text | Yes |
| Document artifact (`_apply_retention`) | file from the turn | Yes, also when the sentence asks for the file |
| Consultation capsule | prompt, contributions, answer | Yes |
| Consultation handoffs | link to the capsule | Yes (made only with a capsule) |
| Persona-state evidence and candidate (`may_capture`) | prompt excerpt | Yes |
| Routing evidence and candidate (`may_capture`) | prompt excerpt, cue word | Yes |
| Remembered auto route (in memory, 15 minutes) | prompt, matched words; a later manual choice could write them to routing evidence | Yes: both are blank; the lead persona is kept for follow-up carry |
| Ratification offer (dialogue state) | an earlier candidate, session, time | Yes: no offer is made or recorded on such a turn |

The "I have not saved that as a lasting preference" note is also withheld on such a turn, because its stated reason would be
wrong.

## Left out, with the reason

| Place | Reason |
| --- | --- |
| Conversation history (`_persist_conversation_turn`, session creation) | The card excludes it; governed by `history_mode`. The whole turn is still stored there. |
| Transcript routes (`/events`, `/audio`, `/import` in `routes/misumi_transcript_routes.py`) | Separate route that stores transcripts; the caller sends to it directly. |
| `/misumi/memory/capture`, `/memory/source-events`, `/handoff` | Explicit calls, separate from the turn. No client in this repository calls them for a turn. |
| Memory extraction from a session (`routes/chat_helpers.py` background extraction, `/extract` in `routes/memory/memory_routes.py`) | Outside this card's paths and reads conversation history. If a Misumi session is continued in the chat interface or extracted by hand, the turn can still become a memory. |
| Operational and demonstration event logs | No prompt text. They keep routing labels (which can be matched words from the prompt), files read, persona and outcome. They are telemetry, not memory or evidence. |
| Error logs of the model client | A failed call can log up to 400 characters of the model's output, which may repeat the turn. Present before this change; follow-up. |
| Answer cache of the model client | In this process only, lost at a restart. Present before this change; follow-up. |
| Offer withdrawal and safety latch | Hold no words from the turn; the latch is a safety control. |
| Use counters on existing memories (`src/chat_processor.py`) | A counter on earlier memories; nothing from the turn. |
| Music turns | The route stores no memory; it keeps an in-process record for retries and an event with no prompt text. The music provider's own history is outside Odysseus. |
| `/misumi/task`, `/route-explain` | Separate routes; neither stores the prompt. |

What the model provider keeps was not checked.

## The reply can claim more than happened (reported, not reworded)

- The reply to "forget ..." is written by the model. The model is not told that nothing was deleted, and nothing checks its
  wording, so it can say something was forgotten or deleted when it was not. The system prompt's general "never claim an
  action" line is the only restraint. No live model was run.
- "Forget that" deletes nothing saved on an earlier turn, and the turn stays in conversation history.
- Because history is unchanged, the model sees the earlier words on later turns and could propose them as a memory then. The
  words of the later turn are what is checked.
- The fixed text of the route itself claims no deletion; it reports memory and artifact as `disabled`.

## Where the recogniser goes beyond or stops short of the card

Added: inflected verb forms; "write it/this/that down"; "rather you did not"; "can/could you please not"; "forget about";
"keep that/it between us / to yourself"; "that/it stays private". "forget" is also not treated as a command after not, won't,
can't, cannot, I'd or "let me" ("don't let me forget that" asks to remember).

Still saved, because the card's lists do not cover them: "I would rather you not save that", "Do not make any record of
this", "I do not want any of this saved", "You should not save this", "Do not, under any circumstances, save this", "Forget
all of that", "Scratch that", "This is private".

Costs of deciding on words alone: "Don't store the milk in the door", "From now on do not keep answers long" (the style
applies to the turn but is not offered as lasting) and "If not, please forget it" save nothing or are read as a request.

## Tests

```
python -m pytest tests/test_misumi_keep_request.py tests/test_misumi_household_corpus.py -q -p no:cacheprovider
236 passed, 3 skipped, 4 xfailed
```

The new file has 50 wordings that save nothing, 25 that still save, 60 old-pattern wordings, the three corpus cases through
the route, and tests for each gated record. With the recogniser disabled in the route and adapter, the gate tests failed
(10 failures, run before the last three tests were added).

Other Misumi test files were not run, as the card directs; the controller runs the full suite. A scan of their string
literals found one kind of new match, in a unit test of style detection that does not use this function.

## Added after the Opus privacy pass

Sentences that only mention forgetting ("I don't want to forget this", "we mustn't forget that", "did you forget that I like
figs") save as before. "Keep this private", "forget what I told you", "don't add that to your memory", "you needn't save that"
and "don't hold on to that" now save nothing. The spoken reply is not told that the conversation history still holds the turn;
that stays open.
