"""Paginated reads from the CommCare HQ API, plus an offline stand-in for testing.

Only status codes and endpoint names are logged. Response bodies are never written to
the log, because an error page can echo back record content.
"""

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List
from urllib.parse import urljoin

MAX_RETRIES = 5


class LiveClient:
    def __init__(self, settings, log: Callable[[str], None]):
        import requests  # imported here so offline runs work without it

        self.requests = requests
        self.s = settings
        self.log = log
        self.base = f"{settings.base_host}/a/{settings.domain}/api/"
        self.headers = {"Authorization": f"ApiKey {settings.username}:{settings.api_key}"}

    def fetch_all(self, endpoint: str) -> List[Dict[str, Any]]:
        url = urljoin(self.base, endpoint)
        params: Dict[str, Any] = {"limit": self.s.page_limit}
        records: List[Dict[str, Any]] = []
        page = 0
        while url:
            page += 1
            for attempt in range(1, MAX_RETRIES + 1):
                r = self.requests.get(url, headers=self.headers, params=params, timeout=180)
                if r.status_code == 429 or r.status_code >= 500:
                    wait = min(30 * attempt, 120)
                    self.log(f"{endpoint} page {page}: status {r.status_code}, retry {attempt} in {wait} s")
                    time.sleep(wait)
                    continue
                break
            if r.status_code != 200:
                raise RuntimeError(f"{endpoint} page {page}: status {r.status_code}")
            data = r.json()
            batch = data.get("objects", []) if isinstance(data, dict) else data
            records.extend(batch)
            nxt = data.get("meta", {}).get("next") if isinstance(data, dict) else None
            # CommCare returns "next" as a path or a bare query string; urljoin handles both.
            url = urljoin(url, nxt) if nxt else None
            params = {}
            time.sleep(self.s.sleep_seconds)
        return records


class OfflineClient:
    """Reads fictional API pages from fixtures/<dataset>/page-N.json."""

    def __init__(self, fixtures: Path, log: Callable[[str], None]):
        self.fixtures = fixtures
        self.log = log

    def fetch_all(self, endpoint: str) -> List[Dict[str, Any]]:
        folder = self.fixtures / endpoint.strip("/").split("/")[0]
        records: List[Dict[str, Any]] = []
        page = 1
        while True:
            path = folder / f"page-{page}.json"
            if not path.exists():
                break
            data = json.loads(path.read_text(encoding="utf-8"))
            records.extend(data.get("objects", []))
            if not data.get("meta", {}).get("next"):
                break
            page += 1
        return records
