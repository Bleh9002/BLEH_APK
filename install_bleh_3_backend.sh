#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

ROOT="$HOME/BLEH_AI"
BASE="https://raw.githubusercontent.com/Bleh9002/BLEH_APK/feat/bleh-ai-3.0-assistant-suite-20261219"
FILES=(ai_brain.py assistant_tools.py dashboard_void_violet.html)

if [ ! -d "$ROOT" ] || [ ! -f "$ROOT/dashboard_server.py" ] || [ ! -f "$ROOT/phone_tools.py" ]; then
  echo "BLEH backend folder was not found at $ROOT. Nothing was changed."
  exit 1
fi
if ! command -v python >/dev/null 2>&1 || ! command -v curl >/dev/null 2>&1; then
  echo "Python and curl are required in Termux. Nothing was changed."
  exit 1
fi

STAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_DIR="$HOME/storage/shared/Download/BLEH_BACKUP"
if [ ! -d "$HOME/storage/shared" ]; then
  BACKUP_DIR="$HOME/BLEH_BACKUP"
fi
mkdir -p "$BACKUP_DIR"
WORK="$(mktemp -d)"
RESTORE_NEEDED=0
cleanup() {
  if [ "$RESTORE_NEEDED" -eq 1 ]; then
    echo "Update failed. Restoring the previous BLEH files..."
    for file in "${FILES[@]}"; do
      if [ -f "$WORK/backup/$file" ]; then
        cp -p "$WORK/backup/$file" "$ROOT/$file"
      elif [ "$file" = "assistant_tools.py" ]; then
        rm -f "$ROOT/$file"
      fi
    done
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT
mkdir -p "$WORK/backup" "$WORK/new"

for file in "${FILES[@]}"; do
  if [ -f "$ROOT/$file" ]; then cp -p "$ROOT/$file" "$WORK/backup/$file"; fi
  curl -fsSL --retry 3 --connect-timeout 15 "$BASE/$file" -o "$WORK/new/$file"
done

python -m py_compile "$WORK/new/ai_brain.py" "$WORK/new/assistant_tools.py"
tar -czf "$BACKUP_DIR/BLEH_AI_3.0_PRE_UPDATE_$STAMP.tar.gz" -C "$WORK/backup" .

RESTORE_NEEDED=1
for file in "${FILES[@]}"; do
  cp "$WORK/new/$file" "$ROOT/$file"
done
python -m py_compile "$ROOT/ai_brain.py" "$ROOT/assistant_tools.py"
RESTORE_NEEDED=0

echo "BLEH 3.0 backend files installed successfully."
echo "Backup: $BACKUP_DIR/BLEH_AI_3.0_PRE_UPDATE_$STAMP.tar.gz"
if command -v pkill >/dev/null 2>&1; then pkill -f '[d]ashboard_server.py' 2>/dev/null || true; fi
if [ -x "$HOME/bleh_start.sh" ]; then
  nohup "$HOME/bleh_start.sh" >/dev/null 2>&1 &
  echo "Dashboard server restart requested."
else
  echo "Open BLEH again to start the dashboard server."
fi
