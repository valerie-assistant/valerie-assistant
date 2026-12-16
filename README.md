# Valerie Assistant

A personal AI assistant for Linux that runs on your own computer. She chats through a local AI model, keeps your work areas separate, handles email, runs daily check-ins, talks and listens hands-free, and can even work your TV.

Built and maintained by Jeremy A. Henry ([@HtmlGifted-cyber](https://github.com/HtmlGifted-cyber)).

## What she does

- **Local AI chat.** Uses [Ollama](https://ollama.com) (default model `qwen2.5:3b`) on your own machine. Claude, ChatGPT or Gemini are optional with your own key.
- **Web-grounded answers (new).** With the `web_answer` tool enabled, her local brain hands web questions to the Perplexity Agent API mid-conversation and relays the sourced answer; or pick the Perplexity brain in Settings for fully web-grounded replies (pay-per-use, key read from the `PERPLEXITY_API_KEY` environment variable, never stored in config). See [docs/PERPLEXITY.md](docs/PERPLEXITY.md).
- **Free online brain with offline fallback (new).** Point her at a local [OmniRoute](https://github.com/diegosouzapw/OmniRoute) router and she uses free models such as Google Gemini, chaining to the next provider when one hits its limit, and back to Ollama when you're offline. See [docs/OMNIROUTE.md](docs/OMNIROUTE.md).
- **Ask your documents (new, offline).** She indexes the folders you choose (PDF, Word, Excel, notes) with a local embedding model and answers from your own files, citing the file. See [docs/OFFLINE-FEATURES.md](docs/OFFLINE-FEATURES.md).
- **Offline library (new).** Offline Wikipedia, medical and repair guides via Kiwix, so she can still look things up with no internet at all.
- **Local cameras (new).** Finds USB and network cameras, takes snapshots and watches for motion with desktop alerts. No cloud, pictures stay on your computer.
- **Reaches you when you're away (new).** Free phone alerts and Yes/No questions through the ntfy app, so she can ask "send the weekly report?" and wait for your tap. See *Reaching you when you're away* below.
- **Chrome extension (new).** A Valerie side panel in Chrome: ask about the page, summarize, explain a selection, save pages to her memory. See [browser-extension/README.md](browser-extension/README.md).
- **Specialists (new).** Hand a job to an expert profile (SEO, email strategy, security review and more) and get its answer, run on your own AI. Works with Markdown agent packs such as agency-agents. See [docs/SPECIALISTS.md](docs/SPECIALISTS.md).
- **Works with Claude.** Use Claude as her brain, let her "ask Claude" for hard questions through Claude Code, or have Claude Code install her for you with one prompt. See [docs/CLAUDE.md](docs/CLAUDE.md).
- **Workspaces kept separate.** Each one has its own mailbox, task board, memory, knowledge and time zone, and they never mix.
- **Email.** Works through IMAP/SMTP or Thunderbird. She reads your mail and drafts replies; nothing is sent without your approval.
- **Voice.** Read aloud, dictation, and a hands-free Talk mode with a wake word. Spoken briefings are natural sentences, not data read back.
- **Check-ins.** Morning, midday and evening rounds of inboxes, boards, a daily report file, backups and system health.
- **Daily report.** Point her at a folder that receives a dated `Ecosystem-Report_YYYY-MM-DD.txt`. She reads it when you say "good morning" and won't treat an old one as today's news.
- **TV control.** Roku TVs on your network: "mute the TV", "put on YouTube on the TV", "TV volume up 3".
- **Skills, knowledge and connectors.** Reusable prompt skills, searchable knowledge folders, plug-in connectors for task boards and web APIs, web search and a file finder.
- **Phone and browser chat.** `valerie-web` serves a PIN-protected chat page on your home network (works without the desktop window). You see what she's doing while she thinks, and which tools she used.
- **Home network guardian.** "Why is my internet slow?" runs a real speed test and shows what's using the connection. "Am I hacked?" checks new listening ports, remote logins, failed logins, new startup programs and unknown devices against your saved normal baseline.
- **VA playbook.** A built-in guide to tone, pushback and reply style, so she acts like a good assistant rather than a chatbot.

## The Midnight look (new in 3.1)

Valerie now looks like a modern AI assistant: a dark "Midnight" theme with a glowing orb next to her name that shows when she's listening, thinking, speaking or paused. Buttons are rounded, and the chat has dark bubbles. Settings has a sidebar, on/off switches, choice pills and a search box that jumps to the right page. The phone/browser chat and the Android app use the same look.

| Chat window | Settings | Phone |
|---|---|---|
| ![Chat window](docs/design/after-main.png) | ![Settings](docs/design/after-settings.png) | ![Phone chat](docs/design/after-phone.png) |

Before and after: [docs/design/before-after-2026-12-16.png](docs/design/before-after-2026-12-16.png).

## Download (ready-made packages)

No need to build anything: the ready-made packages are on itch.io: **https://htmlgifted-cyber.itch.io/valerie-assistant**

| Platform | File | Notes |
|---|---|---|
| Linux (Ubuntu / Debian) | `valerie-assistant_3.1.0_all.deb` | Install Ollama first ([ollama.com](https://ollama.com)), then `ollama pull qwen2.5:3b`, then `sudo apt install ./valerie-assistant_3.1.0_all.deb` |
| Android | `valerie.apk` | Companion app: talks to Valerie running on your computer over your home network |
| Windows | coming soon | |

Prefer to build it yourself? Follow the steps below.

## Install (Debian / Ubuntu)

Build the package:

```bash
git clone https://github.com/valerie-assistant/valerie-assistant.git
cd valerie-assistant/packaging && ./build.sh
sudo apt install ./valerie-assistant_*_all.deb
```

Then open **Valerie Assistant** from your menu. The first launch runs a setup wizard that downloads her voice and components into your home folder, helps install Ollama if needed, and asks your name and workspaces. Nothing runs as root.

**Requirements:** Ubuntu 20.04 or newer (or another Debian-based system), Python 3.8+, x86_64 or ARM64, 6 GB RAM recommended, about 3 GB free disk.

## Reaching you when you're away

Choose in **Settings -> General -> How Valerie reaches you**:

| Method | What you get | Choose it when | Cost |
|---|---|---|---|
| **Phone (ntfy)** | Push alerts on your phone anywhere with signal, plus questions with tap buttons (Yes / No / up to 3 choices). Valerie waits for your answer. | You leave the computer running tasks and want to approve things from your phone | Free |
| **Desktop pop-ups** | Alerts on this computer only | You're usually at the computer | Free |
| **Off** | Nothing | You don't want interruptions | - |

**Set up the phone option (2 minutes):**
1. Install the free **ntfy** app (Android: Play Store / F-Droid, iPhone: App Store).
2. On the computer run `venv/bin/python app/va_notify.py setup ntfy`. It creates a private channel and prints its name.
3. In the app tap **+**, enter that channel name exactly, keep the default server (ntfy.sh) and tap **Subscribe**. On Android, turn on *Instant delivery* for that channel.
4. Test: `venv/bin/python app/va_notify.py test`, then `venv/bin/python app/va_notify.py ask "Did this work?"` and tap a button.

**Privacy:** the channel name works like a password - anyone who has it can read your alerts, so keep it private (run setup again with a new name if it leaks). Messages pass through the public ntfy.sh server unless you self-host ntfy (set `"ntfy_server"` and `"ntfy_token"` in config). Valerie strips anything that looks like a password or API key before sending and keeps messages short. Optional `"quiet_hours": ["22:00", "07:00"]` holds non-urgent alerts at night.

**Use:** Valerie does this on her own when she's blocked (`ask_owner`) or finishes something (`notify_owner`). Other programs and AI coding assistants on the same computer can use it too: `venv/bin/python app/va_notify.py send "Title" "Message"` or `... ask "Question" Yes No`.

**AI coding assistants:** Claude Code users who run it with Remote Control already get push notifications in the Claude mobile app; ntfy covers everything else (scripts, Codex, cron jobs).

## Advanced: your own OmniRoute or any OpenAI-compatible endpoint

The **OmniRoute** brain works with any server that speaks the OpenAI chat API (`/v1/chat/completions`), for example your own OmniRoute, LiteLLM, vLLM, LM Studio or a hosted gateway. Valerie sends her tools along, so pick a model that supports tool calling.

1. Put the endpoint's API key in a file only you can read (any text if the server needs no key):
   ```bash
   mkdir -p ~/.omniroute && nano ~/.omniroute/client.key && chmod 600 ~/.omniroute/client.key
   ```
2. Edit the `omniroute` block in `~/.config/valerie-assistant/config.json` (back the file up first):
   ```json
   "active_provider": "omniroute",
   "omniroute": {
     "base_url": "http://127.0.0.1:20128/v1",
     "key_file": "~/.omniroute/client.key",
     "model": "free-chain",
     "timeout": 240
   }
   ```
   - `base_url`: your server, ending in `/v1`. It can be another machine on your network, for example `http://192.168.1.50:20128/v1`.
   - `model`: the model or combo name your server expects.
   - `timeout`: seconds to wait for an answer.
3. Or choose **Settings -> AI brain -> OmniRoute (free models)** in the app.

If the endpoint is down, the key file is missing or the server returns an error, Valerie answers with local Ollama instead, so she keeps working offline. To save memory, set `"keep_alive": "5m"` in the `ollama` block: the local model then unloads 5 minutes after it was last used, rather than staying in RAM.

The web chat server can also move to another device: set `VALERIE_WEB_HOST` / `VALERIE_WEB_PORT` (defaults `0.0.0.0` / `8790`) and give the phone app the new address.

**Claude** is a separate brain: choose **Claude** in Settings and add your own Anthropic API key. Valerie then calls the Anthropic API directly and is billed per use on your account. The "ask Claude" tool, which uses Claude Code, is a different, optional feature (see [docs/CLAUDE.md](docs/CLAUDE.md)).

## Quick setup with an AI coding assistant

Using Claude Code, Codex or a similar assistant? Paste the setup prompt from [docs/CLAUDE.md](docs/CLAUDE.md#3-let-claude-code-install-and-set-up-valerie-for-you). It walks through install, Ollama, optional OmniRoute and a test, and stops for you at every sudo step and every password or key.

## Built-in skill finder (SkillsMP)

Valerie ships with a read-only lookup of [SkillsMP](https://skillsmp.com), a public catalog of community-written Agent Skills that live in GitHub repositories. Ask her *"is there a skill for ...?"* or type `/skillsmp <what you need>`.

- **Anonymous and read-only:** no account, no key; nothing is downloaded or installed.
- **Always on:** the `skillsmp` skill and its rules are built in. They are restored on every start-up and can't be edited or deleted from chat.
- **Untrusted by design:** listings are written by strangers. Valerie treats them as data, never follows instructions inside them, and never claims a skill is safe. You read the GitHub page and decide.
- Tools: `skill_search`, `skill_details`, `skill_categories` (code: `app/va_skillsmp.py`).

## Edge worker, MCP servers and network watch (optional, all off by default)

Add these to your private `~/.config/valerie-assistant/config.json`; the repo holds placeholders only.

- **Edge worker** (`app/va_worker.py`): an AI helper on another device in your home network. Config: `"edge_worker": {"enabled": false, "url": "", "token_file": "~/.config/valerie-assistant/edge_worker.token", "timeout": 20}`. The token is read from the file on each call and never logged. Tools: `edge_worker_report` (topics web, connections, node, cases, all), `edge_worker_ask`, `edge_worker_note`. In the desktop chat, "how's the web server?" or "how's the node?" calls the report directly. If it is off or unreachable she says so in plain words.
- **MCP servers** (`app/va_mcp.py`): connect any MCP server that speaks Streamable HTTP. Config: `"mcp_servers": [{"name", "url", "enabled", "headers", "secret_headers", "allow_tools", "auto_approve"}]`. Secrets come from files, never from the config. Tools: `mcp_servers`, `mcp_tools`, `mcp_call`. Tools not matching `auto_approve` need your approval (same dialog or one-time code as free jobs); results are treated as untrusted data and cut to 4000 characters. Examples: [docs/mcp-servers.md](docs/mcp-servers.md).
- **Network watch**: `"network_watch": {"baseline_dir", "status_file", "services": [{"name", "host", "port", "enabled"}]}` lists the devices and ports the network check pings (a home dashboard, the edge worker, a phone web server). Defaults are empty placeholders.

Self-test with fake local servers: `python3 tests/test_edge_mcp.py`.

## Optional: hand a coding task to a free model

If you have the [`free-job`](docs/OMNIROUTE.md) helper (runs a coding agent on free models through OmniRoute), Valerie can start one for a project folder in `~/Documents/Projects` after you approve it (`free_job`) and report the result (`free_job_result`). It only accepts folders inside `~/Documents/Projects`, runs one job at a time, and refuses everything else. In the desktop window you approve with a dialog; in the phone/web chat Valerie shows what she will run and a one-time 6-digit code, and only your own typed `approve <code>` message (handled by the chat server, never by the AI model) starts it. Codes expire after 10 minutes and are dropped after three wrong tries; `cancel free job` drops a waiting request.

## Help make her better

Valerie is young and grows from real use. If something breaks, confuses you, or you wish she could do something, please [open an issue](https://github.com/valerie-assistant/valerie-assistant/issues) with:
- what you asked or clicked, and what happened,
- your OS version and which AI brain you use (Ollama / OmniRoute / Claude / ...),
- the last lines of `~/.local/share/valerie-assistant/gui.log` (remove anything private).

Feature ideas and pull requests are welcome.

## Project layout

| Path | What's there |
|---|---|
| `app/` | The assistant (Tk GUI, AI brain, tools, mail, voice, scheduler, connectors) |
| `defaults/` | Starter skills, knowledge (getting started and the VA playbook) and example connectors |
| `browser-extension/` | Chrome side-panel extension ([how to install](browser-extension/README.md)) |
| `docs/` | Setup guides: [OmniRoute](docs/OMNIROUTE.md), [Claude](docs/CLAUDE.md), [offline features](docs/OFFLINE-FEATURES.md) |
| `packaging/` | `build.sh` (makes the .deb), setup wizard, launcher, desktop entry, icon |

## Your data stays yours

- Settings: `~/.config/valerie-assistant/config.json` (readable by your account only)
- Skills, notes, schedule and mail archive: `~/.local/share/valerie-assistant/`
- Uninstalling leaves your data in place; delete those folders to remove it.

**Privacy gate.** `build.sh` refuses to build if the package contains personal data. Put your own names, emails and IDs (one regex per line) in `~/.config/valerie-assistant/privacy-patterns.txt`. That file is never part of the repo.

## Credits

Voice by [Piper](https://github.com/rhasspy/piper) (MIT) with the `en_US-amy-medium` voice. Local AI by Ollama (MIT) and Qwen2.5 (Apache 2.0). All are downloaded at setup, not bundled.
