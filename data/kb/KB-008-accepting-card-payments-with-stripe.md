---
id: KB-008
title: "Accepting card payments with Stripe"
category: integrations
tags: [stripe, payments, payouts, payment link, invoices]
last_updated: 2026-08-05
---

# Accepting card payments with Stripe

Fieldline uses Stripe to let your customers pay invoices by card or ACH. You need a Stripe account in your business's name. Stripe's processing fees apply and are paid by you, not Fieldline.

## Connect Stripe

1. Go to **Settings > Integrations > Payments** and click **Connect Stripe**.
2. Sign in to Stripe (or create an account) and complete Stripe's business verification.
3. Back in Fieldline, choose which payment methods to offer (card, ACH, or both) and whether to allow tips.

The Free plan can accept payments in the mobile app with tap-to-pay. Pro and Enterprise also get **payment links** on emailed invoices and a customer payment portal.

## Taking payment on site

In the Fieldline Tech app, open the job, tap **Invoice > Collect payment**, and choose **Tap to pay** or **Enter card**. A receipt is emailed to the customer automatically.

## How payment status updates

When a customer pays, Stripe notifies Fieldline and the invoice changes to **Paid**, usually within a minute. If an invoice stays **Open** after Stripe shows the payment as succeeded, go to **Settings > Integrations > Payments > Event log** and look for failed events. Click **Resync from Stripe** on the invoice to pull the latest status.

## Payouts

Payouts are handled by Stripe, not Fieldline. New Stripe accounts usually have a 7-day first payout delay; after that, payouts arrive on Stripe's standard schedule (typically 2 business days). Payout amounts and bank deposits are visible in your Stripe dashboard. Fieldline's **Payments** report shows gross payments by invoice, not net payouts.

## Refunding a customer

Open the paid invoice and click **Refund**. Full and partial refunds are sent through Stripe and recorded on the invoice.
