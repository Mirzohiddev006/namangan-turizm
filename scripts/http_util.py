"""Polite HTTP GET for Wikimedia APIs: serial requests, minimum interval,
honours 429 Retry-After, exponential backoff on 5xx / network errors."""
from __future__ import annotations

import time

import httpx

from common import USER_AGENT

_client: httpx.Client | None = None
_last = 0.0
MIN_INTERVAL = 1.5  # seconds between requests


def client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"},
                               timeout=httpx.Timeout(60.0, connect=20.0), follow_redirects=True)
    return _client


def get_json(url: str, params: dict | None = None, attempts: int = 8, max_wait: float = 120.0) -> dict:
    global _last
    delay = 5.0
    last_err = None
    for i in range(attempts):
        gap = time.monotonic() - _last
        if gap < MIN_INTERVAL:
            time.sleep(MIN_INTERVAL - gap)
        _last = time.monotonic()
        try:
            r = client().get(url, params=params)
        except httpx.HTTPError as e:
            last_err = e
            time.sleep(min(delay, max_wait))
            delay *= 2
            continue
        if r.status_code == 429 or r.status_code >= 500:
            ra = r.headers.get("retry-after")
            wait = float(ra) + 1 if ra and ra.isdigit() else delay
            wait = min(wait, max_wait)
            print(f"  HTTP {r.status_code} from {url.split('/')[2]}; waiting {wait:.0f}s (attempt {i + 1}/{attempts})")
            time.sleep(wait)
            delay *= 2
            last_err = RuntimeError(f"HTTP {r.status_code}")
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"GET {url} failed after {attempts} attempts: {last_err}")
