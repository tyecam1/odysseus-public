"""Read-only Odysseus work takes GLM first (config/routing.yaml `lazy_usage_read_order`); nothing else moves."""
import pytest

from core.database import LazyUsageRun
from src import estate_router, estate_worker_client, lazy_usage_runtime as rt
from src.delegation_preflight import delegation_preflight
from tests.test_lazy_usage_runtime import LAB, activate, db, frontier, read_result  # noqa: F401  (fixtures)

KINDS = {"evidence": {}, "reconnaissance": {"approval_required": True, "write": True}}


def _lanes(monkeypatch, *, qualified=("codex", "codex-write", "glm", "glm-flash"), unhealthy=(), spent=(),
           unreachable=(), unready=()):
    """A lab host that qualifies `qualified`; health and the stated usage window are set per provider."""
    def route(task, **kwargs):
        provider = task["routing"].get("paid_provider")
        if provider in unreachable:
            return {"ok": False, "error_code": "provider_unavailable", "hosts_checked": []}
        return {"route": {"host": LAB, "executor": "none", "model_alias": "code-strong"},
                "hosts_checked": [{"host_id": LAB, "qualified_executors": list(qualified)}]}

    def health(host_id):
        if "transport" in unready:
            raise estate_worker_client.WorkerTransportError("worker_unreachable", "down")
        return {provider: {"available": provider not in unready} for provider in ("codex", "glm")}

    monkeypatch.setattr(estate_router, "resolve_route", route)
    monkeypatch.setattr(estate_worker_client, "worker_health", health)
    monkeypatch.setattr(estate_router, "provider_allows_dispatch", lambda provider, **kwargs: {
        "allowed": provider not in unhealthy, "state": "unreachable" if provider in unhealthy else "ok"})
    monkeypatch.setattr(rt, "_usage_block", lambda provider, write: {"why": "spent"} if provider in spent else None)


def _config(monkeypatch, value):
    load = estate_router._load_yaml
    monkeypatch.setattr(estate_router, "_load_yaml", lambda name: value if name == "routing" else load(name))


def _verdict(db, record, scope=("odysseus",)):
    run = db.get(LazyUsageRun, activate(db, scope))
    return rt._assess(rt.refresh_frontier(list(scope)), run, record)


def _todays_order(verdict):
    assert verdict["ok"] is True and verdict["provider"] == "codex"
    assert "paid_provider" not in verdict["task"]["routing"]


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("executor", [None, "", "policy-selected", "codex", "codex_subscription"])
def test_odysseus_read_only_work_takes_glm(db, frontier, monkeypatch, kind, executor):
    add, _ = frontier
    card = add(**KINDS[kind], **({} if executor is None else {"executor": executor}))
    _lanes(monkeypatch)
    verdict = _verdict(db, card)
    assert (verdict["kind"], verdict["ok"], verdict["provider"]) == (kind, True, "glm")
    assert verdict["write"] is False and verdict["task"]["routing"]["paid_provider"] == "glm"
    assert "mode" not in verdict["task"]["routing"]


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("lanes", [{"unhealthy": ("glm",)}, {"spent": ("glm",)}, {"unreachable": ("glm",)},
                                   {"qualified": ("codex", "codex-write")}, {"unready": ("glm",)},
                                   {"unready": ("transport",)}])
def test_codex_takes_the_card_when_glm_cannot(db, frontier, monkeypatch, kind, lanes):
    add, _ = frontier
    card = add(**KINDS[kind])
    _lanes(monkeypatch, **lanes)
    verdict = _verdict(db, card)
    assert (verdict["ok"], verdict["provider"]) == (True, "codex")
    assert verdict["task"]["routing"]["paid_provider"] == "codex"


@pytest.mark.parametrize("lanes, blocker", [
    ({"unhealthy": ("glm", "codex")}, "provider_unavailable"), ({"spent": ("glm", "codex")}, "provider_usage_window"),
    ({"qualified": ()}, "no_qualified_lane")])
def test_with_no_usable_provider_the_blocker_is_todays(db, frontier, monkeypatch, lanes, blocker):
    add, _ = frontier
    card = add()
    _lanes(monkeypatch, **lanes)
    with_order = _verdict(db, card)
    _config(monkeypatch, {})
    without = rt._assess(rt.refresh_frontier(["odysseus"]), db.query(LazyUsageRun).one(), card)
    assert with_order["ok"] is False and with_order["blocker"] == without["blocker"] == blocker


@pytest.mark.parametrize("entry", [
    None, "glm", ["glm"], {}, {"evidence": ["glm"]}, {"evidence": ["glm"], "repos": "odysseus"},
    {"evidence": "glm", "repos": ["odysseus"]}, {"evidence": [], "repos": ["odysseus"]},
    {"evidence": ["glm", "claude"], "repos": ["odysseus"]}, {"evidence": [["glm"]], "repos": ["odysseus"]},
    {"evidence": ["glm-flash", "codex"], "repos": ["odysseus"]}])
def test_an_absent_or_malformed_entry_keeps_todays_order(db, frontier, monkeypatch, entry):
    add, _ = frontier
    card = add()
    _lanes(monkeypatch)
    _config(monkeypatch, {} if entry is None else {"lazy_usage_read_order": entry})
    _todays_order(_verdict(db, card))


def test_an_unreadable_routing_file_keeps_todays_order(db, frontier, monkeypatch):
    add, _ = frontier
    card = add()
    _lanes(monkeypatch)

    load = estate_router._load_yaml

    def broken(name):
        if name == "routing":
            raise estate_router.RoutingConfigError("config/routing.yaml is malformed")
        return load(name)

    monkeypatch.setattr(estate_router, "_load_yaml", broken)
    _todays_order(_verdict(db, card))


OTHER_EXECUTORS = ["claude_subscription", "glm_flash", "unheard-of"]


@pytest.mark.parametrize("executor", OTHER_EXECUTORS)
def test_an_executor_that_is_not_the_default_binds_evidence(db, frontier, monkeypatch, executor):
    add, _ = frontier
    card = add(executor=executor)
    _lanes(monkeypatch)
    _todays_order(_verdict(db, card))


@pytest.mark.parametrize("executor", OTHER_EXECUTORS)
def test_no_executor_binds_a_reconnaissance(db, frontier, monkeypatch, executor):
    add, _ = frontier
    card = add(**KINDS["reconnaissance"], executor=executor)
    _lanes(monkeypatch)
    verdict = _verdict(db, card)
    assert (verdict["kind"], verdict["provider"], verdict["write"]) == ("reconnaissance", "glm", False)


@pytest.mark.parametrize("kind", KINDS)
def test_a_paid_provider_on_the_card_counts_as_named(db, frontier, monkeypatch, kind):
    add, _ = frontier
    card = add(**KINDS[kind], paid_provider="codex")
    _lanes(monkeypatch)
    _todays_order(_verdict(db, card))


@pytest.mark.parametrize("meta", [{}, {"execution_mode": "read-only", "task_type": "evidence",
                                       "allowed_paths": ["automation/review/x/**"]}])
def test_a_write_is_unchanged_even_if_the_config_lists_it(db, frontier, monkeypatch, meta):
    add, _ = frontier
    card = add(write=True, **meta)
    _lanes(monkeypatch)
    _config(monkeypatch, {"lazy_usage_read_order": {
        "implementation": ["glm"], "evidence": ["glm"], "repos": ["odysseus"]}})
    verdict = _verdict(db, card)
    assert verdict["write"] is True
    _todays_order(verdict)


def test_a_review_card_is_unchanged_even_if_the_config_lists_it(db, frontier, monkeypatch):
    add, _ = frontier
    card = add(task_type="review")
    _lanes(monkeypatch)
    _config(monkeypatch, {"lazy_usage_read_order": {"review": ["glm"], "evidence": ["glm"], "repos": ["odysseus"]}})
    verdict = _verdict(db, card)
    # Today's answer: the default route names no attested reviewer model.
    assert (verdict["kind"], verdict["ok"], verdict["blocker"]) == ("review", False, "reviewer_model_not_attested")


@pytest.mark.parametrize("repo, bucket", [("misumi", "codex"), ("obsidian-phd", "ready")])
@pytest.mark.parametrize("kind", KINDS)
def test_another_repository_is_unchanged(db, frontier, monkeypatch, kind, repo, bucket):
    add, _ = frontier
    card = add(repo=repo, **KINDS[kind])
    if bucket != "ready":                      # this repository's queue has no `ready` bucket
        root = rt.refresh_frontier([repo])["roots"][repo] / rt.portfolio.LAYOUT[repo][0]
        (root / bucket).mkdir(parents=True)
        (root / "ready/a.md").rename(root / bucket / "a.md")
        card.update(bucket=bucket, ref=f"{repo}:{bucket}/a.md")
    _lanes(monkeypatch)
    verdict = _verdict(db, card, (repo,))
    assert verdict["kind"] == kind
    _todays_order(verdict)


@pytest.mark.parametrize("need", rt.TOOL_REQUIREMENTS)
def test_glm_is_not_given_evidence_that_needs_a_tool_it_lacks(db, frontier, monkeypatch, need):
    add, _ = frontier
    card = add(**{need: True})
    _lanes(monkeypatch)
    monkeypatch.setattr(rt, "_capability_blocker", lambda *args: None)
    monkeypatch.setattr(rt.zotero_snapshot, "current_snapshot",
                        lambda: (_ for _ in ()).throw(rt.zotero_snapshot.SnapshotUnavailable("zotero_snapshot_missing")))
    assert rt._first_read_provider(card, {need: True}, "evidence",
                                   {"routing": {}, "requirements": {}}) == "codex"
    assert _verdict(db, card).get("provider") != "glm"


def test_a_write_like_card_body_passes_the_real_preflight_as_a_glm_read(db, frontier, monkeypatch):
    add, _ = frontier
    add(approval_required=True, body="Implement the bounded owning task in src/.\n")
    _lanes(monkeypatch)
    monkeypatch.setattr(rt, "delegation_preflight", delegation_preflight)
    calls = []
    monkeypatch.setattr(estate_router, "run_task", lambda task: (calls.append(task), read_result())[1])
    view = rt.advance(db, activate(db))
    assert [call["routing"]["paid_provider"] for call in calls] == ["glm"]
    assert view["checkpoint"].get("pause_reason") != "delegation preflight has no qualified route"


@pytest.mark.parametrize("kind", KINDS)
def test_a_glm_answer_is_advice_and_delivers_nothing(db, frontier, monkeypatch, kind):
    add, _ = frontier
    ref = add(**KINDS[kind], verification_route="V3_INDEPENDENT_MODEL_ADJUDICATION")["ref"]
    _lanes(monkeypatch)
    calls = []
    monkeypatch.setattr(estate_router, "run_task", lambda task: (calls.append(task), read_result(output="approve"))[1])
    view = rt.advance(db, activate(db))
    assert [call["routing"]["paid_provider"] for call in calls] == ["glm"]
    assert view["checkpoint"]["ledger"][ref]["outcome"] == (
        "awaiting_approval" if kind == "reconnaissance" else "advisory_complete")
    assert {debt["gate"] for debt in view["owed_reviews"]} == (
        {"owner_approval"} if kind == "reconnaissance" else {"owner_acceptance", "independent_review"})
