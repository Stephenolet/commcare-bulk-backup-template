"""Read settings from the environment (or a .env file next to the scripts)."""

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PLACEHOLDERS = {"", "your-project-space", "you@example.org", "paste-your-api-key-here", "paste-a-generated-key-here"}


@dataclass
class Settings:
    domain: str
    username: str
    api_key: str
    base_host: str
    page_limit: int
    sleep_seconds: float
    encryption_key: str
    retention_days: int
    keep_plaintext: bool
    output_dir: Path
    offline: bool


def _flag(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes"}


def load(offline: bool = False) -> Settings:
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    s = Settings(
        domain=os.getenv("COMMCARE_DOMAIN", "").strip(),
        username=os.getenv("COMMCARE_USERNAME", "").strip(),
        api_key=os.getenv("COMMCARE_API_KEY", "").strip(),
        base_host=os.getenv("COMMCARE_BASE_HOST", "https://www.commcarehq.org").rstrip("/"),
        page_limit=int(os.getenv("COMMCARE_PAGE_LIMIT", "100")),
        sleep_seconds=float(os.getenv("COMMCARE_SLEEP_SECONDS", "0.5")),
        encryption_key=os.getenv("BACKUP_ENCRYPTION_KEY", "").strip(),
        retention_days=int(os.getenv("BACKUP_RETENTION_DAYS", "30")),
        keep_plaintext=_flag(os.getenv("BACKUP_KEEP_PLAINTEXT", "false")),
        output_dir=Path(os.getenv("BACKUP_OUTPUT_DIR", str(ROOT / "outputs"))),
        offline=offline,
    )

    if offline:
        s.domain = s.domain if s.domain not in PLACEHOLDERS else "demo-project"
        return s

    missing = [name for name, value in [("COMMCARE_DOMAIN", s.domain), ("COMMCARE_USERNAME", s.username),
                                        ("COMMCARE_API_KEY", s.api_key)] if value in PLACEHOLDERS]
    if missing:
        raise SystemExit("Set these in .env before a live run: " + ", ".join(missing))
    if s.encryption_key in PLACEHOLDERS and not s.keep_plaintext:
        raise SystemExit("Set BACKUP_ENCRYPTION_KEY in .env (python make-key.py prints one), "
                         "or set BACKUP_KEEP_PLAINTEXT=true to accept unencrypted output.")
    return s
