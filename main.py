# main.py

import argparse
import sys
import time
from pathlib import Path

import ticket_loader
import load_taxonomy as taxonomy
import classifier


def _bool_str(value: bool) -> str:
    return "true" if value else "false"


def _truncate_body(body: str, max_length: int = 160) -> str:
    collapsed = " ".join(body.split())
    if len(collapsed) > max_length:
        return collapsed[:max_length] + "..."
    return collapsed


def _print_ticket_result(ticket, result) -> None:
    header = f"── {ticket.id} "
    bar = "─" * max(0, 40 - len(ticket.id))
    print(header + bar)
    print(f"Subject: {ticket.subject}")
    print(f"Body: {_truncate_body(ticket.body)}")
    print()
    print(f"{'':16}{'Predicted':>22}{'Gold':>16}")
    print(
        f"{'category':16}"
        f"{result.category + ' (' + f'{result.category_confidence:.2f}' + ')':>22}"
        f"{ticket.labels.category:>16}"
    )
    print(
        f"{'urgency':16}"
        f"{result.urgency + ' (' + f'{result.urgency_confidence:.2f}' + ')':>22}"
        f"{ticket.labels.urgency:>16}"
    )
    print(
        f"{'is_bug':16}"
        f"{_bool_str(result.is_bug) + ' (' + f'{result.is_bug_confidence:.2f}' + ')':>22}"
        f"{_bool_str(ticket.labels.is_bug):>16}"
    )
    print()
    print(f"Rationale: {result.rationale}")
    print()


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Classify support tickets.")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Classify only the first N tickets after other filters.",
    )
    parser.add_argument(
        "--id",
        dest="ticket_id",
        default=None,
        help="Classify only this ticket id.",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=6.0,
        help="Seconds between API calls (default: 6.0).",
    )
    return parser.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)

    script_path = Path(__file__).parent
    tickets = ticket_loader.load_tickets(script_path / "data" / "tickets_dev.jsonl")

    if args.ticket_id is not None:
        tickets = [t for t in tickets if t.id == args.ticket_id]
        if not tickets:
            print(f"Error: no ticket found with id '{args.ticket_id}'.", file=sys.stderr)
            raise SystemExit(1)

    if args.limit is not None:
        tickets = tickets[: args.limit]

    categories, urgency_levels = taxonomy.load_taxonomy()

    for i, ticket in enumerate(tickets):
        if i > 0:
            time.sleep(args.sleep)
        result = classifier.classify(ticket, categories, urgency_levels)
        _print_ticket_result(ticket, result)

    print("All done!")


if __name__ == "__main__":
    main()
