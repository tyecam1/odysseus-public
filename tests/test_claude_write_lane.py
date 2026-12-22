"""The Claude write lane: its boundary, its launch and what it reports. No test starts the CLI."""
import json
import subprocess
from pathlib import Path

import pytest

from src import estate_router, estate_worker
from tests.test_estate_worker_stage6 import _codex_payload, _result, _spool, cfg, units, verified  # noqa: F401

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
    assert str(lane["home"]) in box["filesystem"]["denyRead"]
    assert tree in box["filesystem"]["allowRead"] and str(lane["main"]) not in box["filesystem"]["allowRead"]
    assert box["filesystem"]["denyWrite"] == [shared, tree + "/.git"]
    assert settings["permissions"]["blockReadsOutsideWorkingDirectories"] is True
    assert settings["permissions"]["disableBypassPermissionsMode"] == "disable" and settings["disableAllHooks"] is True
    # the task travels on stdin and the backend's environment stays behind
    assert lane["input"] == "change it" and "change it" not in argv
    assert options["cwd"] == tree and started == [4321]
    assert not {"DATABASE_URL", "AOTERU_TOKEN"} & set(options["env"])
    assert "secret" not in json.dumps(options["env"])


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
    ("SECRET-TASK-TEXT went wrong", 500, "nonzero_exit", "unknown")])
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
    ({"modelUsage": {}}, "model_mismatch"), ({"result": "  "}, "bad_output"), ({"type": "other"}, "bad_output")])
def test_an_unattested_or_empty_answer_is_not_a_success(lane, fields, code):
    lane["stdout"] = _response(**fields)
    result = _write(lane)
    assert result["ok"] is False and result["error_code"] == code


def test_a_timeout_kills_the_tree_and_blocks_nothing_later(lane):
    lane["timeout"] = True
    result = _write(lane, timeout=5)
    assert result["error_code"] == "timeout" and "cleanup_incomplete" not in result


@pytest.mark.parametrize("missing", ["bwrap", "socat"])
def test_without_its_sandbox_the_lane_never_launches(lane, monkeypatch, missing):
    monkeypatch.undo()
    monkeypatch.setattr("shutil.which", lambda name, path=None: None if name == missing else "/usr/bin/" + name)
    available, detail = estate_router._claude_write_available()
    assert available is False and missing in detail
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setattr(estate_router, "provider_allows_dispatch", lambda *a, **k: {"allowed": True, "state": "ok"})
    monkeypatch.setattr(estate_router, "_spawn_advisory_backend", lambda *a, **k: pytest.fail("launched without a sandbox"))
    assert _write(lane)["error_code"] == "launcher_missing"


def _claude_payload(cfg, **kwargs):  # noqa: F811
    return {**_codex_payload(cfg, **kwargs), "kind": "claude-write"}


def test_the_worker_runs_the_claude_writer_in_the_leased_worktree(cfg, units, verified, monkeypatch):  # noqa: F811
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


def test_the_claude_writer_never_runs_on_a_worktree_that_moved(cfg, units, verified, monkeypatch):  # noqa: F811
    _result("start", _claude_payload(cfg))
    verified["head"] = "moved"
    monkeypatch.setattr(estate_worker.estate_router, "_execute_claude_write",
                        lambda *a, **k: pytest.fail("the writer ran on a changed worktree"))
    units.enter("aoteru-run-E1.service")
    estate_worker._run_spooled("E1")
    assert json.loads((_spool("E1") / "state.json").read_text())["state"] == "failed"


def test_a_claude_write_start_still_needs_a_lease(cfg, units, verified):  # noqa: F811
    payload = _claude_payload(cfg)
    del payload["lease"]
    from tests.test_estate_worker_stage6 import _call
    response = _call("start", payload)
    assert response["ok"] is False and response["error"]["code"] == "bad_request"
