---
name: verify-ticket-triage-agent
description: Drive ticket-triage-agent, the Fieldline support-ticket classifier CLI (`python main.py`, `python eval.py`, ticket/taxonomy loaders, and pytest), and capture offline proof. Use when verifying classifier, eval, loader, or test-suite behavior without a Gemini API key or live network calls.
---

# Verify ticket-triage-agent

This skill is for agents. Read it cold, then follow Launch → Doctor → Drive → Evidence → Cleanup. The user-facing surfaces are short-lived Python CLIs in the repo root. There is no web UI, HTTP server, webhook, or long-running process.

Implemented today:

- `python main.py` classifies every ticket in `data/tickets_dev.jsonl` (45 rows) with Gemini and prints the prediction next to gold labels.
- `python eval.py` scores `data/tickets_test.jsonl` (15 rows) and writes predictions plus JSON/Markdown reports.
- `python ticket_loader.py` prints the dev tickets.
- `python load_taxonomy.py` prints the 8 categories and 4 urgency levels.
- `pytest` runs 88 mocked tests across 6 files under `tests/`.

Not implemented (do not try to drive these): prompt-injection screening, PII redaction, KB retrieval, reply drafting, bug-report writing, routing, the planned `triage/` package, and `data/sample_outputs/*.json`. Those files are design targets only.

Default verification is **offline**. Live Gemini calls need `GEMINI_API_KEY` or `GOOGLE_API_KEY` and make paid/quota network requests. Do not require a real key. The production isolation boundary is `classifier.call_model` (`classifier.py`: "The only function that talks to Gemini"). Offline drives stub that function with deterministic JSON, then **observe** what the stub skipped: `_generate_content` call count, `_get_client` call count, and outbound `socket.connect` attempts.

There is no app dry-run flag. `python eval.py --help` is safe. `python main.py --help` is **not** a help flag on this checkout: `main.py` has no argparse, so `--help` starts classification of T-001.

Two eval runs can run side by side if they write different `--predictions` / `--results` paths. `main.py` only reads repo data and prints stdout, so two classify runs can overlap. Never write verification eval output to the default `reports/` paths.

## Launch

From an empty checkout, with no `.venv` and no `.env`:

```bash
cd /workspace   # repo root; use the actual checkout path
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" launch
```

If `python3 -m venv` fails because `ensurepip` is missing, install the matching `python3-venv` package, then recreate `.venv`. Do not skip the venv and do not use a global interpreter for drives.

Launch does **not** start a server. Ready means:

1. `.venv/bin/python` exists.
2. `launch` printed JSON with `evidence_dir` = `/tmp/ticket-triage-verify/$RUN_ID/evidence`.
3. Doctor (below) exits 0.

Seed data is already in the repo: `data/tickets_dev.jsonl`, `data/tickets_test.jsonl`, `data/taxonomy.yaml`, and 21 files in `data/kb/`. `reports/` starts with only `.gitkeep`. No migrations.

Force keys empty for every offline command so a local `.env` cannot silently enable Gemini (`classifier.py` calls `load_dotenv()`, which does not override variables already in the environment):

```bash
export GEMINI_API_KEY=
export GOOGLE_API_KEY=
```

Teardown of a launch is Cleanup. There is no PID to keep alive between drives. Start each drive as its own process.

## Doctor

Read-only. Run this first whenever anything looks off, and always before Drive:

```bash
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" doctor
```

Worth driving only when the command exits 0 and `/tmp/ticket-triage-verify/$RUN_ID/evidence/doctor.json` has `"ok": true`. Doctor checks Python 3.10+, required files, 45/15/60 ticket counts, 21 KB articles, imports (`pytest`, `pydantic`, `yaml`, `dotenv`, `google.genai`), taxonomy ids, `classifier.MODEL`, and `pytest --collect-only` reporting 88 tests. It records whether API-key env vars or `.env` are present; it never prints key values. It does not call Gemini.

If doctor fails, stop. Fix deps or the checkout. Do not drive a broken instance.

## Drive

Harness: the repo CLIs, plus `scripts/verify_cli.py` for offline stubbing, skip observation, and evidence capture. Read `features/README.md`, then the matching feature file. Drive the real entry point named there.

Exact helper invocations:

```bash
# Classify all 45 dev tickets through main.py with call_model stubbed
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" classify

# Real unstubbed main.py with empty keys (must fail on T-001, no Gemini HTTP)
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" missing-key

# Held-out eval CLI, first 2 test tickets, isolated output paths
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" eval --limit 2

# Loader CLIs (already offline; no model)
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" loaders

# Mocked unit/integration suite
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" pytest
```

Direct CLI recipes (same surfaces a user runs):

```bash
.venv/bin/python ticket_loader.py
.venv/bin/python load_taxonomy.py
.venv/bin/python eval.py --help
.venv/bin/python -m pytest -q
```

Live `python main.py` or `python eval.py` is allowed only when the user explicitly wants a keyed Gemini run. That path is out of scope for default verification.

What the offline classify/eval stub skips, and how to confirm it:

| Skipped | How the helper proves the skip |
|---|---|
| Gemini `generate_content` HTTP | `_generate_content` is replaced with a fail-closed stub; proof requires `generate_content_calls == 0` |
| API key / client construction | `_get_client` is fail-closed; proof requires `get_client_calls == 0` |
| Any outbound TCP | `socket.connect` is blocked; proof requires `network_connect_attempts == []` |
| Wall-clock `time.sleep` | sleeps are recorded, not waited; classify proof requires 45 recorded `6`s requests |
| Default `reports/eval_*` writes | eval drive passes `--predictions` / `--results` under `/tmp/.../scratch/eval` and checks repo `reports/` still has no eval outputs |

What the stub still exercises: ticket load, taxonomy load, `build_prompt`, `classify` schema parse, `main.py` print loop, `eval.py` argparse, incremental prediction writes, and metrics rendering.

Stub predictions are fixtures (`category=billing`, `urgency=low`, `is_bug=false`). They prove plumbing, not Gemini quality. Do not treat stub accuracy as a model score.

## Evidence

Write every artifact under `/tmp/ticket-triage-verify/$RUN_ID/evidence/`. Do not put proof files in the git working tree.

| Drive | Capture |
|---|---|
| launch | `evidence/launch.json` |
| doctor | `evidence/doctor.json` |
| classify | `evidence/classify/stdout.txt`, `stderr.txt`, `proof.json`, `skip-report.json` |
| missing-key | `evidence/missing-key/stdout.txt`, `stderr.txt`, `proof.json` |
| eval | `evidence/eval/stdout.txt`, `stderr.txt`, `proof.json`, `skip-report.json`, copied `eval_predictions.jsonl`, `eval_results.json`, `eval_results.md` |
| loaders | `evidence/loaders/tickets/{stdout,stderr,exit}.txt/json`, `evidence/loaders/taxonomy/...`, `evidence/loaders/proof.json` |
| pytest | `evidence/pytest/stdout.txt`, `stderr.txt`, `proof.json` |
| cleanup | `evidence/cleanup.json` |

Proof standards:

- Exercise the real user CLI (`main.py`, `eval.py`, `ticket_loader.py`, `load_taxonomy.py`, `pytest`), not a rewritten classifier.
- Capture the command, stdout, stderr, and exit code, plus files the command wrote.
- For mutations (eval predictions/results), keep a second read of the written files.
- Offline mocks are allowed only at `classifier.call_model`, the boundary the app already uses for Gemini. After a stubbed drive, verify the skip table above by observation, not by trusting the helper's name.
- Record the feature id with every proof JSON (`classify-tickets`, `evaluate-classifier`, `inspect-tickets`, `inspect-taxonomy`, `run-offline-tests`).
- If a path is unreachable, record the attempted command and the unmet precondition. Do not mark a different entry point as covering it.

Classify proof is enough only when stdout contains 45 `Ticket: ` headers, `=== CORRECT LABELS ===`, stub `Category: billing`, and a final `All done!`, and skip-report shows 45 stub calls, 45 six-second sleep requests, zero Gemini client/generate calls, and zero network connects.

Eval proof is enough only when `--limit 2` yields `n=2`, `n_errors=0`, two prediction rows for the first test ids (`T-002`, `T-008`), JSON+MD reports, and repo `reports/` still has no `eval_results.json` / `eval_predictions.jsonl`.

## Cleanup

```bash
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" cleanup
```

Cleanup deletes `/tmp/ticket-triage-verify/$RUN_ID/scratch` only. It never deletes `/tmp/ticket-triage-verify/$RUN_ID/evidence`. After cleanup, confirm `evidence/cleanup.json` has `"evidence_still_present": true` and that the proof files from the drive still exist.

There is no server to kill. Do not `pkill python`. Do not delete `.venv` unless this run created it and the user asked for a full teardown. Do not delete a user's `.env`. Do not remove `reports/.gitkeep`. If a failed eval wrote into repo `reports/`, delete only the generated `reports/eval_*` files from this run.

Leave evidence in `/tmp` for the reviewer. Do not commit `/tmp` artifacts or `.venv`.

## Helpers

Executable helper: `.cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py`

```bash
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --help
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" launch
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" doctor
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" classify
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" missing-key
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" eval --limit 2
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" loaders
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" pytest
.venv/bin/python .cursor/skills/verify-ticket-triage-agent/scripts/verify_cli.py --run-id "$RUN_ID" cleanup
```

`--run-id` defaults to `RUN_ID` or a UTC timestamp. Pass the same id through launch, doctor, drive, and cleanup so evidence stays in one directory.

Feature map: `features/README.md`.
