---
id: KB-017
title: "Fixing common CSV import errors"
category: data_import
tags: [csv, import errors, validation, encoding, dates]
last_updated: 2026-10-01
---

# Fixing common CSV import errors

When you click **Validate**, Fieldline checks every row and lists errors by row number. Rows with errors are skipped; the rest can still be imported. Download the **error report** CSV to see each skipped row with the reason.

## Common errors

**Invalid date in row N**
Dates must be `YYYY-MM-DD` (for example `2026-03-15`) or match the format you pick in the column mapping step. Spreadsheet apps sometimes convert dates to `3/15/26`; re-format the column as text before saving.

**Required field missing**
Customers need a `name` or `company_name`. Jobs need a `customer_external_id` or customer email, and a `scheduled_date` or status of `unscheduled`.

**Customer not found**
A job row references a customer that doesn't exist. Import customers first (KB-016).

**Duplicate external_id in file**
Each `external_id` must be unique within the file for customers and price book items.

**Invalid phone or email**
Phone numbers should include digits only, with an optional leading `+` and country code. Emails must contain `@` and a domain.

## Special characters look wrong

If names like "José" appear as "JosÃ©", the file was not saved as UTF-8. In your spreadsheet app, choose **Save as > CSV UTF-8**. Fieldline should always report rows it cannot read as errors; if row counts in the summary don't add up to your file, contact support with the import ID.

## Blank cells in "Create and update" mode

By default, blank cells are **ignored** when updating existing records. If you check **Overwrite existing values with blanks** during mapping, empty cells will clear existing data, including notes. Use this option only when you intend to erase fields. Updates cannot be reverted automatically, so export your data first (**Settings > Data > Export**).

## Still stuck?

Send support the import ID from **Import history** and the error report. Please don't attach the full customer file unless asked.
