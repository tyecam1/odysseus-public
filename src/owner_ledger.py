"""The owner decision ledger: who decided what about which exact card scope, durably and revocably.

A task card with `approval_required: true` used to be lifted only by the owner hand-editing an `approval` block into
the card. That does not scale to a phone, and it cannot record an advisor model's delegated decision. The ledger holds
those decisions beside the run records instead. Dispatch uses approvals bound to the owner, repository, task id,
scope, full card revision and gate class. A later decision supersedes an earlier one, and any decision can be revoked.

Who may write here is the caller's business (the owner's authenticated reply, or an advisor under the standing
escalation-minimisation rule with its own guardrails): this module only stores, validates and reads. It never decides.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timedelta, timezone

TASK_CLASS = "owner_decision"
CHECKLIST_TICK_CLASS = "checklist_tick"
KINDS = ("approval", "decline", "defer", "escalate")        # escalate: an advisor found the owner is needed
ACTORS = ("owner", "advisor")
DEFAULT_DEFER_DAYS = 7
MAX_DEFER_DAYS = 30
MAX_ACTIVE = 400
MAX_NOTE_CHARS = 120                                        # the owner's own words on an approval; refused, never cut
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_TASK_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,120}\Z")
_REPO = re.compile(r"[a-z][a-z0-9-]{0,40}\Z")
_VIA = re.compile(r"[a-z][a-z0-9_.:-]{0,40}\Z")
_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,60}\Z")


class LedgerError(ValueError):
    pass


class ConfirmationConsumed(LedgerError):
    pass


def checklist_ticks(db, owner: str, message_id: str, changes: list | None = None, model: str | None = None) -> list:
    """Read or atomically record the ticks for a broker message.

    An owner-scoped message prefix identifies the whole transaction. Every
    writer must insert position zero, so even racing interpretations of the
    same reply cannot commit different sets of items.
    """
    from core.database import RoutingDecision
    from sqlalchemy.exc import IntegrityError
    from src import estate_router

    digest = hashlib.sha256(json.dumps([owner, message_id]).encode()).hexdigest()
    prefix = f"checklist-{digest}-"
    query = db.query(RoutingDecision).filter(
        RoutingDecision.task_class == CHECKLIST_TICK_CLASS,
        RoutingDecision.id.startswith(prefix),
    ).order_by(RoutingDecision.id)
    existing = query.all()
    if existing or not changes:
        return [_data(row) for row in existing]
    if (model is not None and not (isinstance(model, str) and _MODEL.fullmatch(model)
                                   and model.startswith("claude-"))):
        raise LedgerError("checklist parser model must be a concrete Claude model")
    host = estate_router.current_host_id() or "unknown"
    for index, change in enumerate(changes):
        db.add(RoutingDecision(
            id=f"{prefix}{index:02d}", task_class=CHECKLIST_TICK_CLASS, host_id=host,
            executor="claude" if model else "deterministic", concrete_model=model,
            status="complete", escalation_reason=json.dumps(change),
        ))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = query.all()
        if not existing:
            raise
        return [_data(row) for row in existing]
    return changes


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _clean(value, limit: int) -> str:
    """One bounded line of plain text: no control characters, no markup that could be read as an instruction."""
    text = re.sub(r"[\x00-\x1f\x7f`<>]", " ", str(value if value is not None else ""))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def _valid_note(note) -> bool:
    return isinstance(note, str) and bool(note) and _clean(note, MAX_NOTE_CHARS) == note


def _stamp(value):
    try:
        when = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def _data(row) -> dict | None:
    try:
        data = json.loads(row.escalation_reason or "{}")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def record(db, *, owner: str, kind: str, task_ref: str, task_id: str, scope_sha256: str, actor: str, via: str,
           rationale: str = "", model: str | None = None, package: str | None = None,
           reply_digest: str | None = None, defer_days: int | None = None, commit: bool = True,
           card_revision: str | None = None, owner_gate_class: str | None = None,
           confirmation_id: str | None = None, note: str | None = None) -> str:
    """Store one decision and supersede any earlier active decision for the same card. Returns the row id.

    `note` is the owner's own words narrowing an approval. It is only stored on an owner approval bound to a card
    revision, exactly as given."""
    from core.database import RoutingDecision
    from sqlalchemy.exc import IntegrityError
    from src import estate_router
    if not isinstance(owner, str) or not owner.strip():
        raise LedgerError("owner is required")
    if kind not in KINDS or actor not in ACTORS:
        raise LedgerError("unknown kind or actor")
    if not isinstance(task_id, str) or not _TASK_ID.match(task_id):
        raise LedgerError("task_id is malformed")
    if not isinstance(scope_sha256, str) or not _HEX64.match(scope_sha256):
        raise LedgerError("scope digest is malformed")
    if not isinstance(task_ref, str) or ":" not in task_ref or len(task_ref) > 240 or not _REPO.match(task_ref.split(":", 1)[0]):
        raise LedgerError("task_ref is malformed")
    repo = task_ref.split(":", 1)[0]
    binding = {}
    if card_revision is not None:
        if not isinstance(card_revision, str) or not _HEX64.fullmatch(card_revision):
            raise LedgerError("card revision is malformed")
        if owner_gate_class is not None and not isinstance(owner_gate_class, str):
            raise LedgerError("owner gate class is malformed")
        binding = {"card_revision": card_revision, "owner_gate_class": owner_gate_class}
    if not isinstance(via, str) or not _VIA.match(via):
        raise LedgerError("via is malformed")
    if actor == "advisor" and not (isinstance(model, str) and _MODEL.match(model)):
        raise LedgerError("an advisor decision must name its model")
    if note is not None:
        if kind != "approval" or actor != "owner" or not binding:
            raise LedgerError("a note requires an owner approval of a card revision")
        if not _valid_note(note):
            raise LedgerError("note is malformed or too long")
        binding["note"] = note
    row_id = str(uuid.uuid4())
    if confirmation_id is not None:
        if kind != "approval" or actor != "owner" or not commit or not isinstance(confirmation_id, str) or not confirmation_id:
            raise LedgerError("a confirmation requires a committed owner approval")
        # The decision row is the receipt. Its primary key fences a concurrent
        # replay, and the receipt survives supersession and revocation.
        digest = hashlib.sha256(json.dumps([owner, confirmation_id]).encode()).hexdigest()
        row_id = f"owner-confirmation-{digest}"
        if db.get(RoutingDecision, row_id) is not None:
            raise ConfirmationConsumed("this confirmation was already used")
    now = _now()
    expires = None
    if kind == "defer":
        days = DEFAULT_DEFER_DAYS if defer_days is None else int(defer_days)
        expires = (now + timedelta(days=max(1, min(days, MAX_DEFER_DAYS)))).isoformat()
    for row in db.query(RoutingDecision).filter_by(task_class=TASK_CLASS, status="active").all():
        data = _data(row)
        if data and data.get("owner") == owner and data.get("task_id") == task_id and _repo_of(data) == repo:
            row.status = "superseded"
    db.add(RoutingDecision(
        id=row_id, task_class=TASK_CLASS, host_id=estate_router.current_host_id(),
        executor="claude" if actor == "advisor" else "deterministic",
        status="active", concrete_model=_clean(model, 60) or None,
        escalation_reason=json.dumps({
            "owner": owner, "kind": kind, "actor": actor, "via": via, "task_ref": task_ref, "repo": repo, "task_id": task_id,
            "scope_sha256": scope_sha256, "rationale": _clean(rationale, 300), "package": _clean(package, 40) or None,
            "reply_digest": _clean(reply_digest, 64) or None, "created": now.isoformat(), "expires": expires, **binding})))
    if commit:
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if confirmation_id is not None and db.get(RoutingDecision, row_id) is not None:
                raise ConfirmationConsumed("this confirmation was already used") from None
            raise
    return row_id


def _repo_of(data: dict) -> str:
    return str(data.get("repo") or str(data.get("task_ref") or "").split(":", 1)[0])


def _rows(db, owner: str, statuses, cap: int = 20000, *, task_id: str | None = None) -> list:
    """This owner's decision rows newest first, read in pages so unrelated rows can never crowd out the owner's. The
    LIKE narrowing is escaped (an owner string containing % or _ matches only itself); the exact owner check follows."""
    from core.database import RoutingDecision
    query = db.query(RoutingDecision).filter(RoutingDecision.task_class == TASK_CLASS, RoutingDecision.status.in_(statuses))
    query = query.filter(RoutingDecision.escalation_reason.contains(json.dumps(owner), autoescape=True))
    if task_id is not None:
        key_value = json.dumps({"task_id": task_id})[1:-1]
        query = query.filter(RoutingDecision.escalation_reason.contains(key_value, autoescape=True))
    out, offset = [], 0
    while offset < cap:
        batch = query.order_by(RoutingDecision.created_at.desc(), RoutingDecision.id).offset(offset).limit(500).all()
        out.extend(batch)
        offset += len(batch)
        if len(batch) < 500:
            break
    return out


def active(db, owner: str, *, task_id: str | None = None) -> list:
    """This owner's live decisions, newest first, bounded: active, unexpired, and only the NEWEST per card. Two writers
    racing can both leave an active row; whichever is newest is the decision, so an approval and a decline never coexist.
    A snooze with a missing or unreadable expiry is not a hold."""
    out, seen = [], set()
    for row in _rows(db, owner, ("active", "revoked"), task_id=task_id):
        data = _data(row)
        if not data or data.get("owner") != owner or (task_id is not None and data.get("task_id") != task_id):
            continue
        key = (_repo_of(data), data.get("task_id"))
        if key in seen:
            continue                                   # an older row for the same card is superseded by the newer one
        seen.add(key)
        if row.status == "revoked":
            continue                                   # a revoked newest row is a tombstone: it must not uncover an older approval
        expires = _stamp(data.get("expires")) if data.get("expires") else None
        if data.get("kind") == "defer" and expires is None:
            continue
        if expires is not None and expires <= _now():
            continue
        out.append({"id": row.id, **data})
        if len(out) >= MAX_ACTIVE:
            break
    return out


def approved_scopes(db, owner: str) -> frozenset:
    """{(repo, task_id, scope_sha256)} for policy decisions and ledger reporting. Dispatch uses approved_cards."""
    return frozenset((_repo_of(d), d["task_id"], d["scope_sha256"]) for d in active(db, owner) if d.get("kind") == "approval")


def approved_cards(db, owner: str) -> frozenset:
    """Current approvals with an explicit card revision and gate class. Legacy rows remain in the audit ledger."""
    return frozenset(
        (_repo_of(d), d["task_id"], d["scope_sha256"], d["card_revision"], d["owner_gate_class"])
        for d in active(db, owner)
        if d.get("kind") == "approval" and _repo_of(d) != "policy"
        and isinstance(d.get("card_revision"), str) and _HEX64.fullmatch(d["card_revision"])
        and "owner_gate_class" in d and (d["owner_gate_class"] is None or isinstance(d["owner_gate_class"], str))
    )


def approved_note(db, owner, repo, task_id, scope_sha256, card_revision, owner_gate_class) -> str | None:
    """The note of the approval in force that matches all five binding fields, or None."""
    if card_revision is None:
        return None
    for d in active(db, owner, task_id=task_id):
        if (_repo_of(d) == repo and d.get("kind") == "approval" and d.get("actor") == "owner"
                and d.get("scope_sha256") == scope_sha256 and d.get("card_revision") == card_revision
                and "owner_gate_class" in d and d["owner_gate_class"] == owner_gate_class and _valid_note(d.get("note"))):
            return d["note"]
    return None


def retire_stale_approval(db, owner, repo, task_id, scope, revision, gate) -> bool:
    """Retire an observed mismatched approval. Return whether this scope owes fresh consent.

    The caller commits the tombstone with its own reconciliation. Only the
    newest decision can authorize work or reopen the scope.
    """
    from core.database import RoutingDecision

    for row in _rows(db, owner, ("active", "revoked"), task_id=task_id):
        data = _data(row)
        if not data or data.get("owner") != owner or data.get("task_id") != task_id or _repo_of(data) != repo:
            continue
        if data.get("kind") != "approval":
            return False
        same_scope = data.get("scope_sha256") == scope
        if row.status == "active":
            if (same_scope and revision is not None and data.get("card_revision") == revision and "owner_gate_class" in data
                    and data["owner_gate_class"] == gate):
                return False
            db.query(RoutingDecision).filter_by(id=row.id, status="active").update({
                "status": "revoked", "escalation_reason": json.dumps({**data, "retired": "the card changed"})})
        return same_scope
    return False


def owner_load(db, owner: str, *, open_gates: int, since: datetime) -> dict:
    """Count current card settlements in the digest window, excluding policy decisions and temporary holds."""
    counts = {"open": open_gates, "agent_or_advisor": 0, "owner": 0}
    for decision in active(db, owner):
        if _repo_of(decision) == "policy" or decision.get("kind") not in {"approval", "decline"}:
            continue
        created = _stamp(decision.get("created"))
        if created is None or created < since:
            continue
        actor = decision.get("actor")
        if actor == "owner":
            counts["owner"] += 1
        elif actor in ("agent", "advisor"):
            counts["agent_or_advisor"] += 1
    return counts


def held_scopes(db, owner: str) -> frozenset:
    """{(repo, task_id, scope_sha256)} the owner declined or snoozed: not asked again until it expires or the scope changes."""
    return frozenset((_repo_of(d), d["task_id"], d["scope_sha256"]) for d in active(db, owner) if d.get("kind") in ("decline", "defer"))


def revoke(db, decision_id: str, owner: str) -> bool:
    from core.database import RoutingDecision
    row = db.query(RoutingDecision).filter_by(id=decision_id, task_class=TASK_CLASS).first()
    data = _data(row) if row is not None else None
    if row is None or row.status != "active" or not data or data.get("owner") != owner:
        return False
    row.status = "revoked"
    db.commit()
    return True


def listing(db, owner: str, limit: int = 50) -> list:
    out = []
    for row in _rows(db, owner, ("active", "revoked", "superseded")):
        data = _data(row)
        if not data or data.get("owner") != owner:
            continue
        out.append({"id": row.id, "status": row.status,
                    **{k: data.get(k) for k in ("kind", "actor", "via", "task_ref", "rationale", "package", "created", "expires",
                                               "card_revision", "owner_gate_class")}})
        if len(out) >= max(1, min(limit, 200)):
            break
    return out


def escalated_scopes(db, owner: str) -> frozenset:
    """{(repo, task_id, scope_sha256)} an advisor judged to need the owner: they go to the phone, not to the advisor again."""
    return frozenset((_repo_of(d), d["task_id"], d["scope_sha256"]) for d in active(db, owner) if d.get("kind") == "escalate")


def revoked_scopes(db, owner: str) -> frozenset:
    """{(repo, task_id, scope_sha256)} whose NEWEST decision is a revoked approval: the owner took an approval back, so the
    card must not go to an advisor again (it returns to the owner)."""
    seen, out = set(), set()
    for row in _rows(db, owner, ("active", "revoked")):
        data = _data(row)
        if not data or data.get("owner") != owner:
            continue
        key = (_repo_of(data), data.get("task_id"))
        if key in seen:
            continue
        seen.add(key)
        if row.status == "revoked" and data.get("kind") == "approval":
            out.add((key[0], key[1], data.get("scope_sha256")))
    return frozenset(out)


def advisor_decisions_since(db, owner: str, since: datetime) -> int:
    """Every advisor decision this owner has had made since `since`, whatever became of it (revoked and superseded rows
    count too), so revoking or replacing a decision never gives its capacity back."""
    count = 0
    for row in _rows(db, owner, ("active", "revoked", "superseded")):
        data = _data(row)
        if data and data.get("owner") == owner and data.get("actor") == "advisor" and data.get("via") != "advisor-integrity-check":
            created = _stamp(data.get("created"))
            if created is not None and created >= since:
                count += 1
    return count


def barred_cards(db, owner: str) -> tuple:
    """(pairs, refs): the cards that must never go (back) to an advisor, from EVERY row in ANY status: anything an advisor
    escalated, and any approval that was revoked. Keyed by (repo, task_id) AND by task_ref, so editing a scope or a task id
    cannot reopen a card, and a later owner decision superseding the row does not either."""
    pairs, refs = set(), set()
    for row in _rows(db, owner, ("active", "revoked", "superseded")):
        data = _data(row)
        if not data or data.get("owner") != owner:
            continue
        if (data.get("kind") == "escalate" or (data.get("kind") == "approval" and row.status == "revoked")
                or (data.get("actor") == "owner" and data.get("kind") in ("decline", "defer"))):
            pairs.add((_repo_of(data), data.get("task_id")))
            refs.add(str(data.get("task_ref") or ""))
    return frozenset(pairs), frozenset(refs)


def advisor_approvals(db, owner: str) -> list:
    """The advisor approvals currently in force: [{task_ref, task_id, scope_sha256, reply_digest}]."""
    return [d for d in active(db, owner) if d.get("actor") == "advisor" and d.get("kind") == "approval"]
