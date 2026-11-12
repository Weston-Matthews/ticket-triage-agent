# tests/test_eval.py
# Eval runner: resume, --limit, and writing predictions/results. Mocked classifier.

from __future__ import annotations

import json

import pytest

import eval as eval_mod
from ticket_loader import Ticket, TicketLabels


def _ticket(ticket_id: str, category: str = "billing", urgency: str = "low", is_bug: bool = False) -> Ticket:
    return Ticket(
        id=ticket_id,
        subject="subject",
        body="body",
        customer_plan="pro",
        channel="email",
        created_at="2026-10-01T00:00:00Z",
        labels=TicketLabels(
            category=category,
            urgency=urgency,
            is_bug=is_bug,
            needs_human=False,
        ),
    )


def _prediction(ticket_id: str, category: str, urgency: str = "low", is_bug: bool = False, gold=None, error=None):
    gold = gold or {"category": category, "urgency": urgency, "is_bug": is_bug}
    predicted = None if error else {
        "category": category,
        "category_confidence": 0.9,
        "urgency": urgency,
        "urgency_confidence": 0.8,
        "is_bug": is_bug,
        "is_bug_confidence": 0.95,
        "rationale": "test",
    }
    return {
        "ticket_id": ticket_id,
        "predicted": predicted,
        "gold": gold,
        "error": error,
    }


def test_default_data_is_held_out_test_set():
    assert eval_mod.DEFAULT_DATA.name == "tickets_test.jsonl"
    args = eval_mod.parse_args([])
    assert args.data.name == "tickets_test.jsonl"
    assert args.sleep == 6.0
    assert args.fresh is False


def test_run_eval_writes_predictions_and_results(tmp_path, monkeypatch):
    tickets = [
        _ticket("T-1", "billing", "low", False),
        _ticket("T-2", "api", "high", True),
    ]
    calls = []

    def fake_classify(ticket, categories, urgency_levels):
        calls.append(ticket.id)
        if ticket.id == "T-1":
            return _prediction("T-1", "billing", "low", False, gold=eval_mod.gold_dict(ticket))
        return _prediction("T-2", "billing", "high", True, gold=eval_mod.gold_dict(ticket))

    pred_path = tmp_path / "predictions.jsonl"
    results_prefix = tmp_path / "results"
    sleeps = []
    monkeypatch.setattr(eval_mod.time, "sleep", lambda seconds: sleeps.append(seconds))

    report = eval_mod.run_eval(
        tickets,
        predictions_path=pred_path,
        results_prefix=results_prefix,
        sleep=1.5,
        fresh=True,
        classify_fn=fake_classify,
        model_id="gemini-3.5-flash-lite",
        date="2026-11-11T19:00:00-06:00",
        dataset="data/tickets_test.jsonl",
    )

    assert calls == ["T-1", "T-2"]
    assert sleeps == [1.5]  # between calls, not before the first
    assert report["n"] == 2
    assert report["n_errors"] == 0
    assert report["per_field_accuracy"]["category"]["correct"] == 1
    assert report["per_field_accuracy"]["category"]["accuracy"] == pytest.approx(0.5)
    assert report["model_id"] == "gemini-3.5-flash-lite"

    saved = [json.loads(line) for line in pred_path.read_text(encoding="utf-8").splitlines() if line]
    assert [row["ticket_id"] for row in saved] == ["T-1", "T-2"]
    assert (tmp_path / "results.json").exists()
    markdown = (tmp_path / "results.md").read_text(encoding="utf-8")
    assert "gemini-3.5-flash-lite" in markdown
    assert "| category | 0.500 | 1 | 2 |" in markdown


def test_resume_skips_complete_and_retries_errors(tmp_path, monkeypatch):
    tickets = [
        _ticket("T-1", "billing"),
        _ticket("T-2", "api", "medium"),
        _ticket("T-3", "general"),
    ]
    existing = [
        _prediction("T-1", "billing", gold={"category": "billing", "urgency": "low", "is_bug": False}),
        _prediction(
            "T-2",
            "api",
            gold={"category": "api", "urgency": "medium", "is_bug": False},
            error="ClientError: 429 RESOURCE_EXHAUSTED",
        ),
    ]
    pred_path = tmp_path / "predictions.jsonl"
    pred_path.write_text("\n".join(json.dumps(row) for row in existing) + "\n", encoding="utf-8")

    calls = []

    def fake_classify(ticket, categories, urgency_levels):
        calls.append(ticket.id)
        if ticket.id == "T-2":
            return _prediction("T-2", "api", "medium", gold=eval_mod.gold_dict(ticket))
        if ticket.id == "T-3":
            return _prediction("T-3", "general", gold=eval_mod.gold_dict(ticket))
        raise AssertionError(f"should not re-classify {ticket.id}")

    report = eval_mod.run_eval(
        tickets,
        predictions_path=pred_path,
        results_prefix=tmp_path / "results",
        sleep=0,
        fresh=False,
        classify_fn=fake_classify,
        model_id="gemini-3.5-flash-lite",
        date="2026-11-11T19:00:00-06:00",
        dataset="data/tickets_test.jsonl",
    )

    assert calls == ["T-2", "T-3"]
    assert report["n"] == 3
    assert report["n_errors"] == 0
    assert report["per_field_accuracy"]["category"]["accuracy"] == pytest.approx(1.0)

    saved = [json.loads(line) for line in pred_path.read_text(encoding="utf-8").splitlines() if line]
    by_id = {row["ticket_id"]: row for row in saved}
    assert by_id["T-2"]["error"] is None
    assert by_id["T-2"]["predicted"]["category"] == "api"
    assert "T-3" in by_id


def test_limit_and_fresh(tmp_path):
    tickets = [_ticket("T-1"), _ticket("T-2"), _ticket("T-3")]
    calls = []

    def fake_classify(ticket, categories, urgency_levels):
        calls.append(ticket.id)
        return _prediction(ticket.id, "billing", gold=eval_mod.gold_dict(ticket))

    pred_path = tmp_path / "predictions.jsonl"
    # leftover from a previous run
    pred_path.write_text(
        json.dumps(_prediction("T-1", "billing", gold={"category": "billing", "urgency": "low", "is_bug": False})) + "\n",
        encoding="utf-8",
    )

    report = eval_mod.run_eval(
        tickets[:2],
        predictions_path=pred_path,
        results_prefix=tmp_path / "results",
        sleep=0,
        fresh=True,
        classify_fn=fake_classify,
        model_id="gemini-3.5-flash-lite",
        date="2026-11-11T19:00:00-06:00",
        dataset="data/tickets_test.jsonl",
    )
    assert calls == ["T-1", "T-2"]
    assert report["n"] == 2


def test_errors_are_recorded_and_counted_wrong(tmp_path):
    tickets = [_ticket("T-1", "billing"), _ticket("T-2", "api")]

    def fake_classify(ticket, categories, urgency_levels):
        if ticket.id == "T-1":
            return _prediction("T-1", "billing", gold=eval_mod.gold_dict(ticket))
        return {
            "ticket_id": "T-2",
            "predicted": None,
            "gold": eval_mod.gold_dict(ticket),
            "error": "TimeoutError: timed out",
        }

    report = eval_mod.run_eval(
        tickets,
        predictions_path=tmp_path / "predictions.jsonl",
        results_prefix=tmp_path / "results",
        sleep=0,
        fresh=True,
        classify_fn=fake_classify,
        model_id="gemini-3.5-flash-lite",
        date="2026-11-11T19:00:00-06:00",
        dataset="data/tickets_test.jsonl",
    )
    assert report["n"] == 2
    assert report["n_errors"] == 1
    assert report["error_ticket_ids"] == ["T-2"]
    assert report["per_field_accuracy"]["category"]["correct"] == 1
    assert report["per_field_accuracy"]["category"]["accuracy"] == pytest.approx(0.5)
    assert report["category_confusion"]["matrix"]["api"]["(error)"] == 1


def test_main_warns_on_dev_split(tmp_path, monkeypatch, capsys):
    # Build a tiny stand-in for the test file so main() does not call the model.
    data_path = tmp_path / "tickets_dev.jsonl"
    ticket = _ticket("T-1")
    data_path.write_text(
        json.dumps({
            "id": ticket.id,
            "subject": ticket.subject,
            "body": ticket.body,
            "customer_plan": ticket.customer_plan,
            "channel": ticket.channel,
            "created_at": ticket.created_at,
            "labels": {
                "category": "billing",
                "urgency": "low",
                "is_bug": False,
                "needs_human": False,
                "relevant_kb_ids": [],
                "expected_reply_points": [],
            },
        }) + "\n",
        encoding="utf-8",
    )

    def fake_classify(ticket, categories, urgency_levels):
        return _prediction(ticket.id, "billing", gold=eval_mod.gold_dict(ticket))

    monkeypatch.setattr(eval_mod, "classify_one", fake_classify)
    # run_eval uses classify_fn or classify_one — main() does not pass classify_fn,
    # so it will call classify_one. Patching classify_one is the right hook.

    eval_mod.main([
        "--data", str(data_path),
        "--predictions", str(tmp_path / "predictions.jsonl"),
        "--results", str(tmp_path / "results"),
        "--sleep", "0",
        "--fresh",
    ])
    captured = capsys.readouterr()
    assert "tickets_dev.jsonl is for prompt iteration" in captured.out
    assert (tmp_path / "results.md").exists()
