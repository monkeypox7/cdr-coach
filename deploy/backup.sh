#!/bin/sh
# Daily backup of data/ (client files + app.db) for the live server. Keeps 14 days. Run it from cron as the app user:
#   30 2 * * * /home/ce/cdr-coach/deploy/backup.sh
# Copy the newest files to your own PC now and then (scp). Never put them in GitHub: they hold client documents.
set -e
APP="${APP:-$HOME/cdr-coach}"
OUT="${OUT:-$HOME/backups}"
PY="${PY:-$APP/.venv/bin/python}"
STAMP=$(date +%F)
mkdir -p "$OUT"
"$PY" - "$APP/data/app.db" "$OUT/app-$STAMP.db" <<'PYEOF'
import sqlite3, sys
src, dst = sqlite3.connect(sys.argv[1]), sqlite3.connect(sys.argv[2])
with dst:
    src.backup(dst)  # a safe copy even while the app is writing
PYEOF
tar -czf "$OUT/files-$STAMP.tar.gz" -C "$APP" --exclude=data/app.db --exclude='data/app.db-*' data
find "$OUT" -type f -mtime +14 -delete
echo "backup ok: $OUT ($STAMP)"
