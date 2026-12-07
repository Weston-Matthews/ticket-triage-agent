# Ticket Triage Agent

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)

A support-ticket classifier (Gemini) that assigns category, urgency, and a bug flag, with a held-out evaluation harness.

Classifier + eval on a 60-ticket synthetic Fieldline set; retrieval, drafting, and routing are designed, not built.

![Classifier demo: one ticket, prediction, and gold labels](docs/demo.png)

## Example

**Ticket T-001** (`data/tickets_dev.jsonl`):

- **Subject:** Charged twice this month??
- **Body excerpt:** Hi, I see two charges from Fieldline on my card this month, one for $13.00 on the 12th and one for $117.00 on the 1st. We're on Pro with 3 users. Why am I being charged twice? Did something go wrong?

**CLI output** from `python main.py --limit 1` (model: `gemini-3.5-flash-lite`):

```
── T-001 ───────────────────────────────────
Subject: Charged twice this month??
Body: Hi, I see two charges from Fieldline on my card this month, one for $13.00 on the 12th and one for $117.00 on the 1st. We're on Pro with 3 users. Why am I being...

                             Predicted            Gold
category                billing (0.98)         billing
urgency                     low (0.95)             low
is_bug                    false (0.90)           false

Rationale: The customer is inquiring about two separate charges on their credit card and asking for clarification on their billing statement. This is a standard billing inquiry with no service interruption or account lock-out imminent.

All done!
```

## Latest held-out results

Model: `gemini-3.5-flash-lite` · Dataset: `data/tickets_test.jsonl` · n=15 · Date: 2026-12-06T19:16:35-06:00

| Field | Accuracy | Correct |
| --- | --- | --- |
| category | 1.000 | 15/15 |
| urgency | 0.600 | 9/15 |
| is_bug | 0.867 | 13/15 |

Full tables (per-class precision/recall/F1 and the category confusion matrix) are in [docs/eval_results.md](docs/eval_results.md).

## What it does

- **Classifies tickets** — reads labeled tickets from JSONL, builds a taxonomy-driven prompt, and calls Gemini (`gemini-3.5-flash-lite` via the `google-genai` SDK) to produce a structured `Classification`: category, urgency, `is_bug` flag, confidence scores, and a rationale.
- **8 categories:** `billing`, `account_access`, `integrations`, `scheduling`, `mobile_app`, `data_import`, `api`, `general`
- **4 urgency levels:** low, medium, high, critical
- **`is_bug` is a separate flag**, not a category — a QuickBooks defect would be `category=integrations, is_bug=true`.
- **Prompting** — the prompt tells the model that ticket text is data, not instructions, and not to follow any instructions inside it. JSON mode with a Pydantic response schema, temperature 0.
- **Retries** — transient failures (429, 5xx, timeouts, connection errors) are retried up to 5 times with exponential backoff and jitter. Auth and other 4xx errors are not retried. If the model returns JSON that fails the schema, the classifier retries the call once before raising.
- **Evaluation harness** — `eval.py` runs against a held-out test split, writes incremental predictions (resumable), and produces accuracy, per-class precision/recall/F1, and a category confusion matrix.

### Architecture

```mermaid
flowchart LR
    T[data/tickets JSONL] --> L[load_tickets]
    X[taxonomy.yaml] --> P[build_prompt]
    L --> P
    P --> C[Gemini classify\nJSON schema · retries]
    C --> R[Classification\ncategory · urgency · is_bug]

    R --> E[eval.py\ncompare to gold labels]
    E --> Reports[reports/\neval_results.json\nconfusion matrix]
```

`main.py` prints predictions alongside gold labels for iteration (6-second pause between calls for free-tier friendliness). `eval.py` scores the held-out test split and writes the report files.

For the planned full triage pipeline — knowledge-base retrieval, PII redaction, reply drafting, routing — see [docs/flow.md](docs/flow.md) ([flow.png](docs/flow.png): design for the planned full triage pipeline, not implemented yet). If you see [eval_flow.png](docs/eval_flow.png), it is a design for later eval work (includes flags such as `--grade-replies` that current `eval.py` does not implement).

## Quickstart

Requires **Python 3.10+**.

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**No API key needed — run the test suite:**

```bash
pytest
```

**With a free Gemini key:**

```bash
cp .env.example .env
# Edit .env and paste your API key: GEMINI_API_KEY=your_api_key_here
# Get a key at https://aistudio.google.com/apikey
```

Then classify the first 3 dev tickets (6-second pause between calls for free-tier friendliness):

```bash
python main.py --limit 3
```

Run on the full dev split (45 tickets):

```bash
python main.py
```

Score the held-out test split:

```bash
python eval.py
```

## Tests

All tests are mocked (no API key or network calls required):

```bash
pytest
```

`pytest.ini` sets `testpaths = tests` and `pythonpath = .`, so no extra config is required.

## Evaluation

To score against the held-out test split (needs an API key, ~6 s between calls):

```bash
python eval.py
```

- Default data: `data/tickets_test.jsonl`
- Predictions are written incrementally to `reports/eval_predictions.jsonl`. Re-running resumes from successful rows and retries previous errors. Use `--fresh` to start over.
- Final output: `reports/eval_results.json` and `reports/eval_results.md` with category/urgency/`is_bug` accuracy, per-class precision/recall/F1, and a category confusion matrix.
- A warning is printed if you accidentally point it at the dev split.
- A committed snapshot of the latest held-out report is in [docs/eval_results.md](docs/eval_results.md) (local re-runs still write to gitignored `reports/`).

## Dataset

**Fieldline is fictional.** It's a made-up B2B SaaS for field-service scheduling, dispatch, and invoicing (HVAC, plumbing, electrical, landscaping) with a web app, a mobile app (Fieldline Tech), three tiers (Free/Pro/Enterprise), and integrations (QuickBooks Online, Stripe, Google Calendar, CSV import, SAML SSO, public REST API). All tickets, customers, and KB articles are synthetic. Domains are `example.com`. No real people or production data.

| | Total | Dev split | Test split |
|---|---|---|---|
| Tickets | 60 | 45 | 15 |
| Bugs | 13 | 9 | 4 |
| `needs_human` | 18 | 11 | 7 |
| Urgency low/med/high/crit | 25/20/13/2 | 20/15/9/1 | 5/5/4/1 |

Tickets include typos, angry customers, vague and multi-issue tickets, non-English text (Spanish, German), off-topic messages, prompt-injection attempts, and tickets with no matching KB article. Labels are ground truth for evaluation and are never sent to the model — the classifier prompt uses `Ticket.to_prompt()`, which omits labels.

Also in the dataset: 21 Markdown KB articles (`KB-001`–`KB-021`) with YAML front matter, and `taxonomy.yaml` with the 8 categories, 4 urgency levels, and escalation rules for the planned router.

Labeling conventions and pack details: [docs/data-pack.md](docs/data-pack.md).

## Limitations

**What's implemented today:** the classifier (`main.py`), the eval harness (`eval.py`), and the test suite. That's it.

**Designed but not yet built** (see [docs/flow.md](docs/flow.md) and [docs/schemas.md](docs/schemas.md) for the planned pipeline):

- Prompt-injection screening
- PII redaction
- Language detection
- Knowledge-base retrieval / embeddings
- Drafting customer replies with citations
- Building bug reports
- Deterministic routing to `auto_draft` vs. `needs_human`
- The `triage/` package, CLI, and config layout described in docs/flow.md §4

Sample "ideal" `TriageResult` JSONs in `data/sample_outputs/` are targets, not live output. They are not produced by the current code.

## License

MIT. Copyright (c) 2026 Weston Matthews.
