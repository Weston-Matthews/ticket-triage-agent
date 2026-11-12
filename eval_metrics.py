# eval_metrics.py
# Pure scoring for the held-out classifier eval. No model calls.

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence

from schemas import CategoryId, UrgencyId

FIELDS = ("category", "urgency", "is_bug")
CATEGORY_LABELS = list(CategoryId.__args__)
URGENCY_LABELS = list(UrgencyId.__args__)
IS_BUG_LABELS = (True, False)
ERROR_LABEL = "(error)"


def is_error(record: Dict[str, Any]) -> bool:
    return bool(record.get("error")) or record.get("predicted") is None


def _prf(tp: int, fp: int, fn: int) -> Dict[str, float]:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def field_accuracy(records: Sequence[Dict[str, Any]], field: str) -> Dict[str, Any]:
    n = len(records)
    correct = 0
    for record in records:
        if is_error(record):
            continue
        if record["predicted"][field] == record["gold"][field]:
            correct += 1
    return {
        "accuracy": (correct / n) if n else 0.0,
        "correct": correct,
        "n": n,
    }


def per_class_metrics(
    records: Sequence[Dict[str, Any]],
    field: str,
    labels: Sequence[Any],
) -> Dict[Any, Dict[str, Any]]:
    stats = {label: {"tp": 0, "fp": 0, "fn": 0, "support": 0} for label in labels}

    def bucket(label: Any) -> Dict[str, int]:
        if label not in stats:
            stats[label] = {"tp": 0, "fp": 0, "fn": 0, "support": 0}
        return stats[label]

    for record in records:
        gold = record["gold"][field]
        bucket(gold)["support"] += 1
        if is_error(record):
            bucket(gold)["fn"] += 1
            continue
        predicted = record["predicted"][field]
        if predicted == gold:
            bucket(gold)["tp"] += 1
        else:
            bucket(gold)["fn"] += 1
            bucket(predicted)["fp"] += 1

    results: Dict[Any, Dict[str, Any]] = {}
    for label, counts in stats.items():
        results[label] = dict(counts)
        results[label].update(_prf(counts["tp"], counts["fp"], counts["fn"]))
    return results


def confusion_matrix(
    records: Sequence[Dict[str, Any]],
    field: str,
    labels: Sequence[Any],
) -> Dict[str, Any]:
    predicted_labels: List[Any] = list(labels) + [ERROR_LABEL]
    matrix = {gold: {pred: 0 for pred in predicted_labels} for gold in labels}
    mismatches = []

    def ensure_gold(label: Any) -> Dict[str, int]:
        if label not in matrix:
            matrix[label] = {pred: 0 for pred in predicted_labels}
        return matrix[label]

    def ensure_pred(label: Any) -> None:
        if label in predicted_labels:
            return
        predicted_labels.append(label)
        for row in matrix.values():
            row[label] = 0

    for record in records:
        gold = record["gold"][field]
        row = ensure_gold(gold)
        if is_error(record):
            predicted = ERROR_LABEL
        else:
            predicted = record["predicted"][field]
            ensure_pred(predicted)
            row = ensure_gold(gold)
        row[predicted] = row.get(predicted, 0) + 1
        if predicted != gold:
            mismatches.append({
                "ticket_id": record.get("ticket_id"),
                "gold": gold,
                "predicted": predicted,
            })

    return {
        "gold_labels": [label for label in list(labels) + [g for g in matrix if g not in labels]],
        "predicted_labels": predicted_labels,
        "matrix": matrix,
        "mismatches": mismatches,
    }


def error_ticket_ids(records: Sequence[Dict[str, Any]]) -> List[str]:
    return [record["ticket_id"] for record in records if is_error(record)]


def _label_key(label: Any) -> str:
    if label is True:
        return "true"
    if label is False:
        return "false"
    return str(label)


def _jsonable_class_metrics(metrics: Dict[Any, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {_label_key(label): values for label, values in metrics.items()}


def _jsonable_confusion(confusion: Dict[str, Any]) -> Dict[str, Any]:
    matrix = {}
    for gold, row in confusion["matrix"].items():
        matrix[_label_key(gold)] = {_label_key(pred): count for pred, count in row.items()}
    mismatches = []
    for item in confusion["mismatches"]:
        mismatches.append({
            "ticket_id": item["ticket_id"],
            "gold": _label_key(item["gold"]) if isinstance(item["gold"], bool) else item["gold"],
            "predicted": _label_key(item["predicted"]) if isinstance(item["predicted"], bool) else item["predicted"],
        })
    return {
        "gold_labels": [_label_key(label) for label in confusion["gold_labels"]],
        "predicted_labels": [_label_key(label) for label in confusion["predicted_labels"]],
        "matrix": matrix,
        "mismatches": mismatches,
    }


def build_report(
    records: Sequence[Dict[str, Any]],
    *,
    model_id: str,
    date: str,
    dataset: str,
) -> Dict[str, Any]:
    errors = error_ticket_ids(records)
    return {
        "model_id": model_id,
        "date": date,
        "n": len(records),
        "n_errors": len(errors),
        "error_ticket_ids": errors,
        "dataset": dataset,
        "per_field_accuracy": {field: field_accuracy(records, field) for field in FIELDS},
        "per_class": {
            "category": _jsonable_class_metrics(per_class_metrics(records, "category", CATEGORY_LABELS)),
            "urgency": _jsonable_class_metrics(per_class_metrics(records, "urgency", URGENCY_LABELS)),
            "is_bug": _jsonable_class_metrics(per_class_metrics(records, "is_bug", IS_BUG_LABELS)),
        },
        "category_confusion": _jsonable_confusion(confusion_matrix(records, "category", CATEGORY_LABELS)),
    }


def _fmt(value: float) -> str:
    return f"{value:.3f}"


def _markdown_table(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def _class_rows(metrics: Dict[str, Dict[str, Any]], labels: Sequence[Any]) -> List[List[Any]]:
    rows = []
    ordered = [_label_key(label) for label in labels]
    for key in list(ordered) + [k for k in metrics if k not in ordered]:
        stats = metrics[key]
        rows.append([
            key,
            _fmt(stats["precision"]),
            _fmt(stats["recall"]),
            _fmt(stats["f1"]),
            stats["support"],
        ])
    return rows


def render_markdown(report: Dict[str, Any]) -> str:
    field_rows = []
    for field, stats in report["per_field_accuracy"].items():
        field_rows.append([field, _fmt(stats["accuracy"]), stats["correct"], stats["n"]])

    confusion = report["category_confusion"]
    pred_labels = confusion["predicted_labels"]
    conf_headers = ["gold \\ pred"] + pred_labels
    conf_rows = []
    for gold in confusion["gold_labels"]:
        row = [gold]
        counts = confusion["matrix"].get(gold, {})
        for pred in pred_labels:
            row.append(counts.get(pred, 0))
        conf_rows.append(row)

    mismatch_lines = []
    for item in confusion["mismatches"]:
        mismatch_lines.append(
            f"- {item['ticket_id']}: gold={item['gold']}, predicted={item['predicted']}"
        )
    if not mismatch_lines:
        mismatch_lines = ["- none"]

    error_ids = report["error_ticket_ids"]
    error_line = ", ".join(error_ids) if error_ids else "none"

    parts = [
        "# Held-out classifier evaluation",
        "",
        f"- Model: `{report['model_id']}`",
        f"- Date: {report['date']}",
        f"- Dataset: `{report['dataset']}`",
        f"- n: {report['n']}",
        f"- Errors: {report['n_errors']} (counted as wrong; ticket ids: {error_line})",
        "",
        "## Per-field accuracy",
        "",
        _markdown_table(["Field", "Accuracy", "Correct", "n"], field_rows),
        "",
        "## Per-class precision / recall / F1",
        "",
        "### category",
        "",
        _markdown_table(
            ["Class", "Precision", "Recall", "F1", "Support"],
            _class_rows(report["per_class"]["category"], CATEGORY_LABELS),
        ),
        "",
        "### urgency",
        "",
        _markdown_table(
            ["Class", "Precision", "Recall", "F1", "Support"],
            _class_rows(report["per_class"]["urgency"], URGENCY_LABELS),
        ),
        "",
        "### is_bug",
        "",
        _markdown_table(
            ["Class", "Precision", "Recall", "F1", "Support"],
            _class_rows(report["per_class"]["is_bug"], IS_BUG_LABELS),
        ),
        "",
        "## Category confusion",
        "",
        _markdown_table(conf_headers, conf_rows),
        "",
        "Mismatches (including errors):",
        "",
        "\n".join(mismatch_lines),
        "",
    ]
    return "\n".join(parts)
