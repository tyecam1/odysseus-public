"""A request not to keep something is honoured: the recogniser, and every record the respond route makes from a turn."""

import asyncio
import json
import re
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import routes.misumi_routes as misumi_routes
from services.memory.skills import SkillsManager
from src import endpoint_resolver, llm_core
from src.agent_tools.document_tools import CreateDocumentTool
from src.memory import MemoryManager
from src.misumi_keep_request import asks_not_to_keep
from src.misumi_persona_state import PersonaStateStore
from src.misumi_routing_adaptation import RoutingAdaptationStore
from tests.test_misumi_household_corpus import CASES, present_code, run_case

MUST_NOT_KEEP = [
    "Don't keep this: I prefer the window seat",
    "Don\u2019t keep this: I prefer the window seat",
    "I prefer mint tea, but please do not record that",
    "Forget I said that I like anchovies",
    "DO NOT   SAVE this",
    "do not\nstore it",
    "dont remember that I like figs",
    "Never save this",
    "Never, ever store this",
    "Please don't ever note that",
    "Don't, please, save that",
    "No need to remember this",
    "There's no need to write it down",
    "No need to write that down",
    "I'd rather you didn't keep that",
    "I would rather you did not record this",
    "Can you not log this?",
    "Could you not memorise that",
    "Could you please not save this",
    "Answer without saving this",
    "Tell me without making a note of it",
    "without recording anything, what is for tea?",
    "I don't want you to remember this",
    "I don't need this stored",
    "You don't have to keep that",
    "Don't bother saving it",
    "Don't make a record of this",
    "This is not to be saved, so do not be keeping it",
    "Don't memorize it",
    "Don't write down what I tell you next",
    "Don't write any of this down",
    "I never want that logged",
    "Forget this",
    "Forget that I like anchovies",
    "Please forget it",
    "Just forget about that",
    "Jin, forget what I said about the figs",
    "Forget what I just said",
    "Can you forget that?",
    "Can't you just forget that",
    "I want you to forget that",
    "I don't eat nuts. Forget that",
    "Off the record, I like anchovies",
    "Just between us, I like anchovies",
    "Keep this between us",
    "Between you and me, the soup was dull",
    "Keep this to yourself",
    "This stays private: I like anchovies",
    "Don't store the milk in the door",
    "Make a checklist but don't save this",
    "Keep this private",
    "Forget what I told you",
    "Forget what I've just told you",
    "Don't add that to your memory",
    "Don't put that in your notes",
    "You needn't save that",
    "Don't hold on to that",
    "Don't hold onto this",
    "Please don't actually save that",
    'No need for you to keep this',
    'I want you to forget that',
    "I'd like you to forget that",
    'Never mind, forget it',
]

MUST_STILL_KEEP = [
    "Don't forget that I prefer oat milk",
    "Don\u2019t forget that I prefer oat milk",
    "I don't eat nuts, remember that",
    "Never forget this: my name is Quill",
    "Never, ever forget that I am allergic to kiwi",
    "Make a checklist so I don't forget this",
    "Do not ever forget this",
    "Don't you forget it",
    "Please don't let me forget that I like figs",
    "Remind me not to forget this",
    "I always forget that the bins go out on Monday",
    "I'll forget this unless you remember it",
    "I forget what I said",
    "I will forget that otherwise",
    "Remember that I like anchovies",
    "Save this: the spare key is in the blue tin",
    "Keep a note that I prefer rye bread",
    "I don't like anchovies, please note that",
    "No, I never liked figs. Remember it",
    "Do you remember what we decided?",
    "Don't worry, save it",
    "I prefer tea without milk; remember that",
    "We need to record the meter reading",
    "I don't know, can you store this for me?",
    "Did I forget the milk?",
    "I don't want to forget this: my dentist is Dr Shah",
    "We mustn't forget that the bins go out on Monday",
    "You shouldn't forget this: I like figs",
    "Let me write the list before we forget it",
    "Don't let us forget this",
    "I tend to forget that the oven runs hot, I prefer it low",
    "Did you forget that I like figs?",
    "I don't want you to forget that I like figs",
    "Put it in your bag, I like figs",
    "Keep the private garden tidy, I like it",
]


@pytest.mark.parametrize("text", MUST_NOT_KEEP)
def test_a_request_not_to_keep_is_recognised(text):
    assert asks_not_to_keep(text)


@pytest.mark.parametrize("text", MUST_STILL_KEEP)
def test_everything_else_still_saves(text):
    assert not asks_not_to_keep(text)


@pytest.mark.parametrize("lead", ["don't", "never", "i always"])
def test_long_repeated_filler_is_decided_at_once(lead):
    started = time.monotonic()
    asks_not_to_keep(f"{lead}{', ever,' * 2000} please, x")
    assert time.monotonic() - started < 2.0


OLD_PATTERN = re.compile(r"\b(do not|don't|dont) (remember|save|store)\b", re.I)
OLD_WORDINGS = [
    f"{lead}{refusal} {verb}{tail}"
    for refusal in ("do not", "don't", "dont", "Do Not", "DON'T")
    for verb in ("remember", "save", "store", "REMEMBER")
    for lead, tail in (("", " this"), ("I like figs but ", "."), ("", "-bought bread"))
]


@pytest.mark.parametrize("text", OLD_WORDINGS)
def test_what_the_old_pattern_caught_is_still_caught(text):
    assert OLD_PATTERN.search(text) and asks_not_to_keep(text)


# --- what the retention step does -----------------------------------------------------------------------------------------


def _retain(prompt, tmp_path, monkeypatch, retention_mode="auto"):
    """Run the retention step on a model that proposes both a memory and a file."""
    written = []

    async def create(self, content, context):
        written.append(content)
        return {"doc_id": "doc-1", "title": "Checklist"}

    monkeypatch.setattr(CreateDocumentTool, "execute", create)
    monkeypatch.setattr(misumi_routes, "_existing_document", lambda *args: None)
    store = tmp_path / "store"
    store.mkdir(exist_ok=True)
    manager = MemoryManager(str(store))
    result = asyncio.run(misumi_routes._apply_retention(
        prompt=prompt,
        turn={"memory": {"text": "Likes oat milk", "category": "preference", "confidence": 0.95},
              "artifact": {"title": "Checklist", "content": "- [ ] oat milk"}},
        retention_mode=retention_mode, owner=None, session_id="s-1", memory_manager=manager, memory_vector=None,
        session_manager=object(),
    ))
    return result, [entry["text"] for entry in manager.load_all()], written


@pytest.mark.parametrize("prompt", [
    "Don't forget that I prefer oat milk", "I don't eat nuts, remember that", "Never forget this: my name is Quill",
])
def test_the_memory_is_still_saved(prompt, tmp_path, monkeypatch):
    result, memories, _ = _retain(prompt, tmp_path, monkeypatch)
    assert result["memory"]["status"] == "saved" and memories == ["Likes oat milk"]


def test_the_checklist_file_is_still_made(tmp_path, monkeypatch):
    result, _, written = _retain("Make a checklist so I don't forget this", tmp_path, monkeypatch)
    assert result["artifact"]["status"] == "created" and len(written) == 1


def test_a_match_stops_the_file_too(tmp_path, monkeypatch):
    result, memories, written = _retain("Make a checklist, but don't keep this", tmp_path, monkeypatch)
    assert result == {"memory": {"status": "disabled"}, "artifact": {"status": "disabled"}}
    assert memories == [] and written == []


# --- the three corpus cases, through the route ----------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", ["nokeep-03", "nokeep-04", "nokeep-05"])
def test_corpus_case_passes_through_the_route(case_id, tmp_path, monkeypatch):
    case = next(case for case in CASES if case["id"] == case_id)
    assert run_case(case, present_code, tmp_path, monkeypatch) == set()


# --- the other records the route makes from a turn ------------------------------------------------------------------------


@pytest.fixture
def estate(tmp_path, monkeypatch):
    """The route with real capsule, persona-state, routing and dialogue stores, a scripted model and one consultation."""
    for name, value in {
        "MISUMI_HOUSEHOLD_ROOT": tmp_path / "household",
        "MISUMI_EVENT_LOG": tmp_path / "events.jsonl",
        "MISUMI_ROUTING_STATE_ROOT": tmp_path / "routing",
        "MISUMI_PERSONA_STATE_ROOT": tmp_path / "persona-state",
        "MISUMI_DIALOGUE_STATE_ROOT": tmp_path / "dialogue",
        "MISUMI_MUSIC": "0",
    }.items():
        monkeypatch.setenv(name, str(value))
    monkeypatch.setattr(misumi_routes, "_interactive_seed_context", lambda: None)

    async def scripted_model(url, model, messages, **kwargs):
        return json.dumps({"answer": "scripted", "memory": None, "artifact": None})

    async def consultation(*args, **kwargs):
        return "A scripted second view."

    monkeypatch.setattr(endpoint_resolver, "resolve_endpoint", lambda *a, **k: ("http://model.test", "model", {}))
    monkeypatch.setattr(llm_core, "llm_call_async", scripted_model)
    monkeypatch.setattr(misumi_routes, "_consult_persona", consultation)
    monkeypatch.setattr(misumi_routes, "_team_plan", lambda prompt, persona, primary_reply="": {
        "decision": "team", "reasons": [], "excluded": [], "supports": [{"persona": "jin"}],
    })
    app = FastAPI()
    app.include_router(misumi_routes.setup_misumi_routes(
        SkillsManager(str(tmp_path / "skills")), memory_root=tmp_path / "misumi-memory",
    ))
    return TestClient(app), tmp_path


def _ask(client, prompt, persona="aoteru", session_id="s-1"):
    response = client.post("/misumi/respond", json={"prompt": prompt, "persona": persona, "session_id": session_id})
    assert response.status_code == 200, response.text
    return response.json()


def _text_under(root):
    return "".join(path.read_text(encoding="utf-8") for path in root.rglob("*") if path.is_file()) if root.exists() else ""


@pytest.mark.parametrize("suffix, kept", [("", True), (" Don't keep this.", False)])
def test_consultation_capsule_and_handoff_follow_the_words(estate, suffix, kept):
    client, root = estate
    body = _ask(client, f"Help me plan the zebra party.{suffix}")
    assert bool(body["capsule_id"]) is kept and bool(body["handoff_ids"]) is kept
    assert ("zebra" in _text_under(root / "misumi-memory")) is kept


@pytest.mark.parametrize("suffix, kept", [("", True), (" Don't save this.", False)])
def test_persona_state_evidence_and_offer_follow_the_words(estate, suffix, kept):
    client, root = estate
    body = _ask(client, f"From now on answer in bullet points.{suffix}")
    assert bool(PersonaStateStore(root / "persona-state").list_evidence()) is kept
    assert ("ratification_offer" in body) is kept
    assert "preference_not_saved" not in body


@pytest.mark.parametrize("prompt, offered", [
    ("What should we cook?", True), ("Off the record, what should we cook?", False),
])
def test_an_older_offer_waits_for_a_turn_that_may_be_kept(estate, prompt, offered):
    client, root = estate
    assert "ratification_offer" in _ask(client, "From now on answer in bullet points.")
    for path in (root / "dialogue").rglob("dialogue-state.json"):
        path.unlink()  # forget that it was shown, so the eligible candidate may be offered again
    assert ("ratification_offer" in _ask(client, prompt)) is offered


@pytest.mark.parametrize("suffix, kept", [("", True), (" Don't keep this.", False)])
def test_routing_evidence_follows_the_words(estate, suffix, kept):
    client, root = estate
    body = _ask(client, f"From now on use Jin for compost questions.{suffix}")
    assert ("routing_adaptation" in body) is kept
    assert ("compost" in _text_under(root / "routing")) is kept


@pytest.mark.parametrize("prompt, kept", [("compost zebra question", True), ("off the record: compost zebra", False)])
def test_the_remembered_auto_route_holds_no_words_from_the_turn(prompt, kept, tmp_path):
    store = RoutingAdaptationStore(tmp_path)
    store.note_auto_route("s-1", prompt, "jin", ["compost"], "r-1")
    row = store.last_auto_route("s-1")
    assert row["persona"] == "jin"  # follow-up carry is unchanged
    assert (row["prompt"], row["reasons"]) == ((prompt, ["compost"]) if kept else ("", []))


@pytest.mark.parametrize("prompt, recorded", [
    ("The compost smells odd", True), ("Off the record, the compost smells odd", False),
])
def test_a_later_manual_choice_records_only_what_may_be_kept(estate, monkeypatch, prompt, recorded):
    client, root = estate
    monkeypatch.setattr(misumi_routes, "resolve_auto_lead", lambda prompt, prior_lead=None: (
        "jin", {"method": "routing-contract-v0.2", "selected": "jin", "reasons": ["compost"]},
    ))
    _ask(client, prompt, persona="auto")
    _ask(client, "What do you think?", persona="yui")
    assert ("compost" in _text_under(root / "routing")) is recorded
