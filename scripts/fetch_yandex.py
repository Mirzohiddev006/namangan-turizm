"""Yandex Places / Geosearch API (search-maps.yandex.ru/v1, type=biz) by region bbox.

Requires env YANDEX_PLACES_KEY. Without it the script prints a message and exits 0.

Terms: results may be cached for at most 30 days and must be shown with Yandex
attribution; on the free tier storing results is not permitted, so the only
long-lived data kept is the organization id and its Yandex Maps link
(data/clean/yandex_org_ids.json). Everything else carries expires_at and is removed by
`--purge-expired`.

Outputs:
  data/raw/yandex/search_<ts>.json   raw responses (expires_at)
  data/clean/places_yandex.json      cached normalized records (expires_at, attribution)
  data/clean/yandex_org_ids.json     org_id + yandex_maps_url
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import httpx
from shapely.geometry import shape

from common import CLEAN, RAW, USER_AGENT, write_json
from osm_util import district_of

API = "https://search-maps.yandex.ru/v1/"
TTL = timedelta(days=30)
PAGE = 50          # API maximum `results`
MAX_SKIP = 1000    # API pagination ceiling
ATTRIBUTION = "Данные © Яндекс (Yandex Places API)"

QUERIES = [  # (text, kind)
    ("гостиница", "hotel"), ("хостел", "hostel"), ("гостевой дом", "guest_house"), ("мотель", "motel"),
    ("санаторий", "sanatorium"), ("зона отдыха", "recreation_zone"), ("база отдыха", "recreation_zone"),
    ("музей", "museum"), ("парк", "park"), ("достопримечательность", "attraction"),
]


def region_bbox() -> tuple[float, float, float, float]:
    fc = json.loads((CLEAN / "boundaries" / "region.geojson").read_text(encoding="utf-8"))
    return shape(fc["features"][0]["geometry"]).bounds


def fetch_query(c: httpx.Client, key: str, text: str, bbox) -> list[dict]:
    minx, miny, maxx, maxy = bbox
    feats, skip = [], 0
    while skip < MAX_SKIP:
        params = {"apikey": key, "text": text, "lang": "ru_RU", "type": "biz", "rspn": 1,
                  "bbox": f"{minx},{miny}~{maxx},{maxy}", "results": PAGE, "skip": skip}
        for i in range(5):
            r = c.get(API, params=params)
            if r.status_code in (429, 500, 503):
                time.sleep(2 ** i * 2)
                continue
            break
        if r.status_code == 403:
            raise RuntimeError(f"Yandex 403 (key invalid or quota exceeded): {r.text[:300]}")
        r.raise_for_status()
        page = r.json().get("features", [])
        feats += page
        if len(page) < PAGE:
            break
        skip += PAGE
        time.sleep(0.5)
    return feats


def purge_expired() -> None:
    now = datetime.now(timezone.utc)
    p = CLEAN / "places_yandex.json"
    if p.exists():
        recs = json.loads(p.read_text(encoding="utf-8"))
        keep = [r for r in recs if datetime.fromisoformat(r["expires_at"]) > now]
        write_json(p, keep)
        print(f"purged {len(recs) - len(keep)} expired Yandex records")
    for f in (RAW / "yandex").glob("search_*.json"):
        meta = json.loads(f.read_text(encoding="utf-8")).get("_meta", {})
        if meta.get("expires_at") and datetime.fromisoformat(meta["expires_at"]) <= now:
            f.unlink()


def main(argv: list[str]) -> int:
    if "--purge-expired" in argv:
        purge_expired()
        return 0
    key = os.environ.get("YANDEX_PLACES_KEY")
    if not key:
        print("YANDEX_PLACES_KEY is not set — skipping Yandex Places (no data fetched, nothing written).")
        return 0
    fetched = datetime.now(timezone.utc).replace(microsecond=0)
    fetched_at, expires_at = fetched.isoformat(), (fetched + TTL).isoformat()
    bbox = region_bbox()
    hits = []
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60) as c:
        for text, kind in QUERIES:
            fs = fetch_query(c, key, text, bbox)
            hits += [{"query": text, "kind": kind, "feature": f} for f in fs]
            print(f"  '{text}': {len(fs)}")
    write_json(RAW / "yandex" / f"search_{fetched.strftime('%Y%m%dT%H%M%S')}.json",
               {"_meta": {"source_name": "Yandex Places API", "source_url": API, "fetched_at": fetched_at,
                          "expires_at": expires_at, "attribution": ATTRIBUTION}, "hits": hits})
    recs: dict[str, dict] = {}
    for h in hits:
        f = h["feature"]
        meta = f.get("properties", {}).get("CompanyMetaData", {})
        oid = meta.get("id")
        if not oid or oid in recs:
            continue
        lng, lat = (f.get("geometry", {}).get("coordinates") or [None, None])[:2]
        slug = district_of(lat, lng)
        if slug is None:
            continue
        phones = [p.get("formatted") for p in meta.get("Phones", []) if p.get("formatted")]
        url = f"https://yandex.ru/maps/org/{oid}/"
        recs[oid] = {
            "kind": h["kind"], "name": meta.get("name"), "lat": lat, "lng": lng, "district_slug": slug,
            "address": meta.get("address"), "phone": phones[0] if phones else None, "website": meta.get("url"),
            "opening_hours": (meta.get("Hours") or {}).get("text"),
            "categories": [c.get("name") for c in meta.get("Categories", [])],
            "yandex_maps_url": url, "org_id": oid, "attribution": ATTRIBUTION,
            "source_name": "Yandex Places API", "source_url": url,
            "fetched_at": fetched_at, "expires_at": expires_at,
        }
    write_json(CLEAN / "places_yandex.json", list(recs.values()))
    write_json(CLEAN / "yandex_org_ids.json",
               [{"org_id": k, "yandex_maps_url": v["yandex_maps_url"], "source_name": "Yandex Places API",
                 "source_url": v["yandex_maps_url"], "fetched_at": fetched_at} for k, v in recs.items()])
    print(f"Yandex: {len(recs)} organizations in region (expires_at {expires_at})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
