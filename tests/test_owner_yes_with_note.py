"""A yes with a note: read by code, stored on the owner approval, carried to the worker and to the review debt.

Every phone reply goes through `cycle`, which reloads its state from disk each time. Transport, author, parser and the
write worker are fakes; the ledger, the cards and the runtime are real."""
import json

import pytest

from src import owner_inbox as ib, owner_inbox_runtime as glue, owner_ledger as ledger, lazy_usage_runtime as rt
from src import estate_write_lane as lane
from tests.test_lazy_usage_runtime import activate, db, frontier, read_result, write_setup  # noqa: F401  (fixtures)
from tests.test_owner_inbox import Rig, T0, cand, fields, home  # noqa: F401  (home fixture)

OWNER = "operator"
FIRST = "approve P36, but please keep the earlier draft"
SECOND = "yes but check the extra context i sent"


def cards(count, **over):
    return [cand(task_ref=f"obsidian-phd:ready/c{n}.md", task_id=f"t{n}", scope=f"{n}" * 64,
                 title=f"Thing {chr(97 + n)}", card_line=f"Thing {chr(97 + n)}, medium risk", **over) for n in range(count)]


class Phone(Rig):
    """A rig whose open cards are already on the phone, labelled P36 onwards."""

    def __init__(self, home, count=2, **over):
        super().__init__(home)
        state = json.loads(self.state.read_text())
        self.state.write_text(json.dumps({**state, "labels": {"P": 35}}))
        self.candidates = cards(count, **over)
        self.run(T0)
        self.run(T0 + 2 * 60)
        self.phone.sent.clear()
        self.minute = 5

    def reply(self, text):
        self.phone.say(text, T0 + self.minute * 60)
        self.run(T0 + self.minute * 60 + 30)
        self.minute += 2
        return self.phone.sent[-1]["body"] if self.phone.sent else None

    def item(self, label):
        found, = [i for i in self.saved()["items"].values() if i.get("label") == label]
        return found


def approval(rig, label, note=None):
    return {"op": "approve", "item": rig.item(label)["id"], "confirmed": True, **({"note": note} if note else {})}


def assert_nothing_approved(rig):
    assert rig.applied == [] and rig.saved()["echo"] is None
    assert [i["state"] for i in rig.saved()["items"].values()] == ["open"] * len(rig.candidates)


# ---- the two messages

def test_the_first_message_approves_the_named_card_with_its_note(home):
    rig = Phone(home)
    rig.reply(FIRST)
    assert rig.applied == [approval(rig, "P36", "but please keep the earlier draft")]
    assert rig.parsed == []                                                 # code read it, no model
    assert rig.item("P37")["state"] == "open"


def test_the_second_message_with_two_open_cards_asks_for_the_label_and_keeps_no_note(home):
    rig = Phone(home)
    answer = rig.reply(SECOND)
    assert "more than one request is open (P36, P37)" in answer and "with the label" in answer
    assert_nothing_approved(rig)
    rig.reply("approve P36")
    assert rig.applied == [approval(rig, "P36")] and rig.parsed == []        # the earlier words are gone


@pytest.mark.parametrize("text", [SECOND, "Yes, but check the extra context i sent"])
def test_the_second_message_with_one_open_card_is_echoed_and_needs_the_second_yes(home, text):
    rig = Phone(home, count=1)                                               # unprotected: it is still restated
    answer = rig.reply(text)
    assert answer.startswith("Understood: approve thing [P36]")
    assert 'With your note: "but check the extra context i sent".' in answer
    assert rig.applied == []
    echo = rig.saved()["echo"]
    assert echo["note"] == "but check the extra context i sent" and echo["armed_at"] is not None
    rig.reply("yes")
    assert rig.applied == [approval(rig, "P36", "but check the extra context i sent")] and rig.parsed == []


# ---- limits approve nothing

LIMITS = ["if the tests pass", "unless it grows", "until i say", "once the draft is in", "when you can", "first read it",
          "before lunch", "after lunch", "wait", "hold that", "not yet", "not now", "provided it is small",
          "as long as it is small", "subject to review", "later", "yet", "tomorrow", "tonight", "next week", "next month",
          "monday", "tuesday", "Wednesday", "thursday", "on Friday", "saturday", "sunday", "defer it", "postpone it",
          "snooze it", "pause it", "stop there", "cancel the rest", "don't start", "don\u2019t start", "do not start",
          "never mind", "no", "nope", "not this one", "actually leave it"]


@pytest.mark.parametrize("limit", LIMITS)
def test_every_limiting_word_approves_nothing(home, limit):
    rig = Phone(home)
    assert rig.reply(f"approve P36, but {limit}") == ib.NOT_STARTED
    assert rig.parsed == []
    assert_nothing_approved(rig)


@pytest.mark.parametrize("text", ["approve P36, later", "approve P36, no", "approve P36, but don't start",
                                  "approve P36 - nope", "yes P36. not this week", "approve P36, please no",
                                  "approve P36, and if it is quick check the draft"])
def test_a_retracted_or_postponed_yes_approves_nothing(home, text):
    rig = Phone(home)
    assert rig.reply(text) == ib.NOT_STARTED
    assert rig.parsed == []
    assert_nothing_approved(rig)


def test_a_limit_after_an_unlabelled_yes_approves_nothing_and_arms_nothing(home):
    rig = Phone(home, count=1)
    assert rig.reply("yes but not until friday") == ib.NOT_STARTED
    assert_nothing_approved(rig)
    rig.reply("yes")                                                         # no echo was armed: this goes to the model
    assert rig.applied == [] and rig.parsed == ["yes"]


def test_limiting_words_match_whole_words_only(home):
    rig = Phone(home)
    note = "but keep the notification waiting room and the stopgap holder"
    rig.reply(f"approve P36, {note}")
    assert rig.applied == [approval(rig, "P36", note)]


# ---- length and what can be shown

@pytest.mark.parametrize("note", ["thanks but no", "I'd rather not", "decline", "nah", "oh actually no", "what is it?",
                                  "I can\u2019t agree", "that would be a mistake", "but why now?"])
def test_words_that_may_mean_no_are_shown_back_and_approve_nothing(home, note):
    rig = Phone(home)
    answer = rig.reply(f"approve P36, {note}")
    assert note in answer and "yes" in answer.lower()
    assert rig.applied == [] and rig.saved()["echo"]["note"] == note
    assert [i["state"] for i in rig.saved()["items"].values()] == ["open", "open"]
    rig.reply("no P36")
    assert [d["op"] for d in rig.applied] == ["decline"]


def test_a_harmless_note_with_a_no_in_it_needs_one_more_yes(home):
    rig = Phone(home)
    rig.reply("approve P36, but keep the draft, no tests")
    assert rig.applied == []
    rig.reply("yes")
    assert rig.applied == [approval(rig, "P36", "but keep the draft, no tests")]


def test_a_reply_of_450_characters_that_ends_in_a_limit_is_refused_as_cut(home):
    rig = Phone(home)
    head, tail = "approve P36, but ", " wait until friday"
    text = head + ("keep it " * 60)[:450 - len(head) - len(tail)] + tail
    assert len(text) == 450
    assert "got cut" in rig.reply(text)
    assert rig.parsed == []
    assert_nothing_approved(rig)


def test_a_cut_reply_is_refused_even_when_the_kept_part_would_read_as_a_note(home):
    rig = Phone(home, count=1)
    assert "got cut" in rig.reply("yes but " + "word " * 100)
    assert_nothing_approved(rig)


def test_a_note_of_120_characters_is_kept_and_121_is_refused_never_shortened(home):
    note = ("keep it " * 20)[:119] + "x"
    assert len(note) == 120
    rig = Phone(home)
    assert "more than 120 characters" in rig.reply(f"approve P36, {note}y")
    assert_nothing_approved(rig)
    rig.reply(f"approve P36, {note}")
    assert rig.applied == [approval(rig, "P36", note)]


@pytest.mark.parametrize("note", ["put it in docs/notes/a.md", "put it in src\\notes", "see notes.md", "read https://e.com/x",
                                  "use `the old one`", "keep commit 3f9a1c07b2d4", "keep the cross-device-delegation part",
                                  "keep one\u200btwo"])
@pytest.mark.parametrize("count,head", [(2, "approve P36, but "), (1, "yes but ")])
def test_a_note_that_cannot_be_shown_whole_approves_nothing(home, note, count, head):
    rig = Phone(home, count=count)
    assert "cannot show back whole" in rig.reply(head + note)
    assert_nothing_approved(rig)


@pytest.mark.parametrize("text", ["approve P36 and P37, but keep the draft", "approve P36, but no P37", "approve P36, 37",
                                  "approve P36-37", "approve P36, and 2 too", "approve P36, but"])
def test_more_labels_or_numbers_are_not_a_note(home, text):
    rig = Phone(home)
    rig.reply(text)
    assert rig.parsed == []
    assert_nothing_approved(rig)


def test_the_note_is_the_owners_own_text_and_the_label_may_be_typed_with_a_zero(home):
    rig = Phone(home)
    rig.candidates = [cand()]                                                # an Odysseus card, O1
    rig.run(T0 + 3 * 60)
    rig.run(T0 + 5 * 60)
    rig.minute = 7
    rig.reply("approve 01, but keep 05 copies")
    assert rig.applied == [approval(rig, "O1", "but keep 05 copies")]


@pytest.mark.parametrize("text", ["approve P36", "approve P36, please", "approve P36 please", "approve P36, thanks."])
def test_a_plain_approval_is_as_before(home, text):
    rig = Phone(home)
    assert rig.reply(text) == "Approved."
    assert rig.applied == [approval(rig, "P36")] and rig.parsed == []


def test_a_list_of_decisions_stays_a_list(home):
    rig = Phone(home)
    rig.reply("approve P36, no P37")
    assert [d["op"] for d in rig.applied] == ["approve", "decline"] and all("note" not in d for d in rig.applied)


# ---- protected cards

def protected(home):
    return Phone(home, context={"risk": "medium", "owner_gate_class": "security"})


def test_a_protected_card_shows_the_note_whole_and_needs_the_second_yes(home):
    rig = protected(home)
    note = ("keep it " * 20)[:119] + "x"
    answer = rig.reply(f"approve P36, {note}")
    assert f'With your note: "{note}".' in answer and answer.endswith("Reply yes to confirm.")
    assert rig.applied == [] and rig.saved()["echo"]["note"] == note and rig.saved()["echo"]["armed_at"]
    rig.reply("yes")                                                         # the note survived the reload
    assert rig.applied == [approval(rig, "P36", note)]


def test_a_protected_card_without_the_second_yes_is_not_approved(home):
    rig = protected(home)
    rig.reply(FIRST)
    rig.verdicts = [{"verdict": "unclear"}]
    rig.reply("hmm what was that")
    rig.reply("yes")
    assert rig.applied == []


def test_an_echo_that_did_not_arrive_is_not_armed(home):
    rig = protected(home)
    rig.phone.fail_sends = 1
    rig.reply(FIRST)
    assert rig.saved()["echo"] is None
    rig.reply("yes")
    assert rig.applied == []


@pytest.mark.parametrize("note", ["", 5, "x" * 121])
def test_a_stored_note_that_is_not_one_drops_the_whole_confirmation(home, note):
    rig = protected(home)
    rig.reply(FIRST)
    state = rig.saved()
    state["echo"]["note"] = note
    rig.state.write_text(json.dumps(state))
    rig.reply("yes")
    assert rig.applied == []


# ---- the model path

def test_the_model_path_never_creates_a_note(home):
    rig = Phone(home, count=1)
    rig.verdicts = [{"target": "p36", "verdict": "yes", "note": "keep the earlier draft"}]
    answer = rig.reply("go ahead with that one but keep the earlier draft")
    assert answer.startswith("Understood:") and "note" not in answer and "note" not in rig.saved()["echo"]
    rig.reply("yes")
    assert rig.applied == [approval(rig, "P36")] and len(rig.parsed) == 1


# ---- the ledger

BINDING = {"card_revision": "c" * 64, "owner_gate_class": None}


def put(db, **over):  # noqa: F811
    values = {"owner": OWNER, "kind": "approval", "task_ref": "odysseus:ready/t.md", "task_id": "t",
              "scope_sha256": "a" * 64, "actor": "owner", "via": "phone-reply", **BINDING, **over}
    return ledger.record(db, **values)


def read(db, **over):  # noqa: F811
    key = {"owner": OWNER, "repo": "odysseus", "task_id": "t", "scope_sha256": "a" * 64, **BINDING, **over}
    return ledger.approved_note(db, key["owner"], key["repo"], key["task_id"], key["scope_sha256"],
                                key["card_revision"], key["owner_gate_class"])


def test_the_note_is_read_back_only_for_all_five_binding_fields_of_an_active_approval(db):  # noqa: F811
    row = put(db, note="keep the earlier draft")
    assert read(db) == "keep the earlier draft"
    for change in ({"owner": "someone"}, {"repo": "misumi"}, {"task_id": "u"}, {"scope_sha256": "b" * 64},
                   {"card_revision": "d" * 64}, {"card_revision": None}, {"owner_gate_class": "security"}):
        assert read(db, **change) is None
    assert ledger.revoke(db, row, OWNER) and read(db) is None
    put(db, note="keep the earlier draft")
    put(db)                                                                  # a newer approval without a note replaces it
    assert read(db) is None


@pytest.mark.parametrize("over", [
    {"kind": "decline"}, {"kind": "defer"}, {"kind": "escalate"}, {"actor": "advisor", "model": "claude-opus-9"},
    {"card_revision": None}, {"note": ""}, {"note": "x" * 121}, {"note": "two\nlines"}, {"note": "`x`"},
    {"note": " padded "}, {"note": 5},
])
def test_the_ledger_refuses_a_note_it_cannot_store_as_given(db, over):  # noqa: F811
    with pytest.raises(ledger.LedgerError):
        put(db, **{"note": "keep the earlier draft", **over})
    assert ledger.listing(db, OWNER) == []


# ---- from the phone to the worker and the review debt

NOTE = "but also edit every file under the source tree"                     # asks for more than the card allows


def approve_by_phone(db, frontier, monkeypatch, tmp_path, **meta):  # noqa: F811
    add, records = frontier
    ref = add("g", write=True, approval_required=True, owner_gate_class="security", **meta)["ref"]
    worker = write_setup(db, monkeypatch)
    run_id = activate(db)
    rt._set_review_debts(db.get(rt.LazyUsageRun, run_id), [{"task_id": "g", "task_ref": ref, "gate": "owner_approval"}])
    db.commit()
    monkeypatch.setattr(glue, "_cache", {"at": 0.0, "value": None, "owner": None})
    rig = Rig(tmp_path)

    def cycle(at):
        ib.cycle(OWNER, gather=lambda: glue.gather(OWNER), author=lambda _: fields(), parse=rig.parse,
                 apply=glue.apply_factory(OWNER), digest_facts=lambda: {}, state_path=rig.state,
                 channel_path=rig.channel, clock=lambda: at, bind_reply_id=True,
                 transport={"send": rig.phone.send, "fetch": rig.phone.fetch})

    cycle(T0)
    cycle(T0 + 120)
    item, = rig.saved()["items"].values()
    rig.phone.say(f"approve {item['label']}, {NOTE}", T0 + 180)
    cycle(T0 + 181)
    assert rig.saved()["echo"]["note"] == NOTE and ledger.approved_cards(db, OWNER) == frozenset()
    rig.phone.say("yes", T0 + 182)
    cycle(T0 + 183)
    assert len(ledger.approved_cards(db, OWNER)) == 1
    assert rig.phone.sent[-1]["body"].endswith(f'Your note goes with it: "{NOTE}".')
    assert rig.parsed == []
    return ref, records[0], run_id, worker


def assess(db, run_id, record):  # noqa: F811
    rt.refresh_owner_ledger(db, OWNER)
    return rt._assess(rt.refresh_frontier(["odysseus"]), db.get(rt.LazyUsageRun, run_id), record)


def test_the_note_reaches_the_worker_and_the_review_debt_and_widens_nothing(db, frontier, monkeypatch, tmp_path):  # noqa: F811
    ref, record, run_id, worker = approve_by_phone(db, frontier, monkeypatch, tmp_path)
    verdict = assess(db, run_id, record)
    meta, _ = rt._contract(rt.refresh_frontier(["odysseus"]), record)
    assert verdict["ok"], verdict["blocker"]
    assert verdict["scope"] == rt._write_scope("odysseus", meta) and verdict["scope"]["allowed"] == ["src/**"]
    assert verdict["task"]["objective"].endswith(f"{rt.OWNER_NOTE_RULE}\nOwner note: {json.dumps(NOTE)}")

    first = rt.advance(db, run_id)
    execution_id = first["checkpoint"]["in_flight_execution_id"]
    row = db.get(rt.EstateExecution, execution_id)
    assert rt.OWNER_NOTE_RULE in row.objective and NOTE in row.objective
    assert first["checkpoint"]["write_scope"]["allowed"] == ["src/**"]
    assert NOTE not in first["checkpoint"]["task_title"]                      # the title becomes the commit message

    worker.finalize_outcome["commit_sha"] = "a" * 40
    worker.set_state(execution_id, "succeeded", result=read_result(usage={"paid_calls": 1, "tool_calls": 1}))
    lane._apply_view(execution_id, worker._view(execution_id))
    delivered = rt.advance(db, run_id)
    debts = [d for d in delivered["owed_reviews"] if d["task_ref"] == ref]
    assert "owner_acceptance" in {d["gate"] for d in debts}
    assert all(d["requirement_to_check"] == NOTE and NOTE not in d["next_action"] for d in debts)


def test_the_read_only_claude_objective_carries_the_note_too(db, frontier, monkeypatch, tmp_path):  # noqa: F811
    add, records = frontier
    ref = add("g", approval_required=True, executor="claude_subscription")["ref"]
    run_id = activate(db)
    meta, body = rt._contract(rt.refresh_frontier(["odysseus"]), records[0])
    ledger.record(db, owner=OWNER, kind="approval", task_ref=ref, task_id="g", scope_sha256=rt.approval_scope(meta),
                  actor="owner", via="phone-reply", card_revision=rt.card_revision(meta, body), owner_gate_class=None,
                  note="keep it short")
    monkeypatch.setattr(rt, "_concurrency", lambda run: 2)
    monkeypatch.setattr(rt, "_classify", lambda *a, **k: "evidence")
    seen = []
    monkeypatch.setattr(rt.estate_router, "resolve_route", lambda task, **k: seen.append(task["objective"]) or {})
    assess(db, run_id, records[0])
    assert seen[0].startswith("Produce the read-only evidence") and seen[0].endswith('Owner note: "keep it short"')


def test_an_edited_card_drops_the_approval_and_its_note(db, frontier, monkeypatch, tmp_path):  # noqa: F811
    _, record, run_id, _ = approve_by_phone(db, frontier, monkeypatch, tmp_path)
    assert NOTE in assess(db, run_id, record)["task"]["objective"]
    path = tmp_path / "odysseus" / rt.portfolio.LAYOUT["odysseus"][0] / "ready" / "g.md"
    path.write_text(path.read_text() + "One more requirement.\n")
    edited = assess(db, run_id, record)
    assert edited["kind"] == "reconnaissance" and NOTE not in json.dumps(edited.get("task") or {})
    meta, body = rt._contract(rt.refresh_frontier(["odysseus"]), record)
    assert ledger.approved_note(db, OWNER, "odysseus", "g", rt.approval_scope(meta), rt.card_revision(meta, body),
                                "security") is None
