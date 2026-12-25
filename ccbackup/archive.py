"""Zip a run folder, encrypt the zip, and delete runs older than the retention period."""

import shutil
import time
import zipfile
from pathlib import Path
from typing import List


def zip_run(run_dir: Path, archive_dir: Path) -> Path:
    archive_dir.mkdir(parents=True, exist_ok=True)
    path = archive_dir / f"{run_dir.name}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(run_dir.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(run_dir.parent))
    return path


def encrypt_file(path: Path, key: str) -> Path:
    from cryptography.fernet import Fernet

    out = path.with_suffix(path.suffix + ".enc")
    out.write_bytes(Fernet(key.encode()).encrypt(path.read_bytes()))
    path.unlink()
    return out


def decrypt_file(path: Path, key: str, out: Path) -> Path:
    from cryptography.fernet import Fernet

    out.write_bytes(Fernet(key.encode()).decrypt(path.read_bytes()))
    return out


def prune(output_dir: Path, retention_days: int) -> List[str]:
    """Remove run folders and archives whose modification time is older than the limit."""
    if retention_days <= 0:
        return []
    cutoff = time.time() - retention_days * 86400
    removed = []
    for p in list(output_dir.glob("backup-*")) + list((output_dir / "archives").glob("backup-*")):
        if p.stat().st_mtime < cutoff:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
            removed.append(p.name)
    return removed
