"""Google Places API (New) — Text Search (default) or Nearby Search (--nearby).

Requires env GOOGLE_MAPS_API_KEY. Without it the script prints a message and exits 0
(the pipeline continues with OSM + Wikipedia only).

ToS (Google Maps Platform): only `place_id` may be stored indefinitely. All other
fields are cached with `expires_at = fetched_at + 30 days` and must be refreshed or
deleted after that (`--purge-expired` removes expired content).

Outputs:
  data/raw/google/search_<ts>.json        raw responses (contain expires_at; purge after 30 d)
  data/clean/google_place_ids.json        permanent: place_id, kind, district_slug, first_seen
  data/clean/places_google.json           cached normalized records (expires_at)
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import httpx
from shapely.geometry import shape

from common import CLEAN, RAW, USER_AGENT, now_iso, write_json
from osm_util import district_of

TEXT_URL = "https://places.googleapis.com/v1/places:searchText"
NEARBY_URL = "https://places.googleapis.com/v1/places:searchNearby"
FIELDS = ["id", "displayName", "formattedAddress", "location", "types", "primaryType", "rating",
          "userRatingCount", "nationalPhoneNumber", "internationalPhoneNumber", "websiteUri",
          "googleMapsUri", "regularOpeningHours.weekdayDescriptions", "businessStatus"]
TEXT_MASK = ",".join("places." + f for f in FIELDS) + ",nextPageToken"
NEARBY_MASK = ",".join("places." + f for f in FIELDS)
TTL = timedelta(days=30)

# (query text, includedType for Text Search)
TEXT_QUERIES = [
    ("hotel", "lodging"), ("hostel", "hostel"), ("guest house", "guest_house"), ("motel", "motel"),
    ("sanatorium", None), ("dam olish maskani", None), ("tourist attraction", "tourist_attraction"),
    ("museum", "museum"), ("park", "park"), ("historical landmark", "historical_landmark"),
]
NEARBY_TYPES = ["lodging", "tourist_attraction", "museum", "park", "historical_landmark"]

KIND = {
    "hostel": "hostel", "guest_house": "guest_house", "bed_and_breakfast": "guest_house", "motel": "motel",
    "resort_hotel": "recreation_zone", "hotel": "hotel", "lodging": "hotel", "extended_stay_hotel": "hotel",
    "museum": "museum", "park": "park", "national_park": "park", "historical_landmark": "historic",
    "tourist_attraction": "attraction", "campground": "recreation_zone", "mosque": "pilgrimage",
}


def kind_of(p: dict, query: str) -> str | None:
    for t in [p.get("primaryType")] + (p.get("types") or []):
        if t in KIND:
            return KIND[t]
    if "sanator" in query:
        return "sanatorium"
    if "dam olish" in query:
        return "recreation_zone"
    return None


def district_bboxes() -> list[tuple[str, tuple[float, float, float, float]]]:
    fc = json.loads((CLEAN / "boundaries" / "districts.geojson").read_text(encoding="utf-8"))
    return [(f["properties"]["slug"], shape(f["geometry"]).bounds) for f in fc["features"]
            if f["properties"]["slug"] not in ("davlatobod", "yangi-namangan")]  # inside the city bbox


def post(c: httpx.Client, url: str, body: dict, mask: str) -> dict:
    for i in range(5):
        r = c.post(url, json=body, headers={"X-Goog-FieldMask": mask})
        if r.status_code in (429, 500, 503):
            time.sleep(2 ** i * 2)
            continue
        if r.status_code >= 400:
            raise RuntimeError(f"Google Places {r.status_code}: {r.text[:500]}")
        return r.json()
    raise RuntimeError("Google Places: retries exhausted")


def search_text(c, bbox, query, itype) -> list[dict]:
    minx, miny, maxx, maxy = bbox
    body = {"textQuery": query, "languageCode": "uz", "pageSize": 20,
            "locationRestriction": {"rectangle": {"low": {"latitude": miny, "longitude": minx},
                                                  "high": {"latitude": maxy, "longitude": maxx}}}}
    if itype:
        body["includedType"] = itype
    out, token = [], None
    for _ in range(3):  # API returns at most 60 results (3 pages)
        if token:
            body["pageToken"] = token
            time.sleep(2)
        d = post(c, TEXT_URL, body, TEXT_MASK)
        out += d.get("places", [])
        token = d.get("nextPageToken")
        if not token:
            break
    return out


def search_nearby(c, lat, lng, radius, itype) -> list[dict]:
    body = {"includedTypes": [itype], "maxResultCount": 20, "languageCode": "uz",
            "locationRestriction": {"circle": {"center": {"latitude": lat, "longitude": lng}, "radius": radius}}}
    return post(c, NEARBY_URL, body, NEARBY_MASK).get("places", [])


def purge_expired() -> None:
    p = CLEAN / "places_google.json"
    if not p.exists():
        return
    now = datetime.now(timezone.utc)
    recs = json.loads(p.read_text(encoding="utf-8"))
    keep = [r for r in recs if datetime.fromisoformat(r["expires_at"]) > now]
    write_json(p, keep)
    for f in (RAW / "google").glob("search_*.json"):
        meta = json.loads(f.read_text(encoding="utf-8")).get("_meta", {})
        if meta.get("expires_at") and datetime.fromisoformat(meta["expires_at"]) <= now:
            f.unlink()
    print(f"purged {len(recs) - len(keep)} expired Google records")


def main(argv: list[str]) -> int:
    if "--purge-expired" in argv:
        purge_expired()
        return 0
    key = os.environ.get("GOOGLE_MAPS_API_KEY")
    if not key:
        print("GOOGLE_MAPS_API_KEY is not set — skipping Google Places (no data fetched, nothing written).")
        return 0
    fetched = datetime.now(timezone.utc).replace(microsecond=0)
    fetched_at, expires_at = fetched.isoformat(), (fetched + TTL).isoformat()
    raw_hits: list[dict] = []
    with httpx.Client(headers={"X-Goog-Api-Key": key, "User-Agent": USER_AGENT}, timeout=60) as c:
        for slug, bbox in district_bboxes():
            if "--nearby" in argv:
                minx, miny, maxx, maxy = bbox
                lat, lng = (miny + maxy) / 2, (minx + maxx) / 2
                radius = min(50000.0, max(maxx - minx, maxy - miny) * 111000 / 2 * 1.2)
                for t in NEARBY_TYPES:
                    for p in search_nearby(c, lat, lng, radius, t):
                        raw_hits.append({"query": t, "district_bbox": slug, "place": p})
            else:
                for q, t in TEXT_QUERIES:
                    for p in search_text(c, bbox, q, t):
                        raw_hits.append({"query": q, "district_bbox": slug, "place": p})
            print(f"  {slug}: {len(raw_hits)} hits so far")
    write_json(RAW / "google" / f"search_{fetched.strftime('%Y%m%dT%H%M%S')}.json",
               {"_meta": {"source_name": "Google Places API (New)", "source_url": TEXT_URL, "fetched_at": fetched_at,
                          "expires_at": expires_at, "tos": "cache <= 30 days; only place_id may be kept"},
                "hits": raw_hits})

    recs: dict[str, dict] = {}
    for h in raw_hits:
        p = h["place"]
        pid = p["id"]
        if pid in recs:
            continue
        loc = p.get("location") or {}
        lat, lng = loc.get("latitude"), loc.get("longitude")
        slug = district_of(lat, lng)
        if slug is None:  # outside Namangan Region
            continue
        recs[pid] = {
            "kind": kind_of(p, h["query"]),
            "name": (p.get("displayName") or {}).get("text"),
            "lat": lat, "lng": lng, "district_slug": slug,
            "address": p.get("formattedAddress"),
            "phone": p.get("internationalPhoneNumber") or p.get("nationalPhoneNumber"),
            "website": p.get("websiteUri"),
            "rating": p.get("rating"), "reviews_count": p.get("userRatingCount"),
            "opening_hours": (p.get("regularOpeningHours") or {}).get("weekdayDescriptions"),
            "google_maps_url": p.get("googleMapsUri"),
            "business_status": p.get("businessStatus"),
            "place_id": pid,
            "source_name": "Google Places API (New)",
            "source_url": p.get("googleMapsUri") or f"https://www.google.com/maps/place/?q=place_id:{pid}",
            "fetched_at": fetched_at, "expires_at": expires_at,
        }
    write_json(CLEAN / "places_google.json", list(recs.values()))

    ids_path = CLEAN / "google_place_ids.json"
    ids = {r["place_id"]: r for r in json.loads(ids_path.read_text(encoding="utf-8"))} if ids_path.exists() else {}
    for pid, r in recs.items():
        ids.setdefault(pid, {"place_id": pid, "first_seen": fetched_at, "source_name": "Google Places API (New)",
                             "source_url": f"https://www.google.com/maps/place/?q=place_id:{pid}", "fetched_at": fetched_at})
        ids[pid]["last_seen"] = fetched_at
    write_json(ids_path, list(ids.values()))
    print(f"Google: {len(recs)} places in region (expires_at {expires_at}); {len(ids)} permanent place_ids")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
