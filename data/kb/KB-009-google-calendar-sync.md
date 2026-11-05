---
id: KB-009
title: "Google Calendar sync"
category: integrations
tags: [google calendar, calendar sync, technicians, events]
last_updated: 2026-09-25
---

# Google Calendar sync

Google Calendar sync (Pro and Enterprise) places each technician's Fieldline jobs on their Google Calendar so they can see work alongside personal events.

## Turn on sync

Each user connects their own calendar:

1. Go to **Profile > Connected calendars** and click **Connect Google Calendar**.
2. Approve access and pick which calendar should receive Fieldline jobs. We recommend a dedicated "Fieldline Jobs" calendar.
3. Choose **One-way** (Fieldline to Google) or **Two-way**. Two-way sync also blocks time in Fieldline when you have busy events in Google Calendar.

## What syncs

- New jobs assigned to you appear within **5 minutes**.
- Time, address, customer name, and job notes are included.
- Rescheduled jobs update in place. **Cancelled jobs are removed** from Google Calendar; if they remain, the job was set to "On hold" rather than cancelled.
- Unassigned jobs and jobs assigned to other technicians do not sync.

## Jobs are not appearing

1. Check **Profile > Connected calendars**. If the status is **Needs attention**, click **Reconnect**. Google revokes access when you change your Google password or remove Fieldline from your Google account permissions.
2. Make sure the job is assigned to you and has a scheduled start time.
3. Check you are looking at the calendar you picked during setup.
4. Click **Resync now** to push the next 30 days of jobs again.

## Times look wrong

Fieldline sends event times in the **workspace time zone** (Settings > Company > Time zone). If the times in Google are shifted by a whole number of hours, compare the workspace time zone with your Google Calendar's time zone setting. See KB-012 for more on time zones.

Google Workspace admins can block third-party calendar apps. If you see "Access blocked: admin policy", ask your Google admin to allow Fieldline.
