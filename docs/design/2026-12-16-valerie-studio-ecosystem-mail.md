# Valerie + Persona Studio + one Gmail per ecosystem (design, Dec 16 2026)

Status: **design only, nothing built.** Starting point for the next big Valerie piece.

## What Jeremy wants

1. **Valerie inside Persona Studio.** Studio is his all-in-one AI manager; Valerie should be reachable there, not only in her own window and phone page.
2. **One Gmail per ecosystem, kept apart.** Valerie reads three ecosystem inboxes with no bleed between them:
   - Author: Jeremy A. Henry
   - MOC: Jeremy A. Tedder
   - Cairn: Kimmy (Studio calls this persona "Kimi Lin (Raven)"; Jeremy to confirm the name)
3. **Notifications wake the right worker.** A Gmail notification on his phone reaches the laptop, wakes the matching ecosystem worker. That worker checks its own inbox, acts if it matters, reports to Valerie, and Valerie tells Jeremy.

## What exists today (checked Dec 16)

| Piece | Where | State |
|---|---|---|
| Separate mailboxes per "workspace" | Valerie `app/workspaces.py`, `mail_client.py`, `mail_router.py` | Built. Each workspace has its own IMAP/SMTP settings and app password; every mail call names one workspace, and replies are looked up in that same workspace only. |
| Valerie's current workspaces | `~/.config/valerie-assistant/config.json` | `home` = the Author Gmail (enabled, server set). `work` = the MOC coaching Gmail (enabled, IMAP host still blank). **No Cairn workspace.** |
| Thunderbird fallback | `thunderbird_mail.py` | Built; reads Thunderbird's copy when no password is set. |
| Valerie web API | `app/valerie_web.py`, port 8790, PIN login | Built; serves the phone chat. No machine-to-machine API (it expects a logged-in browser). |
| Reaching Jeremy | `va_notify.py` (ntfy / desktop pop-up, ask-with-buttons) | Built. |
| Ecosystem workers in Studio | `persona-studio/studio.py` worker registry | `author-worker`, `moc-worker`, `cairn-worker` are registered (role text only, endpoint is just a name; nothing runs behind them yet). |
| Studio boards | `worker/eco_board.py` (ecosystem updates), `worker/office.py` (approval inbox), `worker/scheduled_jobs.py` (cron jobs) | Built. Updates already carry an `ecosystem` field. |
| Link Studio ↔ Valerie | none | **No link today** in either direction. |
| Phone → laptop notifications | KDE Connect | Installed; the REVVL 6 is paired and reachable. Nothing listens to its notifications yet. |

So most of the parts exist. What's missing is the wiring between them.

## How the pieces connect

```
Phone Gmail notification
   │  KDE Connect mirrors it to the laptop desktop (D-Bus notification)
   ▼
notification watcher  (new, small, runs as a user service)
   │  only a WAKE signal: "a Gmail notification arrived, maybe for account X"
   │  never trusts or acts on the notification text itself
   ▼
Valerie: mail-check job for ONE workspace (author / moc / cairn)
   │  reads that workspace's inbox over IMAP with that workspace's own app password
   │  triage on the free brain (OmniRoute); nothing leaves the workspace
   ▼
Result: "nothing important" (logged)  or  "important: …"
   │
   ├─► Studio eco board: post_update(persona=<eco worker>, ecosystem=<eco>, text)
   │       → shows up under that worker in Studio (Valerie inside Studio)
   └─► Valerie tells Jeremy (chat + va_notify to phone if he's away)
```

**Who is "the worker".** The ecosystem worker is a Valerie mail job run *as* that ecosystem: a fixed workspace id, that workspace's mailbox only, and that ecosystem's Studio persona for reporting. This needs no new AI process per ecosystem. Studio's `author-worker` / `moc-worker` / `cairn-worker` entries become the faces of these jobs. If a real separate worker process is wanted later, it can take over the same contract.

**Valerie inside Studio (a).** Two small parts:
1. Valerie gets a local-only API (127.0.0.1, a token file like the edge worker's, never the PIN): `POST /api/ask` and `POST /api/mail-check {workspace}`.
2. Studio gets a "Valerie" panel or persona that calls that API, plus reads the eco board for her reports.
Studio code is not touched until Jeremy says so.

## Keeping the ecosystems apart (b): the rules

- One Valerie workspace per ecosystem: `author`, `moc`, `cairn`. Each has its own Gmail address and **its own Google app password**, entered by Jeremy in Settings > Mail (Claude never types or reads them).
- A mail job takes exactly one workspace id and cannot touch another (this is already how `mail_router` works; keep it that way and add a test that proves it).
- Triage prompts include only that workspace's mail and its own `about` line, never another inbox's content.
- Reports go to the eco board tagged with that ecosystem, and to Jeremy. No ecosystem's mail text is posted into another ecosystem's board, persona or public channel (ecosystem-map rule).
- Valerie's actions stay as today: she may read, label and draft; **sending, deleting or replying needs Jeremy's yes** (the existing confirm step).

## Waking the right worker (c): open questions and risks

- **Can we tell which account a notification is for?** Android Gmail puts the account address in the notification's small print for multi-account phones, but KDE Connect may forward only the title and text. Unknown until we look at real notifications. Fallback that still keeps separation: any Gmail notification wakes **all three** jobs, each checking only its own inbox. That costs three quick IMAP checks, not three AI calls (the AI only runs when there are new unread messages).
- **Notification text is untrusted.** It can contain anything a sender wrote. It is used only to decide *when* to check, never *what to do*.
- **Debounce.** Ten emails in a minute should cause one check per inbox, not ten.
- **Laptop limits.** 5.7 GB RAM: triage goes to OmniRoute; Ollama only as fallback and must unload after; one check at a time.
- **Phone off or away from Wi-Fi:** a plain timer check (e.g. every 30 min in business hours, per ecosystem's hours from Studio) covers missed notifications.

## First small step

**A read-only notification watcher that only logs.** A ~60-line script that listens to desktop notifications on D-Bus, keeps the ones mirrored by KDE Connect from the Gmail app, and writes one line per notification (time, app, title, and whether one of the three ecosystem addresses appears in it) to a log. No mail access, no AI, no actions.

Run it for a day of normal use. The log answers the big unknown (can we tell the account from the notification?) and decides between "wake one worker" and "wake all three". Everything after it is small:

1. Watcher logs only (this step).
2. Jeremy adds the Cairn workspace and fixes the MOC IMAP host in Settings > Mail (he enters the app passwords).
3. `mail-check <workspace>` job + a test that it can't read another workspace.
4. Watcher triggers the job (with debounce).
5. Job posts to the Studio eco board + tells Jeremy.
6. Valerie local API + Studio panel.

## Not in scope

No building yet. No Studio edits. No sending mail. No new Google accounts or OAuth apps (app passwords over IMAP, as today).
