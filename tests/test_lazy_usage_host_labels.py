"""`execution_host: compute-box` on a card means the remote worker Odysseus chooses (obsidian-PhD's own
wording); every other label still resolves strictly against the estate host registry."""
import pytest

from tests.helpers.import_state import clear_fake_database_modules

clear_fake_database_modules()
from src import estate_router, lazy_usage_runtime as rt

LAB = "hz2-workstation"
HOSTS = {"hosts": [
    {"id": LAB, "role": "lab", "hostname": "lab-host", "worker": {"enabled": True, "capabilities": ["web"]}},
    {"id": "laptop-1", "role": "laptop", "hostname": "laptop-host", "worker": {"enabled": False}},
]}


@pytest.fixture(autouse=True)
def estate(monkeypatch):
    monkeypatch.setattr(estate_router, "_load_yaml", lambda name: HOSTS)


def test_compute_box_is_not_a_host_pin():
    assert rt._capability_blocker({"execution_host": "compute-box"}, LAB, ["codex"]) is None


def test_compute_box_label_ignores_case_and_spaces():
    assert rt._capability_blocker({"execution_host": " Compute-Box "}, LAB, ["codex"]) is None


def test_compute_box_still_checks_the_capabilities_the_card_requires():
    meta = {"execution_host": "compute-box", "requires_mcp": True}
    assert rt._capability_blocker(meta, LAB, ["codex"]) == "requires_mcp_unavailable"


def test_laptop_label_is_still_not_a_worker():
    assert rt._capability_blocker({"execution_host": "laptop"}, LAB, ["codex"]) == "execution_host_not_a_worker"


def test_unknown_label_is_still_unresolved():
    assert rt._capability_blocker({"execution_host": "no-such-box"}, LAB, ["codex"]) == "execution_host_unresolved"


def test_a_registered_label_is_still_checked_against_the_selected_host():
    assert rt._capability_blocker({"execution_host": "lab"}, "another-host", ["codex"]) == "execution_host_not_selected"
