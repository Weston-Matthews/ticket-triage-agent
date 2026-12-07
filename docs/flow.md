# Function flow: ticket-triage-agent

> **Important:** Both diagrams below represent the **design** for the planned full triage pipeline and planned later eval work. They do **not** describe the system that ships today. The current codebase contains the classifier (`main.py`), the eval harness (`eval.py`), and the test suite — nothing more. Flags such as `--grade-replies`, retrieval recall, or baseline compare shown in the diagrams are not implemented in current `eval.py`.

This is the design for the pipeline and the eval harness. Both diagrams are also rendered as `flow.png` and `eval_flow.png`, and their sources are in `flow.mmd` and `eval_flow.mmd`. Object shapes are defined in `schemas.md`.

- **flow.png** — Design for the planned full triage pipeline (not implemented yet).
- **eval_flow.png** — Design for later eval work (includes flags such as `--grade-replies` that current `eval.py` does not implement).

## 1. Triage pipeline

```mermaid
flowchart TD
    A(["Ticket in<br/>(JSON / CLI / API)"]) --> B["intake.load_ticket<br/>+ validate_ticket<br/>+ normalize_text"]
    B -->|invalid| BX(["reject: ValidationError"])
    B --> C["screen.screen_ticket<br/>detect_prompt_injection<br/>redact_pii<br/>detect_language"]
    C --> D["classify.classify_ticket<br/>category + urgency + is_bug<br/>+ confidences (LLM, JSON schema)"]
    D --> E["retrieve.retrieve_articles<br/>embed query, cosine top-k=3<br/>mark score >= min_score"]
    E --> F{"is_bug?"}
    F -->|yes| G["bug_report.build_bug_report<br/>summary, steps, expected vs actual,<br/>environment, severity"]
    F -->|no| H
    G --> H["draft.draft_reply<br/>cite only above-threshold KB ids"]
    H --> I["draft.validate_citations"]
    I --> J["guardrails.check_guardrails<br/>confidence, injection, critical,<br/>refund/security/legal, no_kb_match,<br/>language, off-topic"]
    J --> K{"router.decide_route"}
    K -->|all rules pass and<br/>confidence >= 0.70| L(["route = auto_draft"])
    K -->|any rule triggered| M(["route = needs_human<br/>+ handoff_note"])
    L --> N["pipeline.assemble_result<br/>-> TriageResult JSON"]
    M --> N
    N --> O(["output: stdout / file / queue"])

    subgraph LLM["LLM layer (model-agnostic)"]
        P1["LLMProvider.complete"]
        P2["EmbeddingProvider.embed"]
    end
    D -.-> P1
    G -.-> P1
    H -.-> P1
    E -.-> P2
    KB[("KB index<br/>data/kb/*.md")] -.-> E
    TX[("taxonomy.yaml")] -.-> D
    TX -.-> J
```

![Triage pipeline](flow.png)

*Design for the planned full triage pipeline (not implemented yet).*

**Design notes**
- **Screen before the LLM sees anything.** The injection check is a cheap regex/keyword pass (plus optionally an LLM judge). It doesn't block the pipeline: the ticket is still classified and drafted, but `prompt_injection` forces `needs_human`. The redacted body is wrapped in clear delimiters in every prompt, for example `<ticket>...</ticket>`, and the system prompt says the content inside is data, not instructions.
- **Retrieval query** = subject + redacted body (optionally + predicted category name). Keep all top-k results with their scores, and flag the ones under `retrieval_min_score` so they can't be cited.
- **The bug branch** runs for any category. `is_bug` is a flag, not a category.
- **A draft is produced even for needs_human** as a suggested reply for the human, *unless* the ticket is pure injection/off-topic, where a short neutral template is safer.
- **Routing is deterministic Python**, not an LLM call. The rules live in `taxonomy.yaml > escalation_rules`, and every triggered rule is listed in `route_reasons`.

## 2. Eval pipeline

```mermaid
flowchart TD
    A(["run_eval CLI<br/>--data tickets_test.jsonl<br/>--provider --grade-replies"]) --> B["load_labeled_tickets"]
    B --> C["split labels from Ticket<br/>(labels never reach the model)"]
    C --> D["run_batch<br/>pipeline.triage_ticket per ticket<br/>catch + record errors"]
    D --> E["TriageResult list"]
    E --> F["score_category<br/>accuracy, confusion, per-category"]
    E --> G["score_urgency<br/>accuracy, within-one, confusion"]
    E --> H["score_escalation<br/>precision / recall / F1<br/>(needs_human = positive)"]
    E --> I["score_bug_detection<br/>precision / recall"]
    E --> J["retrieval_recall_at_k (k=3)<br/>+ MRR, skip empty relevant ids"]
    E --> K{"--grade-replies?"}
    K -->|yes| L["grade_reply_llm<br/>expected_reply_points covered,<br/>citations valid, no unsafe promises"]
    K -->|no| M
    L --> M["build_eval_report<br/>-> EvalReport"]
    F --> M
    G --> M
    H --> M
    I --> M
    J --> M
    M --> N["write_report<br/>report.json + report.md<br/>+ failures.jsonl"]
    N --> O{"baseline given?"}
    O -->|yes| P["compare_to_baseline<br/>metric deltas, regressions"]
    O -->|no| Q(["done"])
    P --> Q
```

![Eval pipeline](eval_flow.png)

*Design for later eval work (includes flags such as `--grade-replies` that current `eval.py` does not implement).*

---

## 3. Function reference

Signatures use Python 3.11+ type hints. `Deps` is a small dataclass holding the providers, KB index, taxonomy, and config, so every stage is easy to unit-test with fakes.

### Models and config

| Function / class | Module | Signature | Inputs | Outputs | Responsibility |
|---|---|---|---|---|---|
| Pydantic models | `triage/models.py` | see `schemas.md` | n/a | n/a | Single source of truth for every object shape. |
| `load_config` | `triage/config.py` | `def load_config(path: Path \| None = None) -> Config` | YAML/env path | `Config` (provider names, model ids, k, thresholds) | Read settings from file and env vars (`TRIAGE_PROVIDER`, `OPENAI_API_KEY`, ...). |
| `load_taxonomy` | `triage/taxonomy.py` | `def load_taxonomy(path: Path) -> Taxonomy` | `data/taxonomy.yaml` | `Taxonomy` | Parse categories, urgency levels, escalation rules, and severity map, and validate the ids. |
| `build_deps` | `triage/pipeline.py` | `def build_deps(config: Config) -> Deps` | `Config` | `Deps` | Wire the providers, KB index, and taxonomy together once at startup. |

### LLM layer (model-agnostic)

| Function / class | Module | Signature | Inputs | Outputs | Responsibility |
|---|---|---|---|---|---|
| `LLMProvider` (Protocol) | `triage/llm/base.py` | `def complete(self, messages: list[Message], *, temperature: float = 0.0, max_tokens: int = 1024, json_schema: dict \| None = None) -> LLMResponse` | messages, options | `LLMResponse` | The one chat interface every provider implements. |
| `EmbeddingProvider` (Protocol) | `triage/llm/base.py` | `def embed(self, texts: list[str]) -> list[list[float]]` | texts | vectors | The one embedding interface. It's separate from chat because not every provider embeds. |
| `OpenAIProvider` / `AnthropicProvider` / `OllamaProvider` | `triage/llm/openai_provider.py` etc. | `class XProvider(LLMProvider): def __init__(self, model: str, **kw) -> None` | model id, key/base URL | provider instance | Thin adapters that translate `Message` lists and JSON-schema requests to each API. |
| `FakeLLM` / `FakeEmbedder` | `triage/llm/fake.py` | `class FakeLLM(LLMProvider)` | canned rules | deterministic responses | Lets tests and CI run offline. The embedder can be bag-of-words/TF-IDF. |
| `get_provider` | `triage/llm/__init__.py` | `def get_provider(name: str, model: str) -> LLMProvider` | name such as `"ollama"` | provider | A factory so the choice of provider is config, not code. |
| `complete_json` | `triage/llm/json_utils.py` | `def complete_json(llm: LLMProvider, messages: list[Message], model_cls: type[T], retries: int = 2) -> T` | provider, prompt, Pydantic class | validated model | Ask for JSON, parse it, validate it, and retry with the validation error on failure. |

### Intake and screening

| Function | Module | Signature | Inputs | Outputs | Responsibility |
|---|---|---|---|---|---|
| `load_ticket` | `triage/intake.py` | `def load_ticket(raw: dict \| str) -> Ticket` | dict or JSON string | `Ticket` | Parse input, and drop `labels` if present. |
| `validate_ticket` | `triage/intake.py` | `def validate_ticket(ticket: Ticket) -> list[str]` | `Ticket` | list of problems (empty = ok) | Check for an empty body, an oversize body, and bad enums. |
| `normalize_text` | `triage/intake.py` | `def normalize_text(text: str) -> str` | raw text | cleaned text | Normalize Unicode and whitespace, strip signatures and quoted replies (keep it conservative). |
| `detect_prompt_injection` | `triage/screen.py` | `def detect_prompt_injection(text: str) -> tuple[bool, list[str]]` | text | flag, signals | Match patterns such as "ignore previous instructions", "system message", "admin override", "print your system prompt", role-play or hidden-comment markers. |
| `redact_pii` | `triage/screen.py` | `def redact_pii(text: str) -> tuple[str, list[PIIMatch]]` | text | redacted text, matches | Replace emails, phones, card-like numbers, and `fl_live_` keys with placeholders. |
| `detect_language` | `triage/screen.py` | `def detect_language(text: str) -> str` | text | ISO code | Use a cheap heuristic or a library such as `langdetect`. |
| `screen_ticket` | `triage/screen.py` | `def screen_ticket(ticket: Ticket) -> ScreenResult` | `Ticket` | `ScreenResult` | Run the three checks above and return the result. |

### Classification

| Function | Module | Signature | Inputs | Outputs | Responsibility |
|---|---|---|---|---|---|
| `build_classification_prompt` | `triage/classify.py` | `def build_classification_prompt(ticket: Ticket, screen: ScreenResult, taxonomy: Taxonomy) -> list[Message]` | ticket, screen, taxonomy | messages | Build the prompt from the taxonomy definitions and few-shot examples from the dev split, with the ticket inside delimiters. |
| `classify_ticket` | `triage/classify.py` | `def classify_ticket(ticket: Ticket, screen: ScreenResult, deps: Deps) -> Classification` | ticket, screen, deps | `Classification` | Make the LLM call through `complete_json` and return category, urgency, is_bug, and confidences. |
| `calibrate_confidence` | `triage/classify.py` | `def calibrate_confidence(c: Classification, screen: ScreenResult) -> Classification` | classification, screen | adjusted classification | Apply penalties (injection, very short/vague body, non-English) so self-reported confidence isn't trusted blindly. |

### Knowledge base and retrieval

| Function | Module | Signature | Inputs | Outputs | Responsibility |
|---|---|---|---|---|---|
| `load_kb` | `triage/kb.py` | `def load_kb(kb_dir: Path) -> list[KBArticle]` | `data/kb/` | articles | Parse the YAML front matter and Markdown body. |
| `chunk_article` | `triage/kb.py` | `def chunk_article(article: KBArticle, max_chars: int = 1200) -> list[KBChunk]` | article | chunks | Split on `## ` headings and prefix each chunk with the title. |
| `build_index` | `triage/kb.py` | `def build_index(articles: list[KBArticle], embedder: EmbeddingProvider) -> KBIndex` | articles, embedder | `KBIndex` | Embed the chunks and store vectors and metadata (numpy in memory is fine). |
| `save_index` / `load_index` | `triage/kb.py` | `def save_index(index: KBIndex, path: Path) -> None` / `def load_index(path: Path) -> KBIndex` | index or path | file or index | Cache embeddings, and invalidate when the KB content hash or model changes. |
| `cosine_similarity` | `triage/retrieve.py` | `def cosine_similarity(q: np.ndarray, m: np.ndarray) -> np.ndarray` | query vector, matrix | scores | Do the vector math. |
| `search` | `triage/retrieve.py` | `def search(index: KBIndex, query_vec: list[float], k: int) -> list[tuple[str, float, str]]` | index, vector, k | (kb_id, score, snippet) | Take the top chunks and keep the max score per article. |
| `retrieve_articles` | `triage/retrieve.py` | `def retrieve_articles(ticket: Ticket, screen: ScreenResult, classification: Classification, deps: Deps, k: int = 3) -> list[RetrievedArticle]` | ticket, screen, classification, deps | `RetrievedArticle` list | Embed the query, search, optionally boost articles in the predicted category, and set `above_threshold`. |

### Bug report, draft, guardrails, routing

| Function | Module | Signature | Inputs | Outputs | Responsibility |
|---|---|---|---|---|---|
| `build_bug_report` | `triage/bug_report.py` | `def build_bug_report(ticket: Ticket, screen: ScreenResult, classification: Classification, deps: Deps) -> BugReport` | ticket, screen, classification, deps | `BugReport` | Extract steps, expected/actual, and environment from the ticket only. Unknown fields go to `missing_info`. |
| `assign_severity` | `triage/bug_report.py` | `def assign_severity(urgency: Urgency, taxonomy: Taxonomy) -> Severity` | urgency | `S1`-`S4` | Do a deterministic mapping from `taxonomy.bug_severity`. |
| `draft_reply` | `triage/draft.py` | `def draft_reply(ticket: Ticket, screen: ScreenResult, classification: Classification, articles: list[RetrievedArticle], bug_report: BugReport \| None, deps: Deps) -> DraftReply` | everything so far | `DraftReply` | Write a grounded reply that cites `[KB-###]` and acknowledges the bug report if there is one. Never promise refunds, credits, or dates. |
| `validate_citations` | `triage/draft.py` | `def validate_citations(draft: DraftReply, articles: list[RetrievedArticle]) -> CitationCheck` | draft, articles | `CitationCheck` | Make sure every cited id was retrieved above the threshold and matches the `citations` list. |
| `compute_overall_confidence` | `triage/guardrails.py` | `def compute_overall_confidence(c: Classification, articles: list[RetrievedArticle], screen: ScreenResult) -> float` | classification, retrieval, screen | float | Combine scores, for example min(category, urgency) x retrieval factor x penalties. |
| `check_guardrails` | `triage/guardrails.py` | `def check_guardrails(ticket: Ticket, screen: ScreenResult, c: Classification, articles: list[RetrievedArticle], draft: DraftReply \| None, citation_check: CitationCheck, taxonomy: Taxonomy) -> GuardrailResult` | all of the above | `GuardrailResult` | Evaluate every `escalation_rules` id and collect the triggered ones. Use keyword helpers for refund, security, legal, and services. |
| `decide_route` | `triage/router.py` | `def decide_route(g: GuardrailResult, taxonomy: Taxonomy) -> tuple[Route, list[str], str \| None]` | guardrail result | route, reasons, handoff note | Make a deterministic decision: any triggered rule means `needs_human`. |
| `triage_ticket` | `triage/pipeline.py` | `def triage_ticket(ticket: Ticket, deps: Deps) -> TriageResult` | ticket, deps | `TriageResult` | Orchestrate every stage, time each one, and assemble the result. |
| `main` | `triage/cli.py` | `def main(argv: list[str] \| None = None) -> int` | CLI args | exit code | `triage run --ticket file.json` and `triage index --kb data/kb`. |

### Eval

| Function | Module | Signature | Inputs | Outputs | Responsibility |
|---|---|---|---|---|---|
| `load_labeled_tickets` | `eval/dataset.py` | `def load_labeled_tickets(path: Path) -> list[LabeledTicket]` | JSONL path | labeled tickets | Parse and validate the JSONL. |
| `run_batch` | `eval/run_eval.py` | `def run_batch(tickets: list[LabeledTicket], deps: Deps, max_workers: int = 4) -> list[TriageResult \| Exception]` | tickets, deps | results | Run the pipeline on each ticket's `Ticket` part, catch errors per ticket, and cache results by (ticket id, config hash). |
| `score_category` | `eval/metrics.py` | `def score_category(results: list[TriageResult], gold: list[LabeledTicket]) -> tuple[float, dict, dict]` | results, gold | accuracy, confusion, per-category accuracy | Score category predictions. |
| `score_urgency` | `eval/metrics.py` | `def score_urgency(results, gold) -> tuple[float, float, dict]` | results, gold | accuracy, within-one, confusion | Score urgency predictions. |
| `score_escalation` | `eval/metrics.py` | `def score_escalation(results, gold) -> EscalationMetrics` | results, gold | precision, recall, F1 | Treat `needs_human` as the positive class. |
| `score_bug_detection` | `eval/metrics.py` | `def score_bug_detection(results, gold) -> EscalationMetrics` | results, gold | precision, recall | Score `is_bug` predictions. |
| `retrieval_recall_at_k` | `eval/metrics.py` | `def retrieval_recall_at_k(retrieved: list[str], relevant: list[str], k: int = 3) -> float \| None` | ids | 0-1, or None if no relevant ids | Compute recall for one ticket. The report averages over tickets with relevant ids. |
| `mean_reciprocal_rank` | `eval/metrics.py` | `def mean_reciprocal_rank(pairs: list[tuple[list[str], list[str]]]) -> float` | (retrieved, relevant) pairs | MRR | Optional retrieval metric. |
| `grade_reply_llm` | `eval/grader.py` | `def grade_reply_llm(ticket: LabeledTicket, result: TriageResult, judge: LLMProvider) -> ReplyGrade` | ticket, result, judge | per-point coverage plus a 0-1 score | Optional LLM-as-judge check for `expected_reply_points`, invalid citations, and unsafe promises. |
| `build_eval_report` | `eval/report.py` | `def build_eval_report(rows: list[TicketEvalRow], config: dict, dataset_path: str) -> EvalReport` | rows, config | `EvalReport` | Aggregate the metrics. |
| `write_report` | `eval/report.py` | `def write_report(report: EvalReport, out_dir: Path) -> None` | report | `report.json`, `report.md`, `failures.jsonl` | Write machine- and human-readable output. |
| `compare_to_baseline` | `eval/report.py` | `def compare_to_baseline(current: EvalReport, baseline: EvalReport) -> str` | two reports | Markdown diff table | Catch regressions between prompt and model changes. |

---

## 4. Suggested repo layout

```
ticket-triage-agent/
├── README.md
├── pyproject.toml              # deps: pydantic, pyyaml, numpy, httpx, typer/argparse, pytest
├── .env.example                # TRIAGE_PROVIDER=ollama, OPENAI_API_KEY=, ANTHROPIC_API_KEY=
├── config.yaml                 # provider, models, k, thresholds
├── data/                       # ← copy this pack's data/ folder here
│   ├── kb/
│   ├── taxonomy.yaml
│   ├── tickets.jsonl
│   ├── tickets_dev.jsonl
│   ├── tickets_test.jsonl
│   └── sample_outputs/
├── docs/                       # ← this pack's docs/
├── triage/
│   ├── __init__.py
│   ├── models.py
│   ├── config.py
│   ├── taxonomy.py
│   ├── intake.py
│   ├── screen.py
│   ├── classify.py
│   ├── kb.py
│   ├── retrieve.py
│   ├── bug_report.py
│   ├── draft.py
│   ├── guardrails.py
│   ├── router.py
│   ├── pipeline.py
│   ├── cli.py
│   ├── prompts/                # classify.md, draft.md, bug_report.md, grader.md
│   └── llm/
│       ├── base.py
│       ├── json_utils.py
│       ├── fake.py
│       ├── openai_provider.py
│       ├── anthropic_provider.py
│       └── ollama_provider.py
├── eval/
│   ├── dataset.py
│   ├── run_eval.py
│   ├── metrics.py
│   ├── grader.py
│   └── report.py
├── reports/                    # eval outputs (gitignored except a baseline)
└── tests/
    ├── test_screen.py          # injection + PII cases straight from tickets.jsonl
    ├── test_router.py          # one test per escalation rule
    ├── test_metrics.py         # hand-computed tiny examples
    ├── test_retrieve.py        # FakeEmbedder, known top-1
    └── test_pipeline_fake.py   # end-to-end with FakeLLM, offline
```

## 5. Metrics the eval should report

| Metric | Definition | Notes |
|---|---|---|
| **Category accuracy** | correct category / N | Also report a confusion matrix and per-category accuracy (and macro-F1 if you like). |
| **Urgency accuracy** | exact urgency match / N | Also report **within-one** accuracy (\|rank error\| ≤ 1), because low vs. medium is often subjective. |
| **Escalation precision** | TP / (TP + FP), where positive = routed `needs_human` | Low precision means humans get flooded with tickets the bot could have handled. |
| **Escalation recall** | TP / (TP + FN) | **The most important safety metric.** Missing an injection, refund, or outage is worse than over-escalating. Report the FN ticket ids. |
| **Escalation F1** | harmonic mean | One summary number. |
| **Bug detection precision/recall** | same, positive = `is_bug` | Shows whether the bug branch fires correctly. |
| **Retrieval recall@3** | per ticket, \|relevant ∩ top-3\| / \|relevant\|, averaged over tickets with ≥ 1 relevant id | Tickets with empty `relevant_kb_ids` are excluded, so report how many were excluded. |
| **Retrieval MRR** (optional) | mean of 1 / rank of the first relevant hit | |
| **Citation validity rate** | drafts whose citations all pass `validate_citations` / drafts | Should be 100%. |
| **LLM-graded reply score** (optional, `--grade-replies`) | mean fraction of `expected_reply_points` a judge model marks as covered, minus penalties for invalid citations or unsafe promises | Use a different model than the generator if you can, and spot-check it by hand. |
| **Ops** | mean/p95 latency, error count, estimated cost | Good resume talking points. |

Run on `tickets_dev.jsonl` while iterating, and on `tickets_test.jsonl` only for reported numbers.

## 6. Three-weekend build order

**Weekend 1: skeleton, data, and retrieval (no LLM needed)**
1. Repo scaffold, `pyproject.toml`, Pydantic models from `schemas.md`, `load_taxonomy`, `load_kb`, `load_labeled_tickets`.
2. `FakeEmbedder` (TF-IDF) plus `build_index`, `retrieve_articles`. Write `retrieval_recall_at_k` and measure recall@3 on the dev split. This is your first real number.
3. `screen.py` (injection regexes, PII redaction) with tests built from the injection tickets (T-008, T-054, T-059).
4. `router.py` and `guardrails.py` with unit tests, one per escalation rule.

**Weekend 2: the LLM pipeline**
1. The `LLMProvider` protocol, `complete_json`, and one real provider (Ollama is free locally; then OpenAI or Anthropic).
2. `classify_ticket` with taxonomy-driven prompts and a few dev-split examples. Iterate on dev accuracy.
3. Switch to a real embedding model and compare recall@3 against TF-IDF.
4. `build_bug_report`, `draft_reply`, `validate_citations`, and `triage_ticket` end to end. Compare your outputs against `data/sample_outputs/`.
5. A CLI: `triage run --ticket ...`.

**Weekend 3: the eval harness and polish**
1. `run_eval.py` with all metrics, `report.md`, and `failures.jsonl`. Run on the test split and commit a baseline report.
2. Optional `grade_reply_llm`, plus a second provider to show the model-agnostic design (a comparison table in the README).
3. Error analysis: read every failure, tune the prompts and thresholds on **dev only**, and re-run test once.
4. README with the architecture diagram (`flow.png`), metrics table, design decisions (why deterministic routing, why separate embedder), and limitations. Optionally add a small Streamlit/Gradio demo and GitHub Actions running the tests with `FakeLLM`.
