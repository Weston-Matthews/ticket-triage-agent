# ticket-triage-agent verification map

This directory is the maintained source for verifying the user-facing behavior of ticket-triage-agent. Read the index before driving the app, then use the matching feature file as the recipe.

## Baseline preconditions

- Work from the repo root with `.venv/bin/python` after `pip install -r requirements.txt`.
- Set `RUN_ID` and create `/tmp/ticket-triage-verify/$RUN_ID/{evidence,scratch}` with the skill helper `launch`.
- Export empty `GEMINI_API_KEY` and `GOOGLE_API_KEY` so offline drives cannot pick up a local `.env` key.
- Run helper `doctor` and require `"ok": true`.
- Seed data is the committed Fieldline pack: 45 dev tickets, 15 test tickets, `data/taxonomy.yaml`, 21 KB articles.
- Never drive a live Gemini classify/eval unless the user explicitly asked for a keyed run.
- Never write eval outputs to the default `reports/eval_*` paths during verification.

## Driving conventions

- Start every recipe from the baseline state unless its preconditions say otherwise.
- Prefer the real CLI entry points over importing internals, except for the documented `classifier.call_model` stub used to stay offline.
- Treat every command as literal. Keep quoted names and flags unchanged.
- `main.py` has no flags on this checkout. Do not pass `--limit`, `--id`, or `--help` to `main.py`.
- `eval.py` flags are `--data`, `--limit`, `--sleep`, `--predictions`, `--results`, `--fresh`.
- Restore nothing in `data/`; verification does not mutate the ticket pack.
- Do not remove proof artifacts during cleanup.

## Proof and skip reporting

- Capture the user command and the resulting stdout/stderr/exit code, not only a final summary line.
- CLI proof includes the command, stdout, stderr, and exit code.
- File-writing proof includes a second read of the written predictions and reports.
- Offline stub proof includes the skip report: Gemini generate/client call counts, network connect attempts, and recorded sleeps.
- Record the feature ID and entry point used with every artifact.
- Report an unreachable path with the attempted command and the unmet precondition.
- Do not report a skipped entry point as verified through a different path.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections in this order.

1. `Sub-features` lists short IDs with one line for each behavior.
2. `How to get to it (user POV)` lists every user entry point.
3. `Driving it with <harness>` starts with `Preconditions:` and uses labeled bullets that pair each user action with an exact command and observable result.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

Keep implementation details out of the map. Name only user paths, stable handles, required state, commands, and observable proof.

## Features

- [Classify tickets](./classify-tickets.md) covers `python main.py` on the 45-ticket dev split, gold-label printing, the missing-key failure, and the offline `call_model` stub.
- [Evaluate the classifier](./evaluate-classifier.md) covers `python eval.py` flags, held-out test scoring, resume/fresh writes, and isolated report paths.
- [Inspect tickets](./inspect-tickets.md) covers `python ticket_loader.py` printing the dev JSONL without gold labels.
- [Inspect taxonomy](./inspect-taxonomy.md) covers `python load_taxonomy.py` printing the 8 categories and 4 urgency levels.
- [Run offline tests](./run-offline-tests.md) covers `pytest` as the documented no-key regression path (88 tests, 6 files).
