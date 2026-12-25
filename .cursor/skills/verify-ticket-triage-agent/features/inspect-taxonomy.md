# Inspect taxonomy

Inspect taxonomy lets a user print the Fieldline category and urgency definitions that the classifier prompt is built from.

## Sub-features

- `taxonomy-categories` prints the 8 category ids, names, descriptions, examples, and owner teams.
- `taxonomy-urgency` prints the 4 urgency ids, ranks, definitions, examples, and target response times.
- `taxonomy-offline` runs with no API key and no model call.

## How to get to it (user POV)

- Run `python load_taxonomy.py` from the repo root.
- The same file is loaded automatically by `python main.py` and `python eval.py`.

## Driving it with the ticket-triage CLI

Preconditions:

- Doctor reports `"ok": true`.
- `data/taxonomy.yaml` is present.
- No API key is required.

- **Print taxonomy.** Run `.venv/bin/python load_taxonomy.py`, or capture it through `.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" loaders`. Exit code `0`. Stdout contains `=== CATEGORIES ===` and `=== URGENCY LEVELS ===`.
- **Category handles.** Stdout includes `[billing] Billing and subscription`, `[account_access]`, `[integrations]`, `[scheduling]`, `[mobile_app]`, `[data_import]`, `[api]`, and `[general]`.
- **Urgency handles.** Stdout includes `[LOW] (rank 1)`, `[MEDIUM] (rank 2)`, `[HIGH] (rank 3)`, and `[CRITICAL] (rank 4)`.
- **Proof.** `evidence/loaders/taxonomy/stdout.txt`, `stderr.txt`, `exit.json`, plus `evidence/loaders/proof.json` with `"ok": true`.

## Gotchas

- `load_taxonomy.py` always reads `data/taxonomy.yaml` next to the module. There is no `--path` flag.
- Escalation rules and `bug_severity` live in the YAML but are not printed by this CLI and are unused by the current classifier/eval.
- `is_bug` is not a taxonomy category. Do not look for a `bug` category id.
- A successful taxonomy print does not prove classification.
