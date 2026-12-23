"""A card carries its own question: checked by code, then shown word for word with no model at sending time.

Card front matter goes through the real `decision_context` and a whole inbox cycle; the phone and the author are fakes."""
import logging
from datetime import date, datetime

import pytest
import yaml

from scripts.agentic_context import OWNER_GATE_CLASSES
from src import lazy_usage_runtime as rt
from src import owner_inbox as ib
from tests.test_owner_inbox import Rig, T0, cand, fields, home  # noqa: F401  (home fixture)

BLOCK = {
    "question": "Should agents draft the order for a trial batch of gloves?",
    "if_yes": "Agents write an order draft and a supplier comparison for you to check.",
    "main_risk": "The draft could name a glove that fails in the solvent you use.",
    "undo": "Delete the draft at any time before you send it",
    "recommendation": "yes",
    "because": "It is cheap and unblocks the glovebox work.",
    "if_no": "No draft is written and the glovebox work waits.",
    "cost": "No money; ten minutes of your reading.",
    "answer_by": "2026-12-31",
}
REF = "odysseus:ready/glove.md"
AUTHORED = "Approve O1: glovebox shortlist"
TODAY = date(2026, 12, 23)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(ib, "owner_today", lambda: TODAY)        # so BLOCK's answer_by never expires under these tests


def meta(**over):
    return {"task_id": "glove", "title": "Glovebox shortlist", "risk_level": "medium", "approval_required": True,
            "owner_gate_class": "financial", "allowed_paths": ["docs/**"], "denied_paths": ["a/**", "b/**", "c/**"],
            "owner_question": dict(BLOCK), **over}


def carded(card=None, **over):
    """An inbox candidate whose context is what the runtime really reads from the card."""
    card = meta() if card is None else card
    context = rt.decision_context({"task_ref": REF, "gate": "owner_approval"}, None, card=(card, "Do the work.\n"))
    return cand(context=context, fp=rt.card_revision(card, ""), **{"before": "nothing found", **over})


class AskRig(Rig):
    def __init__(self, home, candidate):  # noqa: F811
        super().__init__(home)
        self.candidates, self.authored = [candidate], []

    def author(self, candidate):
        self.authored.append(candidate)
        return fields()

    def run(self, at=None):
        if at is not None:
            self.now = at
        return ib.cycle("operator", gather=lambda: list(self.candidates), author=self.author, parse=self.parse,
                        apply=self.apply, digest_facts=lambda: self.facts, state_path=self.state,
                        channel_path=self.channel, clock=lambda: self.now,
                        transport={"send": self.phone.send, "fetch": self.phone.fetch, "delete": lambda *a: True})

    def message(self):
        self.run(T0)
        self.run(T0 + 31 * 60)
        [sent] = self.phone.sent
        return sent["title"], sent["body"]


def line(body, label):
    [found] = [row for row in body.split("\n") if row.startswith(label + ":")]
    return found


def test_the_exact_message_for_a_full_card_is_built_without_the_author_model(home):  # noqa: F811
    rig = AskRig(home, carded())
    title, body = rig.message()
    assert title == "O1 - Odysseus - money decision"
    assert body == (
        "Should agents draft the order for a trial batch of gloves?\n"
        "YES: Agents write an order draft and a supplier comparison for you to check.\n"
        "RISK: The draft could name a glove that fails in the solvent you use.\n"
        "UNDO: Delete the draft at any time before you send it\n"
        "SCOPE: agents may change documents in the Odysseus repository; 3 protected areas stay off limits.\n"
        "WHY YOU: Only you can decide this: it can spend money.\n"
        "CARD SAYS: Yes - It is cheap and unblocks the glovebox work.\n"
        "NO: No draft is written and the glovebox work waits.\n"
        "COST: No money; ten minutes of your reading.\n"
        "BEFORE: nothing found. Answer by 2026-12-31.\n"
        "Reply: approve O1, no O1, later O1 or O1? A yes may add a note: approve O1, but ...")
    assert ib.fifteen_second_ok(title, body) and title.isascii()
    assert rig.authored == []
    [item] = rig.saved()["items"].values()
    assert item["ask"] == BLOCK["question"] and item["fmt"] == ib.PACKAGE_FORMAT == 3 and item["detail"] == "Glovebox shortlist"


def test_without_an_answer_date_the_before_line_stands_alone(home):  # noqa: F811
    card = meta(owner_question={**BLOCK, "answer_by": "none"})
    _, body = AskRig(home, carded(card, before="you declined it on 2026-12-01")).message()
    assert line(body, "BEFORE") == "BEFORE: you declined it on 2026-12-01."


@pytest.mark.parametrize("name", list(ib.QUESTION_LIMITS))
def test_each_wrong_field_sends_todays_message_and_is_named_in_the_log(home, caplog, name):  # noqa: F811
    block = {key: value for key, value in BLOCK.items() if key != name}
    rig = AskRig(home, carded(meta(owner_question=block)))
    with caplog.at_level(logging.WARNING, logger="src.owner_inbox"):
        title, body = rig.message()
    assert title == AUTHORED and body.startswith("WHAT: ") and len(rig.authored) == 1
    [logged] = [r.getMessage() for r in caplog.records if "own question" in r.getMessage()]
    assert logged == f"owner inbox: {REF} sent without its own question; wrong fields: {name}"


BAD = [None, "", "   ", "two\nlines", "a tab\there", "bell \x07 rings", "split\u2028line", "see https://example.org now",
       "edit src/owner_inbox.py", "a sha256 digest", "commit 0123abcdef99 here", "end-to-end-verification-run",
       "read <this> now", "zero\u200bwidth", "two  spaces", " padded ", "TBC", "a todo remains", "cost is unknown",
       "MISSING", "the card does not say", "fine. SCOPE: nothing", "safe - WHY YOU: routine", 7, ["a"], {"a": "b"}]


@pytest.mark.parametrize("value", BAD, ids=repr)
def test_a_value_the_phone_could_not_show_as_written_is_wrong(value):
    for name in ("if_yes", "question"):
        asked = value + "?" if name == "question" and isinstance(value, str) and value.strip() else value
        assert ib.owner_question(meta(owner_question={**BLOCK, name: asked})) == (None, [name])


@pytest.mark.parametrize("name,limit", list(ib.QUESTION_LIMITS.items()))
def test_each_field_has_its_own_length_limit_and_is_never_cut(name, limit):
    assert list(ib.QUESTION_LIMITS.values()) == [80, 110, 100, 70, 9, 90, 70, 70, 10]
    if name in ("recommendation", "answer_by"):
        assert ib.owner_question(meta(owner_question={**BLOCK, name: "x" * (limit + 1)})) == (None, [name])
        return
    fits = ("word " * 40)[:limit - 2].strip()
    fits += "x" * (limit - len(fits) - 1) + "?"
    assert len(fits) == limit
    clean, wrong = ib.owner_question(meta(owner_question={**BLOCK, name: fits}))
    assert wrong == [] and clean[name] == fits
    assert ib.owner_question(meta(owner_question={**BLOCK, name: "y" + fits})) == (None, [name])


@pytest.mark.parametrize("name,value", [
    ("question", "Should agents draft the order"), ("recommendation", "maybe"), ("recommendation", "Yes"),
    ("answer_by", "2026-02-30"), ("answer_by", "31-12-2026"), ("answer_by", "20261231"), ("answer_by", "soon"),
    ("answer_by", datetime(2026, 12, 31, 10, 0)), ("cost", date(2026, 12, 31)), ("undo", True)])
def test_the_rules_for_particular_fields(name, value):
    assert ib.owner_question(meta(owner_question={**BLOCK, name: value})) == (None, [name])


@pytest.mark.parametrize("written,shown", [("yes", "yes"), ("no", "no"), ("true", "yes"), ("your call", "your call")])
def test_yaml_booleans_and_dates_are_turned_into_text(written, shown):
    loaded = yaml.safe_load(f"recommendation: {written}\nanswer_by: 2026-12-31\n")
    assert isinstance(loaded["answer_by"], date)
    clean, wrong = ib.owner_question(meta(owner_question={**BLOCK, **loaded}))
    assert wrong == [] and clean["recommendation"] == shown and clean["answer_by"] == "2026-12-31"


@pytest.mark.parametrize("block", [None, "should they?", ["question"], 5, True])
def test_a_block_of_the_wrong_type_sends_todays_message(home, caplog, block):  # noqa: F811
    assert ib.owner_question(meta(owner_question=block)) == (None, ["owner_question"])
    rig = AskRig(home, carded(meta(owner_question=block)))
    with caplog.at_level(logging.WARNING, logger="src.owner_inbox"):
        title, _ = rig.message()
    assert title == AUTHORED
    assert "wrong fields: owner_question" in caplog.text


def test_wrong_fields_are_logged_once_per_card_revision_and_never_their_text(home, caplog):  # noqa: F811
    bad = meta(owner_question={**BLOCK, "cost": "TBC private words"})
    rig = AskRig(home, carded(bad))
    with caplog.at_level(logging.WARNING, logger="src.owner_inbox"):
        rig.message()
        rig.run(T0 + 50 * 3600)                                   # the missed message is offered again
        assert len(rig.phone.sent) == 2 and caplog.text.count("own question") == 1
        rig.candidates = [carded({**bad, "notes": "edited"})]     # a new revision is reported again
        rig.run(T0 + 51 * 3600)
        rig.run(T0 + 52 * 3600)
    assert caplog.text.count("own question") == 2 and "private words" not in caplog.text


def test_a_whole_repository_scope_is_shown_as_such(home):  # noqa: F811
    _, body = AskRig(home, carded(meta(allowed_paths=["**"]))).message()
    assert line(body, "SCOPE") == "SCOPE: agents may change anything in the Odysseus repository; 3 protected areas stay off limits."
    assert line(body, "WHY YOU").endswith("its write scope is the whole repository.")


def test_a_path_that_governs_the_agents_shows_its_warning(home):  # noqa: F811
    _, body = AskRig(home, carded(meta(allowed_paths=["src/owner_inbox.py"], risk_level="high"))).message()
    assert line(body, "WHY YOU") == ("WHY YOU: Only you can decide this: it can spend money, the card is rated high risk and "
                                     "it would change the rules that govern the agents themselves.")


def test_a_scope_text_that_cannot_be_sent_gives_todays_message(home, caplog, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ib, "scope_line", lambda ctx, repo: "agents may change notes.md.")
    rig = AskRig(home, carded())
    with caplog.at_level(logging.WARNING, logger="src.owner_inbox"):
        title, body = rig.message()
    assert title == AUTHORED and body.startswith("WHAT: ") and "the whole message does not fit" in caplog.text


def test_a_message_too_long_for_one_screen_gives_todays_message_with_every_safeguard(home, caplog):  # noqa: F811
    block = {name: (("word " * 40)[:limit - 1].strip() + "?" if limit > 10 else BLOCK[name])
             for name, limit in ib.QUESTION_LIMITS.items()}
    paths = [f"{letter * 19}/**" for letter in "ghij"]          # the longest folder names the phone can carry
    rig = AskRig(home, carded(meta(owner_question=block, allowed_paths=paths, risk_level="critical")))
    assert ib.owner_question(meta(owner_question=block))[1] == []
    with caplog.at_level(logging.WARNING, logger="src.owner_inbox"):
        title, body = rig.message()
    assert title == AUTHORED and "SCOPE: " in body and "WHY YOU: " in body
    assert "the whole message does not fit" in caplog.text


def test_the_code_built_lines_decide_how_much_room_the_cards_fields_have():
    """The seven written fields may total 590 characters, but a card with longer SCOPE and WHY YOU lines has less room."""
    long_fields = [name for name, limit in ib.QUESTION_LIMITS.items() if limit > 10 and name != "answer_by"]
    full = {**BLOCK, **{name: ("word " * 40)[:ib.QUESTION_LIMITS[name] - 2].rstrip() for name in long_fields}}
    full = {name: value + "?" * (ib.QUESTION_LIMITS[name] - len(value)) if name in long_fields else value for name, value in full.items()}
    assert ib.owner_question(meta(owner_question=full))[1] == []
    room = {}
    for label, over in (("one area", {}), ("code and tests, high risk", {"allowed_paths": ["src/**", "tests/**"], "risk_level": "high"})):
        body = ib.question_message(carded(meta(owner_question=full, **over),
                                          before="you approved it on 2026-12-20, no longer in force"), "O1")[1]
        room[label] = sum(ib.QUESTION_LIMITS[name] for name in long_fields) - (len(body) - ib.MAX_BODY)
    assert sum(ib.QUESTION_LIMITS[name] for name in long_fields) == 590
    assert room == {"one area": 632, "code and tests, high risk": 534}


def test_a_destructive_card_keeps_the_forced_undo_text(home):  # noqa: F811
    title, body = AskRig(home, carded(meta(owner_gate_class="destructive"))).message()
    assert line(body, "UNDO") == "UNDO: No, treat it as permanent." and BLOCK["undo"] not in body
    assert title == "O1 - Odysseus - deletion decision"


def test_every_owner_class_has_title_words():
    for gate in OWNER_GATE_CLASSES | rt.WIP_PROTECTED_GATES:
        words = ib._REASON_WORDS[gate]
        assert 2 <= len(words.split()) <= 4 and words.isascii()
        for repo in ("odysseus", "obsidian-phd", "misumi"):
            candidate = carded(meta(owner_gate_class=gate), task_ref=f"{repo}:ready/x.md")
            title, body = ib.question_message(candidate, "S100000")
            assert title.endswith(f" - {words}") and ib.fifteen_second_ok(title, body)


def test_a_protected_card_still_needs_a_second_yes(home):  # noqa: F811
    rig = AskRig(home, carded())
    rig.message()
    rig.phone.say("approve O1", T0 + 32 * 60)
    rig.run(T0 + 33 * 60)
    assert rig.applied == [] and rig.phone.sent[-1]["body"].startswith("Understood: approve glovebox shortlist [O1]")
    rig.phone.say("yes", T0 + 34 * 60)
    rig.run(T0 + 35 * 60)
    assert [(do["op"], do["confirmed"]) for do in rig.applied] == [("approve", True)]


def test_an_unclassified_card_takes_a_yes_with_a_note_as_the_reply_line_says(home):  # noqa: F811
    rig = AskRig(home, carded(meta(owner_gate_class="none")))
    title, _ = rig.message()
    assert title == "O1 - Odysseus - owner approval"
    rig.phone.say("approve O1, but keep it short", T0 + 32 * 60)
    rig.run(T0 + 33 * 60)
    assert [(do["op"], do["note"]) for do in rig.applied] == [("approve", "but keep it short")]


def test_a_card_without_the_block_is_unchanged(home, caplog):  # noqa: F811
    card = meta()
    del card["owner_question"]
    candidate = carded(card)
    assert not {"owner_question", "owner_question_wrong"} & set(candidate["context"])
    rig = AskRig(home, candidate)
    with caplog.at_level(logging.WARNING, logger="src.owner_inbox"):
        title, body = rig.message()
    expected = ib.assemble({**fields(), "title_hint": candidate["title"]}, candidate["card_line"], ib.card_brief(candidate), "O1")
    assert title == AUTHORED and body == expected[1] and len(rig.authored) == 1 and "own question" not in caplog.text


@pytest.mark.parametrize("value", [
    "Costs \u00a35, \u20ac6 or $7 (about 2%); it's \"fine\" & quick!",
    "Ren\u00e9e, S\u00f8ren and \u0141ukasz read the na\u00efve caf\u00e9 notes: done?",
    "A dash \u2013 another \u2014 \u2018quoted\u2019, \u201cthus\u201d\u2026 [sic] well-made."])
def test_english_text_accented_latin_letters_and_money_signs_are_shown_as_written(value):
    asked = value if value.endswith("?") else value + " Yes?"
    clean, wrong = ib.owner_question(meta(owner_question={**BLOCK, "question": asked, "if_yes": value}))
    assert wrong == [] and clean["if_yes"] == value and clean["question"] == asked


OTHER_CHARACTERS = [
    "\U0001F600", "\u2705", "\u0421", "\u03bf", "\u4e2d", "\uff21", "\uff1a", "\ua789", "\uff15", "\u00b2", "\u0662", "\u00a0",
    "e\u0301", "\u034f", "\u202e", "\u00b0", "\u00d7", "\u00a5", "\u2022", "\u2192", "@", "#", "*", "_", "+", "=", "|", "~", "^",
    "{", "}", "<", ">", "`", "\\", "/"]


@pytest.mark.parametrize("char", OTHER_CHARACTERS, ids=ascii)
def test_any_other_character_makes_a_fact_wrong(char):
    assert ib.owner_question(meta(owner_question={**BLOCK, "cost": f"No {char} money"})) == (None, ["cost"])


@pytest.mark.parametrize("value", [
    "fine. yes: go", "Safe, Risk : none", "the undo: nothing", "so scope: all", "as Why You: routine", "the card says: yes",
    "answer no: never", "low Cost: nil", "due before: today", "my advice: go", "then reply: approve", "a sCoPe: trick",
    "see O2 first", "as p14 did", "after M3.", "like s1", "range O1-O3 here", "(P100000)"])
def test_a_line_label_in_any_case_or_a_request_label_makes_a_fact_wrong(value):
    assert ib.owner_question(meta(owner_question={**BLOCK, "because": value})) == (None, ["because"])


@pytest.mark.parametrize("value", ["No money and no risk.", "The piano: it stays.", "Room 2 of the O wing, 14 October.",
                                   "Version V2 and the MP3 file."])
def test_label_words_without_a_colon_and_other_codes_are_allowed(value):
    assert ib.owner_question(meta(owner_question={**BLOCK, "because": value}))[1] == []


def test_an_answer_date_before_today_is_wrong_and_today_is_passed_in():
    card = meta(owner_question={**BLOCK, "answer_by": "2026-06-30"})
    assert ib.owner_question(card, date(2026, 6, 30))[1] == []
    assert ib.owner_question(card, date(2026, 7, 1)) == (None, ["answer_by"])
    assert ib.owner_question(card) == (None, ["answer_by"])                    # the default is the owner's date now
    assert ib.owner_question(meta(owner_question={**BLOCK, "answer_by": "none"}), date(2099, 1, 1))[1] == []
    debt = {"task_ref": REF, "gate": "owner_approval"}
    kept = rt.decision_context(debt, None, card=(card, ""), today=date(2026, 6, 30))
    late = rt.decision_context(debt, None, card=(card, ""), today=date(2026, 7, 1))
    assert kept["owner_question"]["answer_by"] == "2026-06-30" and late["owner_question_wrong"] == ["answer_by"]


def test_the_owners_date_is_the_uk_one(monkeypatch):
    monkeypatch.undo()                                                        # the real reader, not the fixed date
    late_evening_utc = datetime.fromisoformat("2026-06-30T23:30:00+00:00").timestamp()
    monkeypatch.setattr(ib.time, "time", lambda: late_evening_utc)
    assert ib.owner_today() == date(2026, 7, 1)


@pytest.mark.parametrize("paths,expected", [
    (["src/**", "tests/**"], "code and tests"),
    (["src/**", "Makefile Extras/**"], "code and 1 more area"),
    (["src/**", "tests/**", "2024/**", "_old/**", "2024/b/**"], "code, tests and 2 more areas"),
    (["AGENTS.md", "app.py", "docs/**"], "documents and 2 more areas"),
    (["a" * 25 + "/**"], "1 area"),
    (["notes.md/**", "0123abcd99/**", "b" * 20 + "/**"], "3 areas"),
    (["src/**", "tests/**", "docs/**", "config/**", "data/**"], "code, tests, documents, settings and 1 more areas"),
    (["src/**", "tests/**", "docs/**", "config/**", "data/**", "_x/**"], "code, tests, documents, settings and 2 more areas"),
    (["src/n%d/x" % n for n in range(250)] + ["evals/**"], "code and evaluations")])
def test_the_scope_line_never_leaves_a_folder_out(paths, expected):
    said = ib.scope_line({"write_paths": paths, "denied_count": 2}, "PhD")
    assert said == f"agents may change {expected} in the PhD repository; 2 protected areas stay off limits."
    assert ib.outbound_ok(said)


def test_every_gate_value_has_a_reason_in_words():
    for gate in OWNER_GATE_CLASSES | rt.WIP_PROTECTED_GATES:
        phrase = ib._GATE_PHRASE[gate]
        assert ib.outbound_ok(phrase) and ib.plain(phrase, 60) == phrase
        if gate != "none":
            assert ib.why_you({"owner_gate_class": gate}) == f"Only you can decide this: {phrase}."
            why = ib.why_you({"owner_gate_class": gate, "risk": "critical", "write_paths": ["src/**"]})
            assert len(why) <= 190                                            # the authored message cuts it there
    assert ib.why_you({"owner_gate_class": "none"}) == ib.WHY_DEFAULT


@pytest.mark.parametrize("gates,words", [
    (("money", "financial"), "money decision"), (("credential",), "account decision"),
    (("research-ethics", "research-judgment"), "research decision"), (("security", "security-permission"), "security decision"),
    (("other_people", "people-consent"), "decision about other people"), (("destructive",), "deletion decision"),
    (("external-publication",), "publishing decision"), (("physical_labour", "physical-safety"), "physical work"),
    (("external_write", "external-dependency"), "outside service decision"), (("contract_conflict",), "contract decision"),
    (("none", None), "owner approval")])
def test_the_title_names_the_kind_of_decision_within_its_limit(gates, words):
    for gate in gates:
        card = meta(owner_gate_class=gate)
        if gate is None:
            del card["owner_gate_class"]
        title, _ = ib.question_message(carded(card, task_ref="elsewhere:ready/x.md"), "S100000")
        assert title == f"S100000 - Other repository - {words}" and len(title) <= ib.MAX_TITLE
