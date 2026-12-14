"""Merge place sources into data/clean/places.json.

Inputs (each optional except at least one):
  data/clean/places_osm.json      (fetch_osm_pois.py)
  data/clean/places_wiki.json     (fetch_wiki.py)
  data/clean/places_google.json   (fetch_google.py, only with API key)
  data/clean/places_yandex.json   (fetch_yandex.py, only with API key)
  data/clean/wikidata_osm.json    (Wikidata enrichment for OSM objects, fetch_wiki.py)
  data/clean/images_commons.json  (Commons images keyed by wikidata id)

Match rule (SPEC §6): normalized name similarity (rapidfuzz token_set_ratio >= 85,
after Cyrillic→Latin transliteration) AND distance < 100 m → one place.
Additionally, records sharing the same Wikidata id are the same place (exact key).

Field priority: official > admin > osm > google > yandex > wikipedia — the first
non-null value wins. Google/Yandex-only fields keep their expires_at.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from collections import Counter

from rapidfuzz import fuzz

from common import CLEAN, norm, now_iso, write_json

PRIORITY = ["official", "admin", "osm", "google", "yandex", "wikipedia"]
NAME_THRESHOLD = 85
DIST_M = 100.0

CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "",
    "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h", "ә": "a", "ө": "o", "ү": "u",
    "ң": "ng", "і": "i",
}
# Generic words that inflate similarity between different objects of the same type.
STOP = {"tumani", "shahri", "viloyati", "namangan", "qishloq", "qishlogi", "mahalla", "hotel", "mehmonxona",
        "mehmonxonasi", "gostinitsa", "otel", "hostel", "the", "va", "i", "imeni", "nomli", "nomidagi"}


def translit(s: str) -> str:
    return "".join(CYR.get(ch, ch) for ch in s.lower())


def name_key(s: str | None) -> str:
    if not s:
        return ""
    t = norm(translit(s))
    t = t.replace("x", "h").replace("kh", "h")  # x/h/kh spelling variants (Xo'ja / Khodja / Ходжа)
    t = re.sub(r"[^\w\s]", " ", t)
    toks = [w for w in t.split() if w not in STOP]
    return " ".join(toks)


def haversine(a_lat, a_lng, b_lat, b_lng) -> float:
    r = 6371008.8
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lng - a_lng)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def load(name: str) -> list[dict]:
    p = CLEAN / name
    if not p.exists():
        print(f"  (skip) {name} not found")
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    print(f"  {name}: {len(data)}")
    return data


def to_candidates() -> list[dict]:
    cands = []
    for r in load("places_osm.json"):
        cands.append({**r, "_source": "osm", "_external_id": r["osm_id"]})
    for r in load("places_wiki.json"):
        cands.append({**r, "_source": "wikipedia", "_external_id": r.get("heritage_id") or r.get("wikidata")})
    for r in load("places_google.json"):
        cands.append({**r, "_source": "google", "_external_id": r["place_id"]})
    for r in load("places_yandex.json"):
        cands.append({**r, "_source": "yandex", "_external_id": r["org_id"]})
    for c in cands:
        c["_keys"] = {name_key(c.get(k)) for k in ("name", "name_uz", "name_ru", "name_en") if c.get(k)} - {""}
    return cands


def same_place(a: dict, b: dict) -> bool:
    if a.get("wikidata") and a.get("wikidata") == b.get("wikidata"):
        return True
    if None in (a.get("lat"), a.get("lng"), b.get("lat"), b.get("lng")):
        return False
    if haversine(a["lat"], a["lng"], b["lat"], b["lng"]) >= DIST_M:
        return False
    return any(fuzz.token_set_ratio(x, y) >= NAME_THRESHOLD for x in a["_keys"] for y in b["_keys"])


def cluster(cands: list[dict]) -> list[list[dict]]:
    cands.sort(key=lambda c: PRIORITY.index(c["_source"]))
    clusters: list[list[dict]] = []
    for c in cands:
        hit = None
        for cl in clusters:
            if any(same_place(c, m) for m in cl):
                hit = cl
                break
        if hit is None:
            clusters.append([c])
        else:
            hit.append(c)
    return clusters


FIELDS = ["kind", "name", "name_uz", "name_ru", "name_en", "lat", "lng", "district_slug", "address", "phone",
          "website", "stars", "rating", "reviews_count", "opening_hours", "google_maps_url", "yandex_maps_url",
          "description", "wikidata", "wikipedia", "heritage_id", "period", "commons_category"]
EPHEMERAL = {"rating", "reviews_count", "phone", "website", "opening_hours", "address"}  # if from google/yandex


def merge(cl: list[dict], wd_osm: dict, images_by_qid: dict) -> dict:
    cl = sorted(cl, key=lambda c: PRIORITY.index(c["_source"]))
    out: dict = {}
    field_source: dict = {}
    expires = []
    for f in FIELDS:
        for c in cl:
            v = c.get(f)
            if v not in (None, "", []):
                out[f] = v
                field_source[f] = c["_source"]
                if c["_source"] in ("google", "yandex") and c.get("expires_at"):
                    expires.append(c["expires_at"])
                break
        else:
            out[f] = None
    # Wikidata enrichment for OSM-only objects (labels / coordinates never override OSM)
    q = out.get("wikidata")
    if q and q in wd_osm:
        e = wd_osm[q]
        for lang in ("uz", "ru", "en"):
            if out.get(f"name_{lang}") is None and e.get("labels", {}).get(lang):
                out[f"name_{lang}"] = e["labels"][lang]
                field_source[f"name_{lang}"] = "wikidata"
        if out.get("wikipedia") is None and e.get("wikipedia"):
            out["wikipedia"] = e["wikipedia"]
            field_source["wikipedia"] = "wikidata"
        if out.get("commons_category") is None and e.get("commons_category"):
            out["commons_category"] = e["commons_category"]
    primary = cl[0]
    sources, seen = [], set()
    for c in cl:
        if (c["_source"], c["_external_id"]) in seen:
            continue
        seen.add((c["_source"], c["_external_id"]))
        s = {"source": c["_source"], "external_id": c["_external_id"], "url": c.get("source_url"),
             "fetched_at": c.get("fetched_at")}
        if c.get("expires_at"):
            s["expires_at"] = c["expires_at"]
        sources.append(s)
    pid = hashlib.sha1(f"{primary['_source']}:{primary['_external_id']}".encode()).hexdigest()[:12]
    out = {"id": pid, **out}
    out["images"] = images_by_qid.get(q, []) if q else []
    out["field_sources"] = field_source
    out["expires_at"] = min(expires) if expires else None
    out["sources"] = sources
    out["source_name"] = primary.get("source_name")
    out["source_url"] = primary.get("source_url")
    out["fetched_at"] = primary.get("fetched_at")
    return out


def main() -> int:
    print("loading inputs:")
    cands = to_candidates()
    if not cands:
        print("ERROR: no input files")
        return 1
    wd_osm = json.loads((CLEAN / "wikidata_osm.json").read_text(encoding="utf-8")) if (CLEAN / "wikidata_osm.json").exists() else {}
    images_by_qid: dict[str, list] = {}
    if (CLEAN / "images_commons.json").exists():
        for im in json.loads((CLEAN / "images_commons.json").read_text(encoding="utf-8")):
            if im.get("wikidata"):
                images_by_qid.setdefault(im["wikidata"], []).append(
                    {k: im.get(k) for k in ("provider", "file", "url", "author", "license", "license_url", "source_url")})
    clusters = cluster(cands)
    places = [merge(cl, wd_osm, images_by_qid) for cl in clusters]
    places.sort(key=lambda p: (p["kind"] or "", p["district_slug"] or "~", p["name"] or ""))
    write_json(CLEAN / "places.json", places)
    multi = [p for p in places if len(p["sources"]) > 1]
    print(f"{len(cands)} candidate records → {len(places)} places ({len(multi)} merged from >1 record)")
    print("by source combination:", Counter("+".join(sorted({s['source'] for s in p['sources']})) for p in places))
    write_json(CLEAN / "dedupe_report.json", {
        "generated_at": now_iso(), "candidates": len(cands), "places": len(places),
        "merged": [{"id": p["id"], "name": p["name"], "sources": [s["external_id"] for s in p["sources"]]} for p in multi],
        "rule": f"token_set_ratio>={NAME_THRESHOLD} AND distance<{DIST_M:.0f}m, or same wikidata id",
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
