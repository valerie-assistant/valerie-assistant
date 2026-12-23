# Valerie dev log

A running record of builds, releases and public listing updates. Newest first.
Every change to a public listing (GitHub release, website, itch.io) gets an entry here.

## 2026-12-23 — Version 3.1.4 rebuilt from `ca562ce`, release and listings updated

**Source:** commit `ca562ce` on `main` (includes the security checks).

**Changes since 3.1.3**
- Offline library and document answers show source, date and whether the index is current. No-result, offline and low-confidence states are labelled.
- Personal coordinator keeps check-in memory per workspace (open items carry forward, missed check-ins counted once).
- Computer health: checks are read-only; saving the normal setup needs owner approval.
- Specialist jobs: job IDs, duplicate refusal, one free job at a time, cancel. Specialist work uses OmniRoute only for models the owner lists.
- Remote approvals: quiet hours set in Settings; routine alerts held until quiet hours end; approvals are single-use and expire.
- Security checks: ports open to the network that the owner hasn't marked as expected; devices on the local network not in the owner's known list.
- Vetted skill refresh from the Valerie skills folder, installed only after approval.
- Public defaults: no personal drive paths in shipped code.

**Builds**
| File | Built from | Notes |
|---|---|---|
| `Valerie-3.1.4-linux.deb` | `ca562ce` | Includes the Android app for phone downloads |
| `Valerie-3.1.4-linux-portable.tar.gz` | `ca562ce` | Run `run.sh` after unpacking |
| `Valerie-3.1.4-windows.exe` | `ca562ce` (GitHub Actions run 51416630783) | Voice input not included yet |
| `Valerie-3.1.4-android.apk` | 3.1.4 wrapper, versionCode 13 | Unchanged this round |

**Earlier 3.1.4 files** (built from `de399d2`, replaced by the rebuild above) are not published.

**Not verified:** Windows exe on a Windows PC; live phone round trip on this release; real offline library pack; live scheduled check-ins.

**Public listings**
- GitHub release `v3.1.4`: files replaced with the rebuild above (see SHA256SUMS in the release).
- Website valerie-assistant.github.io: links point at `v3.1.4`; platforms list Linux, Windows and Android; OmniRoute described as optional.
- itch.io (htmlgifted-cyber/valerie-assistant): **not yet updated.** Still shows 3.0.0, Linux only, and an install file name that doesn't exist. Planned text and uploads are in the next entry once done.

## 2026-12-23 — Public wording and icon

- Website: platform chips now list Windows; the offline card describes OmniRoute as optional and set up by the user.
- Organization profile README: Valerie runs on Linux, Windows and Android; cloud AIs and OmniRoute are optional.
- Org icon: exported from the site's SVG as a 500×500 PNG for the organization's profile picture (upload by hand in GitHub settings).
- Still owner-only: the personal contact email shown on the organization profile.

## 2026-12-23 — Version 3.1.4 first build (superseded)

- Built from `de399d2`, released as `v3.1.4`, then replaced by the rebuild above.

## 2026-12-23 — itch.io listing updated to 3.1.4

- Listing: short description, full description and install steps rewritten for 3.1.4. Platforms: Windows, Linux, Android.
- Release status set to Released (project complete, may receive updates). Price unchanged: $0 or donate.
- Downloads: the four 3.1.4 files are external links to the `v3.1.4` GitHub release: `.deb`, portable `.tar.gz`, `.exe`, `.apk`. The Windows, Linux and Android platform flags are set on the matching rows.
- Old uploads `valerie-assistant_3.0.0_all.deb` and `valerie.apk` are hidden from downloads, not deleted.
- Screenshots: the three 3.1.4 screenshots from the site (chat, settings, phone) were added by hand in the editor.
- AI disclosure on the listing: "AI Assisted" / "Code"; "AI generated, developer approved."
- Verified on the public page (https://htmlgifted-cyber.itch.io/valerie-assistant) after saving.
- Not verified on the public page: whether the Windows exe row shows the Windows platform flag, and whether the three screenshots are the final ones.

## 2026-12-23 — Organization profile credit and source location

- Organization profile README (valerie-assistant/.github): the credit line now reads "Made by HtmlGifted-cyber" instead of a personal name. The links were checked: website, itch.io listing, source code, releases, issues and profile all load.
- Source code location: the Valerie source lives only in the organization's repo, valerie-assistant/valerie-assistant. The old personal address redirects there; no separate copy remains under HtmlGifted-cyber. The organization hosts the source code and the website (valerie-assistant.github.io).
- Not changed: the itch.io listing and the GitHub release files.
