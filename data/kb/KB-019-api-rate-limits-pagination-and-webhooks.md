---
id: KB-019
title: "API rate limits, pagination, and webhooks"
category: api
tags: [api, rate limit, 429, pagination, webhooks, signatures]
last_updated: 2026-09-21
---

# API rate limits, pagination, and webhooks

## Rate limits

| Plan | Limit |
|---|---|
| Pro | 120 requests per minute per workspace |
| Enterprise | 600 requests per minute per workspace (higher on request) |

Responses include `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset`. When you exceed the limit you receive **429 Too Many Requests** with a `Retry-After` header in seconds. Wait that long, then retry with exponential backoff. Spreading bulk jobs over time and using webhooks instead of polling are the best ways to stay under the limit.

## Pagination

List endpoints use **cursor pagination**. Pass `limit` (max 100) and use the `next_cursor` value from the response as `cursor` on the next request. Stop when `next_cursor` is `null`.

```
GET /v2/jobs?limit=100&sort=created_at
GET /v2/jobs?limit=100&sort=created_at&cursor=eyJpZCI6...
```

Keep the same `sort` and filter parameters on every page. Records created or updated while you page through may appear on a later page; de-duplicate by `id` if you need an exact snapshot.

## Webhooks

Webhooks notify your server when something happens, such as `job.completed` or `invoice.paid`.

1. Go to **Settings > Developers > Webhooks > Add endpoint**.
2. Enter an HTTPS URL and choose event types.
3. Copy the **signing secret**.

Each delivery includes a `Fieldline-Signature` header: an HMAC-SHA256 of the **raw request body** using your signing secret, plus a timestamp. To verify:

- Compute the HMAC over the exact raw bytes received, **before** any JSON parsing or re-serialization.
- Compare using a constant-time comparison.
- Reject deliveries with timestamps older than 5 minutes.

Failed deliveries (non-2xx responses or timeouts over 10 seconds) are retried for up to 24 hours with backoff. You can replay events from the endpoint's **Deliveries** tab.
