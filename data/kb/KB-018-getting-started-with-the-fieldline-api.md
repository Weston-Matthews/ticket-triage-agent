---
id: KB-018
title: "Getting started with the Fieldline API"
category: api
tags: [api, api key, authentication, scopes, rest]
last_updated: 2026-08-08
---

# Getting started with the Fieldline API

The Fieldline REST API lets you read and write customers, jobs, invoices, and more from your own systems. API access is included with **Pro** and **Enterprise** plans. The Free plan does not include API access.

Base URL: `https://api.fieldline.example.com/v2`

## Create an API key

1. Sign in as a workspace admin and go to **Settings > Developers > API keys**.
2. Click **Create key**, give it a name, and choose **scopes** (for example `jobs:read`, `jobs:write`, `invoices:write`).
3. Copy the key now. It is shown only once. Keys start with `fl_live_` (production) or `fl_test_` (sandbox).

Treat keys like passwords. Never put them in front-end code or share them in support tickets. If a key is exposed, click **Revoke** and create a new one.

## Authenticate

Send the key as a bearer token:

```
curl https://api.fieldline.example.com/v2/jobs \
  -H "Authorization: Bearer fl_test_XXXXXXXX"
```

## Requests and responses

- Requests and responses are JSON with `Content-Type: application/json`.
- Timestamps are ISO 8601 in UTC.
- Money amounts are integers in the smallest currency unit (cents).
- Every response includes an `X-Request-Id` header. **Include this ID when contacting support** about an API error.

## Errors

| Status | Meaning |
|---|---|
| 400 | Validation error; see `error.details` |
| 401 | Missing or invalid API key |
| 403 | Key lacks the required scope |
| 404 | Record not found or not in your workspace |
| 429 | Rate limited (see KB-019) |
| 5xx | Server error; retry with backoff and contact support if it persists |

## Sandbox

Each Pro and Enterprise workspace can create a sandbox under **Settings > Developers > Sandbox** for testing without touching live data.
