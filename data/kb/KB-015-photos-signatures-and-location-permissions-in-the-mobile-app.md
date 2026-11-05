---
id: KB-015
title: "Photos, signatures, and location permissions in the mobile app"
category: mobile_app
tags: [photos, signature, gps, location, permissions, camera]
last_updated: 2026-08-27
---

# Photos, signatures, and location permissions in the mobile app

Fieldline Tech uses your device's camera, storage, and location to attach job photos, capture customer signatures, and record where time entries happen.

## Photos

- Open a job and tap **Photos > Add** to take a photo or pick one from your gallery.
- Photos upload in the background. Over cellular data, uploads wait for Wi-Fi if **Menu > Settings > Upload photos on Wi-Fi only** is on.
- Each photo can be up to 25 MB. Videos up to 60 seconds are supported on Pro and Enterprise.
- If photos are stuck, check **Menu > Sync status** (see KB-014).

## Customer signatures

1. Open the job and tap **Complete job** or **Invoice > Get signature**.
2. Hand the device to the customer to sign, then tap **Save**.
3. The signature is attached to the job and the invoice PDF.

If the signature pad is blank or unresponsive, rotate the device to landscape and try again. Make sure screen-zoom accessibility features are off while signing.

## Location (GPS)

Location is used to stamp clock-in, clock-out, and "On my way" events, and to show technicians on the dispatcher's Map view.

- **iOS:** Settings > Fieldline Tech > Location > **While Using the App**, and turn on **Precise Location**.
- **Android:** Settings > Apps > Fieldline Tech > Permissions > Location > **Allow only while using the app**, and turn on **Use precise location**.

If location is off or approximate, time entries are stamped with "Location unavailable" or a rough area. Location is only collected while a technician is clocked in, and admins can turn tracking off under **Settings > Team > Location tracking**.

## Camera or photo permission denied

If you tapped "Don't allow" earlier, the app can't ask again. Go to your device's settings for Fieldline Tech and enable Camera and Photos.
