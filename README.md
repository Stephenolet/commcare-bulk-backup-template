# CommCare Bulk Backup Template

This repository makes a daily backup of a CommCare HQ project space through the CommCare API. It saves forms, cases, mobile users and locations as raw JSON, flat CSV files and one Excel workbook, and adds a field list for each dataset. It then packs the run into an encrypted archive and deletes archives older than a set number of days. It is a template: it holds no project names, accounts, keys or records, and the fixtures used for testing are fictional.

## What a run does

1. Reads every page of the form, case, user and location APIs, retrying when the server asks it to slow down.
2. Writes the run to `outputs/backup-YYYYMMDD-HHMMSS/`. Form submissions are also split into one file per form type.
3. Packs the run folder into a zip and encrypts it with the key in `.env`.
4. Removes the unencrypted run folder (unless `BACKUP_KEEP_PLAINTEXT=true`).
5. Deletes archives older than `BACKUP_RETENTION_DAYS`.

A short `run-summary.json` in each archive records the number of records per dataset and any endpoint that failed. The script exits with code 2 when an endpoint fails, so a monitoring tool can flag the run.

## Protecting the data

A backup of a project space is a full copy of personal data, so the defaults are cautious:

| Setting | Default |
| --- | --- |
| Archive encryption | Required for a live run unless you opt out with `BACKUP_KEEP_PLAINTEXT=true` |
| Plain-text run folder | Deleted after archiving |
| Retention | 30 days |
| File permissions | Owner only (umask 077) |
| Service account | A system user with no login shell, not root |
| Log content | Dataset names, record counts and status codes; never response bodies or credentials |

The field list in `data-dictionary/` gives field names, types and completeness without sample values, so it can go to people who should not see records.

Before using this on a real project, agree with the data owner where the archives may be kept, who holds the encryption key and how long backups are needed. Use an API key created for this job only, so it can be revoked on its own.

## Try it offline first

Python 3.9 or later, on Linux or macOS (the run lock uses `fcntl`, which Windows lacks):

```
python -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/python run-backup.py --offline
```

The offline run reads the fictional API pages in `fixtures/` and needs no account. To test encryption as well:

```
export BACKUP_ENCRYPTION_KEY=$(venv/bin/python make-key.py)
venv/bin/python run-backup.py --offline
venv/bin/python decrypt-archive.py outputs/archives/backup-*.zip.enc
```

## Install on a server

On a Debian or Ubuntu server, from this folder:

```
cp .env.example .env
nano .env            # project space, account, API key, encryption key
chmod 600 .env
sudo bash deploy/install.sh
sudo systemctl start commcare-backup.service
sudo tail /var/lib/commcare-backup/backup.log
```

`install.sh` creates the `ccbackup` service user, installs the code in `/opt/commcare-backup`, keeps output in `/var/lib/commcare-backup` and turns on a systemd timer that runs at 02:00 each day. The timer is the only scheduler; do not add a cron entry as well, or the backup will run twice. A lock file stops two runs overlapping if one is slow.

Keep a copy of the encryption key away from the server. An archive cannot be opened without it. Decrypted copies made with `decrypt-archive.py` should be deleted once you have finished with them.

## Files

| File | Purpose |
| --- | --- |
| `run-backup.py` | Runs one backup (`--offline` for the fictional fixtures) |
| `ccbackup/settings.py` | Reads and checks settings from `.env` |
| `ccbackup/client.py` | Paginated API reads and the offline stand-in |
| `ccbackup/outputs.py` | JSON, CSV, Excel, field lists and per-form files |
| `ccbackup/archive.py` | Zip, encryption and retention |
| `make-key.py` | Prints a new encryption key |
| `decrypt-archive.py` | Decrypts one archive |
| `deploy/` | Install script, systemd service and timer |
| `fixtures/` | Fictional API pages for offline testing |

## Licence and citation

Released under the MIT License. Citation details are in `CITATION.cff`.
