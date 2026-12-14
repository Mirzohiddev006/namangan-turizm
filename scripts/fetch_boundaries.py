"""Fetch Namangan Region (OSM relation 178017) and its administrative subdivisions.

Primary source: Overpass API. Fallback (if Overpass is unreachable): OSM API v0.6
`relation/{id}/full` for the region and its `subarea` members only (~17 requests).

Outputs:
  data/raw/osm/boundaries_*.json                      raw responses
  data/clean/boundaries/region.geojson                region polygon
  data/clean/boundaries/districts.geojson             14 units (SPEC §1)
  data/clean/boundaries/match_report.json             name matching result
  frontend/public/geo/namangan-districts.geojson      copy of districts.geojson

Note: OSM maps Namangan shahri as admin_level=5 with Davlatobod and Yangi Namangan
(admin_level=6) as its subareas, so the city polygon overlaps the two city
districts. Each feature carries `unit_type`/`parent` so the frontend can filter.
"""
from __future__ import annotations

import json
import shutil
import sys

from pyproj import Geod
from shapely.geometry import mapping
from shapely.ops import unary_union

from common import CLEAN, RAW, ROOT, UNITS, norm, now_iso, write_json
from osm_util import FetchError, assemble_relation, index_elements, osm_api, overpass

REGION_ID = 178017
RAW_DIR = RAW / "osm"
OUT_DIR = CLEAN / "boundaries"
FRONT = ROOT / "frontend" / "public" / "geo" / "namangan-districts.geojson"
SIMPLIFY_DEG = 0.001
GEOD = Geod(ellps="WGS84")

OVERPASS_Q = f"""[out:json][timeout:180];
rel({REGION_ID});
out geom;
rel({REGION_ID});
map_to_area->.a;
rel(area.a)[boundary=administrative][admin_level~"^(5|6|7|8|9|10)$"];
out geom;
"""


def fetch() -> tuple[list[dict], str, str]:
    """Return (elements, source_name, source_url)."""
    fetched = now_iso()
    try:
        print("Overpass: region + admin subdivisions ...")
        data = overpass(OVERPASS_Q)
        data["_meta"] = {"source_name": "OpenStreetMap (Overpass API)", "source_url": "https://overpass-api.de/api/interpreter",
                         "fetched_at": fetched, "query": OVERPASS_Q}
        write_json(RAW_DIR / "boundaries_overpass.json", data)
        return data["elements"], "OpenStreetMap (Overpass API)", "https://overpass-api.de/api/interpreter"
    except FetchError as e:
        print(f"Overpass unavailable ({e}). Falling back to OSM API v0.6 relation/full.")

    elements: dict[tuple, dict] = {}
    seen: set[int] = set()
    queue = [REGION_ID]
    while queue:
        rid = queue.pop(0)
        if rid in seen:
            continue
        seen.add(rid)
        print(f"  OSM API relation/{rid}/full")
        data = osm_api(f"/relation/{rid}/full.json")
        data["_meta"] = {"source_name": "OpenStreetMap (OSM API v0.6)",
                         "source_url": f"https://www.openstreetmap.org/api/0.6/relation/{rid}/full",
                         "fetched_at": now_iso()}
        write_json(RAW_DIR / f"boundaries_osmapi_relation_{rid}.json", data)
        for e in data["elements"]:
            elements[(e["type"], e["id"])] = e
        rel = next(e for e in data["elements"] if e["type"] == "relation" and e["id"] == rid)
        queue += [m["ref"] for m in rel["members"] if m["type"] == "relation" and m.get("role") == "subarea"]
    return list(elements.values()), "OpenStreetMap (OSM API v0.6)", "https://www.openstreetmap.org/api/0.6/relation/{id}/full"


def area_km2(geom) -> float:
    a, _ = GEOD.geometry_area_perimeter(geom)
    return round(abs(a) / 1e6, 1)


def rounded(geom, nd=5):
    def rnd(obj):
        if isinstance(obj, (list, tuple)):
            if obj and isinstance(obj[0], (int, float)):
                return [round(obj[0], nd), round(obj[1], nd)]
            return [rnd(x) for x in obj]
        return obj
    m = mapping(geom)
    return {"type": m["type"], "coordinates": rnd(m["coordinates"])}


def simplify(geom):
    g = geom.simplify(SIMPLIFY_DEG, preserve_topology=True)
    return g if g.is_valid else g.buffer(0)


def unit_key(name: str) -> str:
    n = norm(name)
    for suf in (" tumani", " shahri", " district", " city", " районы", " район"):
        n = n.replace(suf, "")
    return n.strip()


def match_unit(tags: dict) -> dict | None:
    cands = [tags.get(k) for k in ("name:uz", "name", "name:uz-Latn") if tags.get(k)]
    for c in cands:
        for u in UNITS:
            if norm(c) == norm(u["name_uz"]):
                return u
    return None


def main() -> int:
    elements, src_name, src_url_tpl = fetch()
    fetched_at = now_iso()
    nodes, ways, rels = index_elements(elements)
    if REGION_ID not in rels:
        print("ERROR: region relation not in response")
        return 1

    def src_url(rid: int) -> str:
        return f"https://www.openstreetmap.org/relation/{rid}"

    # Region
    region_rel = rels[REGION_ID]
    region_geom, probs = assemble_relation(region_rel, nodes, ways)
    if region_geom is None:
        print("ERROR: could not assemble region:", probs)
        return 1
    rt = region_rel.get("tags", {})
    region_feat = {
        "type": "Feature",
        "properties": {
            "slug": "namangan-viloyati", "name_uz": "Namangan viloyati", "name_osm": rt.get("name"),
            "name_ru": rt.get("name:ru"), "name_en": rt.get("name:en"), "unit_type": "region",
            "osm_relation_id": REGION_ID, "admin_level": int(rt["admin_level"]) if rt.get("admin_level") else None,
            "wikidata": rt.get("wikidata"), "iso3166_2": rt.get("ISO3166-2"),
            "area_km2": area_km2(region_geom),
            "source_name": src_name, "source_url": src_url(REGION_ID), "fetched_at": fetched_at,
        },
        "geometry": rounded(simplify(region_geom)),
    }

    # Subdivisions
    features, unmatched_osm, report_rows = [], [], []
    matched_slugs: dict[str, int] = {}
    for rid, rel in sorted(rels.items()):
        if rid == REGION_ID:
            continue
        t = rel.get("tags", {})
        if t.get("boundary") != "administrative":
            continue
        geom, probs = assemble_relation(rel, nodes, ways)
        row = {"osm_relation_id": rid, "admin_level": t.get("admin_level"), "name": t.get("name"),
               "name:uz": t.get("name:uz"), "name:ru": t.get("name:ru"), "problems": probs}
        if geom is None:
            row["slug"] = None
            report_rows.append(row)
            continue
        # keep only units whose representative point falls inside the region
        if not region_geom.buffer(0.01).contains(geom.representative_point()):
            continue
        u = match_unit(t)
        row["slug"] = u["slug"] if u else None
        row["area_km2"] = area_km2(geom)
        report_rows.append(row)
        if not u:
            unmatched_osm.append(row)
            continue
        if u["slug"] in matched_slugs:
            row["problems"].append(f"duplicate match for {u['slug']} (also {matched_slugs[u['slug']]})")
            continue
        matched_slugs[u["slug"]] = rid
        features.append({
            "type": "Feature",
            "properties": {
                "slug": u["slug"], "name_uz": u["name_uz"], "name_osm": t.get("name"),
                "name_ru": t.get("name:ru"), "name_en": t.get("name:en"),
                "unit_type": u["unit_type"], "parent": u["parent"],
                "osm_relation_id": rid, "admin_level": int(t["admin_level"]) if t.get("admin_level") else None,
                "wikidata": t.get("wikidata"), "area_km2": area_km2(geom),
                "source_name": src_name, "source_url": src_url(rid), "fetched_at": fetched_at,
            },
            "geometry": rounded(simplify(geom)),
            "_full": geom,
        })

    unmatched_units = [u["slug"] for u in UNITS if u["slug"] not in matched_slugs]

    # Coverage diagnostics (on full-resolution geometry)
    by_slug = {f["properties"]["slug"]: f["_full"] for f in features}
    diag = {}
    top = [g for s, g in by_slug.items() if s not in ("davlatobod", "yangi-namangan")]
    if top:
        union = unary_union(top)
        diag["region_area_km2"] = area_km2(region_geom)
        diag["sum_top_level_units_km2"] = round(sum(area_km2(g) for g in top), 1)
        diag["region_minus_units_km2"] = area_km2(region_geom.difference(union)) if not region_geom.difference(union).is_empty else 0.0
    if "namangan-shahri" in by_slug:
        city = by_slug["namangan-shahri"]
        subs = [by_slug[s] for s in ("davlatobod", "yangi-namangan") if s in by_slug]
        if subs:
            rest = city.difference(unary_union(subs))
            diag["city_area_km2"] = area_km2(city)
            diag["city_not_covered_by_city_districts_km2"] = area_km2(rest) if not rest.is_empty else 0.0

    for f in features:
        f.pop("_full")
    order = {u["slug"]: i for i, u in enumerate(UNITS)}
    features.sort(key=lambda f: order[f["properties"]["slug"]])

    fc_meta = {"attribution": "© OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright)",
               "simplify_deg": SIMPLIFY_DEG, "coordinate_precision": 5, "generated_at": fetched_at}
    write_json(OUT_DIR / "region.geojson", {"type": "FeatureCollection", "metadata": fc_meta, "features": [region_feat]})
    districts_fc = {"type": "FeatureCollection", "metadata": fc_meta, "features": features}
    (OUT_DIR).mkdir(parents=True, exist_ok=True)
    compact = json.dumps(districts_fc, ensure_ascii=False, separators=(",", ":"))
    (OUT_DIR / "districts.geojson").write_text(compact, encoding="utf-8")
    FRONT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(OUT_DIR / "districts.geojson", FRONT)
    # region also compact
    (OUT_DIR / "region.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "metadata": fc_meta, "features": [region_feat]},
                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    write_json(OUT_DIR / "match_report.json", {
        "source_name": src_name, "source_url": src_url_tpl, "fetched_at": fetched_at,
        "matched": matched_slugs, "unmatched_osm_relations": unmatched_osm,
        "unmatched_units": unmatched_units, "relations": report_rows, "coverage": diag,
    })

    print(f"matched {len(matched_slugs)}/{len(UNITS)} units; unmatched units: {unmatched_units}; "
          f"unmatched OSM relations: {[(r['osm_relation_id'], r['name']) for r in unmatched_osm]}")
    print("coverage:", diag)
    for p in (OUT_DIR / "region.geojson", OUT_DIR / "districts.geojson"):
        print(f"{p.relative_to(ROOT)}: {p.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
