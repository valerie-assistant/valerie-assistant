#!/bin/bash
# Portable Linux build: an archive you unpack anywhere and start with ./run.sh.
# Works on any Linux with python3 and tkinter; the first run sets up the rest in your home folder.
#   ./build_portable.sh <version> <output folder> [path to valerie.apk]
set -euo pipefail
VERSION="${1:?version, e.g. 3.1.3}"
OUTDIR="${2:?output folder}"
APK="${3:-}"
B="$(cd "$(dirname "$0")" && pwd)"
SRC="$B/../app"
NAME="valerie-assistant-$VERSION-linux-portable"
D="$OUTDIR/$NAME"
rm -rf "$D" && mkdir -p "$D/app/builtin_skills" "$D/downloads"
for f in "$SRC"/*.py; do install -m 644 "$f" "$D/app/"; done
install -m 644 "$SRC"/builtin_skills/*.md "$D/app/builtin_skills/"
cp -r "$B/../defaults" "$D/defaults"
install -m 755 "$B/setup_wizard.py" "$D/setup_wizard.py"
install -m 644 "$B/requirements.txt" "$D/requirements.txt"
[ -n "$APK" ] && [ -f "$APK" ] && install -m 644 "$APK" "$D/downloads/valerie.apk"
cat > "$D/run.sh" <<'RUN'
#!/bin/bash
# Start Valerie from this folder. First run: setup (downloads what Valerie needs into your home folder).
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="$HOME/.local/share/valerie-assistant"
CONF="$HOME/.config/valerie-assistant/config.json"
if ! python3 -c "import tkinter, dateutil, requests, psutil, PIL" 2>/dev/null; then
    echo "Valerie needs Python 3 with tkinter, python-dateutil, requests, psutil and Pillow."
    echo "On Debian/Ubuntu:  sudo apt install python3 python3-tk python3-venv python3-dateutil python3-requests python3-psutil python3-pil"
    exit 1
fi
if [ ! -x "$DATA/venv/bin/python" ] || ! grep -q '"setup_done": true' "$CONF" 2>/dev/null; then
    python3 "$HERE/setup_wizard.py" || exit 0
fi
cd "$HERE/app" && exec "$DATA/venv/bin/python" gui_bot.py "$@"
RUN
chmod 755 "$D/run.sh"
cat > "$D/README.txt" <<TXT
Valerie Assistant $VERSION (portable Linux)

Start:  ./run.sh   (from this folder)
Needs:  Python 3 with tkinter (see run.sh for the one-line install)
Phone:  the phone app is in downloads/valerie.apk. Set a phone PIN during setup or in Settings > Setup.
TXT
mkdir -p "$OUTDIR" && (cd "$OUTDIR" && tar -czf "$NAME.tar.gz" "$NAME")
echo "$OUTDIR/$NAME.tar.gz"
