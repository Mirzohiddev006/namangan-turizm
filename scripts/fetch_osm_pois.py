"""Fetch tourism POIs inside Namangan Region (OSM relation 178017) via Overpass.

Usage:
  python fetch_osm_pois.py              # query Overpass, save raw, normalize
  python fetch_osm_pois.py --from-raw   # re-normalize the last saved raw file

There is deliberately NO bulk fallback to the OSM editing API (its usage policy
forbids bulk downloads; the region exceeds the 50k-node /map limit many times over).
If Overpass is unreachable the script exits with code 2 and writes nothing.

Output: data/clean/places_osm.json (list of normalized records, SPEC §3 kinds).
"""
from __future__ import annotations

import json
import re
import sys

from common import CLEAN, RAW, now_iso, write_json
from osm_util import FetchError, district_of, overpass

REGION_ID = 178017
AREA_ID = 3600000000 + REGION_ID
RAW_FILE = RAW / "osm" / "pois_overpass.json"
OUT = CLEAN / "places_osm.json"
SOURCE_NAME = "OpenStreetMap (Overpass API)"

QUERY = f"""[out:json][timeout:180];
area({AREA_ID})->.a;
(
  nwr(area.a)[tourism~"^(hotel|hostel|guest_house|motel|apartment|attraction|museum|viewpoint|camp_site)$"];
  nwr(area.a)[historic];
  nwr(area.a)[leisure~"^(park|resort)$"];
  nwr(area.a)[amenity=place_of_worship][historic];
  nwr(area.a)[amenity=place_of_worship][wikidata];
  nwr(area.a)[amenity=sanatorium];
  nwr(area.a)[leisure=sanatorium];
  nwr(area.a)[name~"санатор|sanator",i];
  node(area.a)[natural=peak][name];
);
out center tags;
"""

SAN_RE = re.compile(r"санатор|sanator", re.I)
TOURISM_KIND = {
    "hotel": "hotel", "hostel": "hostel", "guest_house": "guest_house", "motel": "motel",
    # SPEC §3 has no `apartment`; closest accommodation class. Original tag kept in `tags`.
    "apartment": "guest_house",
    "attraction": "attraction", "museum": "museum", "viewpoint": "viewpoint",
    "camp_site": "recreation_zone",
}
KEEP_TAGS = {
    "tourism", "historic", "leisure", "amenity", "natural", "religion", "denomination", "heritage",
    "heritage:operator", "ele", "rooms", "beds", "building", "start_date", "operator", "brand",
    "internet_access", "wheelchair", "fee", "description", "image", "wikimedia_commons", "healthcare",
    "email", "contact:email", "contact:instagram", "contact:telegram", "contact:facebook",
}


def classify(t: dict) -> str | None:
    name = " ".join(t.get(k, "") for k in ("name", "name:uz", "name:ru", "name:en"))
    if t.get("amenity") == "sanatorium" or t.get("leisure") == "sanatorium" or SAN_RE.search(name):
        return "sanatorium"
    if t.get("tourism") in TOURISM_KIND:
        return TOURISM_KIND[t["tourism"]]
    if t.get("amenity") == "place_of_worship" and (t.get("historic") or t.get("wikidata")):
        return "pilgrimage"
    if t.get("historic"):
        return "historic"
    if t.get("leisure") == "park":
        return "park"
    if t.get("leisure") == "resort":
        return "recreation_zone"
    if t.get("natural") == "peak" and t.get("name"):
        return "mountain"
    return None


def first(t: dict, *keys):
    for k in keys:
        v = t.get(k)
        if v not in (None, ""):
            return v
    return None


def address(t: dict) -> str | None:
    if t.get("addr:full"):
        return t["addr:full"]
    street = " ".join(x for x in (t.get("addr:street"), t.get("addr:housenumber")) if x)
    parts = [p for p in (street, t.get("addr:place"), t.get("addr:suburb"), t.get("addr:city"),
                         t.get("addr:district"), t.get("addr:postcode")) if p]
    return ", ".join(parts) or None


def stars(t: dict):
    v = t.get("stars")
    if not v:
        return None
    m = re.match(r"^\s*(\d)", v)
    return int(m.group(1)) if m else None


def normalize(raw: dict) -> list[dict]:
    fetched_at = raw.get("_meta", {}).get("fetched_at")
    out, skipped = [], 0
    for e in raw["elements"]:
        t = e.get("tags", {})
        kind = classify(t)
        if kind is None:
            skipped += 1
            continue
        if e["type"] == "node":
            lat, lng = e.get("lat"), e.get("lon")
        else:
            c = e.get("center") or {}
            lat, lng = c.get("lat"), c.get("lon")
        osm_id = f"{e['type']}/{e['id']}"
        url = f"https://www.openstreetmap.org/{osm_id}"
        out.append({
            "kind": kind,
            "name": first(t, "name", "name:uz", "name:ru", "name:en"),
            "name_uz": first(t, "name:uz", "name:uz-Latn"),
            "name_ru": t.get("name:ru"),
            "name_en": t.get("name:en"),
            "lat": round(lat, 6) if lat is not None else None,
            "lng": round(lng, 6) if lng is not None else None,
            "district_slug": district_of(lat, lng),
            "address": address(t),
            "phone": first(t, "phone", "contact:phone", "contact:mobile", "mobile"),
            "website": first(t, "website", "contact:website", "url"),
            "stars": stars(t),
            "opening_hours": t.get("opening_hours"),
            "wikidata": t.get("wikidata"),
            "wikipedia": t.get("wikipedia"),
            "osm_id": osm_id,
            "tags": {k: v for k, v in t.items() if k in KEEP_TAGS},
            "source_name": SOURCE_NAME,
            "source_url": url,
            "fetched_at": fetched_at,
        })
    print(f"normalized {len(out)} records, skipped {skipped} unclassified elements")
    return out


def main(argv: list[str]) -> int:
    if "--from-raw" in argv:
        if not RAW_FILE.exists():
            print(f"No raw file at {RAW_FILE}")
            return 2
        raw = json.loads(RAW_FILE.read_text(encoding="utf-8"))
    else:
        try:
            print("Overpass: POIs in area of relation 178017 ...")
            raw = overpass(QUERY)
        except FetchError as e:
            print(f"ERROR: Overpass unreachable — {e}\n"
                  "places_osm.json NOT written. Re-run when overpass-api.de is reachable "
                  "(or run this script on a machine with direct internet access).")
            return 2
        raw["_meta"] = {"source_name": SOURCE_NAME, "source_url": "https://overpass-api.de/api/interpreter",
                        "fetched_at": now_iso(), "query": QUERY}
        write_json(RAW_FILE, raw)
    records = normalize(raw)
    write_json(OUT, records)
    print(f"wrote {OUT} ({len(records)} records)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
