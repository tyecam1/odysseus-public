# Aoteru/Odysseus operating handbook

Workstream K's "minimal operating handbook covering normal use, experiment
reservation, recovery and host re-entry"
(docs/aoteru-long-horizon-autonomous-convergence.agent-task.md). Points at
the real commands/scripts rather than re-explaining them — each links to
the file that's the actual authority, so this doc can't drift out of sync
with what the code does.

## Normal use

**From a repo checkout (lab or any host with one):**

```
scripts/agent status          # host + repo + service + capability + memory-source snapshot
scripts/agent where           # current repo's registry identity + lease
scripts/agent explain <alias> # "why this route?" — resolution, host eligibility, real production evidence
scripts/agent park <repo_id>  # acquire a write lease before mutating a registered repo
scripts/agent heartbeat <repo_id>   # renew a lease periodically during long work
scripts/agent release <repo_id>
scripts/agent claude auto "<task>"  # resolve + dispatch a Claude session
```

**From a laptop with no checkout at all:** see
`companion/laptop_client/README.md` — one file (`aoteru.py`), no install,
against a running backend over its REST API:

```
aoteru status                      # backend reachability and eligible hosts
aoteru preflight "<task>" --repo <repo_id>   # which lane the task belongs in
aoteru route ...                   # dry-run a route
aoteru park-status                 # estate-wide active leases
aoteru park <repo_id> [--branch <b>] [--host <host_id>]   # --host requires --branch
aoteru heartbeat <repo_id>         # --host <host_id> for another host's lease
aoteru release <repo_id>           # refused while an execution is unresolved
aoteru ask "<objective>" --repo <repo_id> --capability code-strong --allow-paid --implementation
```

A write (`--implementation`) needs an existing lease; it never takes one. It
runs on the routed host's worker and returns an `execution_id`. Follow it with:

```
aoteru execution <execution_id> --wait 60
aoteru finalize <execution_id>     # commit the result in the leased worktree
aoteru push <execution_id>         # retry the push of that exact commit
aoteru resolve-prepare ...         # a park that returned prepare_outcome_unresolved
aoteru recover ...                 # release the lease of an unresolved execution
```

**Programmatic job submission** (from any authenticated caller, including
the laptop client): `POST /api/estate/route` (dry-run),
`POST /api/estate/run` (execute), `GET /api/estate/run/{execution_id}`, and
`/api/estate/park/*` for leases — `routes/estate_routing_routes.py`.
Requires an API token scoped `estate:read` (route and observe) or
`estate:execute` (run and change leases), or an operator's own session cookie.

## Experiment reservation

Robotics/experiment work on the lab GPU takes priority over background
inference automatically — each host's worker runs
`experiment_priority_active()` (`src/estate_worker.py`), which checks that
host's `~/.aoteru/experiment_reservation.json` (host-local, never committed)
and live non-Ollama GPU memory via `nvidia-smi`. `config/models.yaml` tags `local-strong`/`reasoning-strong`/
`vision` as `gpu_priority: yield_to_experiment` — those three fail
truthfully while an experiment is reserved; `local-fast`/`code-fast` are
never yielded. To reserve: write
`{"active": true, "reason": "<why>"}` to
`~/.aoteru/experiment_reservation.json` on the host doing the experiment
before starting, and remove it when done.

## Recovery

**Cold reboot** (an authorised `sudo reboot` of the lab host):
`docs/aoteru-cold-reboot-checklist.md` is the exact one-human-action-plus-
one-command procedure. The command is
`scripts/cold_reboot_verify.py` — checks systemd, app liveness/readiness,
Ollama, ChromaDB, Tailscale stays private-only, and no stale ParkLease.

**A stuck/stale ParkLease:** `scripts/agent park <repo_id>` auto-reclaims
a lease whose holder crashed without releasing
(`core.database.park_lease_is_stale`) — you don't need to touch the
database by hand.

**Routing/paid-execution failures:** `src/estate_router.py`'s
`execute_local()` already retries transient transport failures (connection
refused/reset, timeout) once before failing; a deterministic upstream
rejection (bad request, model not found) never retries. `execute_codex()`
(the paid lane) never retries automatically — a paid prompt is never
repeated blindly. `scripts/agent explain <alias>` shows current
eligibility/evidence if a route looks wrong.

## Memory

Day-to-day capture/recall goes through `src/misumi_memory.py`
(`MisumiMemory.capture`/`glance`/`loops`) — see
`routes/misumi_routes.py` for the HTTP surface. To move lab-accumulated
memory into a future home-primary (or any other target root) without
duplicating anything already moved:

```
venv/bin/python scripts/memory_promote_replay.py --target <destination misumi memory root>
```

Safe to run repeatedly — see `src/memory_outbox.py`.

## Host re-entry (home)

Home (`desktop-in7o23d`) is an enabled worker for deterministic and local work
only, reached over SSH; `config/estate.yaml` is the authority. After it has
been offline or rebuilt, check it from the lab checkout:

```
scripts/agent explain local-fast   # per-host eligibility and the reason when a host is refused
aoteru status                      # the same eligibility from a laptop
```

`GET /api/estate/route/alias/local-fast?host=desktop-in7o23d` resolves the
alias on that host's own model inventory. A host is eligible only while its
worker answers a health check. On the host itself,
`venv/bin/python scripts/home_reentry_inventory.py` (on Windows,
`venv\Scripts\python.exe`) is a read-only inventory of hardware, Tailscale,
Ollama models, config roots and matching services.

Reachability alone never implies trust or promotion. Changing what a host may
do is a deliberate, reviewed edit: `worker.enabled` and
`worker.qualified_executors` in `config/estate.yaml`, and each alias's
`qualified_hosts` in `config/models.yaml`. `worker.enabled: false` withdraws
the host.

## Routing evidence / "is this alias actually any good?"

```
venv/bin/python scripts/routing_replay_evaluator.py            # table
venv/bin/python scripts/routing_replay_evaluator.py --json      # machine-readable
scripts/agent explain <alias>                                   # same evidence, scoped to one alias, plus host eligibility
```

`src/routing_evaluator.py` aggregates real `RoutingDecision` telemetry —
`evidence_sufficient: false` means fewer than `EVIDENCE_THRESHOLD` (20)
recorded decisions exist for that route; treat its rates as noise, not a
basis for a config change, until more real traffic accumulates.

## What's not here yet

Cross-repo work outside this repo (`misumi`, `obsidian-phd`,
`s2-e1-ros2-measurement-spine`) needs either a reachable clone or
operator-confirmed remotes — see
docs/aoteru-autonomous-programme-state.md workstream F. Glovebox Jetson
and interface-PC/mobile front-door work are prepared as deployable
artefacts but not live — see workstreams G and H in the same file.
Interface-PC install/update/rollback procedure (once it's reachable):
docs/aoteru-interface-pc-deployment.md.


## Global initialising prompt register

Cross-repository session initialisers are owned centrally by Odysseus:

- `config/initialising-prompts.yaml` — prompt/version registry and scope;
- `docs/initialising-prompt-register.md` — lifecycle and rating contract;
- `docs/initialising-prompts/**` — immutable prompt bodies;
- `evals/prompt-applications/**` — append-only application traces.

A repository may point to the register but must not fork it. At session start,
resolve the exact registered version selected for the task. At session close,
append one trace with commits/outcome/evidence and the five-dimension agent
rating. An explicit operator rating can be appended later as an amendment; do
not overwrite the original trace or fabricate operator feedback.
