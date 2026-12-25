# Inspect tickets

Inspect tickets lets a user print the labeled dev JSONL as prompt-shaped ticket text (id, plan, channel, subject, body) without calling Gemini.

## Sub-features

- `tickets-load-dev` reads `data/tickets_dev.jsonl` (45 tickets).
- `tickets-print` prints `=== TICKETS ===` and each ticket's prompt view.
- `tickets-hide-labels` omits gold labels from the printed prompt view.

## How to get to it (user POV)

- Run `python ticket_loader.py` from the repo root.
- The classifier itself reads the same file when you run `python main.py`.

## Driving it with the ticket-triage CLI

Preconditions:

- Doctor reports `"ok": true`.
- No API key is required.

- **Print dev tickets.** Run `.venv/bin/python ticket_loader.py`, or capture it through `.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" loaders`. Exit code `0`. Stdout starts with `=== TICKETS ===`, includes `Ticket ID: T-001` and subject `Charged twice this month??`, and contains 45 `Ticket ID: ` lines.
- **Labels stay out of the prompt view.** The printed ticket text includes `Plan:`, `Channel:`, `Subject:`, and `Body:` and does not include `Needs a Human:`.
- **Proof.** `evidence/loaders/tickets/stdout.txt`, `stderr.txt`, `exit.json`, plus `evidence/loaders/proof.json` with `"ok": true`.

## Gotchas

- `ticket_loader.py` always loads the dev split. It has no CLI flags for the test split or a single id.
- Gold labels exist on the `Ticket` object but `Ticket.to_prompt()` / `__str__` omit them. Seeing labels in this CLI output is a leak.
- Bad JSONL lines print `Bad line:` and are skipped rather than aborting the load.
- This command does not classify. A successful print is not classifier proof.
