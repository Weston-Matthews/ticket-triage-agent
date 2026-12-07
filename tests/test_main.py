import runpy
from pathlib import Path

import pytest

import classifier
import load_taxonomy as taxonomy
import main as triage_main
import schemas
import ticket_loader

MAIN_PATH = Path(__file__).resolve().parent.parent / "main.py"
DATA_PATH = MAIN_PATH.parent / "data" / "tickets_dev.jsonl"


def _fake_classification():
    return schemas.Classification(
        category="billing",
        category_confidence=0.9,
        urgency="low",
        urgency_confidence=0.8,
        is_bug=False,
        is_bug_confidence=0.9,
        rationale="because",
    )


def _patch_classifiers(monkeypatch, classify_fn=None, sleep_calls=None):
    if sleep_calls is None:
        sleep_calls = []
    if classify_fn is None:
        def classify_fn(ticket, categories, urgency_levels):
            return _fake_classification()
    monkeypatch.setattr(classifier, "classify", classify_fn)
    monkeypatch.setattr("time.sleep", lambda seconds: sleep_calls.append(seconds))
    return sleep_calls


def test_real_dev_data_counts_and_order(monkeypatch, capsys):
    tickets = ticket_loader.load_tickets(DATA_PATH)
    assert len(tickets) == 45
    classify_ids = []
    sleep_calls = _patch_classifiers(
        monkeypatch,
        lambda ticket, categories, urgency_levels: classify_ids.append(ticket.id) or _fake_classification(),
    )
    triage_main.main([])
    out = capsys.readouterr().out
    assert classify_ids == [t.id for t in tickets]
    assert sleep_calls == [6] * 44
    assert out.strip().splitlines()[-1] == "All done!"


def test_output_format(monkeypatch, capsys):
    tickets = ticket_loader.load_tickets(DATA_PATH)
    _patch_classifiers(monkeypatch)
    triage_main.main([])
    out = capsys.readouterr().out
    assert "Charged twice this month??" in out
    assert "Predicted" in out
    assert "Gold" in out
    assert "billing" in out
    assert "low" in out
    assert "is_bug" in out
    assert "Rationale: because" in out
    assert "Here is the agent's response:" not in out
    assert "=== CORRECT LABELS ===" not in out


def test_one_ticket_line_per_ticket(monkeypatch, capsys):
    _patch_classifiers(monkeypatch)
    triage_main.main([])
    out = capsys.readouterr().out
    assert out.count("── T-") == 45


def test_runtime_error_on_third_ticket(monkeypatch, capsys):
    calls = []
    def fake_classify(ticket, categories, urgency_levels):
        calls.append(ticket.id)
        if len(calls) == 3:
            raise RuntimeError("boom")
        return _fake_classification()
    sleep_calls = _patch_classifiers(monkeypatch, fake_classify)
    with pytest.raises(RuntimeError, match="boom"):
        triage_main.main([])
    assert len(calls) == 3
    assert sleep_calls == [6, 6]
    assert "All done!" not in capsys.readouterr().out


def test_empty_ticket_list(monkeypatch, capsys):
    monkeypatch.setattr(ticket_loader, "load_tickets", lambda path: [])
    classify_calls = []
    sleep_calls = _patch_classifiers(
        monkeypatch,
        lambda ticket, categories, urgency_levels: classify_calls.append(ticket.id) or _fake_classification(),
    )
    triage_main.main([])
    assert classify_calls == []
    assert sleep_calls == []
    assert capsys.readouterr().out.strip() == "All done!"


def test_classify_receives_taxonomy(monkeypatch, capsys):
    captured = []
    def fake_classify(ticket, categories, urgency_levels):
        captured.append((categories, urgency_levels))
        return _fake_classification()
    _patch_classifiers(monkeypatch, fake_classify)
    triage_main.main([])
    assert len(captured) == 45
    assert all(len(categories) == 8 for categories, _ in captured)
    assert all(len(urgency_levels) == 4 for _, urgency_levels in captured)


def test_limit_flag(monkeypatch, capsys):
    tickets = ticket_loader.load_tickets(DATA_PATH)
    classify_ids = []
    sleep_calls = _patch_classifiers(
        monkeypatch,
        lambda ticket, categories, urgency_levels: classify_ids.append(ticket.id) or _fake_classification(),
    )
    triage_main.main(["--limit", "3"])
    out = capsys.readouterr().out
    assert classify_ids == [t.id for t in tickets[:3]]
    assert sleep_calls == [6] * 2
    assert out.strip().splitlines()[-1] == "All done!"


def test_id_flag(monkeypatch, capsys):
    classify_ids = []
    sleep_calls = _patch_classifiers(
        monkeypatch,
        lambda ticket, categories, urgency_levels: classify_ids.append(ticket.id) or _fake_classification(),
    )
    triage_main.main(["--id", "T-001"])
    out = capsys.readouterr().out
    assert classify_ids == ["T-001"]
    assert sleep_calls == []
    assert "Charged twice this month??" in out
    assert out.strip().splitlines()[-1] == "All done!"


def test_unknown_id_exits(monkeypatch, capsys):
    classify_calls = []
    _patch_classifiers(
        monkeypatch,
        lambda ticket, categories, urgency_levels: classify_calls.append(ticket.id) or _fake_classification(),
    )
    with pytest.raises(SystemExit):
        triage_main.main(["--id", "T-999"])
    assert classify_calls == []


def test_import_as_module_does_nothing(monkeypatch, capsys):
    classify_calls = []
    sleep_calls = []
    loader_calls = []
    monkeypatch.setattr(classifier, "classify", lambda *args: classify_calls.append(args))
    monkeypatch.setattr("time.sleep", lambda seconds: sleep_calls.append(seconds))
    monkeypatch.setattr(ticket_loader, "load_tickets", lambda *args: loader_calls.append(args) or [])
    runpy.run_path(str(MAIN_PATH), run_name="not_main")
    assert classify_calls == []
    assert sleep_calls == []
    assert loader_calls == []
    assert capsys.readouterr().out == ""
