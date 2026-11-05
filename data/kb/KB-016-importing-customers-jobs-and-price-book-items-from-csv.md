---
id: KB-016
title: "Importing customers, jobs, and price book items from CSV"
category: data_import
tags: [csv, import, migration, customers, jobs, price book]
last_updated: 2026-09-03
---

# Importing customers, jobs, and price book items from CSV

You can bulk-load records into Fieldline from a CSV file. This is the fastest way to move from spreadsheets or another system. Imports are available to workspace admins on all plans; the Free plan is limited to 500 rows per import.

## Supported import types

- **Customers** (with one or more service addresses)
- **Jobs** (historical or upcoming, with line items)
- **Price book** items (services, materials, and prices)
- **Team members** (sends invitations)

## Run an import

1. Go to **Settings > Data > Import** and pick the import type.
2. Click **Download template** to get a CSV with the correct column headers.
3. Fill in your data. Save the file as **CSV UTF-8**. Maximum file size is 20 MB or 50,000 rows.
4. Upload the file and map any columns Fieldline didn't recognize.
5. Choose a mode:
   - **Create new only** skips rows that match existing records.
   - **Create and update** updates matching records (matched by `external_id`, then email).
6. Click **Validate**. Fix any errors shown (see KB-017), then click **Start import**.

You'll get an email with a summary when the import finishes. Large imports can take up to 30 minutes.

## Jobs with multiple line items

Use one row per line item and repeat the same `job_external_id` on each row. Fields like customer and date are read from the first row of each job.

## Import order

Import **customers first**, then **price book**, then **jobs**, so jobs can link to existing customers and services.

## Undo an import

Within 7 days, go to **Settings > Data > Import history** and click **Revert** on an import that used **Create new only**. Updates made in **Create and update** mode cannot be reverted automatically.
