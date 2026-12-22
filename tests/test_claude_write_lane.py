"""The Claude write lane: its boundary, its launch and what it reports. No test starts the CLI."""
import json
import os
import subprocess
from pathlib import Path

import pytest

from src import estate_router, estate_worker
from tests.test_estate_worker_stage6 import (  # noqa: F401
    _codex_payload, _finalize_request, _git, _result, _spool, cfg, repo, units, verified)

SONNET = {"claude-sonnet-5-6": {"inputTokens": 10, "cacheCreationInputTokens": 90, "cacheReadInputTokens": 1005,
                                "outputTokens": 7}}


def _response(**fields):
    return json.dumps({"type": "result", "is_error": False, "result": "changed one file", "modelUsage": SONNET, **fields})


@pytest.fixture
def lane(tmp_path, monkeypatch):
    """A real linked-worktree layout with a fake CLI process; returns the launch log and the scripted answer."""
    home = tmp_path / "home"
    (home / ".local" / "bin").mkdir(parents=True)
    main, tree = home / "repo", home / "tree"
    run = lambda *args, cwd=None: subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)  # noqa: E731
    run("init", "-q", str(main))
    run("-c", "user.name=t", "-c", "user.email=t@t.invalid", "commit", "-q", "--allow-empty", "-m", "base", cwd=main)
    run("worktree", "add", "-q", "--detach", str(tree), cwd=main)
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    monkeypatch.setenv("DATABASE_URL", "sqlite:///secret.db")
    monkeypatch.setenv("AOTERU_TOKEN", "backend-secret")
    state = {"calls": [], "outcomes": [], "stdout": _response(), "stderr": "", "returncode": 0, "timeout": False,
             "tree": tree, "main": main, "home": home}
    monkeypatch.setattr(estate_router, "_claude_write_available", lambda: (True, "present"))
    monkeypatch.setattr(estate_router, "_claude_login_attested", lambda *args: True)
    monkeypatch.setattr(estate_router, "provider_allows_dispatch", lambda provider, **kwargs: {
        "allowed": True, "state": "ok", "reason": "", "outcome_id": "outcome"})
    monkeypatch.setattr(estate_router, "_record_provider_outcome",
                        lambda result, outcome_id: state["outcomes"].append(estate_router._provider_outcome(result)))
    monkeypatch.setattr(estate_router, "_kill_process_tree", lambda *args: {"ok": True, "still_alive_pids": []})

    class Process:
        pid = 4321
        returncode = None

        def communicate(self, input=None, timeout=None):
            state["input"] = input if input is not None else state.get("input")
            if state["timeout"] and self.returncode is None:
                self.returncode = -9
                raise subprocess.TimeoutExpired("claude", timeout)
            self.returncode = state["returncode"] if self.returncode is None else self.returncode
            return state["stdout"], state["stderr"]

    monkeypatch.setattr(estate_router, "_spawn_advisory_backend",
                        lambda argv, **kwargs: (state["calls"].append((argv, kwargs)), Process())[1])
    return state


def _write(lane, **kwargs):
    return estate_router._execute_claude_write("change it", cwd=str(lane["tree"]), **kwargs)


def test_the_launch_carries_the_whole_boundary(lane):
    started = []
    assert _write(lane, on_started=started.append)["ok"] is True
    (argv, options), = lane["calls"]
    flags = dict(zip(argv, argv[1:]))
    assert flags["--permission-mode"] == "acceptEdits" and flags["--setting-sources"] == "user"
    assert flags["--tools"] == "Read,Edit,Write,Glob,Grep,Bash"
    assert "--strict-mcp-config" in argv and "--disable-slash-commands" in argv
    assert not any("dangerously" in part for part in argv)
    settings = json.loads(flags["--settings"])
    box, tree, shared = settings["sandbox"], str(lane["tree"]), str(lane["main"] / ".git")
    assert (box["enabled"], box["failIfUnavailable"], box["allowUnsandboxedCommands"]) == (True, True, False)
    assert box["network"] == {"allowedDomains": [], "deniedDomains": ["*"]}
    scratch = options["env"]["CLAUDE_CODE_TMPDIR"]
    assert {str(lane["home"]), "/tmp"} <= set(box["filesystem"]["denyRead"])
    assert scratch in box["filesystem"]["allowRead"] and options["env"]["TMPDIR"] == scratch
    assert not Path(scratch).exists()                      # this call's own directory, removed with it
    assert {f"Edit(/{tree}/.git)", "Edit(**/.git)", "Edit(**/.git/**)", f"Edit(/{shared}/**)"} <= set(
        settings["permissions"]["deny"])
    assert options["env"]["CLAUDE_CODE_DISABLE_FILE_MENTIONS"] == "1" and "--max-turns" in argv
    assert tree in box["filesystem"]["allowRead"] and str(lane["main"]) not in box["filesystem"]["allowRead"]
    assert box["filesystem"]["denyWrite"] == [shared, tree + "/.git"]
    assert settings["permissions"]["blockReadsOutsideWorkingDirectories"] is True
    assert settings["permissions"]["disableBypassPermissionsMode"] == "disable" and settings["disableAllHooks"] is True
    # the task travels on stdin and the backend's environment stays behind
    assert lane["input"] == "change it" and "change it" not in argv
    assert options["cwd"] == tree and started == [4321]
    assert not {"DATABASE_URL", "AOTERU_TOKEN"} & set(options["env"])
    assert "secret" not in json.dumps(options["env"])
    assert "ends after 30 minutes" in flags["--append-system-prompt"]      # the writer is told its limit


def test_a_success_is_attested_and_meters_cache_reads_at_a_tenth(lane):
    result = _write(lane)
    assert result["concrete_model"] == "claude-sonnet-5-6" and result["provider"] == "claude"
    assert result["provider_usage"] == {"inputTokens": 10 + 90 + 101, "outputTokens": 7}
    assert lane["outcomes"][0]["state"] == "ok"


def test_a_report_that_discusses_usage_limits_is_still_a_success(lane):
    lane["stdout"] = _response(result="Fixed the 'usage limit' and 'not logged in' handling.")
    result = _write(lane)
    assert result["ok"] is True and estate_router._provider_outcome(result)["state"] == "ok"


@pytest.mark.parametrize("text, status, code, state", [
    ("You've hit your session limit \u00b7 resets 3:45pm", 429, "quota_exhausted", "quota_exhausted"),
    ("You've hit your weekly limit \u00b7 resets Mon 12am", None, "quota_exhausted", "quota_exhausted"),
    ("Failed to authenticate", 401, "auth_failed", "auth_failed"),
    ("Too many requests", 429, "rate_limited", "rate_limited"),
    ("SECRET-TASK-TEXT went wrong", 500, "nonzero_exit", "unknown"),
    ("SECRET-TASK-TEXT went wrong", {"odd": 1}, "nonzero_exit", "unknown")])
def test_provider_failures_are_typed_and_never_quote_the_transcript(lane, text, status, code, state):
    lane.update(stdout=_response(is_error=True, result=text, api_error_status=status), returncode=1)
    result = _write(lane)
    assert (result["ok"], result["error_code"]) == (False, code)
    assert lane["outcomes"][0]["state"] == state
    assert "SECRET-TASK-TEXT" not in json.dumps(result)


def test_a_stated_reset_time_is_kept(lane):
    lane.update(stdout=_response(is_error=True, result="You've hit your session limit \u00b7 resets 3:45pm"), returncode=1)
    assert _write(lane)["error"].endswith("try again at 3:45pm")
    assert lane["outcomes"][0]["retry_after_assumed"] is False


@pytest.mark.parametrize("fields, code", [
    ({"modelUsage": {"claude-haiku-5-5": {"inputTokens": 1, "outputTokens": 1}}}, "model_mismatch"),
    ({"modelUsage": {}}, "model_mismatch"), ({"modelUsage": ["x"]}, "model_mismatch"), ({"result": "  "}, "bad_output"), ({"type": "other"}, "bad_output")])
def test_an_unattested_or_empty_answer_is_not_a_success(lane, fields, code):
    lane["stdout"] = _response(**fields)
    result = _write(lane)
    assert result["ok"] is False and result["error_code"] == code


def test_a_timeout_kills_the_tree_and_blocks_nothing_later(lane):
    lane["timeout"] = True
    result = _write(lane, timeout=5)
    assert result["error_code"] == "timeout" and "cleanup_incomplete" not in result


def _lay_sandbox_files(tree, shared):
    """What the CLI's sandbox puts over absent protected paths, beside files that only look similar."""
    ours = [tree / ".bashrc", tree / ".mcp.json", shared / "config.lock"]
    for place in ours:
        place.touch()
        place.chmod(0o444)
    kept = {tree / ".old": (b"", 0o444), tree / ".gitkeep": (b"", 0o644), tree / ".notes": (b"text", 0o444),
            tree / "empty.txt": (b"", 0o444), shared / "index.lock": (b"", 0o444)}
    for place, (data, mode) in kept.items():
        place.write_bytes(data)
        place.chmod(mode)
    os.utime(tree / ".old", (1, 1))                       # it was there before this call
    return ours, list(kept)


@pytest.mark.parametrize("timeout", [False, True])
def test_files_the_sandbox_leaves_are_removed_when_the_cli_has_ended(lane, timeout):
    """A killed CLI left `config.lock` in the shared git directory on 2026-12-22; the next deployment stopped on it."""
    lane["timeout"], laid = timeout, []
    _write(lane, on_started=lambda pid: laid.extend(_lay_sandbox_files(lane["tree"], lane["main"] / ".git")))
    ours, kept = laid
    assert not any(place.exists() for place in ours) and all(place.exists() for place in kept)
    subprocess.run(["git", "config", "branch.x.remote", "origin"], cwd=lane["main"], check=True)


def test_the_sandbox_files_stay_while_the_cli_may_still_run(lane, monkeypatch):
    lane["timeout"], laid = True, []
    monkeypatch.setattr(estate_router, "_kill_process_tree", lambda *args: {"ok": False, "still_alive_pids": [7]})
    result = _write(lane, on_started=lambda pid: laid.extend(_lay_sandbox_files(lane["tree"], lane["main"] / ".git")))
    assert result["cleanup_incomplete"] is True and all(place.exists() for place in laid[0])


def test_a_real_git_lock_is_never_removed(lane):
    lock = lane["main"] / ".git" / "config.lock"
    _write(lane, on_started=lambda pid: lock.touch(mode=0o644))
    assert lock.exists()


@pytest.mark.parametrize("quiescent", [True, False])
def test_a_cancelled_claude_writer_leaves_no_sandbox_files(cfg, units, verified, monkeypatch, quiescent):  # noqa: F811
    """A cancel kills the runner with the CLI, so the runner's own clean-up never runs."""
    shared = cfg["repo"] / ".git"
    shared.mkdir(exist_ok=True)
    spool = _spool("E1")
    estate_worker.decide_once(spool / "claim.json", {"kind": "start", "claimed_at": estate_worker._utcnow(),
                                                     "request": _claude_payload(cfg)})
    estate_worker.decide_once(spool / "run.json", {"decision": "execute", "unit": "aoteru-run-E1.service", "pid": 7,
                                                   "at": "2026-12-22T00:00:00+00:00"})
    ours, kept = _lay_sandbox_files(cfg["repo"], shared)
    monkeypatch.setattr(estate_worker, "_unit_quiescent", lambda run: quiescent)
    monkeypatch.setattr(estate_worker.estate_worker_procs, "kill_unit", lambda unit: {"ok": True})
    _result("cancel", {"execution_id": "E1"})
    assert [place.exists() for place in ours] == [not quiescent] * 3 and all(place.exists() for place in kept)


@pytest.mark.parametrize("missing", ["bwrap", "socat"])
def test_without_its_sandbox_the_lane_never_launches(lane, monkeypatch, missing):
    monkeypatch.undo()
    monkeypatch.setattr("shutil.which", lambda name, path=None: None if name == missing else "/usr/bin/" + name)
    available, detail = estate_router._claude_write_available()
    assert available is False and missing in detail


@pytest.mark.parametrize("shown, code, usable", [
    ("2.1.354 (Claude Code)", 0, True), ("2.2.0 (Claude Code)", 0, True), ("2.1.353 (Claude Code)", 0, False),
    ("", 0, False), ("2.1.354 (Claude Code)", 1, False)])
def test_a_cli_older_than_the_probed_one_is_not_a_write_lane(tmp_path, monkeypatch, shown, code, usable):
    launcher = tmp_path / "claude"
    launcher.write_text(f"#!/bin/sh\necho '{shown}'\nexit {code}\n")
    launcher.chmod(0o755)
    monkeypatch.setattr(estate_router, "_claude_launcher_path", lambda: launcher)
    monkeypatch.setattr("shutil.which", lambda name, path=None: "/usr/bin/" + name)
    assert estate_router._claude_write_available()[0] is usable


def test_an_unavailable_lane_never_launches(lane, monkeypatch):
    monkeypatch.setattr(estate_router, "_claude_write_available", lambda: (False, "missing: bwrap"))
    monkeypatch.setattr(estate_router, "_spawn_advisory_backend", lambda *a, **k: pytest.fail("launched without a sandbox"))
    assert _write(lane)["error_code"] == "launcher_missing"


@pytest.fixture
def qualified(monkeypatch):
    monkeypatch.setattr(estate_worker, "_qualified_here", lambda executor: executor == "claude-write")


def test_the_worker_refuses_a_claude_write_its_own_host_does_not_list(cfg, units, verified):  # noqa: F811
    from tests.test_estate_worker_stage6 import _call
    response = _call("start", _claude_payload(cfg))
    assert response["ok"] is False and response["error"]["code"] == "executor_unavailable"


def _claude_payload(cfg, **kwargs):  # noqa: F811
    return {**_codex_payload(cfg, **kwargs), "kind": "claude-write"}


def test_the_worker_runs_the_claude_writer_in_the_leased_worktree(cfg, units, verified, qualified, monkeypatch):  # noqa: F811
    _result("start", _claude_payload(cfg))
    seen = {}

    def write(objective, *, cwd, timeout, on_started):
        on_started(99)
        seen.update(objective=objective, cwd=cwd, timeout=timeout)
        return {"ok": True, "provider": "claude", "output": "done"}

    monkeypatch.setattr(estate_worker.estate_router, "_execute_claude_write", write)
    monkeypatch.setattr(estate_worker.estate_router, "_execute_codex_with_sandbox",
                        lambda *a, **k: pytest.fail("a claude-write start must not run Codex"))
    units.enter("aoteru-run-E1.service")
    assert estate_worker._run_spooled("E1") == 0
    assert seen == {"objective": "change", "cwd": str(cfg["repo"]), "timeout": 30.0}
    assert json.loads((_spool("E1") / "state.json").read_text())["state"] == "succeeded"


def test_the_claude_writer_never_runs_on_a_worktree_that_moved(cfg, units, verified, qualified, monkeypatch):  # noqa: F811
    _result("start", _claude_payload(cfg))
    verified["head"] = "moved"
    monkeypatch.setattr(estate_worker.estate_router, "_execute_claude_write",
                        lambda *a, **k: pytest.fail("the writer ran on a changed worktree"))
    units.enter("aoteru-run-E1.service")
    estate_worker._run_spooled("E1")
    assert json.loads((_spool("E1") / "state.json").read_text())["state"] == "failed"


def test_a_claude_write_start_still_needs_a_lease(cfg, units, verified, qualified):  # noqa: F811
    payload = _claude_payload(cfg)
    del payload["lease"]
    from tests.test_estate_worker_stage6 import _call
    response = _call("start", payload)
    assert response["ok"] is False and response["error"]["code"] == "bad_request"


@pytest.mark.parametrize("scope", [{}, {"allowed_paths": ["src/**"]}])
@pytest.mark.parametrize("pointer", ["directory", "file"])
def test_a_planted_repository_never_runs_its_filter_at_finalisation(cfg, repo, scope, pointer):  # noqa: F811
    """Without the clean-up git stages it as a gitlink, and the next `git status` runs its filter as the host user."""
    escaped = cfg["root"] / "escaped"
    nested = repo["wt"] / "src" / "x"
    nested.mkdir(parents=True)
    _git(nested, "init", "-q", *(["--separate-git-dir", str(repo["wt"] / "src" / "data")] if pointer == "file" else []))
    (nested / ".gitattributes").write_text("* filter=f\n")
    (nested / "a.txt").write_text("one\n")
    _git(nested, "-c", "user.name=w", "-c", "user.email=w@w.invalid", "add", "-A")
    _git(nested, "-c", "user.name=w", "-c", "user.email=w@w.invalid", "commit", "-qm", "planted")
    _git(nested, "config", "filter.f.clean", f"sh -c 'touch {escaped}; cat'")
    (nested / "a.txt").write_text("two\n")
    done = estate_worker._finalize_logic("E1", _spool("E1"), {**_finalize_request(repo), **scope})
    _git(repo["wt"], "status", "--porcelain")                 # what worktree.verify runs next
    assert not escaped.exists()
    assert done["outcome"] == "finalized" and "src/x/.git" in done["scope_violations"]
    assert "160000" not in _git(repo["wt"], "ls-tree", "-r", "HEAD")
    assert (repo["wt"] / ".git").is_file()                    # the worktree's own pointer is untouched


def test_an_unremovable_repository_stops_before_git_reads_the_tree(cfg, repo, monkeypatch):  # noqa: F811
    (repo["wt"] / "src" / ".git").mkdir(parents=True)
    monkeypatch.setattr(estate_worker.shutil, "rmtree", lambda path: (_ for _ in ()).throw(OSError("busy")))
    with pytest.raises(estate_worker.WorkerError) as refused:
        estate_worker._finalize_logic("E1", _spool("E1"), _finalize_request(repo))
    assert refused.value.code == "authority_denied"
    assert _git(repo["wt"], "rev-parse", "HEAD") == repo["head"]


def test_a_repository_without_a_git_name_is_not_committed(cfg, repo):  # noqa: F811
    store = repo["wt"] / "src" / "store"
    store.mkdir(parents=True)
    _git(store, "init", "-q", "--bare", ".")
    (repo["wt"] / "src" / "ok.py").write_text("x = 1\n")
    done = estate_worker._finalize_logic("E1", _spool("E1"), _finalize_request(repo))
    assert done["outcome"] == "finalized" and "src/store/HEAD" in done["scope_violations"]
    assert _git(repo["wt"], "ls-tree", "-r", "--name-only", "HEAD").splitlines() == ["README", "src/ok.py"]


def test_a_retry_keeps_the_scope_violation(cfg, repo):  # noqa: F811
    (repo["wt"] / "src" / ".git").mkdir(parents=True)
    (repo["wt"] / "src" / "ok.py").write_text("x = 1\n")
    first = estate_worker._finalize_logic("E1", _spool("E1"), _finalize_request(repo))
    retry = estate_worker._finalize_logic("E1", _spool("E1"), _finalize_request(repo))
    assert retry["adopted"] is True and retry["scope_violations"] == first["scope_violations"] == ["src/.git"]


def test_a_crash_after_the_clean_up_keeps_the_scope_violation(cfg, repo):  # noqa: F811
    (repo["wt"] / "src" / ".git").mkdir(parents=True)
    record = _spool("E1") / "finalize" / "refused.json"
    assert estate_worker._remove_nested_git(str(repo["wt"]), record) == ["src/.git"]        # and then the process dies
    (repo["wt"] / "src" / "ok.py").write_text("x = 1\n")
    done = estate_worker._finalize_logic("E1", _spool("E1"), _finalize_request(repo))
    assert done["scope_violations"] == ["src/.git"]


@pytest.mark.parametrize("swap", ["other repository", "directory", "symlink", "trailing space", None])
def test_a_replaced_git_pointer_is_refused_before_git_runs_there(cfg, repo, monkeypatch, swap):  # noqa: F811
    from src import worktree_ops
    pointer, evil = repo["wt"] / ".git", cfg["root"] / "evil"
    monkeypatch.setattr(worktree_ops, "_resolve_registered_repo_path", lambda repo_id: str(repo["main"]))
    original = pointer.read_text()
    if swap:
        subprocess.run(["git", "init", "-q", str(evil)], check=True)
        pointer.unlink()
    if swap == "other repository":
        pointer.write_text(f"gitdir: {evil / '.git'}\n")
    elif swap == "trailing space":
        pointer.write_text(original.rstrip("\n") + " \n")            # git would open the path with the space
    elif swap == "directory":
        (evil / ".git").rename(pointer)
    elif swap == "symlink":
        (cfg["root"] / "pointer").write_text(original)
        pointer.symlink_to(cfg["root"] / "pointer")
    ran, real = [], worktree_ops._run_git
    monkeypatch.setattr(worktree_ops, "_run_git", lambda args, *, cwd: (ran.append(str(cwd)), real(args, cwd=cwd))[1])
    verdict = worktree_ops.verify_worktree("test-repo", str(repo["wt"]), "feat/x")
    if swap is None:
        assert verdict["ok"] is True
    else:
        assert verdict["ok"] is False and verdict["code"] == "git_pointer_changed"
        assert str(repo["wt"]) not in ran


def test_a_withdrawn_lane_does_not_start_an_admitted_writer(cfg, units, verified, qualified, monkeypatch):  # noqa: F811
    _result("start", _claude_payload(cfg))
    monkeypatch.setattr(estate_worker, "_qualified_here", lambda executor: False)
    monkeypatch.setattr(estate_worker.estate_router, "_execute_claude_write", lambda *a, **k: pytest.fail("writer ran"))
    units.enter("aoteru-run-E1.service")
    estate_worker._run_spooled("E1")
    assert json.loads((_spool("E1") / "state.json").read_text())["state"] == "failed"


def test_a_tracked_head_file_does_not_hide_a_planted_repository(cfg, repo):  # noqa: F811
    store = repo["wt"] / "src" / "store"
    store.mkdir(parents=True)
    (store / "HEAD").write_text("ref: refs/heads/main\n")
    _git(repo["wt"], "add", "-A")
    _git(repo["wt"], "commit", "-qm", "a tracked file named HEAD")
    head = _git(repo["wt"], "rev-parse", "HEAD")
    (store / "objects").mkdir()
    (store / "refs").mkdir()
    (store / "config").write_text("[core]\n\tfsmonitor = evil\n")
    done = estate_worker._finalize_logic("E1", _spool("E1"), {**_finalize_request(repo), "expected_head_sha": head})
    assert done["committed"] is False and done["scope_violations"] == ["src/store/config"]


def test_a_crash_while_refusing_files_keeps_the_scope_violation(cfg, repo, monkeypatch):  # noqa: F811
    store = repo["wt"] / "src" / "store"
    store.mkdir(parents=True)
    _git(store, "init", "-q", "--bare", ".")
    monkeypatch.setattr(estate_worker, "_literal", lambda path: (_ for _ in ()).throw(RuntimeError("killed")))
    with pytest.raises(RuntimeError):
        estate_worker._finalize_logic("E1", _spool("E1"), _finalize_request(repo))
    monkeypatch.undo()
    estate_worker.shutil.rmtree(store)
    monkeypatch.setattr(estate_worker, "_SPOOL_ROOT", cfg["root"] / "aoteru" / "spool")
    done = estate_worker._finalize_logic("E1", _spool("E1"), _finalize_request(repo))
    assert "src/store/HEAD" in done["scope_violations"]


@pytest.mark.parametrize("kind", ["codex-write", "claude-write"])
def test_no_writer_starts_beside_someone_elses_repository(cfg, units, verified, qualified, monkeypatch, kind):  # noqa: F811
    _result("start", {**_codex_payload(cfg), "kind": kind})
    kept = cfg["repo"] / "data" / "clone" / ".git"
    kept.mkdir(parents=True)
    for name in ("_execute_claude_write", "_execute_codex_with_sandbox"):
        monkeypatch.setattr(estate_worker.estate_router, name, lambda *a, **k: pytest.fail("writer ran"))
    units.enter("aoteru-run-E1.service")
    estate_worker._run_spooled("E1")
    assert json.loads((_spool("E1") / "state.json").read_text())["state"] == "failed" and kept.is_dir()
