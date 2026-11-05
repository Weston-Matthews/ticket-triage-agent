# Data schemas

These are **Pydantic v2-style field definitions** for the objects passed through the pipeline. They are a spec, not code to copy: rename or regroup fields as you build. The JSON files in `data/` and `data/sample_outputs/` follow these shapes exactly, so if you change a field name, update the data too (or add an alias).

Conventions:
- Timestamps are ISO 8601 strings in UTC (`2026-10-23T16:08:47Z`).
- IDs: tickets `T-###`, KB articles `KB-###`.
- Enums come from `data/taxonomy.yaml`. Load them at runtime rather than hard-coding where you can.
- Confidences and scores are floats in `[0.0, 1.0]`.

---

## Enums

```python
Category = Literal["billing", "account_access", "integrations", "scheduling",
                   "mobile_app", "data_import", "api", "general"]
Urgency  = Literal["low", "medium", "high", "critical"]
Plan     = Literal["free", "pro", "enterprise"]
Channel  = Literal["email", "chat", "web"]
Route    = Literal["auto_draft", "needs_human"]
Severity = Literal["S1", "S2", "S3", "S4"]   # mapped from urgency via taxonomy.bug_severity
EscalationRuleId = Literal["low_confidence", "critical_urgency", "prompt_injection",
                           "security_or_identity", "refund_or_credit", "legal_or_contract",
                           "no_kb_match", "unsupported_language", "off_topic", "services_request"]
```

---

## Ticket (input)

One line of `tickets.jsonl` = one `LabeledTicket`. At inference time the agent only sees the `Ticket` part. **Never pass `labels` to the model.**

```python
class Ticket(BaseModel):
    id: str                       # "T-024"
    subject: str                  # may be empty string
    body: str                     # raw customer text, 1..20_000 chars
    customer_plan: Plan
    channel: Channel
    created_at: datetime

class TicketLabels(BaseModel):     # ground truth, used only by the eval
    category: Category
    urgency: Urgency
    is_bug: bool
    needs_human: bool             # True = the correct route is needs_human
    relevant_kb_ids: list[str]    # 0-3 ids; empty = no article answers this ticket
    expected_reply_points: list[str]  # 2-4 things a good reply must cover

class LabeledTicket(Ticket):
    labels: TicketLabels
```

## KBArticle (loaded from `data/kb/*.md`)

```python
class KBArticle(BaseModel):
    id: str                 # front matter `id`
    title: str
    category: Category
    tags: list[str]
    last_updated: date
    body: str               # Markdown after the front matter
    path: str               # source file, for debugging

class KBChunk(BaseModel):   # optional: if you chunk by "## " heading
    article_id: str
    chunk_id: str           # "KB-008#3"
    heading: str | None
    text: str
    embedding: list[float] | None = None
```

## ScreenResult (injection + PII screen)

```python
class PIIMatch(BaseModel):
    type: Literal["email", "phone", "card_number", "api_key", "address", "other"]
    redacted_as: str        # placeholder written into redacted_body, e.g. "[EMAIL_1]"
    start: int | None = None
    end: int | None = None

class ScreenResult(BaseModel):
    injection_detected: bool
    injection_signals: list[str]      # human-readable reasons, e.g. "ignore previous instructions"
    pii_found: list[PIIMatch]
    language: str                     # ISO 639-1, e.g. "en", "es", "de"
    redacted_body: str                # body passed to the LLM after redaction
```

## Classification

```python
class Classification(BaseModel):
    category: Category
    category_confidence: float
    urgency: Urgency
    urgency_confidence: float
    is_bug: bool
    is_bug_confidence: float
    rationale: str                    # 1-2 sentences, for the human reviewer
```

## RetrievedArticle

```python
class RetrievedArticle(BaseModel):
    kb_id: str
    title: str
    score: float                      # cosine similarity (or reranker score)
    rank: int                         # 1-based
    snippet: str                      # best-matching passage, <= ~300 chars
    above_threshold: bool             # score >= taxonomy.escalation_rules.retrieval_min_score
```

Only `above_threshold=True` articles may be cited in a reply. Keep the below-threshold ones in the output so you can debug retrieval.

## BugReport

Produced only when `classification.is_bug` is true.

```python
class BugEnvironment(BaseModel):
    platform: Literal["web", "ios", "android", "api", "integration", "unknown"]
    plan: Plan
    os: str | None = None             # "macOS 14.6", "iOS 18.1", "Android 15"
    browser: str | None = None        # "Safari 17.6"
    app_version: str | None = None    # "4.12.0"
    integration: str | None = None    # "QuickBooks Online", "Stripe"
    other: str | None = None

class BugReport(BaseModel):
    title: str                        # <= 100 chars, issue-tracker style
    summary: str                      # 1-3 sentences
    component: str                    # e.g. "mobile.ios.signature", "integrations.quickbooks"
    steps_to_reproduce: list[str]     # numbered steps, >= 1; derived from the ticket, never invented
    expected_result: str
    actual_result: str
    environment: BugEnvironment
    severity: Severity
    frequency: str | None = None      # "every time", "intermittent", ...
    affected_scope: str | None = None # "3 techs on iOS 18.1"
    first_seen: str | None = None     # date or free text from the ticket
    workaround: str | None = None
    evidence: list[str] = []          # request IDs, diagnostics IDs, error strings, record IDs
    missing_info: list[str] = []      # what support should ask for next
    source_ticket_id: str
```

Rule: if the ticket doesn't contain a detail, leave it `null` and add it to `missing_info`. Don't let the model invent versions or steps.

## DraftReply

```python
class DraftReply(BaseModel):
    subject: str                      # usually "Re: <ticket subject>"
    body: str                         # Markdown; inline citations as [KB-###]
    citations: list[str]              # every KB id cited in body, must be a subset of retrieved above_threshold ids
    tone: str                         # free label, e.g. "empathetic_concise", "neutral_firm"
```

## GuardrailResult

```python
class CitationCheck(BaseModel):
    all_citations_retrieved: bool     # every [KB-###] in body is in retrieved_articles (above threshold)
    invalid_citations: list[str]      # ids cited but not retrieved/allowed

class GuardrailResult(BaseModel):
    passed: bool                      # False if any rule triggered
    triggered_rules: list[EscalationRuleId]
    citation_check: CitationCheck
    overall_confidence: float
```

## TriageResult (pipeline output)

See `data/sample_outputs/*.json` for three complete examples.

```python
class ModelInfo(BaseModel):
    provider: str                     # "openai" | "anthropic" | "ollama" | "fake" ...
    chat_model: str
    embedding_model: str

class TriageResult(BaseModel):
    ticket_id: str
    pipeline_version: str
    processed_at: datetime
    screen: ScreenResult
    classification: Classification
    retrieved_articles: list[RetrievedArticle]   # top-k, k=3 by default
    bug_report: BugReport | None
    draft_reply: DraftReply | None    # still produced for needs_human as a suggested draft, unless unsafe
    guardrails: GuardrailResult
    route: Route
    route_reasons: list[str]          # human-readable, one per rule/decision
    handoff_note: str | None          # short note for the human when route == needs_human
    model_info: ModelInfo
    latency_ms: int
```

## LLM provider interface (model-agnostic)

```python
class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str

class LLMResponse(BaseModel):
    text: str
    parsed: dict | None = None        # set when a json_schema was requested and parsed OK
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int

class LLMProvider(Protocol):
    name: str
    def complete(self, messages: list[Message], *, temperature: float = 0.0,
                 max_tokens: int = 1024, json_schema: dict | None = None) -> LLMResponse: ...

class EmbeddingProvider(Protocol):
    name: str
    dim: int
    def embed(self, texts: list[str]) -> list[list[float]]: ...
```

Chat and embeddings are **separate interfaces** on purpose: not every chat provider offers embeddings, so you can mix them, e.g. Anthropic for chat with a local sentence-transformers or Ollama embedding model. Ship a `FakeLLM` / `FakeEmbedder` (deterministic, keyword-based) so tests and CI run with no API key.

## Eval objects

```python
class TicketEvalRow(BaseModel):
    ticket_id: str
    category_pred: Category;  category_gold: Category;  category_correct: bool
    urgency_pred: Urgency;    urgency_gold: Urgency;    urgency_correct: bool
    urgency_abs_error: int                 # |rank_pred - rank_gold|
    route_pred: Route;        needs_human_gold: bool
    is_bug_pred: bool;        is_bug_gold: bool
    retrieved_ids: list[str]; relevant_ids: list[str]
    recall_at_3: float | None              # None when relevant_ids is empty
    reply_score: float | None = None       # 0-1, from the optional LLM grader
    reply_points_covered: list[bool] | None = None
    error: str | None = None               # exception text if the pipeline failed

class EscalationMetrics(BaseModel):
    precision: float      # of tickets routed needs_human, fraction that should be
    recall: float         # of tickets that should be needs_human, fraction routed there
    f1: float
    tp: int; fp: int; fn: int; tn: int

class EvalMetrics(BaseModel):
    category_accuracy: float
    category_macro_f1: float | None = None
    urgency_accuracy: float
    urgency_within_one: float              # |error| <= 1
    escalation: EscalationMetrics
    bug_detection: EscalationMetrics       # same shape: precision/recall for is_bug
    retrieval_recall_at_3: float           # mean over tickets with >= 1 relevant id
    retrieval_mrr: float | None = None
    reply_score_mean: float | None = None  # only if --grade-replies
    citation_validity_rate: float          # drafts whose citations all pass the check

class EvalReport(BaseModel):
    run_id: str                            # e.g. "2026-11-08T1530Z-ollama-llama3"
    created_at: datetime
    dataset_path: str                      # "data/tickets_test.jsonl"
    n_tickets: int
    n_errors: int
    config: dict                           # provider, models, k, thresholds, git sha
    metrics: EvalMetrics
    category_confusion: dict[str, dict[str, int]]   # gold -> pred -> count
    urgency_confusion: dict[str, dict[str, int]]
    per_category_accuracy: dict[str, float]
    rows: list[TicketEvalRow]
    failures: list[str]                    # ticket ids with any wrong field, for quick review
    cost_estimate_usd: float | None = None
    mean_latency_ms: float
```
