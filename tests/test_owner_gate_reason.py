"""Only a card that names an owner reason reaches the owner; the rest start inside the advisor floor or wait for Opus."""
import pytest
import yaml

from scripts.agentic_context import OWNER_GATE_CLASSES
from src import estate_router, lazy_usage_runtime as rt, owner_inbox_runtime as glue, owner_ledger
from tests.test_lazy_usage_runtime import (  # noqa: F401  (fixtures)
    EstateExecution, ParkLease, activate, db, fail_dispatch, frontier, read_result, write_setup,
)

OWNER = "operator"
DOCS = ["docs/notes/**"]
NAMED = sorted((rt.WIP_PROTECTED_GATES | OWNER_GATE_CLASSES | {"mony"}) - {"none"})
CLASSLESS = [{}, {"owner_gate_class": "none"}, {"owner_gate_class": ""}]


@pytest.fixture(autouse=True)
def fresh_inbox_cache():
    glue._cache.update(at=0.0, value=None, owner=None)
    yield
    glue._cache.update(at=0.0, value=None, owner=None)


def gated(add, paths=DOCS, **meta):
    return add("g", write=True, approval_required=True, executor="codex", allowed_paths=list(paths), **meta)


def card_path():
    root = rt.refresh_frontier(["odysseus"])["roots"]["odysseus"]
    return root / rt.portfolio.LAYOUT["odysseus"][0] / "ready" / "g.md"


def read_card(record):
    return rt._contract(rt.refresh_frontier(["odysseus"]), record)


def rewrite(record, drop=(), **changes):
    meta, body = read_card(record)
    meta = {k: v for k, v in {**meta, **changes}.items() if k not in drop}
    card_path().write_text("---\n" + yaml.safe_dump(meta) + "---\nRun the bounded owning task.\n")


def reads(monkeypatch, during=lambda: None):
    """Record read-only dispatches."""
    sent = []

    def run_task(task):
        sent.append(task["objective"])
        during()
        return read_result()

    monkeypatch.setattr(estate_router, "_resolve_paid_provider", lambda *a, **k: {"provider": "codex"})
    monkeypatch.setattr(estate_router, "run_task", run_task)
    return sent


def no_dispatch(monkeypatch):
    monkeypatch.setattr(estate_router, "run_task", fail_dispatch)
    monkeypatch.setattr(estate_router, "execute_write_via_worker", fail_dispatch)


def again(db, run_id):
    """Another real pass: a run with nothing eligible parks itself, so wake it first."""
    if db.get(rt.LazyUsageRun, run_id).state == "paused":
        rt.resume_run(db, run_id, OWNER)
    view = rt.advance(db, run_id)
    assert view["checkpoint"]["phase"] != "selecting"
    return view


def gates(view):
    return [d["gate"] for d in view["owed_reviews"]]


def phone():
    glue._cache.update(at=0.0, value=None, owner=None)
    return [c["task_id"] for c in glue.gather(OWNER)]


def started(view, worker):
    return bool(view["checkpoint"].get("in_flight_execution_id")) and worker.verbs().count("start") == 1


def ledger_approve(db, record):
    meta, body = read_card(record)
    owner_ledger.record(db, owner=OWNER, kind="approval", task_ref=record["ref"], task_id=meta["task_id"],
                        scope_sha256=rt.approval_scope(meta), actor="owner", via="phone-reply",
                        card_revision=rt.card_revision(meta, body), owner_gate_class=meta.get("owner_gate_class"))


def block_approve(db, record):
    meta, body = read_card(record)
    rewrite(record, approval={
        "status": "approved", "approved_by": "claude-opus", "approved_at": "2026-12-23T10:00:00+00:00",
        "scope_sha256": rt.approval_scope(meta), "card_revision": rt.card_revision(meta, body),
        "owner_gate_class": meta.get("owner_gate_class")})


def seed(db, run_id, record, gate="owner_approval"):
    run = db.get(rt.LazyUsageRun, run_id)
    rt._set_review_debts(run, [{"task_ref": record["ref"], "task_id": "g", "gate": gate,
                                "opened_at": "2026-12-01T00:00:00"}])
    db.commit()


@pytest.mark.parametrize("meta,expected", [
    ({}, "none"), ({"approval_required": False, "owner_gate_class": "security"}, "none"),
    ({"approval_required": "true"}, "none"),
    *[({"approval_required": True, **extra}, "opus") for extra in CLASSLESS],
    *[({"approval_required": True, "owner_gate_class": name}, "owner") for name in [*NAMED, "None", " "]],
    *[({"approval_required": True, "owner_gate_class": value}, "invalid")
      for value in (None, 0, False, ["security"], {"class": "security"})],
])
def test_owner_gate(meta, expected):
    assert rt.owner_gate(meta) == expected


@pytest.mark.parametrize("name", NAMED)
def test_a_named_class_still_blocks_and_reaches_the_owner(db, frontier, monkeypatch, name):
    add, _ = frontier
    gated(add, owner_gate_class=name, risk_level="low")
    sent = reads(monkeypatch)
    monkeypatch.setattr(estate_router, "execute_write_via_worker", fail_dispatch)
    view = rt.advance(db, activate(db))
    assert len(sent) == 1 and sent[0].startswith("Read-only repository reconnaissance")
    assert gates(view) == ["owner_approval"]
    assert phone() == ["g"]
    assert not db.query(ParkLease).count()


@pytest.mark.parametrize("value", [None, 0, ["security"]])
def test_a_malformed_class_blocks_and_is_not_sent(db, frontier, monkeypatch, value):
    add, _ = frontier
    record = gated(add, owner_gate_class=value)
    no_dispatch(monkeypatch)
    view = rt.advance(db, activate(db))
    assert view["checkpoint"]["skipped"][record["ref"]] == "malformed_owner_gate_class"
    assert gates(view) == [] and phone() == []


@pytest.mark.parametrize("risk", [{}, {"risk_level": "low"}, {"risk_level": "high"}, {"risk_level": "critical"}])
@pytest.mark.parametrize("extra", CLASSLESS[:2], ids=["missing", "none"])
def test_a_classless_drafts_only_card_starts_whatever_its_risk_label(db, frontier, monkeypatch, extra, risk):
    add, _ = frontier
    record = gated(add, **extra, **risk)
    worker = write_setup(db, monkeypatch)
    view = rt.advance(db, activate(db))
    assert started(view, worker)
    assert view["checkpoint"]["task_kind"] == "implementation"
    assert gates(view) == [] and phone() == []
    meta, _ = read_card(record)
    assert glue.advisor_floor(meta) is (risk.get("risk_level") == "low")     # unchanged for its other callers


@pytest.mark.parametrize("paths", [["src/**"], ["config/models.yaml"], ["docs/notes/**", "src/a.py"]],
                         ids=["src", "config", "mixed"])
@pytest.mark.parametrize("extra", CLASSLESS, ids=["missing", "none", "empty"])
def test_a_classless_card_outside_the_floor_neither_starts_nor_is_sent(db, frontier, monkeypatch, extra, paths):
    add, _ = frontier
    record = gated(add, paths, risk_level="low", **extra)
    no_dispatch(monkeypatch)
    run_id = activate(db)
    for attempt in range(2):
        view = again(db, run_id) if attempt else rt.advance(db, run_id)
        assert view["checkpoint"]["skipped"][record["ref"]] == "awaiting_opus_decision"
        assert gates(view) == ["opus_decision"]
        assert phone() == []
    debt, = view["owed_reviews"]
    meta, body = read_card(record)
    assert debt["task_revision"] == rt.card_revision(meta, body)
    assert not db.query(EstateExecution).count() and not db.query(ParkLease).count()


def test_a_held_read_only_card_gets_no_reconnaissance(db, frontier, monkeypatch):
    add, _ = frontier
    record = add("g", approval_required=True)
    no_dispatch(monkeypatch)
    view = rt.advance(db, activate(db))
    assert view["checkpoint"]["skipped"][record["ref"]] == "awaiting_opus_decision"
    assert gates(view) == ["opus_decision"]


@pytest.mark.parametrize("paths,expected", [(["src/**"], ["opus_decision"]), (DOCS, [])], ids=["outside", "inside"])
def test_a_waiting_owner_question_for_a_classless_card_is_withdrawn(db, frontier, monkeypatch, paths, expected):
    add, _ = frontier
    record = gated(add, paths)
    run_id = activate(db)
    seed(db, run_id, record)
    assert phone() == ["g"]
    if expected:
        no_dispatch(monkeypatch)
        view = rt.advance(db, run_id)
        debt, = view["owed_reviews"]
        assert debt["opened_at"] == "2026-12-01T00:00:00"
    else:
        worker = write_setup(db, monkeypatch)
        view = rt.advance(db, run_id)
        assert started(view, worker)
    assert gates(view) == expected and phone() == []


@pytest.mark.parametrize("approve", [ledger_approve, block_approve], ids=["ledger", "block"])
@pytest.mark.parametrize("extra,debt", [({}, "owner_approval"), ({}, "opus_decision"),
                                        ({"owner_gate_class": "security"}, "owner_approval")])
def test_an_approval_that_exists_unlocks_its_card_and_clears_its_debt(db, frontier, monkeypatch, approve, extra, debt):
    add, _ = frontier
    record = gated(add, ["src/**"], **extra)
    approve(db, record)
    worker = write_setup(db, monkeypatch)
    run_id = activate(db)
    seed(db, run_id, record, debt)
    view = rt.advance(db, run_id)
    assert started(view, worker)
    assert gates(view) == []


def test_an_approval_block_settles_an_opus_decision(db, frontier, monkeypatch):
    add, _ = frontier
    record = gated(add, ["src/**"])
    worker = write_setup(db, monkeypatch)
    run_id = activate(db)
    held = rt.advance(db, run_id)
    assert gates(held) == ["opus_decision"] and "start" not in worker.verbs()
    block_approve(db, record)
    assert read_card(record)[0]["approval"]["owner_gate_class"] is None
    view = again(db, run_id)
    assert started(view, worker)
    assert gates(view) == []


def test_a_held_card_that_gains_a_class_goes_the_owner_way(db, frontier, monkeypatch):
    add, _ = frontier
    record = gated(add, ["src/**"])
    sent = reads(monkeypatch)
    monkeypatch.setattr(estate_router, "execute_write_via_worker", fail_dispatch)
    run_id = activate(db)
    assert gates(rt.advance(db, run_id)) == ["opus_decision"] and not sent
    rewrite(record, owner_gate_class="security")
    view = again(db, run_id)
    assert len(sent) == 1 and gates(view) == ["owner_approval"]
    assert phone() == ["g"]


@pytest.mark.parametrize("change", [{"owner_gate_class": "security"}, {"owner_gate_class": None},
                                    {"allowed_paths": ["src/**"]}], ids=["class", "malformed", "left-floor"])
def test_a_card_that_gains_a_gate_after_selection_is_not_dispatched(db, frontier, monkeypatch, change):
    add, _ = frontier
    record = gated(add)
    worker = write_setup(db, monkeypatch)

    def preflight(units):
        rewrite(record, **change)
        return {"ok": True}

    monkeypatch.setattr(rt, "delegation_preflight", preflight)
    view = rt.advance(db, activate(db))
    assert view["state"] == "paused"
    assert "approval withdrawn or card changed" in view["checkpoint"]["pause_reason"]
    assert "start" not in worker.verbs() and not db.query(EstateExecution).count()
    lease, = db.query(ParkLease).all()
    assert lease.status == "released"


def test_a_reconnaissance_in_flight_for_a_card_that_lost_its_class_asks_the_owner_nothing(db, frontier, monkeypatch):
    add, _ = frontier
    record = gated(add, ["src/**"], owner_gate_class="security")
    sent = reads(monkeypatch, during=lambda: rewrite(record, drop=("owner_gate_class",)))
    monkeypatch.setattr(estate_router, "execute_write_via_worker", fail_dispatch)
    view = rt.advance(db, activate(db))
    assert len(sent) == 1
    assert "owner_approval" not in gates(view) and phone() == []
