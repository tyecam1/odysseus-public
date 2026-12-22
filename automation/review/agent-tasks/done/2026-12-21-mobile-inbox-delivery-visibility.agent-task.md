---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-21-mobile-inbox-delivery-visibility
title: "Mobile inbox delivery visibility: per-route outcome record, an opt-in quiet daily check, and a guarded diagnostic publish"
status: "done"
priority: high
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-21T22:30:00+00:00
executor: codex
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One implementing worker with deterministic tests, then independent cross-family review. The change extends the existing inbox worker and broker and adds no service, scheduler or queue."
single_agent_baseline: "One qualified worker changes the existing inbox worker and its tests against the live module; there is no second web service."
execution_host: lab
context_budget: medium
requires_remote_compute: false
requires_local_model: false
requires_zotero: false
requires_mcp: false
requires_web: false
verification_route: V3_INDEPENDENT_MODEL_ADJUDICATION
risk_level: high
approval_required: false
source_traceability_required: true
repo: tyecam1/odysseus
branch: ""
allowed_paths:
  - src/owner_inbox.py
  - tests/test_owner_inbox.py
  - docs/runtime-work-packages/2026-12-21-mobile-inbox-delivery-visibility.md
denied_paths:
  - "**/.env"
  - "**/secrets/**"
  - "**/*credential*"
  - "**/*password*"
inputs:
  - AGENTS.md
  - src/owner_inbox.py
  - src/owner_inbox_runtime.py
  - src/owner_alerts.py
  - src/owner_checklist.py
  - src/owner_ledger.py
  - docs/runtime-work-packages/2026-11-21-owner-intervention-mobile-inbox-acceptance.md
outputs:
  - per-route record of poll, publish, failure and suppression outcomes for the owner inbox worker
  - an opt-in quiet daily check, off by default
  - a guarded, off-by-default diagnostic publish per route
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-21-mobile-inbox-delivery-visibility.md
verification_evidence:
  - result: "pass"
    commit_sha: "4aaff5dae545b0a114d0de34e1cfbf6743bff873"
    ref: "lab run_suite_sharded for odysseus#444, whose head is this commit, merged onto dev: 11473 passed, 0 failed, secret scan clean"
    verified_by: "controller (claude-opus-5-6 session), 2026-12-22"
review_evidence:
  - ref: "sol-pr444-4aaff5da-20261222"
    reviewer_provider: "gpt-6.2-sol"
    commit_sha: "4aaff5dae545b0a114d0de34e1cfbf6743bff873"
    execution_id: "092df0a5-b8df-4315-8fba-1d5403821c19"
    verdict: "CHANGES_REQUIRED"
    summary: "Sol on PR #444 at this commit: four P1 on replies and repeat offers in rare timings (a reply typed while a repeat is authored; an uncertain fallback send; the seven-day limit after a failed poll; a parked record that returns after cleanup)."
  - ref: "opus-pr444-4aaff5da-20261222"
    reviewer_provider: "claude-opus-5-6"
    commit_sha: "4aaff5dae545b0a114d0de34e1cfbf6743bff873"
    execution_id: "092df0a5-b8df-4315-8fba-1d5403821c19"
    verdict: "approve"
    summary: "Opus on PR #444 at this exact commit: SECURITY: CLEAR, MERGE: YES, card ACCEPT. No sequence found that approves something the owner did not approve. Sol's four P1 were weighed as follow-ups, not blockers."
acceptance_evidence:
  - accepted_by: "Opus (claude-opus-5-6), 2026-12-22, under AGENTS.md Decision authority"
    execution_id: "092df0a5-b8df-4315-8fba-1d5403821c19"
    commit_sha: "4aaff5dae545b0a114d0de34e1cfbf6743bff873"
    merge_sha: "4c89f1672fcea69cfab319594e1a3e187f735424"
    ref: "PR #444, deployed to the lab on 2026-12-22 at 10:13Z with the inbox healthy. Writer gpt-6.2-sol. All 21 cards of that morning's send were matched with notifications on the owner's phone by the controller before this version was deployed; that is an observation, not proof of delivery by the broker. Follow-ups go to the neighbouring inbox cards: bind the shared topic after an uncertain fallback send, file a refused early reply as open, and offer a card again after a failed save."
---

## Plan (written 2026-12-21 by the controller; step 0 is to verify it against HEAD)
**Goal in one line.** The owner can tell, from the worker's own record and from the phone, whether approval cards actually reach the phone: record each route's outcomes, add an opt-in quiet daily check, and add a guarded diagnostic publish.
**Why (observed on the lab on 2026-12-21; read-only checks, no secrets read).** The inbox worker polled successfully that day and its state records 101 messages published in total, but the last recorded inbound owner message is dated 2026-12-11 and the last daily digest day recorded is 2026-11-26. That digest was removed from the approval topics at the owner's request (PR #334, 2026-11-26, "approval topics carry only required approvals"); `last_digest_day` is now a leftover field, and a test enforces that no digest or status message is posted. The general alerts channel, whose daily heartbeat is the detector for a silently broken phone link, is disabled by design while the approval topics are configured (the pre-check in `src/owner_alerts.py`). Nothing in the repository can show whether a broker-accepted message reached the handset. The acceptance document lists the real-phone loop (screen off, Wi-Fi and mobile switching, Tailscale loss and recovery, background delivery) as not yet exercised.
**Observed on the handset (2026-12-22, owner present, phone connected to the controller).** Twelve approval cards that the worker had marked `open`, sent between 16 and 20 December, were absent from the phone. The phone had restarted on 20 December, after the last of them was sent; why it missed the earlier ones is not known. The broker keeps a message for 12 hours, so a phone that is not listening for longer loses it. The worker has no way to notice: `open` means only that a post was attempted and not refused (a timed-out post also stays `open`). An accepted card that does not change is not offered again while it is `open`: it is parked after 7 days and dropped about 3 days later, and only then can it be queued again. One labelled test message to the checklist topic and one to an approval topic both reached the handset and were deleted. The twelve cards were queued again by hand.
**Already done / do not redo:** the private broker, the three repository approval topics, the owner ledger, the labelled-reply parser and the approval packages. Do not change approval semantics, labels, revision binding or the reply parser (odysseus#431 and the mobile-surface card own those); do not re-enable the general alerts channel; do not add a service, scheduler or queue; leave the Discord fallback unchanged.
**Scope guard.** Only `src/owner_inbox.py`, its test file and the result document are in scope. Do not edit `interpret`, `_direct`, `_multi`, `_echo`, `_decision`, `parse_reply`, `_after_action`, `_package` or the reply loop, except to record a poll or send outcome. Existing approval tests stay unchanged. If a change in any of them looks necessary, stop and report it in the result document.
**Steps:**
0. At HEAD, read `src/owner_inbox.py` (the cycle, the publish path, the state file and `_read_state`/`_empty_state`) and the other inputs. Correct this plan to what the code does. If odysseus#431 or the mobile-surface fix round is unmerged, keep your edits clear of their hunks and list any overlap in the result document.
1. **Outcomes.** Add to the worker's existing state a bounded record per route (the repository topics) of: last poll result, last publish attempt and its result (accepted, refused, failed, ambiguous), a count of cards suppressed and the reason class (already decided, deduplicated, quiet hours, per-cycle limit), and the time of each. Store counts and fixed reason words only, never card text, topic names or message content. `_read_state` drops unknown keys, so add the record to `_empty_state` and validate it in `_read_state`.
2. **Opt-in quiet daily check.** Add one short daily message, off by default, sent only to a separate non-approval topic named in a private file beside the channel file (the `owner_checklist.load_topic` pattern). With no such file nothing is posted. Never post it to an approval topic or the shared channel. Its content is closed by construction, as in `src/owner_alerts.py`: the date, outstanding counts per repository and a delivery-check line. Keep `test_no_digest_and_no_status_message_is_ever_posted` passing unchanged.
3. **Guarded diagnostic publish.** Off by default; the controller triggers it once, after the owner agrees to a test post on the approval topics, through the smallest mechanism the worker already has (decide after step 0; no new endpoint or service). Never post to any topic while a confirmation is pending (a bare "yes" on that topic would approve the card; packages avoid this through `held_topic`) or during quiet hours. A diagnostic creates no item, label or echo, has no authority, is never treated as an owner reply, and its outcome never changes `sends_ok` or `last_ok`. Test each of these.
4. **Missed cards.** Offer an `open` card again when 48 hours have passed since its last send and no reply is recorded for it (its `thread` is empty). Do this in a new block after the reply loop and before the queue is built, never beside the `fmt` branch, so waiting replies are read first. Skip it when the feed could not be read, when unread replies remain, during quiet hours, or when any confirmation is pending on that card or its topic. Offer only as many cards as the per-cycle limit has left after cards already queued. Use the same `_retire` call and field reset as the `fmt` branch, and keep the label and `fp`. Deletion of the old message is best effort and follows the new post, so two copies may show; both carry the same label and revision. Keep `first_sent_at` from the first accepted or ambiguous send, validate it in `_valid_item` (called by `_read_state`), count the 7-day park limit from it, keep it across repeat offers, and clear it when `fp` changes. Do not lengthen the broker's cache instead: `processed` is a capped list, so an old reply could be read again.
5. Tests, offline and deterministic: an unanswered card is offered again once per 48 hours with the same label and its old message queued for deletion; a card with a recorded reply, or with a confirmation pending on it or its topic, is not; a labelled or unlabelled reply waiting in the same cycle is applied to the card as it stood before any repeat offer; nothing is withdrawn or offered again during quiet hours, after a failed poll, while unread replies remain or beyond the per-cycle limit; a labelled decision typed before the repeat send is refused; the park limit counts from the first send and restarts when the card changes; a failed publish is recorded and retried within the existing bounds, an ambiguous send is recorded as ambiguous and not as accepted, deduplication and quiet hours still hold, a restart in the middle of a cycle neither loses the outcome record nor posts twice, the daily check posts nothing without its private file and never to an approval topic, the diagnostic is refused while a confirmation is pending, and no record or message contains card text, topic names or message content.
6. Write the result document at `result_path`: the design, the tests, the model used, the rollback and the controller's post-deploy procedure. Do not read live state or send anything. The controller records live dispositions and broker acceptance after deployment, publishing only counts and fixed reason words, never topic names or message text.
**Done when:** offline tests show every owed item gets a delivery disposition and each route records a diagnostic's broker result; the opt-in daily check and the guarded diagnostic are covered by tests and off by default; an unanswered card is offered again under the Missed cards rules, with each rule tested; existing approval tests are unchanged and pass.
**Review needed.** This changes a protected inbox module: it needs a real Sol review and an Opus decision on the exact head; a same-family GLM fallback is not enough.
**Do not claim handset delivery.** Broker acceptance is not proof the phone received the message. The result document must say so, and handset receipt on each route (screen-off delivery, network switching, connection loss and recovery) is an owner-only physical step to be recorded separately.
**Owner-only steps (not for the writer):** agree to the one test post on the approval topics; confirm on the handset that it arrives on each route; check the ntfy app's subscriptions to the three repository topics, its background-delivery setting and battery restrictions, and that Tailscale stays connected with the screen off; decide whether to opt in to the daily check and name its topic.
**Related cards:** `2026-11-21-owner-communication-grapheneos-inbox-restricted-email` (approval binding, odysseus#431) and `2026-11-29-mobile-complete-owner-surface` (reply and recovery fixes) own the neighbouring defects in the same module.
