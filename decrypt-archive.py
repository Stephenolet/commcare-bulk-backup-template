"""Decrypt one backup archive.

Usage: python decrypt-archive.py outputs/archives/backup-20260101-020000.zip.enc

The key is read from BACKUP_ENCRYPTION_KEY (environment or .env). The decrypted zip is
written next to the encrypted file. Delete it once you have finished with it.
"""

import os
import sys
from pathlib import Path

from ccbackup import archive, settings

if len(sys.argv) != 2 or not sys.argv[1].endswith(".enc"):
    sys.exit("Usage: python decrypt-archive.py <archive>.zip.enc")

try:
    from dotenv import load_dotenv
    load_dotenv(settings.ROOT / ".env")
except ImportError:
    pass

key = os.getenv("BACKUP_ENCRYPTION_KEY", "").strip()
if not key:
    sys.exit("BACKUP_ENCRYPTION_KEY is not set")

src = Path(sys.argv[1])
os.umask(0o077)
out = archive.decrypt_file(src, key, src.with_suffix(""))
print(f"Decrypted to {out}")
