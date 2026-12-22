"""Tests for scripts/agent's LogicalSession lifecycle handling.

Finding: failed or non-launched Claude sessions must not remain
`status="active"` forever. Covers both halves of the fix:
- `cmd_claude` writes the real terminal status at creation time instead of
  "active" then never updating it;
- `_reconcile_stale_sessions` sweeps any row that still ends up stuck
  "active" (e.g. a wrapper process that died mid-dispatch) once it is
  old enough that a real launch would have confirmed itself.
"""
import importlib.machinery
import importlib.util
import json
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "agent"
_LAUNCH_BOUND_SECONDS = 300


def load_module():
    loader = importlib.machinery.SourceFileLoader("agent_cli", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader("agent_cli", loader)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    loader.exec_module(module)
    return module


@pytest.fixture
def agent_cli():
    return load_module()


def test_reconcile_leaves_fresh_active_session_alone(agent_cli):
    from core.database import get_db_session, LogicalSession

    session_id = str(uuid.uuid4())
    with get_db_session() as db:
        db.add(LogicalSession(
            id=session_id, host_id="test-host", repo_id="test-repo",
            engine="claude", status="active",
        ))

    with get_db_session() as db:
        reconciled = agent_cli._reconcile_stale_sessions(db, LogicalSession)
        assert reconciled == 0
        row = db.query(LogicalSession).filter(LogicalSession.id == session_id).first()
        assert row.status == "active"


# --- Remote-session outcomes: held, refused, disconnected, no response ---
# Time bounds under test: a refusal resolves at the next read. Held,
# disconnected and silent confirmed sessions resolve at the first read after
# 30 minutes without a recorded write to the row.

_CONTACT_BOUND_SECONDS = 1800


def _add_session(age_seconds, *, claude_session_id="peer-session", last_result=None):
    from core.database import get_db_session, LogicalSession, utcnow_naive

    session_id = str(uuid.uuid4())
    stamp = utcnow_naive() - timedelta(seconds=age_seconds)
    with get_db_session() as db:
        db.add(LogicalSession(
            id=session_id, host_id="test-host", repo_id="test-repo", engine="claude",
            status="active", claude_session_id=claude_session_id,
            last_result=json.dumps(last_result) if last_result is not None else None,
            created_at=stamp, updated_at=stamp,
        ))
    return session_id


def _close_session(session_id):
    from core.database import get_db_session, LogicalSession

    with get_db_session() as db:
        db.query(LogicalSession).filter(LogicalSession.id == session_id).update({"status": "closed"})


def _reconcile_and_read(agent_cli, session_id):
    from core.database import get_db_session, LogicalSession

    with get_db_session() as db:
        agent_cli._reconcile_stale_sessions(db, LogicalSession)
    with get_db_session() as db:
        row = db.query(LogicalSession).filter(LogicalSession.id == session_id).first()
        return row.status, json.loads(row.last_result or "{}"), row.claude_session_id


@pytest.mark.parametrize("peer_state, age_seconds, outcome", [
    ("refused", 0, "refused"),
    ("held", _CONTACT_BOUND_SECONDS + 60, "held"),
    ("disconnected", _CONTACT_BOUND_SECONDS + 60, "disconnected"),
    (None, _CONTACT_BOUND_SECONDS + 60, "no_response"),
])
def test_remote_session_reaches_bounded_outcome(agent_cli, peer_state, age_seconds, outcome):
    recorded = {"handoff": "keep-me"}
    if peer_state:
        recorded["peer_state"] = peer_state
    session_id = _add_session(age_seconds, last_result=recorded)
    try:
        status, result, claude_session_id = _reconcile_and_read(agent_cli, session_id)

        assert status == "failed"
        assert result["outcome"] == outcome
        assert result["reconciled"] is True
        assert result["previous"]["handoff"] == "keep-me"
        assert claude_session_id == "peer-session"  # still identifiable for resume
    finally:
        _close_session(session_id)


@pytest.mark.parametrize("peer_state", ["held", "disconnected", None])
def test_remote_session_inside_its_bound_stays_active(agent_cli, peer_state):
    recorded = {"peer_state": peer_state} if peer_state else None
    session_id = _add_session(_CONTACT_BOUND_SECONDS - 60, last_result=recorded)
    try:
        assert _reconcile_and_read(agent_cli, session_id)[0] == "active"
    finally:
        _close_session(session_id)


def test_reconcile_marks_stale_unconfirmed_session_failed(agent_cli):
    from core.database import get_db_session, LogicalSession, utcnow_naive

    session_id = str(uuid.uuid4())
    with get_db_session() as db:
        row = LogicalSession(
            id=session_id, host_id="test-host", repo_id="test-repo",
            engine="claude", status="active",
        )
        db.add(row)

    with get_db_session() as db:
        # Backdate created_at past the staleness window, as if the wrapper
        # died shortly after creating the row and never confirmed launch.
        stale_row = db.query(LogicalSession).filter(LogicalSession.id == session_id).first()
        stale_row.created_at = utcnow_naive() - timedelta(seconds=_LAUNCH_BOUND_SECONDS + 60)

    with get_db_session() as db:
        reconciled = agent_cli._reconcile_stale_sessions(db, LogicalSession)
        assert reconciled == 1
        row = db.query(LogicalSession).filter(LogicalSession.id == session_id).first()
        assert row.status == "failed"
        assert "reconciled" in row.last_result


def test_reconcile_leaves_confirmed_launch_alone_even_if_old(agent_cli):
    """A session with a real claude_session_id is a confirmed launch, not
    an orphan — staleness alone must not reclassify it."""
    from core.database import get_db_session, LogicalSession, utcnow_naive

    session_id = str(uuid.uuid4())
    with get_db_session() as db:
        db.add(LogicalSession(
            id=session_id, host_id="test-host", repo_id="test-repo",
            engine="claude", status="active", claude_session_id="real-claude-session-abc",
        ))

    with get_db_session() as db:
        row = db.query(LogicalSession).filter(LogicalSession.id == session_id).first()
        row.created_at = utcnow_naive() - timedelta(seconds=_LAUNCH_BOUND_SECONDS + 60)

    with get_db_session() as db:
        reconciled = agent_cli._reconcile_stale_sessions(db, LogicalSession)
        assert reconciled == 0
        row = db.query(LogicalSession).filter(LogicalSession.id == session_id).first()
        assert row.status == "active"


# --- Session reachability is not execution state ---

def _add_execution(lifecycle_state):
    from core.database import get_db_session, EstateExecution

    execution_id = str(uuid.uuid4())
    with get_db_session() as db:
        db.add(EstateExecution(
            id=execution_id, objective="o", executor="codex-write", provider="codex",
            host_id="test-host", repo_id="test-repo", lifecycle_state=lifecycle_state,
        ))
    return execution_id


def _execution_snapshot(execution_id):
    from core.database import get_db_session, EstateExecution

    with get_db_session() as db:
        row = db.query(EstateExecution).filter(EstateExecution.id == execution_id).first()
        return [getattr(row, column.name) for column in EstateExecution.__table__.columns]


@pytest.mark.parametrize("lifecycle_state, peer_state, age_seconds", [
    ("running", "disconnected", 1860),  # lost session, work still running
    ("running", "refused", 0),
    ("succeeded", None, 0),             # reachable session, work finished
])
def test_session_outcome_never_changes_or_replaces_execution_state(lifecycle_state, peer_state, age_seconds):
    from core.database import get_db_session, EstateExecution
    from src.estate_router import active_logical_sessions

    execution_id = _add_execution(lifecycle_state)
    recorded = {"execution_id": execution_id}
    if peer_state:
        recorded["peer_state"] = peer_state
    session_id = _add_session(age_seconds, last_result=recorded)
    try:
        before = _execution_snapshot(execution_id)
        view = active_logical_sessions()
        assert _execution_snapshot(execution_id) == before

        active = {s["id"] for s in view["active_sessions"]}
        ended = {s["id"]: s for s in view["recent_outcomes"]}
        if peer_state:
            assert session_id not in active
            assert ended[session_id]["outcome"] == peer_state
            assert "lifecycle_state" not in ended[session_id]
        else:
            assert session_id in active  # a finished execution does not end the session
    finally:
        _close_session(session_id)
        with get_db_session() as db:
            db.query(EstateExecution).filter(EstateExecution.id == execution_id).delete()


# --- Recent outcomes: separate from active sessions, and bounded ---

def test_view_reports_ended_sessions_apart_from_active_ones():
    from src.estate_router import active_logical_sessions

    live = _add_session(0)
    silent = _add_session(1860)
    try:
        view = active_logical_sessions()
        active = [s["id"] for s in view["active_sessions"]]
        ended = {s["id"]: s for s in view["recent_outcomes"]}
        assert live in active and silent not in active
        assert live not in ended
        assert ended[silent]["status"] == "failed"
        assert ended[silent]["outcome"] == "no_response"
        assert "1800s" in ended[silent]["reason"]
    finally:
        _close_session(live)


def test_view_drops_outcomes_older_than_a_day():
    from core.database import get_db_session, LogicalSession, utcnow_naive
    from src.estate_router import active_logical_sessions

    session_id = _add_session(0)
    with get_db_session() as db:
        db.query(LogicalSession).filter(LogicalSession.id == session_id).update(
            {"status": "failed", "updated_at": utcnow_naive() - timedelta(hours=25)})

    assert session_id not in {s["id"] for s in active_logical_sessions()["recent_outcomes"]}


def test_agent_dispatch_records_refusal_and_where_shows_it(agent_cli, monkeypatch, capsys):
    import argparse

    monkeypatch.setattr(agent_cli, "_load_host_local", lambda: {})
    monkeypatch.setattr(agent_cli, "_resolve_target_host",
                        lambda *a: {"id": "test-host", "hostname": agent_cli.socket.gethostname()})
    monkeypatch.setattr(agent_cli, "_host_reachable", lambda *a: (True, ""))
    monkeypatch.setattr(agent_cli, "_resolve_repos", lambda *a: [])

    with pytest.raises(SystemExit):
        agent_cli.cmd_claude(argparse.Namespace(mode="lab", task="t", repo=None, pretty=False))
    session_id = json.loads(capsys.readouterr().out)["session_id"]

    agent_cli.cmd_claude(argparse.Namespace(mode="where", task=None, repo=None, pretty=False))
    view = json.loads(capsys.readouterr().out)
    assert session_id not in [s["id"] for s in view["active_sessions"]]
    assert [s["outcome"] for s in view["recent_outcomes"] if s["id"] == session_id] == ["refused"]


def test_sessions_route_returns_both_fields():
    import asyncio
    from types import SimpleNamespace

    from routes.estate_routing_routes import setup_estate_routing_routes

    router = setup_estate_routing_routes()
    endpoint = next(r.endpoint for r in router.routes if r.path.endswith("/sessions"))
    request = SimpleNamespace(state=SimpleNamespace(api_token=True, api_token_scopes=["estate:read"]))
    body = asyncio.run(endpoint(request))
    assert set(body) == {"active_sessions", "recent_outcomes"}
