# eval.py
# Held-out evaluation for the ticket classifier. Uses tickets_test.jsonl only
# by default — never iterate on this split.

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import classifier
import eval_metrics
import load_taxonomy as taxonomy
import ticket_loader

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / "data" / "tickets_test.jsonl"
DEFAULT_PREDICTIONS = ROOT / "reports" / "eval_predictions.jsonl"
DEFAULT_RESULTS = ROOT / "reports" / "eval_results"


def gold_dict(ticket: ticket_loader.Ticket) -> Dict[str, Any]:
    labels = ticket.labels
    return {
        "category": labels.category,
        "urgency": labels.urgency,
        "is_bug": labels.is_bug,
    }


def is_complete(record: Optional[Dict[str, Any]]) -> bool:
    if not record:
        return False
    return record.get("predicted") is not None and not record.get("error")


def load_prediction_records(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    records = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                print(f"Skipping bad predictions line {line_number}: {exc}")
    return records


def write_prediction_records(path: Path, records: Sequence[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    tmp.replace(path)


def ordered_records(
    tickets: Sequence[ticket_loader.Ticket],
    by_id: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    seen = set()
    records = []
    for ticket in tickets:
        if ticket.id in by_id:
            records.append(by_id[ticket.id])
            seen.add(ticket.id)
    for ticket_id, record in by_id.items():
        if ticket_id not in seen:
            records.append(record)
    return records


def classify_one(
    ticket: ticket_loader.Ticket,
    categories,
    urgency_levels,
) -> Dict[str, Any]:
    if ticket.labels is None:
        return {
            "ticket_id": ticket.id,
            "predicted": None,
            "gold": None,
            "error": "Missing gold labels",
        }
    gold = gold_dict(ticket)
    try:
        result = classifier.classify(ticket, categories, urgency_levels)
        return {
            "ticket_id": ticket.id,
            "predicted": result.model_dump(),
            "gold": gold,
            "error": None,
        }
    except Exception as exc:
        return {
            "ticket_id": ticket.id,
            "predicted": None,
            "gold": gold,
            "error": f"{type(exc).__name__}: {exc}",
        }


def run_eval(
    tickets: Sequence[ticket_loader.Ticket],
    *,
    predictions_path: Path,
    results_prefix: Path,
    sleep: float = 0.0,
    fresh: bool = False,
    classify_fn: Optional[Callable[..., Dict[str, Any]]] = None,
    categories=None,
    urgency_levels=None,
    model_id: Optional[str] = None,
    date: Optional[str] = None,
    dataset: str = "data/tickets_test.jsonl",
) -> Dict[str, Any]:
    """Classify each ticket, write predictions incrementally, and score the run.

    Successful rows in an existing predictions file are skipped so a free-tier
    quota stop can be resumed. Rows that previously errored are retried.
    """
    classify_fn = classify_fn or classify_one
    model_id = model_id or classifier.MODEL
    date = date or datetime.now().astimezone().isoformat(timespec="seconds")

    by_id: Dict[str, Dict[str, Any]] = {}
    if not fresh and predictions_path.exists():
        for record in load_prediction_records(predictions_path):
            ticket_id = record.get("ticket_id")
            if ticket_id:
                by_id[ticket_id] = record

    made_call = False
    for ticket in tickets:
        if is_complete(by_id.get(ticket.id)):
            print(f"{ticket.id}: skipped (already complete)")
            continue
        if sleep and made_call:
            time.sleep(sleep)
        print(f"{ticket.id}: classifying...")
        by_id[ticket.id] = classify_fn(ticket, categories, urgency_levels)
        write_prediction_records(predictions_path, ordered_records(tickets, by_id))
        made_call = True
        record = by_id[ticket.id]
        if record.get("error"):
            print(f"{ticket.id}: ERROR {record['error']}")
        else:
            predicted = record["predicted"]
            print(
                f"{ticket.id}: "
                f"category={predicted['category']} "
                f"urgency={predicted['urgency']} "
                f"is_bug={predicted['is_bug']}"
            )

    scored = [by_id[ticket.id] for ticket in tickets]
    write_prediction_records(predictions_path, ordered_records(tickets, by_id))
    report = eval_metrics.build_report(
        scored,
        model_id=model_id,
        date=date,
        dataset=dataset,
    )

    results_prefix = Path(results_prefix)
    if results_prefix.suffix in {".json", ".md"}:
        results_prefix = results_prefix.with_suffix("")
    json_path = results_prefix.with_suffix(".json")
    md_path = results_prefix.with_suffix(".md")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    markdown = eval_metrics.render_markdown(report)
    md_path.write_text(markdown, encoding="utf-8")
    report["_predictions_path"] = str(predictions_path)
    report["_results_json"] = str(json_path)
    report["_results_md"] = str(md_path)
    return report


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the held-out classifier evaluation on tickets_test.jsonl."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA,
        help="Labeled JSONL (default: data/tickets_test.jsonl). Use the test split for reported numbers.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Score only the first N tickets (useful for a smoke test).",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=6.0,
        help="Seconds to wait between API calls (default: 6, free-tier friendly).",
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        default=DEFAULT_PREDICTIONS,
        help="Predictions JSONL path. Existing successful rows are resumed.",
    )
    parser.add_argument(
        "--results",
        type=Path,
        default=DEFAULT_RESULTS,
        help="Results path prefix (writes .json and .md).",
    )
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Ignore any existing predictions file and start over.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    args = parse_args(argv)
    data_path = args.data
    if "tickets_dev" in data_path.name:
        print(
            "Warning: tickets_dev.jsonl is for prompt iteration. "
            "Reported numbers should come from tickets_test.jsonl."
        )
    tickets = ticket_loader.load_tickets(data_path)
    if args.limit is not None:
        tickets = tickets[: args.limit]
    if not tickets:
        raise SystemExit(f"No tickets loaded from {data_path}")

    categories, urgency_levels = taxonomy.load_taxonomy()
    try:
        dataset = str(data_path.relative_to(ROOT))
    except ValueError:
        dataset = str(data_path)

    report = run_eval(
        tickets,
        predictions_path=args.predictions,
        results_prefix=args.results,
        sleep=args.sleep,
        fresh=args.fresh,
        categories=categories,
        urgency_levels=urgency_levels,
        dataset=dataset,
    )
    print()
    print(Path(report["_results_md"]).read_text(encoding="utf-8"))
    print(f"Predictions: {report['_predictions_path']}")
    print(f"Results JSON: {report['_results_json']}")
    print(f"Results MD:   {report['_results_md']}")
    return report


if __name__ == "__main__":
    main()
