# Evaluate the classifier

Evaluate the classifier lets a user score predictions against the held-out test split, resume a partial run, and read accuracy, per-class metrics, and a category confusion matrix from JSON and Markdown reports.

## Sub-features

- `eval-help` prints the real argparse usage.
- `eval-default-test-split` scores `data/tickets_test.jsonl` unless `--data` is set.
- `eval-limit` scores only the first N tickets.
- `eval-sleep` waits between API calls (default 6 seconds).
- `eval-write` writes predictions JSONL plus results `.json` and `.md`.
- `eval-resume` skips successful prediction rows and retries previous errors unless `--fresh` is set.
- `eval-dev-warning` warns when `--data` points at `tickets_dev.jsonl`.

## How to get to it (user POV)

- Run `python eval.py` for the full held-out eval (needs a Gemini key; default sleep 6).
- Run `python eval.py --help` to see flags.
- Smoke-test with `python eval.py --limit 2 --sleep 0 --predictions <path> --results <prefix> --fresh`.
- Point `--data` at another labeled JSONL only when you intend to; reported numbers belong on the test split.

## Driving it with the ticket-triage CLI

Preconditions:

- Doctor reports `"ok": true`.
- Empty API keys are exported for the offline drive.
- Scratch eval outputs go under `/tmp/ticket-triage-verify/$RUN_ID/scratch/eval/`, never `reports/`.
- First two test ticket ids are `T-002` and `T-008`.

- **Help.** Run `.venv/bin/python eval.py --help`. Exit code `0`. Stdout lists `--data`, `--limit`, `--sleep`, `--predictions`, `--results`, and `--fresh`.
- **Offline limited eval.** Run `.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" eval --limit 2`. Exit code `0`. The helper invokes `eval.main` with `--data data/tickets_test.jsonl --limit 2 --sleep 0 --predictions <scratch>/eval_predictions.jsonl --results <scratch>/eval_results --fresh` and `classifier.call_model` stubbed.
- **Observe writes.** `evidence/eval/eval_predictions.jsonl` has two rows, ids `T-002` then `T-008`. `evidence/eval/eval_results.json` has `"n": 2` and `"n_errors": 0`. `evidence/eval/eval_results.md` contains `Held-out classifier evaluation`. Stdout contains `Results JSON:` and `Results MD:`.
- **Skip observation.** `evidence/eval/skip-report.json` shows `stub_call_count` `2`, `generate_content_calls` `0`, `get_client_calls` `0`, `network_connect_attempts` `[]`. Repo `reports/` still has no `eval_predictions.jsonl` or `eval_results.json`.
- **Proof.** Keep `evidence/eval/proof.json` with `"ok": true`. Stub accuracy is not a Gemini score.

## Gotchas

- Default `--predictions` / `--results` write `reports/eval_predictions.jsonl`, `reports/eval_results.json`, and `reports/eval_results.md`. Those files are gitignored; still keep verification writes out of `reports/`.
- Re-running without `--fresh` resumes successful rows and will not re-call the model for them. A resume proof needs a pre-seeded predictions file; the default helper drive uses `--fresh`.
- `--sleep` defaults to `6.0`. A live 15-ticket eval waits between calls.
- Passing `--data data/tickets_dev.jsonl` prints `Warning: tickets_dev.jsonl is for prompt iteration.`
- `eval.py --limit` is real. `main.py --limit` is not.
- The current eval scores category, urgency, and `is_bug` only. It does not score `needs_human`, retrieval, or reply quality.
