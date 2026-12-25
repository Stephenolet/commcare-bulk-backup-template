"""Back up forms, cases, users and locations from a CommCare HQ project space.

Live run (needs .env):   python run-backup.py
Offline test run:        python run-backup.py --offline

Each run writes outputs/backup-YYYYMMDD-HHMMSS/, packs it into an encrypted archive in
outputs/archives/, removes the plain-text folder unless BACKUP_KEEP_PLAINTEXT=true, and
deletes runs older than BACKUP_RETENTION_DAYS.
"""

import argparse
import fcntl
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

from ccbackup import archive, outputs, settings
from ccbackup.client import LiveClient, OfflineClient

ENDPOINTS = {
    "forms": "form/v1/",
    "cases": "case/v2/",
    "users": "user/v1/",
    "locations": "location/v1/",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="read fictional pages from fixtures/ instead of the API")
    args = ap.parse_args()

    os.umask(0o077)  # every file this run creates is readable by its owner only
    s = settings.load(offline=args.offline)
    s.output_dir.mkdir(parents=True, exist_ok=True)

    lock = open(s.output_dir / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Another backup run is still in progress. Exiting.")
        return 1

    run_dir = s.output_dir / f"backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    run_dir.mkdir()
    log_path = s.output_dir / "backup.log"

    def log(msg: str) -> None:
        line = f"{datetime.now().isoformat(timespec='seconds')} | {msg}"
        print(line)
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    log(f"Run started ({'offline test' if s.offline else 'live'}), project space {s.domain}")
    client = OfflineClient(settings.ROOT / "fixtures", log) if s.offline else LiveClient(s, log)

    datasets, summary, failed = {}, {}, []
    for name, endpoint in ENDPOINTS.items():
        try:
            records = client.fetch_all(endpoint)
            datasets[name] = outputs.write_dataset(run_dir, name, records)
            summary[name] = len(records)
            log(f"{name}: {len(records)} records")
        except Exception as exc:  # keep going so one failing endpoint does not stop the others
            datasets[name] = None
            failed.append(name)
            log(f"{name}: FAILED ({exc})")

    types = outputs.write_forms_by_type(run_dir, datasets.get("forms"))
    outputs.write_workbook(run_dir, datasets)
    (run_dir / "run-summary.json").write_text(json.dumps(
        {"run": run_dir.name, "mode": "offline" if s.offline else "live", "records": summary,
         "form_types": types, "failed": failed}, indent=1), encoding="utf-8")

    packed = archive.zip_run(run_dir, s.output_dir / "archives")
    if s.encryption_key and s.encryption_key not in settings.PLACEHOLDERS:
        packed = archive.encrypt_file(packed, s.encryption_key)
        log(f"Encrypted archive: {packed.name}")
    else:
        log(f"Archive NOT encrypted: {packed.name}")

    if not s.keep_plaintext:
        shutil.rmtree(run_dir)
        log("Plain-text run folder removed")

    removed = archive.prune(s.output_dir, s.retention_days)
    if removed:
        log(f"Retention: removed {len(removed)} item(s) older than {s.retention_days} days")

    log("Run finished" + (f" with failures: {', '.join(failed)}" if failed else ""))
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
