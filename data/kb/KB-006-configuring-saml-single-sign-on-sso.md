---
id: KB-006
title: "Configuring SAML single sign-on (SSO)"
category: account_access
tags: [sso, saml, okta, azure ad, entra id, enterprise]
last_updated: 2026-06-11
---

# Configuring SAML single sign-on (SSO)

SAML SSO is available on the **Enterprise** plan. Once enabled, users sign in to Fieldline with your identity provider (IdP), such as Okta, Microsoft Entra ID (Azure AD), or Google Workspace.

## Set up SSO

1. In Fieldline, go to **Settings > Security > Single sign-on** and click **Configure SAML**.
2. Copy the **ACS URL** (`https://app.fieldline.example.com/sso/saml/acs`) and **Entity ID / Audience URI** (`https://app.fieldline.example.com/sso/saml/metadata/<workspace-id>`).
3. In your IdP, create a new SAML 2.0 application and paste those values.
4. Set the **NameID format** to `EmailAddress` and map the attributes `email`, `firstName`, and `lastName`.
5. Download the IdP metadata XML and upload it to Fieldline, or paste the SSO URL and X.509 certificate.
6. Click **Test connection** before enforcing SSO.

## Common errors

| Error | Likely cause |
|---|---|
| `Invalid audience` | The Audience URI in your IdP does not exactly match Fieldline's Entity ID, including the workspace ID and no trailing slash. |
| `Signature validation failed` | The certificate was rotated in the IdP but not re-uploaded to Fieldline. |
| `User not provisioned` | The user's email does not exist in Fieldline and Just-in-Time provisioning is off. |
| `Clock skew` | The IdP server time is more than 3 minutes off. |

## Enforcing SSO

When **Require SSO** is on, password sign-in is disabled for everyone except workspace owners, who keep a break-glass password login. Keep at least one owner able to sign in with a password in case your IdP is unavailable.

## Browser issues

SSO relies on a session cookie set after the IdP redirect. Browsers that block third-party or cross-site cookies, and some privacy extensions, can interrupt that redirect. If sign-in loops back to the login page, try a private window with extensions disabled and include the browser name and version in your ticket.
