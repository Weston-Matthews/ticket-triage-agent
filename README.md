# ticket-triage-agent

A support-ticket classifier that uses the Gemini API to assign category, urgency, and a bug flag to each ticket, plus an evaluation harness to score it.

## What it does

- **Classifies tickets** — reads labeled tickets from JSONL, builds a taxonomy-driven prompt, and calls Gemini (`gemini-3.5-flash-lite` via the `google-genai` SDK) to produce a structured `Classification`: category, urgency, `is_bug` flag, confidence scores, and a rationale.
- **8 categories:** `billing`, `account_access`, `integrations`, `scheduling`, `mobile_app`, `data_import`, `api`, `general`
- **4 urgency levels:** low, medium, high, critical
- **`is_bug` is a separate flag**, not a category — a QuickBooks defect would be `category=integrations, is_bug=true`.
- **Prompting** — the prompt tells the model that ticket text is data, not instructions, and not to follow any instructions inside it. JSON mode with a Pydantic response schema, temperature 0.
- **Retries** — transient failures (429, 5xx, timeouts, connection errors) are retried up to 5 times with exponential backoff and jitter. Auth and other 4xx errors are not retried. If the model returns JSON that fails the schema, the classifier retries the call once before raising.
- **Evaluation harness** — `eval.py` runs against a held-out test split, writes incremental predictions (resumable), and produces accuracy, per-class precision/recall/F1, and a category confusion matrix.

## Architecture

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

For the planned full triage pipeline — knowledge-base retrieval, PII redaction, reply drafting, routing — see [docs/flow.md](docs/flow.md) (and [docs/flow.png](docs/flow.png)). That pipeline is designed but not yet implemented.

## Quickstart

Requires **Python 3.10+** and a [Gemini API key](https://aistudio.google.com/apikey) (the free tier works fine).

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and paste your API key: GEMINI_API_KEY=your_api_key_here
```

Run the classifier on the dev split:

```bash
python main.py
```

## Tests

88 tests, no API key needed (model calls are mocked):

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

## Limitations and roadmap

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

Sample "ideal" `TriageResult` JSONs for these later stages live in `data/sample_outputs/` as targets. They are not produced by the current code.

## License

MIT. Copyright (c) 2026 Weston-Matthews.
