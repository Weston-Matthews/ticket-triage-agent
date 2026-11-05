---
id: KB-012
title: "Time zones, technician working hours, and double-booking warnings"
category: scheduling
tags: [time zone, working hours, availability, double booking, conflicts]
last_updated: 2026-09-14
---

# Time zones, technician working hours, and double-booking warnings

## Workspace and user time zones

Every workspace has a **company time zone** (Settings > Company > Time zone). Jobs are stored in this zone and shown in it on the schedule board. Each user can also set a **personal time zone** under Profile; the mobile app shows times in the device's time zone and labels them if they differ from the company zone.

Daylight saving time changes are applied automatically based on the time zone name (for example `America/Denver`). If you set a fixed offset instead of a named zone, times will be off by an hour after DST changes. Always pick a named zone.

## Technician working hours

1. Go to **Settings > Team > (technician) > Availability**.
2. Set working hours for each day and add time off (vacation, training).
3. Click **Save**.

Outside working hours, the technician's row on the schedule board is shaded. You can still drop a job there, but Fieldline will warn you.

## Double-booking warnings

Fieldline shows a warning when you assign a job that overlaps another job for the same technician, or falls inside their time off. Warnings are controlled by **Settings > Scheduling > Conflict checks**:

- **Warn** (default): show a warning but allow the booking.
- **Block**: prevent the booking unless an admin overrides.
- **Off**: no conflict checks. Use with care.

Conflict checks include travel buffer time if **Settings > Scheduling > Travel buffer** is set (for example 15 minutes between jobs).

Conflict checks do not apply to jobs created through the API or CSV import, because those are often bulk-loaded historical jobs. Review the board after bulk loads.

## Two-way calendar blocking

If a technician uses two-way Google Calendar sync (KB-009), busy events from Google appear as gray blocks and are included in conflict checks.
