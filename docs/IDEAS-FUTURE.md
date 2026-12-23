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

## Two editions: developer build and open-source build (Jeremy, Dec 16)
- Every new feature lands in Jeremy's developer (admin) build first. He uses and tests it.
- Only after he approves does it move into the open-source GitHub build. Unready features stay admin-only behind a feature flag, so the public code never needs them.

## Check-ins from the ecosystem workers (recommended first step)
- The Author, MOC and Cairn workers on the laptop each run a daily scheduled email check in their own ecosystem.
- Each writes a short report to a known folder. Valerie reads the newest reports aloud at check-in.
- Each ecosystem stays separate: Valerie never logs into those inboxes herself.
- This uses what already exists and works offline; Valerie reads the last reports.

## Developer-only: several Composio accounts
- In the developer build, Valerie connects to the Author, MOC and Cairn Composio accounts on the laptop, one account per ecosystem, with no crossover, through Composio's MCP connection.
- Online, she checks live ecosystem information. Offline, she works with the laptop workers (testing, Lab Tanks and Valerie builds) and syncs or pushes when the connection returns.

## Simpler app, richer settings
- Keep the main Valerie window slim. Move features into Settings and make those pages more visual and interactive.

## First-run setup interview
- Valerie interviews a new user: what they want to build or do, and which accounts to connect.
- Accounts connect through Composio, or the Apps Script web-app guide, so Google passwords never touch Valerie.
- She recommends skills and MCP connections that work well offline.
- Idea: a dedicated public GitHub repo of offline-friendly skills and MCP servers that Valerie is built to recommend.

## Release process: developer build first, then public (Jeremy, Dec 16)
Expands "Two editions" above into the actual steps.
1. Every feature lands in the developer build, behind a `developer.*` flag in config.json (as the check-in report and updates folder already are).
2. Jeremy tests it for about a week: bugs, critiques, settings changes. Fixes go in during that week.
3. When he approves: strip or keep-off the developer-only parts, run the public build **with every developer flag absent** (fresh config) and check it still starts, chats offline and passes the tests.
4. Only then push the public build to GitHub. The public build is a customizable offline assistant; nothing in it depends on Jeremy's folders, accounts or workers.
- Possible helper: a `packaging/check-public.sh` that runs the tests with an empty HOME and greps the diff for developer-only paths before a push.

## Users customize their own copy through an AI (Jeremy, Dec 16)
- A user points Claude Code (or any coding AI) at Valerie's GitHub repo through an MCP URL and asks it to build their own version.
- So the repo's docs must be written for an AI reader, not just people:
  - `AGENTS.md` (and/or `llms.txt`) at the repo root: what Valerie is, the folder map, how to run the tests, the rules (offline-first, ask before sending, never store passwords).
  - `docs/BUILD.md`: build the .deb / Windows .exe / phone app step by step, with the exact commands.
  - `docs/CUSTOMIZE.md`: the common changes with file and function names - add a tool (`app/tools.py`), add a skill (Markdown file), add a workspace, change the look (`app/theme.py`), add a connector.
- Goal: the MCP URL serves working instructions an AI can follow end to end, not just a pile of files. docs/CLAUDE.md is a start.

## AI skills over MCP: working skills, online and offline (Jeremy, Dec 16)
- Valerie uses Jeremy's ai-skills repo two ways:
  - **Offline:** from the downloaded copy on the laptop (a local folder Valerie indexes).
  - **Online:** through the ai-skills MCP URL, so she always has the newest version.
  - Same skill names both ways; online wins when reachable, local copy otherwise.
- The skills are **working skills**, not reference reading: when asked "code me a WordPress plugin that does X", she loads that skill's method and follows it step by step (plan, write files, test), using her tools and asking before anything outward-facing.
- Builds on what exists: `app/skills.py` (prompt skills) and `app/va_mcp.py` (MCP client). Open question for later: which skills run on the local model vs. need OmniRoute/Claude for quality.

## Two codebases: developer and open-source (Jeremy's rule, Dec 17) - PROPOSAL, not done yet
Today it's one repo, one `main`, with `developer.*` flags in config.json. Jeremy wants them truly separate: everything is built and tested in the developer code first; after testing he picks which features move to the open-source code, which is packaged and released on its own.

**Recommended: two branches in this one repo, with the developer branch never pushed.**
- `dev` - the developer code. All new work lands here. It holds Jeremy's own parts (check-in report, updates folder, ecosystem names, Composio multi-account). It has **no upstream**, and `git config branch.dev.pushRemote no-push` makes an accidental `git push` fail.
- `main` - the open-source code, the only branch that goes to GitHub. It only receives features Jeremy picked, brought over with `git cherry-pick` of their commits (each feature kept in its own commits on `dev` so it can be picked cleanly).
- Developer-only files go in `app/dev/` on `dev` (e.g. `app/dev/eco_reports.py`, `app/dev/va_updates.py`), and the hooks in shared files are one guarded line (`try: import dev... except ImportError: dev = None`). So `main` simply has no `app/dev/` folder, and the shared files stay almost identical - cherry-picks rarely conflict.
- Packaging: `packaging/build.sh` builds whatever branch is checked out; developer builds get a `~devN` version (e.g. `3.1.4~dev1`), which sorts *before* `3.1.4`, so the public release installs over it cleanly.
- Before any push of `main`: run the tests with an empty HOME, and `git diff origin/main..main -- app/dev` must be empty (a small `packaging/check-public.sh`).

**Alternatives considered:**
- *Two separate repos (a private dev repo + the public repo):* strongest separation, but every picked feature is copied by hand between folders and history splits; more work each release.
- *Keep one branch with flags (today):* simplest, but developer code ships in the public repo (switched off), which is what Jeremy wants to avoid.

**Moving to it (one afternoon, when Jeremy says go):** create `dev` from today's `main`; move the developer modules into `app/dev/`; on `main`, remove `app/dev/` and the developer flags; check the public build runs with a fresh config; only then think about pushing.

## Author status question: "When did my last book go live on KDP?" (Jeremy, Dec 17)
- Jeremy wants to ask "what's my status in the Author ecosystem? When did my last book go live on KDP?"
- Data side (Control room): the daily check-in job adds KDP publish dates to the Author part of ECOSYSTEM-CHECKIN.md (or drops a KDP note into the updates folder).
- Valerie side (done in the developer build, Dec 17): "what's my status in X", "how are things going with X", "check in on X" and "give me an update on X" all start a named-topic updates check-in, which reads the check-in report and the updates folder and answers only from them. Once the KDP dates are in the report, she answers that question with no further code.

## Next Valerie round (Jeremy, Dec 17 2026, for after December 22)
- **Setup interview as the Settings experience:** visual and interactive. Valerie walks a new user through connecting everything. For several accounts she recommends Composio: connect all accounts there, then give Valerie that one connection (her "office").
- **Her own skills:** add a `valerie/` folder to the ai-skills repo. Build the ai-skills MCP URL into Valerie as her skills source, with the local copy used when offline. She can help build new skills from the ones she has.
- **Builds:** laptop .deb; APK installed on both the A10e and the Rebel 6; Windows .exe; a Mac version if Godot/packaging allows it from Linux (unsigned).
- **Mac support note** for itch.io and the repo: "built for Mac but not tested on one; bug reports are welcome, with no guarantee; volunteers to maintain Mac support are welcome."
- **Private interview mode** (a fixed interviewer persona, transcripts saved to a folder the owner chooses) was built as a developer experiment on Dec 16; the public build uses the generic journalist interview.
