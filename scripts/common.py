"""Shared conventions for data scripts.

Every record written to data/raw or data/clean MUST carry:
  source_name, source_url, fetched_at (ISO-8601 UTC).
Unknown values are null — never guessed.
"""
from __future__ import annotations

import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
USER_AGENT = "namangan-turizm-data/0.1 (+https://github.com/Mirzohiddev006/namangan-turizm)"

# Canonical administrative units (SPEC §1). Names to be confirmed against
# official sources in stage 2; slug is the stable key used everywhere.
UNITS: list[dict] = [
    {"slug": "namangan-shahri", "name_uz": "Namangan shahri", "unit_type": "city", "parent": None},
    {"slug": "davlatobod", "name_uz": "Davlatobod tumani", "unit_type": "city_district", "parent": "namangan-shahri"},
    {"slug": "yangi-namangan", "name_uz": "Yangi Namangan tumani", "unit_type": "city_district", "parent": "namangan-shahri"},
    {"slug": "chortoq", "name_uz": "Chortoq tumani", "unit_type": "district", "parent": None},
    {"slug": "chust", "name_uz": "Chust tumani", "unit_type": "district", "parent": None},
    {"slug": "kosonsoy", "name_uz": "Kosonsoy tumani", "unit_type": "district", "parent": None},
    {"slug": "mingbuloq", "name_uz": "Mingbuloq tumani", "unit_type": "district", "parent": None},
    {"slug": "namangan-tumani", "name_uz": "Namangan tumani", "unit_type": "district", "parent": None},
    {"slug": "norin", "name_uz": "Norin tumani", "unit_type": "district", "parent": None},
    {"slug": "pop", "name_uz": "Pop tumani", "unit_type": "district", "parent": None},
    {"slug": "toraqorgon", "name_uz": "To'raqo'rg'on tumani", "unit_type": "district", "parent": None},
    {"slug": "uchqorgon", "name_uz": "Uchqo'rg'on tumani", "unit_type": "district", "parent": None},
    {"slug": "uychi", "name_uz": "Uychi tumani", "unit_type": "district", "parent": None},
    {"slug": "yangiqorgon", "name_uz": "Yangiqo'rg'on tumani", "unit_type": "district", "parent": None},
]

INDICATORS = [
    "accommodation_count", "rooms", "beds", "guests_total", "guests_domestic",
    "guests_foreign", "overnights", "tourism_services_volume", "tour_operators", "vouchers_sold",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def norm(text: str) -> str:
    """Lowercase, strip apostrophe variants/diacritics for fuzzy matching."""
    t = unicodedata.normalize("NFKD", text or "").lower()
    for ch in "'`ʻʼ‘’":
        t = t.replace(ch, "")
    return "".join(c for c in t if not unicodedata.combining(c)).strip()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
