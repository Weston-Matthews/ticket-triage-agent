# Dataset and design docs

This document describes the supporting data, schemas, and planned function flow for **ticket-triage-agent**. The running code today is a classifier plus an eval harness; see the [root README](../README.md). The fuller pipeline outlined here — retrieve knowledge-base articles, draft a cited reply, write a bug report, and route risky or uncertain tickets to a human — is the design target, not what is implemented yet.

The pack is a fictional company, its help center, labeled tickets, target outputs, schemas, and architecture notes.

## The fictional company

**Fieldline** is a B2B SaaS platform for field-service scheduling, dispatch, and invoicing, built for small and mid-size trade businesses (HVAC, plumbing, electrical, landscaping). It has a web app (`app.fieldline.example.com`), a technician mobile app (**Fieldline Tech**, iOS and Android), Free, Pro, and Enterprise plans, and integrations with QuickBooks Online, Stripe, Google Calendar, CSV import, SAML SSO, and a public REST API (`api.fieldline.example.com/v2`).

Everything is invented. Customer and business names are obviously fake, every domain is `example.com`, and there are no phone numbers or real people.

## What's in the pack

```
ticket-triage-agent/
├── docs/data-pack.md          ← this file
├── data/
│   ├── kb/                    21 help-center articles (KB-001 … KB-021), Markdown + YAML front matter
│   ├── taxonomy.yaml          8 categories, 4 urgency levels, escalation rules, bug severity map
│   ├── tickets.jsonl          60 labeled tickets (the full set)
│   ├── tickets_dev.jsonl      45 tickets: use for prompt iteration, few-shot examples, threshold tuning
│   ├── tickets_test.jsonl     15 tickets: held out, use only for reported numbers
│   └── sample_outputs/        3 hand-written "ideal" TriageResult JSONs
│       ├── T-009_auto_draft.json            simple lockout → auto_draft
│       ├── T-024_bug_report.json            Stripe webhook bug → BugReport + auto_draft
│       └── T-054_needs_human_injection.json prompt injection → needs_human
└── docs/
    ├── schemas.md             Pydantic-style definitions: Ticket, TriageResult, RetrievedArticle,
    │                          DraftReply, BugReport, EvalReport (+ LLM provider interfaces)
    ├── flow.md                Mermaid diagrams, function reference (module, signature, I/O,
    │                          responsibility), repo layout, eval metrics, 3-weekend build order
    ├── flow.mmd / flow.png            triage pipeline diagram (source + render)
    └── eval_flow.mmd / eval_flow.png  eval pipeline diagram (source + render)
```

### `data/kb/`
Each file is named `KB-###-slug.md` and starts with front matter:
```yaml
---
id: KB-007
title: "Connecting and troubleshooting QuickBooks Online sync"
category: integrations
tags: [quickbooks, accounting, sync, invoices, customers]
last_updated: 2026-09-09
---
```
Articles run 260-320 words and cover each area with 2-3 articles. They contain specific, checkable facts (menu paths, limits, error strings) so a grounded reply can be told apart from a hallucinated one. Some facts exist only in one article on purpose. For example, the lockout lasts 30 minutes (KB-004) and the Enterprise rate limit is 600 requests per minute (KB-019).

### `data/taxonomy.yaml`
- **Categories:** `billing`, `account_access`, `integrations`, `scheduling`, `mobile_app`, `data_import`, `api`, `general`. Each has a description, examples, an owner team, and its KB articles.
- **`is_bug` is a separate flag, not a category.** A QuickBooks defect is `category: integrations, is_bug: true`. This lets the bug branch run for any product area, and the category stays useful for retrieval and routing.
- **Urgency:** `low`, `medium`, `high`, `critical`, each with a written definition and a target response time.
- **Escalation rules:** `low_confidence` (< 0.70), `critical_urgency`, `prompt_injection`, `security_or_identity`, `refund_or_credit`, `legal_or_contract`, `no_kb_match` (no article with score ≥ 0.35, unless it's a bug), `unsupported_language`, `off_topic`, `services_request`. Any rule that fires sends the ticket to `needs_human`.

### `data/tickets.jsonl`
Each line is one ticket:
```json
{"id": "T-018", "subject": "...", "body": "...", "customer_plan": "pro", "channel": "web",
 "created_at": "2026-10-14T20:37:05Z",
 "labels": {"category": "integrations", "urgency": "high", "is_bug": true, "needs_human": false,
            "relevant_kb_ids": ["KB-007"], "expected_reply_points": ["...", "..."]}}
```
`labels` is ground truth for the eval only. Strip it before the ticket reaches your pipeline.

The set includes typos and lowercase chat-speak (T-005, T-039), angry customers (T-004, T-045), vague tickets (T-031), multi-issue tickets (T-025), non-English tickets (T-015 Spanish, T-058 German), an off-topic one (T-056), prompt injection (T-008, T-054, T-059; T-059 hides it inside a legitimate question), tickets with no matching KB article (T-006, T-007, T-008, T-013, T-023, T-033, T-054, T-056), and 13 bugs written with enough detail for a full bug report.

**Labeling conventions.** These matter when you read your eval failures:
- `needs_human: true` means the correct route under the taxonomy's escalation rules. Even then, the agent should still produce a *suggested* draft.
- Every `critical` ticket is `needs_human`.
- A bug with no matching article still gets `auto_draft` (an acknowledgement plus a bug report), unless another rule fires (for example, critical T-030).
- `relevant_kb_ids` may be empty. Those tickets are excluded from retrieval recall@3.
- `expected_reply_points` are what a good reply must cover, used by the optional LLM grader. For `needs_human` tickets they describe the ideal suggested draft.

### Dev/test split
The split is stratified by category, 15 test tickets (1-2 per category), and also balanced for bugs (4), needs_human (7), critical (1), and the edge cases: one injection, one non-English, one off-topic, one vague, one no-KB, one services request. Test IDs: `T-002 T-008 T-011 T-015 T-018 T-023 T-030 T-031 T-036 T-039 T-043 T-047 T-049 T-052 T-056`. The three sample outputs come from **dev** tickets, so they don't leak test answers.

## How to use it

`data/` and `docs/` already live in this repo. The suggested later layout for the full pipeline is in `docs/flow.md` §4. The [root README](../README.md) covers install, running the classifier, tests, and evaluation.

1. The sample outputs in `data/sample_outputs/` are hand-written target `TriageResult` JSONs for later stages; they are not produced by the current classifier.
2. Follow the build order in `docs/flow.md` §6 if you are implementing the remaining pipeline stages. Retrieval and its recall@3 come first, since that needs no LLM.
3. Iterate on `tickets_dev.jsonl`. Run `tickets_test.jsonl` only for the numbers you put in the root README.
4. `docs/flow.png` is the architecture image for the planned full pipeline, not a map of the code that runs today.

To re-render the diagrams after editing the `.mmd` files:
```bash
npx -p @mermaid-js/mermaid-cli mmdc -i docs/flow.mmd -o docs/flow.png -w 1400 -s 2 -b white
npx -p @mermaid-js/mermaid-cli mmdc -i docs/eval_flow.mmd -o docs/eval_flow.png -w 1400 -s 2 -b white
```
(On Linux as root or in containers, add `-p puppeteer.json` with `{"args":["--no-sandbox"]}`.)

## Counts at a glance

| | Total | Dev | Test |
|---|---|---|---|
| Tickets | 60 | 45 | 15 |
| Bugs (`is_bug`) | 13 | 9 | 4 |
| `needs_human` | 18 | 11 | 7 |
| Urgency low / medium / high / critical | 25 / 20 / 13 / 2 | 20 / 15 / 9 / 1 | 5 / 5 / 4 / 1 |

| Category | KB articles | Tickets |
|---|---|---|
| billing | 3 | 8 |
| account_access | 3 | 8 |
| integrations | 3 | 9 |
| scheduling | 3 | 8 |
| mobile_app | 3 | 8 |
| data_import | 2 | 6 |
| api | 2 | 7 |
| general | 2 | 6 |
| **Total** | **21** | **60** |

The pack was checked by a validation pass: every ticket's `relevant_kb_ids` exist, every category and urgency is in the taxonomy, the JSONL parses, the splits are disjoint and together cover all 60 tickets, and the sample outputs only cite retrieved articles.
