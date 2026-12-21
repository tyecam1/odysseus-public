---
artifact_type: agent-task
task_schema: agent-task/v2
task_id: 2026-12-21-mobile-inbox-delivery-visibility
title: "Mobile inbox delivery visibility: per-route outcomes, a quiet daily check on zero-decision days, and a harmless diagnostic publish"
status: ready
priority: high
task_type: implementation
created_by: operator-directed-claude-code
created_at: 2026-12-21T22:30:00+00:00
executor: codex_subscription
execution_mode: standard
architecture: single-plus-verifier
architecture_rationale: "One implementing worker with deterministic tests, then independent cross-family review. The change extends the existing inbox worker and broker and adds no service, scheduler or queue."
single_agent_baseline: "One qualified worker changes the existing inbox worker and its tests against the live modules; there is no second web service."
execution_host: lab
context_budget: medium
requires_remote_compute: false
requires_local_model: false
requires_zotero: false
requires_mcp: false
requires_web: false
verification_route: V3_INDEPENDENT_MODEL_ADJUDICATION
risk_level: medium
approval_required: false
source_traceability_required: true
repo: tyecam1/odysseus
branch: ""
allowed_paths:
  - src/owner_inbox.py
  - src/owner_inbox_runtime.py
  - tests/test_owner_inbox.py
  - tests/test_owner_inbox_runtime.py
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
  - src/owner_ledger.py
  - docs/runtime-work-packages/2026-11-21-owner-intervention-mobile-inbox-acceptance.md
outputs:
  - per-route record of poll, publish, failure and suppression outcomes for the owner inbox worker
  - a quiet daily delivery check posted on days with zero decisions
  - a harmless diagnostic publish per route
  - result document at result_path
result_path: docs/runtime-work-packages/2026-12-21-mobile-inbox-delivery-visibility.md
---

## Plan (written 2026-12-21 by the controller; step 0 is to verify it against HEAD)
**Goal in one line.** The owner can tell, from the phone and from the worker's own record, whether approval cards actually reach the phone: restore a quiet daily check, record each route's publish outcome, and let each route publish a harmless diagnostic.
**Why (observed on the lab on 2026-12-21; read-only checks, no secrets read).** The inbox worker polled successfully that day and its state records 101 messages published in total, but the last recorded inbound owner message is dated 2026-12-11 and the last daily digest day is 2026-11-26. The general alerts channel, whose daily heartbeat is the detector for a silently broken phone link, is disabled by design while the approval topics are configured (the pre-check in `src/owner_alerts.py`). Nothing in the repository can show whether a broker-accepted message reached the handset. The acceptance document lists the real-phone loop (screen off, Wi-Fi and mobile switching, Tailscale loss and recovery, background delivery) as not yet exercised.
**Already done / do not redo:** the private broker, the three repository approval topics, the owner ledger, the labelled-reply parser and the approval packages. Do not change approval semantics, labels, revision binding or the reply parser (odysseus#431 and the mobile-surface card own those); do not re-enable the general alerts channel; do not add a service, scheduler or queue; Discord stays disabled.
**Steps:**
0. At HEAD, read `src/owner_inbox.py` and `src/owner_inbox_runtime.py` (the cycle, the publish path, the digest and its day marker, the state file) and `src/owner_alerts.py` (why the heartbeat is suppressed). Correct this plan to what the code does.
1. **Outcomes.** Add to the worker's existing state a bounded record per route (the repository topics) of: last poll result, last publish attempt and its result (accepted, refused, failed, ambiguous), count of cards suppressed and the reason class (already decided, deduplicated, quiet hours, cap), and the time of each. Store counts and fixed reason words only, never card text or message content.
2. **Quiet daily check.** Restore one short plain-text daily message through the existing worker on one nominated existing route, including on days with zero decisions: the date, outstanding counts per repository and a delivery-check line (when the last publish was accepted and when the last inbound owner message was seen). It replaces the missing heartbeat and respects the existing quiet hours and batching. Its content is closed by construction, as in `src/owner_alerts.py`: counts, fixed words and dates only.
3. **Diagnostic publish.** Provide a harmless fixed-text diagnostic that publishes once to each route and records broker acceptance in the outcomes record, triggered by the smallest existing mechanism the worker already has (decide after step 0; no new endpoint, no new service). A diagnostic message has no authority and is never treated as an owner reply.
4. Tests, offline and deterministic: the zero-decision digest posts once per day, a failed publish is recorded and retried within the existing bounds, an ambiguous send is recorded as ambiguous and not as accepted, the deduplication and quiet-hours cases still hold, a restart in the middle of a cycle neither loses the outcome record nor posts the digest twice, and no outcome record or digest contains card text or message content.
5. Write the result document at `result_path`: for every current owner debt the delivery disposition (published, suppressed with reason, or not selected and why), the per-route acceptance evidence, and the owner-only steps.
**Done when:** every current owner debt has an explainable delivery disposition in the result document; each route can independently show broker acceptance of a diagnostic; the quiet daily check is covered by tests and does not duplicate; the tests above pass offline.
**Do not claim handset delivery.** Broker acceptance is not proof the phone received the message. The result document must say so, and handset receipt on each route (screen-off delivery, network switching, connection loss and recovery) is an owner-only physical step to be recorded separately.
**Owner-only steps (not for the writer):** confirm on the handset that the diagnostic and the daily check arrive on each route; check the ntfy app's subscriptions to the three repository topics, its background-delivery setting and battery restrictions, and that Tailscale stays connected with the screen off.
**Related cards:** `2026-11-21-owner-communication-grapheneos-inbox-restricted-email` (approval binding, odysseus#431) and `2026-11-29-mobile-complete-owner-surface` (reply and recovery fixes) own the neighbouring defects in the same modules.
