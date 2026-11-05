---
id: KB-005
title: "Two-factor authentication, recovery codes, and suspicious sign-ins"
category: account_access
tags: [2fa, mfa, security, recovery codes, suspicious login]
last_updated: 2026-08-30
---

# Two-factor authentication, recovery codes, and suspicious sign-ins

Two-factor authentication (2FA) adds a one-time code from an authenticator app to your sign-in. Workspace admins on Pro and Enterprise can require 2FA for everyone under **Settings > Security**.

## Turn on 2FA

1. Go to **Profile > Security > Two-factor authentication** and click **Enable**.
2. Scan the QR code with an authenticator app.
3. Enter the 6-digit code to confirm.
4. **Save your 10 recovery codes** somewhere safe. Each code works once.

## Lost your phone or authenticator app

- Sign in with your password, then click **Use a recovery code** and enter one of your saved codes. Then re-enroll 2FA on your new device.
- If you have no recovery codes, a **workspace admin** can reset 2FA for you from **Settings > Team > (user) > Reset 2FA**.
- If you are the only admin and have no recovery codes, Fieldline support must verify your identity before resetting 2FA. This is a manual process handled by a support specialist and can take up to 1 business day. We will never reset 2FA based on an email request alone.

## Suspicious sign-in alerts

Fieldline emails you when your account signs in from a new device or location. If you don't recognize the activity:

1. Change your password immediately (see KB-004).
2. Go to **Profile > Security > Active sessions** and click **Sign out all other sessions**.
3. Turn on 2FA if it is not already on.
4. Tell your workspace admin and contact support so we can review the sign-in logs. Mark the ticket as a security concern.

Admins on Enterprise can export the sign-in audit log under **Settings > Security > Audit log**.
