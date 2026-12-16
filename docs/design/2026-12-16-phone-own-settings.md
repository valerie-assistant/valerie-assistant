# Phone keeps its own settings, skills and notes (design, Dec 16 2026)

Status: **design + first small step only.**

## The plain answer first: do laptop settings show on the phone?

Yes, almost everything the phone does comes from the laptop. The phone app is a window onto Valerie running on the laptop. Her brain, mail accounts, workspaces (Author / Coaching), skills, connectors and memory all live in the laptop's settings. So if something isn't set up on the laptop, the phone can't use it.

The only things the phone keeps today are its own display and voice choices, saved on the phone: Read on/off, voice, speed, large text and "Talk mode sends right away". Changing those on the phone doesn't change the laptop.

## What Jeremy wants

The phone app keeps **its own** settings, skills and small knowledge base, **stored on the phone**:
- phone-only connectors (things that live on the phone: its calendar, contacts, the accounts already signed in there),
- a few phone-only skills (short instructions, e.g. "when I say 'parking', note where I parked"),
- a small notes/knowledge list (facts he wants the phone Valerie to know).

The **brain stays on the laptop**: OmniRoute when online, the local Ollama/Qwen model as fallback. The phone does not run an AI model.

## How it fits together

```
Phone (Valerie app)                         Laptop (Valerie web, port 8790)
 ├─ phone settings   (stored on phone)
 ├─ phone notes      (stored on phone)  ──►  each chat message carries a small
 ├─ phone skills     (stored on phone)       "from this phone" block:
 └─ phone connectors (Android, on phone)      device name + notes + skills
                                              │
                                              ▼
                                         brain (OmniRoute → Ollama fallback)
                                         uses the block for THAT reply only;
                                         it is never saved into laptop memory
```

Rules:
- **Stored on the phone, not the laptop.** Phone notes/skills are sent with a message and used for that reply only. The laptop does not save them (so they don't leak into Author/Coaching memory or other devices).
- **Size cap** (e.g. 4,000 characters total) so a small phone list can't bloat every prompt.
- **Phone connectors run on the phone.** When the laptop brain wants phone data (e.g. "what's on my phone calendar today"), it asks the app through the bridge; the app reads it on the phone and sends back only the answer text. Each connector is off until Jeremy switches it on in the phone settings, and Android asks its own permission the first time.
- **No passwords on the phone side.** Phone connectors use what Android already has (calendar/contacts providers), not stored logins.
- **Two phones (Rebel 6 and A10e)** each keep their own list; the device name tells Valerie which one is talking.

## Preferred route for phone accounts: ask Android, don't store logins

The Google accounts are already signed in on the phone. Valerie's phone app should **borrow them through Android's own permission screens** instead of asking for passwords:

| What | Android flow | Permission / API | Works offline? |
|---|---|---|---|
| Pick which Google account Valerie may use | System account picker: `AccountManager.newChooseAccountIntent(...)` with type `com.google` (Jeremy taps one account; the app sees only that one) | none extra for the picker | picker yes |
| Read Gmail / Calendar / Drive for that account online | Google Sign-In on the phone (Credential Manager + Authorization API) asking for read-only scopes, e.g. `gmail.readonly`, `calendar.readonly`. Android shows Google's "Allow Valerie to…" screen; the token is held by Google Play services, not by Valerie | Google consent screen per scope; needs a free Google Cloud OAuth client for the app (one-time setup Jeremy does himself) | no, needs internet |
| Phone calendar (all accounts synced to the phone) | `CalendarContract` provider | `READ_CALENDAR` (Android asks "Allow Valerie to access your calendar?") | **yes**, reads the phone's synced copy |
| Contacts | `ContactsContract` provider | `READ_CONTACTS` | **yes** |
| Hand off to other apps (open Gmail to a draft, start navigation, call) | ordinary Android intents; the other app does the action and Jeremy confirms there | none | depends on the app |

How it degrades:
- **Online:** the phone answers from the chosen account's Gmail/Calendar (read-only) plus the phone providers, and the laptop brain writes the reply.
- **Offline (no internet, but the laptop is on the home Wi-Fi):** Gmail via Google is unavailable; the phone still reads its synced calendar and contacts and the laptop brain falls back to Ollama.
- **Phone away from the laptop:** the app can't reach the brain. It says so plainly and can still read out today's calendar from the phone. No AI answer.

Rules: each permission is asked only when Jeremy first switches that connector on, read-only first, nothing sent to the laptop except the short answer text for that reply, and any send/delete stays a hand-off to the real app where Jeremy taps Send himself.

Order: phone calendar (offline, one permission, no Google setup) → contacts → account picker + Gmail read-only (needs the OAuth client).

## First small step (next build)

**"Phone notes" in the phone settings.**
1. A text box under ⚙ → "Phone notes", saved on the phone (like the voice settings are).
2. Every chat message from that phone sends `{device: "Rebel 6", notes: "..."}` along with the text.
3. The laptop adds it to that one reply's prompt as "Notes from Jeremy's phone", and does not store it.
4. Test: put "my parking spot is level 3" in phone notes, ask "where did I park?" on the phone gets it; the same question on the laptop does not.

After that: phone skills (same storage, a list of short skills), then the first phone connector (calendar, read-only).

## Not in scope now

No AI model on the phone. No copying laptop accounts to the phone. No syncing phone notes into laptop memory.
