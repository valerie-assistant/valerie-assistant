# Valerie: future ideas (parked, not scheduled)

Added Dec 16, 2026 from Jeremy. Design these after the current release; nothing here is being built yet.

## Linux tray icon
- A system tray icon on the Linux desktop with quick actions: open chat, Talk, Pause, and an unread-alert badge.

## Important-notification alerts (phone first)
- Valerie runs in the background on the Android phone with very low battery and memory use. She watches incoming notifications and speaks up only for important ones.
- "Important" starts as: starred Gmail, payment and receipt emails, subscription or renewal warnings (for example, "your ChatGPT plan renews tomorrow, renew before ..."), appointment reminders, and new calendar events or bookings.
- She gives a short spoken or written heads-up, for example "You just got a payment email" or "Your doctor's reminder for tomorrow came in."
- She reads and alerts only. Replying, paying or changing anything still needs Jeremy.
- This connects to the per-device phone settings (the phone's own Google accounts through Android permission) and to the laptop notification watcher in docs/design/2026-12-16-valerie-studio-ecosystem-mail.md.

## Settings polish (before the joint release, if time allows)
- Some laptop Settings pages look modern and visual, while others still look flat and plain. Jeremy will name the flat ones. Bring them up to the Midnight style.

## Guide: connect Valerie to your Google account through an Apps Script web app
- A step-by-step guide, inside Valerie and in the docs, showing a user how to create their own Google Apps Script web app that Valerie can call.
- It covers Gmail, Drive, Docs, Calendar, YouTube and YouTube Analytics, and other Google data useful to Valerie.
- The user authorizes the script with Google's normal consent screen on their own account. Valerie stores only the web app URL and a shared secret. No Google password ever goes to Valerie.
- Read-only by default. Any write action (send, edit, delete) is opt-in and still asks the user first.
