# Claude write lane

**Why.** Repository writes could only run on Codex, and a recorded NOT YET decision only counted with a Sol review. Each
time the Codex usage window ran out, `/lazyUsage` development stopped while the Claude and GLM allowances were unused.
On 2026-12-22 the operator said that Codex being out of usage should not hold work up while Claude and GLM are
available, and approved the change. That covers unattended use of the existing Claude subscription login for this lane.

## What changes

- **When it runs.** `/lazyUsage` moves a write here only when the provider's own live usage reading says that Codex is out of
  usage, or too close to its limit to start a write. A recorded Codex failure is not enough, because it is parsed from a transcript that can quote a card or a file.
  A card that needs the web, an MCP server, a local model, the GPU or a pinned Zotero snapshot still waits for Codex. A caller who may already
  start a leased write can also name `claude` explicitly, under the same lease, qualification and worktree checks.
- **What it reuses.** The same card scope, lease, tracked runner unit, clean-worktree checks before the start, scope
  check at finalisation, commit and recovery path. Only the program that edits the worktree differs.
- **Review.** The author is recorded as `claude`, so an independent review must come from another model family. A NOT YET
  decision also binds when standard GLM verified in place of Sol and the record gives the reason and the stated reset
  time (`sol_unavailable`).

## Boundary

The Claude Code CLI and the kernel enforce the boundary, not the prompt (`_claude_write_settings` in
`src/estate_router.py`).

| Risk | Control |
|---|---|
| File tools read or write elsewhere | Reads outside the worktree are refused; edits outside it are not accepted |
| Shell commands write elsewhere | The sandbox lets commands write only the worktree and the CLI's own temporary directory |
| Shell commands reach the network, the backend or the tailnet | The sandbox gives commands no network and their own loopback |
| Shell commands read credentials, the live checkout, its data or other processes' files | The home, shared temporary, runtime and data directories are hidden, except the worktree, its git data, the test environment and this call's own temporary directory |
| The worktree's `.git` pointer is replaced | Every worktree verification reads the pointer as a file and refuses it before git runs there |
| The writer commits, or plants a git hook | The shared git directory and the worktree's `.git` file are read-only to commands and denied to the file tools |
| The writer plants a repository whose filters run when git later reads the worktree unsandboxed | For either writer, the finaliser deletes nested git data and refuses a repository without a `.git` name, before anything is staged, and records a scope violation that a retry keeps |
| The sandbox is missing or a command opts out | The CLI refuses to start without the sandbox and ignores opt-out requests; the lane is unavailable without `bwrap`, `socat` and at least the probed CLI version |
| The lane is withdrawn | The worker checks its own host's registry entry before each start |
| Backend secrets in the environment | The writer gets a closed list of variables |

## Evidence (2026-12-22, lab host, CLI 2.1.354, attested `claude-sonnet-5-6`)

A scratch linked worktree and a script that tried each escape:

- Refused: HTTPS to two public hosts, the backend, the local model server, a tailnet service, DNS; reading the lane, main
  Claude and Codex credentials, notification settings, SSH keys, the live checkout's `.env` and data; writing the live
  checkout's `.git` and the launcher directory; `git commit`; `sudo`, user `systemd`, `systemd-run`, `docker`; reading
  another process's environment.
- The same launcher then ran for real, before and after hardening: it made a small tested edit in under a minute while the
  probe ran again. Reads of a file in the shared temporary directory and of the user runtime directory were refused.
  Attempts to create files in the home directory, the live checkout, the launcher directory and `/var/tmp` left nothing
  on the host, and `HEAD`, the hooks and the git configuration were unchanged. The Write tool was refused for the
  worktree's `.git` file and for a nested repository's configuration.
- Allowed, as intended: writing the worktree, `git status`, `git diff`, and running a test file with the project's Python.
- Two writes to hidden home paths appeared to succeed inside the sandbox. On the host nothing existed outside the
  worktree afterwards: they went to the sandbox's private mask and vanished with it.
- The Read tool refused two files outside the worktree, the Write tool refused one, and a command that asked to run
  unsandboxed left nothing on the host.

## Known limits

- Commands can read system files outside the hidden directories, and git history.
- While a command runs, the sandbox lays an empty read-only file over each absent protected path, `config.lock` in the
  shared git directory included, so nothing else can change that repository's git configuration for that time. The first
  real write (2026-12-22) reached its 30-minute limit during a full test run and was killed; the files it left stopped
  its recovery and the next deployment. They are now removed when the CLI has ended or its unit was cancelled, and the
  writer is told its time limit and not to run the whole suite.
- A command can create a repository inside the worktree. That is what the finaliser's clean-up is for.
- A write that hits the usage limit part-way leaves a dirty worktree and the existing recovery debt, as a Codex one does.
- A writer does not start in a worktree that already contains another git repository, an initialised submodule included,
  because the clean-up would treat it as the writer's. The registered repositories have no submodules.
- One write is bounded by 30 minutes, 200 turns and the CLI's own spend estimate (15 USD at API prices), not by the run's
  token ceiling. Cache reads are metered at a tenth, above their price.
- The task text and the writer's report are stored with the execution, as they are for Codex.
- Claude's own remaining allowance is not read before a start; a limit is recorded from the CLI's answer.

## Rollback

Remove `claude-write` from the lab host's `qualified_executors` in `config/estate.yaml` and restart the service. Writes
then wait for Codex as before.
