# An avenue to develop

The candidate is in the governed Odysseus worktree under `estate-queue-priority-execution@v2`. Its admission base is `b87720ae6fc33c0b4be5c758a99e2bf0c1046884`. The owning card stays ready for acceptance evidence. [Owning card](../../automation/review/agent-tasks/ready/2026-11-26-avenue-to-develop-reservoir.agent-task.md) · [Registered initializer](../initialising-prompts/estate-queue-priority-execution-v2.md)

## Findings at admission HEAD

- The portfolio reads inbox, active and blocked buckets. Lazy usage selects active cards and records feasibility skips, including host and reviewer-attestation blockers. It retains a bounded skip summary for status. This change passes the complete selection result to the proposal planner and reads `blocked_by` separately for cards already in blocked buckets. Existing owner-queue precedence and coordinator tie-breaking continue to govern owner work. [Portfolio](../../scripts/agentic_portfolio.py) · [Runtime](../../src/lazy_usage_runtime.py)
- The shared hygiene checker already diagnoses card scope and host metadata. The existing PR audit reads GitHub through `gh`. HEAD has neither a `src/prompt_library.py` implementation nor a weekly digest renderer. Challenger proposals carry the prompt-library dependency. The existing owner digest shows the preceding seven days on its current cadence. [Hygiene checker](../../scripts/agentic_context.py) · [PR audit](../../scripts/pr_blocker_audit.py) · [Digest](../../src/owner_inbox.py)
- The Zotero, card hygiene and mechanical verification mechanisms belong to their sibling cards. The planner links to those cards in the proposals it derives. Challenger promotion remains dependent on an evaluated improvement over the parent under the eventual prompt-library path. [Zotero](../../automation/review/agent-tasks/ready/2026-11-26-zotero-read-snapshot.agent-task.md) · [Card hygiene](../../automation/review/agent-tasks/ready/2026-11-26-card-hygiene-validator-and-sweeper.agent-task.md) · [Mechanical verification](../../automation/review/agent-tasks/ready/2026-11-26-mechanical-verification-and-advisor-acceptance.agent-task.md)

## Proposal and intake behaviour

When selection has no dispatchable work, the runtime stages unblocking children first, then verification debt tied to a merged PR and exact commit, flaky-test and documentation drift, challenger prompts, read-only retrospectives, and read-only owner-labour preparation. Parent priority orders proposals within each tier. A blocked frontier can supply the retrospective count. Flaky-test, documentation and prompt metrics require a structured `development_signals` entry on an existing card with a known kind, a positive count and a same-repository evidence file. Proposals remain in run status and the advisor packet. The owning repository controls intake. [Planner](../../src/lazy_usage_development.py) · [Runtime](../../src/lazy_usage_runtime.py) · [Advisor](../../src/lazy_usage_advisor.py)

The signal kinds are `flaky_test`, `documentation_drift`, `challenger_prompt` and `retrospective`. Each entry uses `kind`, `count` and a repository-relative `evidence` path. The planner checks that the path points to a regular file before proposing work.

Inbox triage reuses the card checker and exact task identity, title and relationship matches. It writes an atomic report under `automation/review/triage/<repo>/inbox.json` on an activation with Odysseus in scope. Every readable proposal carries a source hash. A malformed card needs scope and the report includes the read failure. The advisor sees report paths and counts. The existing propose, review and ratify path controls any canonical promotion. [Planner](../../src/lazy_usage_development.py) · [Queue ownership](../../automation/review/agent-tasks/README.md)

The same admission check holds proposals and promoted self-generated cards when live PR evidence is unavailable or the owning repository already has three open self-generated PRs. Existing GitHub PRs are recognised by a canonical generated-card PR link, an estate branch tied to the card, or the `self-generated` label. Closed unmerged PRs are outside open WIP. The stable `development_proposal_id` links promoted work to its proposal for de-duplication. Owner work precedes available promoted cards at selection and clears pending suggestions at the next advisor checkpoint. In-flight work stays on the existing observation path. [Planner](../../src/lazy_usage_development.py) · [Runtime admission](../../src/lazy_usage_runtime.py)

## Read-only frontier replay

The 2026-11-29 writer reported 158 parsed frontier records and 85 inbox files in copies of the three registered lab queues. The writer reported that the replay used the static gate rules, wrote triage reports only inside the temporary copy, and preserved all canonical Markdown hashes. Their counts included 3 explicit protected gates, 15 protected handoffs and 9 Zotero capability skips among the copied active and blocked cards. The writer reported that the sandbox could not retrieve live PR evidence and that the planner held all 20 derived suggestions.

| Queue | Local revision | Inbox files | Ready as is | Needs scope | Owner class |
|---|---|---:|---:|---:|---:|
| Odysseus | `b87720ae` | 37 | 4 | 33 | 0 |
| Misumi | `4e259185` | 44 | 0 | 35 | 9 |
| Obsidian-PhD | `e5f3c282` | 4 | 0 | 2 | 2 |

The writer included one Misumi file with unreadable frontmatter in needs scope. The disposable fixture covers the duplicate and superseded cases.

## Verification and remaining acceptance

Lab execution `65be7f9b-22ae-4aeb-8078-fa39b09b4aac` was admitted as `codex-write` and bound to active lease `127af434-2739-4dd9-affe-0ed58de1f729` for this worktree. The authenticated resolver reported `gpt-6.2-sol` at high effort. The controller's durable per-launch model receipt follows worker completion. Deterministic verification runs Python and pytest without model inference. The existing preflight recommended the lab deterministic lane and refused an additional Codex dispatch while the original launch was in flight. Claude, Codex and GLM remaining quota were unknown. [Routing contract](../aoteru-model-host-routing-contract.md) · [Model currency policy](../subscription-model-currency-policy.md)

The fixture suite exercises all five inbox classes, proposal order, exact merged-revision checks, the PR cap, uncited and duplicate work, an external repository refusal, the state of suggestions at the advisor and in-flight boundaries, and the existing digest renderer. The writer reported that 26 owner-inbox test failures under the ambient group-writable umask reproduced on unmodified HEAD. With `umask 022`, the test-only selector workaround and disposable data, the writer reported 45 passing focused tests and passing AST, changed-path scope and whitespace checks. [Development tests](../../tests/test_lazy_usage_development.py) · [Test-runner workaround](2026-11-09-lazyusage-lab-persistence-acceptance.md)

The writer reported 788 passes and two failures in the broader deterministic run, with both failures reproducing on unmodified admission HEAD. The cases cover a budget-stop cancellation and a provider failure coinciding with an operator stop. The writer reported local TCP and Unix socket denials and a DNS failure on unmodified admission HEAD. The full-suite invocation and parallel replay encountered failures, and the worker window ended before the full invocation produced a summary. Full-suite acceptance remains open.

Independent cross-family V3 review remains owed. Preflight denied an additional Codex session while the write was in flight. A reviewer from the implementing family cannot satisfy V3 by itself. GLM-Flash failed the lab qualification check. Standard GLM passed read-only advisory preflight. Its review invocation and effective model still require the controller's qualified route. The estate CLI has no configured backend in the worker sandbox, and HTTP/SSH to the registered service are unavailable from it. Recheck after the worker result is recorded. Merge, acceptance and closure follow the repository's [decision authority rule](../../AGENTS.md). Shipment requires the normal PR, review, merge and applicable lab deployment evidence. [Routing contract](../aoteru-model-host-routing-contract.md) · [Owning card](../../automation/review/agent-tasks/ready/2026-11-26-avenue-to-develop-reservoir.agent-task.md)

## 2026-12-21 fix round

Admission HEAD `625f954f6a9cabf93b22b94044e3229b90cb6b8d` contains the original planner and triage delivery. Failing-first tests reproduced the three open findings. An unreadable child hid a third open PR, an idle activation parked without reaching the advisor, and the second blocker on a parent collided with the first proposal ID. [Owning acceptance decision](../../automation/review/agent-tasks/ready/2026-11-26-avenue-to-develop-reservoir.agent-task.md)

- Incomplete card inventory holds development admission for the affected repository before PR attribution. An unreadable card can conceal either its linked PR or its generated origin. [Admission](../../src/lazy_usage_development.py)
- The delivery routed idle proposals into the existing opted-in advisor checkpoint with disposition `proposed`. The owner repository's propose, review and ratify path controls canonical promotion. [Advisor](../../src/lazy_usage_advisor.py) · [Runtime](../../src/lazy_usage_runtime.py)
- The delivery added blocker citations to proposal IDs while preserving IDs for proposals without blockers and parents that move buckets. [Planner](../../src/lazy_usage_development.py)

The delivery writer reported that the dry run copied the Odysseus queue at admission HEAD and preserved all 136 canonical Markdown hashes. The writer classified four of 39 inbox cards as ready as is and 35 as needing scope, and reported seven held development proposals and one triage report in the disposable copy. [Development tests](../../tests/test_lazy_usage_development.py)

The terminal worker result for lab execution `88d4d3b2-252f-4962-a3a1-267fb9f21f33` attests `gpt-6.2-sol` on Codex at high reasoning effort. The deterministic checks use Python and pytest without model inference. Remaining Claude, Codex and GLM quota was unknown.

The delivery writer reported 267 passing focused development, advisor and runtime tests using the documented selector workaround. The writer recorded code and test patch SHA-256 `210e3d2d9e19938282ec3bac7e36fdc5677756e03b5be584c1852b1c476e7c7a`. [Test runner evidence](2026-11-09-lazyusage-lab-persistence-acceptance.md)

The delivery writer reported that the single-process full-suite run stalled in a Misumi test and later advanced. The writer combined its first 5,331 cases with three batches for the remaining files and reported 11,410 collected cases, with 11,302 passed, 34 failed, 3 errors, 66 skipped and 5 expected failures. The writer reported reproducing all 37 failures and errors on an unmodified copy of admission HEAD in the sandbox. The full-suite gate remained open.

Sol preflight was refused while the Codex writer was in flight. Standard GLM passed read-only preflight, then the routed review failed before launch because the sandbox's authoritative database was read-only. Independent exact-head verification and Opus acceptance remain due after finalization. [Routing contract](../aoteru-model-host-routing-contract.md)

## Follow-up to PR #437

The follow-up started at the unmerged delivery commit `77e1bda6bc31f0b72fb1a277ea04aba295211fc5`. Lab execution `e5af6d44-addb-4452-b783-ec918a700eb7` model is not attested in the sandbox; controller to record.

- Intake ends the activation at the existing paid-call boundary. Successful intake records the proposal IDs with the disposition in one transaction. A failed send, invalid answer, interrupted claim or failed save leaves proposals eligible for another attempt under the existing budgets.
- Checkpoint pre-emption passes over owner refs recorded in `wip_denials`. After intake an exhausted frontier completes with `authorised_work_exhausted`, and a provider usage window keeps its 900-second recheck.
- The planner preserves the ID of proposals without blockers. An exact ID is a hash of repository, parent key, proposal kind and blocker. It covers that one blocker and never a sibling. When the child's parent link has changed, it covers the same blocker under the new parent, provided the parent key it was made from is still a card or a parent link in the inventory. A bare legacy ID carries no blocker. It is read as the first blocker of its kind that its parent lists. If that blocker has cleared, the ID suppresses nothing. An ID that resolves to no known parent and blocker covers the first proposal for the parent the child now points to.

At this follow-up, `done/2026-10-02-ci-gate-hygiene.agent-task.md` had no YAML frontmatter, so the inventory reported `unreadable_card` and held every development proposal and self-generated card in Odysseus. Owner cards were unaffected. odysseus#439 (`a2b665c7`) has since added the frontmatter. [Archived card](../../automation/review/agent-tasks/done/2026-10-02-ci-gate-hygiene.agent-task.md)

The follow-up writer recorded 11 regression cases failing against the unmodified delivery commit, followed by 278 passing focused development, advisor and runtime tests and four passing disposable activation acceptance tests. The malformed-card test's fixture assertions also passed on the parent of the delivery, where the test failed because admission let the proposals through. The code and test patch SHA-256 was `02e33d2c61767468b1c30d1f73e14457dfe98c8ce2f3b7743aaf290ad793bb50`.

The follow-up writer ran all 11,421 collected cases in six disposable batches and reported 11,309 passed, 37 failed, 3 errors, 67 skipped and 5 expected failures. The writer also reported that all 40 failures and errors reproduced with the same statuses on the unmodified delivery commit in the sandbox; that comparison has not been independently checked. The overlapping single-process run was stopped after the batches covered the suite. The full-suite gate remains open.

The authoritative preflight withheld the Sol route while the writer's launch outcome was pending. Standard GLM passed read-only preflight, then the routed call timed out without a verdict. The routing-decision write also failed against the sandbox's read-only authority database. Sol verification and Opus acceptance remain due after worker finalization. The owning task remains ready pending its full-suite, review, merge and applicable deployment evidence.

## Third increment (2026-12-22)

Written by the `/lazyUsage` Claude write lane in lab execution `a55fefb7-866b-45a9-af21-413e6c32f490`. That execution reached its 30-minute limit after its last edit, so it returned no report, no test results and no model attestation; the lane's configured class is Sonnet. The controller saved its seven files unchanged and then made the two corrections marked below after the Sol and Opus reviews of odysseus#449. The lab suite result for the merged head is recorded on the owning card.

- An ID resolves to the one blocker it covered, as described above. Parents that survive only as another card's parent link now count as known (controller).
- Checkpoint pre-emption receives every ref that selection refused, protected waits included, without the earlier limit of 40.
- A failed or invalid send can be retried in the same activation with one advisor checkpoint, inside the paid-call and advisor-call caps. A crash after the provider answers on the last paid call stages no ordinary checkpoint, adopts no hint and renews no tranche.
- A cooling provider costs no paid call, and waiting for it costs no no-delivery turn (controller).
- An unreadable card holds generated work at dispatch while an eligible owner card still runs.
- The fix-round path now classifies with the card revision and body. This has no effect in production yet: the merge evaluator parks every approval-gated parent before that point.
