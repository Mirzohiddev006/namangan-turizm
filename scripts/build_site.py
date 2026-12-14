"""Build the single-file site: site/index.html (all data + code inline, no external requests).

Usage: python scripts/build_site.py
Reads data/clean/*.json and site/template.html, writes site/index.html.
Nothing is invented: every number comes from data/clean with its source.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CLEAN, ROOT, now_iso  # noqa: E402

SITE = ROOT / "site"
SHOW_INDICATORS = {
    "accommodation_count", "rooms", "beds", "guests_total", "guests_domestic", "guests_foreign",
    "overnights", "tour_operators", "vouchers_sold", "tour_firm_served_persons",
}


def load(name):
    return json.loads((CLEAN / name).read_text(encoding="utf-8"))


def main() -> None:
    units_raw = load("districts.json")
    stats_raw = load("district_stats.json")
    places_raw = load("places.json")
    region_raw = load("region_stats.json")
    geo = load("boundaries/districts.geojson")
    region_geo = load("boundaries/region.geojson")

    units = [
        {
            "slug": u["slug"], "name": u["name_uz"], "ru": u.get("name_ru"), "type": u["unit_type"],
            "parent": u.get("parent"), "soato": u.get("soato_code"), "pop": u.get("population"),
            "popYear": u.get("population_year"), "popNote": u.get("population_note"),
            "popSrc": u.get("population_source_url"),
        }
        for u in units_raw
    ]
    area = {f["properties"]["slug"]: f["properties"].get("area_km2") for f in geo["features"]}
    osm = {f["properties"]["slug"]: f["properties"].get("osm_relation_id") for f in geo["features"]}
    for u in units:
        u["area"] = area.get(u["slug"])
        u["osm"] = osm.get(u["slug"])

    # sources are de-duplicated into a table; stats refer to them by index
    sources: list[dict] = []
    sidx: dict[tuple, int] = {}

    def src(name, url, fetched):
        k = (name, url, fetched)
        if k not in sidx:
            sidx[k] = len(sources)
            sources.append({"n": name, "u": url, "f": fetched})
        return sidx[k]

    stats = []
    for r in stats_raw:
        if r["indicator"] not in SHOW_INDICATORS:
            continue
        pg = r.get("page")
        stats.append({
            "d": r["district_slug"], "y": r["year"], "i": r["indicator"], "c": r["category"],
            "v": r["value"], "raw": r.get("raw_value"),
            "s": src(r["source_name"], r["source_url"], r["fetched_at"]),
            "p": pg if not isinstance(pg, list) else "–".join(map(str, [pg[0], pg[-1]])) if len(pg) > 1 else pg[0],
            "m": r.get("method"), "n": r.get("note"),
        })

    series = []
    for r in region_raw:
        if r["geo"] == "namangan" and r["siat_id"] in (864, 3962) and r["value"] is not None:
            series.append({
                "id": r["siat_id"], "y": r["year"], "v": r["value"], "name": r["indicator_name_uz"],
                "s": src(r["source_name"], r.get("source_url") or "https://siat.stat.uz/", r["fetched_at"]),
            })

    places = []
    for p in places_raw:
        img = (p.get("images") or [None])[0]
        places.append({
            "id": p["id"], "k": p["kind"], "name": p["name"], "ru": p.get("name_ru"), "en": p.get("name_en"),
            "d": p.get("district_slug"), "addr": p.get("address"), "lat": p.get("lat"), "lng": p.get("lng"),
            "wp": p.get("wikipedia"), "wd": p.get("wikidata"), "per": p.get("period"), "hid": p.get("heritage_id"),
            "img": ({"u": img["url"], "a": img.get("author"), "l": img.get("license"),
                     "lu": img.get("license_url"), "su": img.get("source_url")} if img else None),
            "s": src(p["source_name"], p["source_url"].split("#")[0], p["fetched_at"]),
        })

    def slim(g):
        return {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {k: f["properties"].get(k) for k in ("slug", "name_uz", "unit_type")},
             "geometry": f["geometry"]} for f in g["features"]]}

    data = {
        "built": now_iso(), "units": units, "stats": stats, "series": series, "places": places,
        "sources": sources, "geo": slim(geo), "regionGeo": slim(region_geo),
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = (SITE / "template.html").read_text(encoding="utf-8")
    assert "/*__DATA__*/null" in tpl
    out = tpl.replace("/*__DATA__*/null", blob)
    (SITE / "index.html").write_text(out, encoding="utf-8")
    print(f"site/index.html: {len(out)/1024:.0f} KB, stats={len(stats)} places={len(places)} sources={len(sources)}")


if __name__ == "__main__":
    main()
