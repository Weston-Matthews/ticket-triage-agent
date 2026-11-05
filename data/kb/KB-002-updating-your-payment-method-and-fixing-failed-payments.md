---
id: KB-002
title: "Updating your payment method and fixing failed payments"
category: billing
tags: [billing, payment method, card declined, past due, dunning]
last_updated: 2026-09-02
---

# Updating your payment method and fixing failed payments

If a renewal payment fails, your workspace goes into **Past due** status. You keep full access for 14 days while Fieldline retries the card on days 1, 3, 7 and 14. If every retry fails, the workspace is downgraded to read-only until the balance is paid. Your data is not deleted.

## Update the card on file

1. Sign in as the workspace owner or a billing admin.
2. Go to **Settings > Billing > Payment method**.
3. Click **Replace card** and enter the new card details. Card details are entered in a secure payment form and are never stored by Fieldline.
4. Click **Save and pay now** to retry the outstanding balance right away.

If the retry succeeds, the Past due banner clears within a few minutes and any read-only restriction is lifted.

## Common reasons a card is declined

- **Expired card or new card number.** Banks often issue replacements after fraud alerts.
- **Billing ZIP/postal code mismatch.** The address must match what your bank has on file.
- **Bank blocking a recurring or international charge.** Ask your bank to allow charges from "FIELDLINE*SUBSCRIPTION".
- **Corporate card limits.** Some company cards have per-transaction limits lower than an annual renewal.

## Paying by invoice (ACH or bank transfer)

Enterprise workspaces and Pro workspaces on annual billing with 10 or more seats can request invoice billing. Contact support from the billing admin's account and include the legal entity name and billing contact.

## Still stuck?

If the payment form shows an error code (for example `card_declined` or `insufficient_funds`), include that code in your ticket. Support cannot see or change your card details, but we can confirm what the payment processor returned.
