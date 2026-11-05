---
id: KB-014
title: "Offline mode and sync troubleshooting in the mobile app"
category: mobile_app
tags: [offline, sync, conflicts, mobile app, stuck syncing]
last_updated: 2026-10-06
---

# Offline mode and sync troubleshooting in the mobile app

Fieldline Tech works offline so technicians can keep working in basements, rural areas, and other places with weak signal.

## What works offline

- Viewing today's and the next 7 days' assigned jobs.
- Updating job status, notes, checklists, and time entries.
- Capturing photos and customer signatures.
- Creating invoices (payments require a connection).

Changes are saved on the device and sent when the connection returns. A cloud icon with a number shows how many changes are waiting.

## Sync conflicts

If the same field is edited on the web and on the device while offline, Fieldline keeps the **most recent edit** (last write wins). The other version is **not lost**: it is saved in the job's **History** tab as a "conflict copy". To restore it, open **Job > History**, find the conflict copy, and tap **Restore**.

Checklists and photos merge instead of overwriting, so both versions are kept.

## Stuck on "Syncing..."

1. Check that the device has a working connection (open a web page).
2. Pull down on the job list to force a sync.
3. Check **Menu > Sync status** for an item with an error. Large videos and photos over 25 MB are skipped.
4. Make sure you are on one of the two latest app versions (KB-013).
5. Sign out and back in. **Warning:** signing out deletes unsynced changes. If Sync status shows pending items, contact support before signing out.

## When to contact support

If sync stays stuck after these steps, use **Menu > Help > Send diagnostics**. This uploads app logs (no photos or customer data) and gives you a diagnostics ID. Include that ID, the app version, device model, and OS version in your ticket.
