# tests/test_metrics.py
# Hand-computed metric math on a tiny fixture. No model calls.

from __future__ import annotations

import pytest

import eval_metrics

# Four tickets, one of them an error:
#   T-1: all fields correct
#   T-2: category wrong (billing -> api), urgency and is_bug correct
#   T-3: error (counts as wrong on every field)
#   T-4: urgency wrong (medium -> low), category and is_bug correct
RECORDS = [
    {
        "ticket_id": "T-1",
        "predicted": {"category": "billing", "urgency": "low", "is_bug": False},
        "gold": {"category": "billing", "urgency": "low", "is_bug": False},
        "error": None,
    },
    {
        "ticket_id": "T-2",
        "predicted": {"category": "api", "urgency": "high", "is_bug": True},
        "gold": {"category": "billing", "urgency": "high", "is_bug": True},
        "error": None,
    },
    {
        "ticket_id": "T-3",
        "predicted": None,
        "gold": {"category": "api", "urgency": "medium", "is_bug": False},
        "error": "TimeoutError: timed out",
    },
    {
        "ticket_id": "T-4",
        "predicted": {"category": "api", "urgency": "low", "is_bug": False},
        "gold": {"category": "api", "urgency": "medium", "is_bug": False},
        "error": None,
    },
]


def test_field_accuracy_counts_errors_as_wrong():
    category = eval_metrics.field_accuracy(RECORDS, "category")
    urgency = eval_metrics.field_accuracy(RECORDS, "urgency")
    is_bug = eval_metrics.field_accuracy(RECORDS, "is_bug")

    # category: T-1 and T-4 correct; T-2 wrong; T-3 error -> 2/4
    assert category == {"accuracy": 0.5, "correct": 2, "n": 4}
    # urgency: T-1 and T-2 correct; T-4 wrong; T-3 error -> 2/4
    assert urgency == {"accuracy": 0.5, "correct": 2, "n": 4}
    # is_bug: T-1, T-2, T-4 correct; T-3 error -> 3/4
    assert is_bug["accuracy"] == pytest.approx(0.75)
    assert is_bug["correct"] == 3
    assert is_bug["n"] == 4


def test_per_class_category_metrics():
    metrics = eval_metrics.per_class_metrics(RECORDS, "category", eval_metrics.CATEGORY_LABELS)

    billing = metrics["billing"]
    # support 2 (T-1, T-2); TP T-1; FN T-2; FP 0
    assert billing["support"] == 2
    assert billing["tp"] == 1
    assert billing["fp"] == 0
    assert billing["fn"] == 1
    assert billing["precision"] == pytest.approx(1.0)
    assert billing["recall"] == pytest.approx(0.5)
    assert billing["f1"] == pytest.approx(2 / 3)

    api = metrics["api"]
    # support 2 (T-3, T-4); TP T-4; FN T-3 (error); FP T-2
    assert api["support"] == 2
    assert api["tp"] == 1
    assert api["fp"] == 1
    assert api["fn"] == 1
    assert api["precision"] == pytest.approx(0.5)
    assert api["recall"] == pytest.approx(0.5)
    assert api["f1"] == pytest.approx(0.5)

    # unused classes stay at zero
    general = metrics["general"]
    assert general == {
        "tp": 0,
        "fp": 0,
        "fn": 0,
        "support": 0,
        "precision": 0.0,
        "recall": 0.0,
        "f1": 0.0,
    }


def test_per_class_urgency_and_is_bug():
    urgency = eval_metrics.per_class_metrics(RECORDS, "urgency", eval_metrics.URGENCY_LABELS)
    is_bug = eval_metrics.per_class_metrics(RECORDS, "is_bug", eval_metrics.IS_BUG_LABELS)

    # low: support 1 (T-1); TP T-1; FP T-4; FN 0 -> P=0.5, R=1, F1=2/3
    assert urgency["low"]["support"] == 1
    assert urgency["low"]["tp"] == 1
    assert urgency["low"]["fp"] == 1
    assert urgency["low"]["fn"] == 0
    assert urgency["low"]["precision"] == pytest.approx(0.5)
    assert urgency["low"]["recall"] == pytest.approx(1.0)
    assert urgency["low"]["f1"] == pytest.approx(2 / 3)

    # medium: support 2 (T-3, T-4); TP 0; FP 0; FN 2
    assert urgency["medium"]["support"] == 2
    assert urgency["medium"]["tp"] == 0
    assert urgency["medium"]["fp"] == 0
    assert urgency["medium"]["fn"] == 2
    assert urgency["medium"]["precision"] == pytest.approx(0.0)
    assert urgency["medium"]["recall"] == pytest.approx(0.0)
    assert urgency["medium"]["f1"] == pytest.approx(0.0)

    # high: support 1 (T-2); all correct
    assert urgency["high"]["tp"] == 1
    assert urgency["high"]["fp"] == 0
    assert urgency["high"]["fn"] == 0
    assert urgency["high"]["precision"] == pytest.approx(1.0)
    assert urgency["high"]["recall"] == pytest.approx(1.0)
    assert urgency["high"]["f1"] == pytest.approx(1.0)

    # is_bug true: support 1 (T-2); TP 1
    assert is_bug[True]["support"] == 1
    assert is_bug[True]["tp"] == 1
    assert is_bug[True]["fp"] == 0
    assert is_bug[True]["fn"] == 0
    assert is_bug[True]["f1"] == pytest.approx(1.0)

    # is_bug false: support 3 (T-1, T-3, T-4); TP T-1 and T-4; FN T-3; FP 0
    # P=1, R=2/3, F1=0.8
    assert is_bug[False]["support"] == 3
    assert is_bug[False]["tp"] == 2
    assert is_bug[False]["fp"] == 0
    assert is_bug[False]["fn"] == 1
    assert is_bug[False]["precision"] == pytest.approx(1.0)
    assert is_bug[False]["recall"] == pytest.approx(2 / 3)
    assert is_bug[False]["f1"] == pytest.approx(0.8)


def test_category_confusion_and_errors():
    confusion = eval_metrics.confusion_matrix(RECORDS, "category", eval_metrics.CATEGORY_LABELS)

    assert confusion["matrix"]["billing"]["billing"] == 1
    assert confusion["matrix"]["billing"]["api"] == 1
    assert confusion["matrix"]["api"]["api"] == 1
    assert confusion["matrix"]["api"][eval_metrics.ERROR_LABEL] == 1
    assert confusion["matrix"]["billing"][eval_metrics.ERROR_LABEL] == 0

    mismatches = {(item["ticket_id"], item["gold"], item["predicted"]) for item in confusion["mismatches"]}
    assert mismatches == {
        ("T-2", "billing", "api"),
        ("T-3", "api", eval_metrics.ERROR_LABEL),
    }


def test_build_report_metadata_and_error_count():
    report = eval_metrics.build_report(
        RECORDS,
        model_id="gemini-3.5-flash-lite",
        date="2026-11-11T19:00:00-06:00",
        dataset="data/tickets_test.jsonl",
    )
    assert report["model_id"] == "gemini-3.5-flash-lite"
    assert report["date"] == "2026-11-11T19:00:00-06:00"
    assert report["dataset"] == "data/tickets_test.jsonl"
    assert report["n"] == 4
    assert report["n_errors"] == 1
    assert report["error_ticket_ids"] == ["T-3"]
    assert report["per_field_accuracy"]["category"]["accuracy"] == pytest.approx(0.5)
    assert report["per_class"]["is_bug"]["false"]["f1"] == pytest.approx(0.8)
    assert report["category_confusion"]["matrix"]["api"]["(error)"] == 1

    markdown = eval_metrics.render_markdown(report)
    assert "gemini-3.5-flash-lite" in markdown
    assert "Errors: 1" in markdown
    assert "T-3" in markdown
    assert "| category | 0.500 | 2 | 4 |" in markdown


def test_empty_records():
    report = eval_metrics.build_report(
        [],
        model_id="gemini-3.5-flash-lite",
        date="2026-11-11",
        dataset="data/tickets_test.jsonl",
    )
    assert report["n"] == 0
    assert report["n_errors"] == 0
    assert report["per_field_accuracy"]["category"] == {"accuracy": 0.0, "correct": 0, "n": 0}


def test_all_correct():
    records = [
        {
            "ticket_id": "T-1",
            "predicted": {"category": "billing", "urgency": "low", "is_bug": False},
            "gold": {"category": "billing", "urgency": "low", "is_bug": False},
            "error": None,
        }
    ]
    acc = eval_metrics.field_accuracy(records, "category")
    assert acc == {"accuracy": 1.0, "correct": 1, "n": 1}
    confusion = eval_metrics.confusion_matrix(records, "category", eval_metrics.CATEGORY_LABELS)
    assert confusion["mismatches"] == []
