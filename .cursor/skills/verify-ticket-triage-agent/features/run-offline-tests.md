# Run offline tests

Run offline tests lets a developer prove classifier, retry, loader, eval, and metrics behavior with mocked model calls and no Gemini API key.

## Sub-features

- `pytest-collect` finds 88 tests in 6 files under `tests/`.
- `pytest-run` executes the suite with `pythonpath = .` from `pytest.ini`.
- `pytest-mocked-main` covers `main.py` via `runpy` with `classifier.classify` patched.
- `pytest-mocked-eval` covers resume, `--limit`, `--fresh`, and report writes with a fake `classify_fn` / `classify_one`.

## How to get to it (user POV)

- From the repo root, after installing requirements, run `pytest` or `python -m pytest`.
- README documents this as the no-key path.

## Driving it with the ticket-triage CLI

Preconditions:

- Doctor reports `"ok": true` and `pytest --collect-only` already showed 88 tests.
- Empty API keys are exported.
- No Gemini network access is required.

- **Collect.** Run `.venv/bin/python -m pytest --collect-only -q`. Exit code `0`. Summary includes `88 tests collected`.
- **Run.** Run `.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" pytest`. Exit code `0`. `evidence/pytest/stdout.txt` ends with a line containing `88 passed`.
- **Proof.** Keep `evidence/pytest/proof.json` with `"ok": true` and `"passed_88": true`.

## Gotchas

- This checkout has **6** test files, not 7: `test_classifier_extra.py`, `test_eval.py`, `test_load_taxonomy.py`, `test_main.py`, `test_metrics.py`, `test_retries.py`. A leftover root `test_loader.py` was removed earlier and is not part of the suite.
- Tests mock the model. Passing pytest does not prove a live Gemini call, and it does not replace driving `python main.py` / `python eval.py`.
- `tests/test_main.py` patches `classifier.classify` and `time.sleep`. That is the test harness, not the user CLI.
- Do not add an API key to make pytest pass. The suite deletes key env vars in classifier tests.
