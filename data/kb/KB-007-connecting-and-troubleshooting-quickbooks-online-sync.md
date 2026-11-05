---
id: KB-007
title: "Connecting and troubleshooting QuickBooks Online sync"
category: integrations
tags: [quickbooks, accounting, sync, invoices, customers]
last_updated: 2026-09-09
---

# Connecting and troubleshooting QuickBooks Online sync

The QuickBooks Online integration (Pro and Enterprise) sends Fieldline invoices and payments to QuickBooks and keeps customer records matched between the two systems.

## Connect QuickBooks

1. Go to **Settings > Integrations > QuickBooks Online** and click **Connect**.
2. Sign in to QuickBooks as an admin user and approve access.
3. Choose your **sync direction** for customers (Fieldline to QuickBooks, or two-way) and map your income account and tax codes.
4. Run **Sync now** to perform the first match. Fieldline matches customers by **email first, then exact display name**.

## Sync stopped or "Reconnect required"

QuickBooks access tokens expire if the connection is not refreshed for 100 days, or when the QuickBooks admin who connected it changes their password or leaves the company. To fix:

1. Go to **Settings > Integrations > QuickBooks Online**.
2. Click **Reconnect** and sign in with a current QuickBooks admin.
3. Click **Retry failed items**. Items that failed while disconnected are queued for 30 days.

## Reading the sync log

**Settings > Integrations > QuickBooks Online > Sync log** lists every item with a status. Common errors:

- **Duplicate name exists:** a QuickBooks customer, vendor, or employee already uses that display name. Rename one record or link them manually.
- **Tax code not mapped:** map the Fieldline tax rate to a QuickBooks tax code.
- **Closed period:** QuickBooks rejects changes dated in a closed books period.

## Duplicate customers

If customers have no email address and slightly different names (for example "Smith, Jo" vs. "Jo Smith"), the matcher may create a new customer. Use **Link to existing** in the sync log to merge them going forward. Fieldline never deletes QuickBooks records, so duplicates already created must be merged inside QuickBooks.

When reporting a sync issue, include the sync log entry ID and the QuickBooks record name.
