#!/usr/bin/env bash
# Install the backup on a Debian or Ubuntu server. Run from the repository folder with sudo.
# Creates a service user with no login shell, installs to /opt/commcare-backup, stores
# output in /var/lib/commcare-backup, and enables the daily systemd timer.
set -euo pipefail

APP=/opt/commcare-backup
DATA=/var/lib/commcare-backup

if [ "$(id -u)" -ne 0 ]; then echo "Run with sudo."; exit 1; fi
if [ ! -f .env ]; then echo "Create .env from .env.example first."; exit 1; fi

apt-get update
apt-get install -y python3-venv

id ccbackup >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin ccbackup

install -d -o root -g ccbackup -m 750 "$APP"
cp -r ccbackup run-backup.py make-key.py decrypt-archive.py requirements.txt fixtures "$APP"/
install -o root -g ccbackup -m 640 .env "$APP/.env"
install -d -o ccbackup -g ccbackup -m 700 "$DATA"

python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install --quiet -r "$APP/requirements.txt"

install -m 644 deploy/commcare-backup.service deploy/commcare-backup.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now commcare-backup.timer

echo "Installed. Test now with: sudo systemctl start commcare-backup.service"
echo "Then read the log: sudo tail $DATA/backup.log"
