"""OSM helpers shared by fetch_boundaries.py and fetch_osm_pois.py.

- overpass(): Overpass API with timeout, retries and exponential backoff.
- osm_api(): OSM editing API v0.6 (www.openstreetmap.org) — used only as a
  low-volume fallback for a handful of boundary relations (never for bulk POIs).
- assemble_relation(): build a shapely (Multi)Polygon from relation members.
"""
from __future__ import annotations

import time

import httpx
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import linemerge, polygonize, unary_union

from common import USER_AGENT

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OSM_API = "https://www.openstreetmap.org/api/0.6"
HEADERS = {"User-Agent": USER_AGENT}


class FetchError(RuntimeError):
    pass


def _retry(fn, attempts: int, base_delay: float, label: str):
    last = None
    for i in range(attempts):
        try:
            return fn()
        except (httpx.HTTPError, FetchError) as e:  # network / 429 / 5xx
            last = e
            wait = base_delay * (2 ** i)
            print(f"  [{label}] attempt {i + 1}/{attempts} failed: {type(e).__name__}: {e}; retry in {wait:.0f}s")
            if i < attempts - 1:
                time.sleep(wait)
    raise FetchError(f"{label}: all {attempts} attempts failed: {last}")


def overpass(query: str, attempts: int = 4, base_delay: float = 15.0) -> dict:
    """POST an Overpass QL query, return parsed JSON."""

    def _do():
        with httpx.Client(headers=HEADERS, timeout=httpx.Timeout(300.0, connect=30.0)) as c:
            r = c.post(OVERPASS_URL, data={"data": query})
        if r.status_code in (429, 502, 503, 504):
            raise FetchError(f"HTTP {r.status_code}")
        r.raise_for_status()
        data = r.json()
        remark = data.get("remark")
        if remark and ("runtime error" in remark or "timed out" in remark):
            raise FetchError(f"Overpass remark: {remark}")
        return data

    return _retry(_do, attempts, base_delay, "overpass")


def osm_api(path: str, attempts: int = 3, base_delay: float = 5.0) -> dict:
    """GET {OSM_API}{path} (JSON). Low volume only (OSM API usage policy)."""
    url = OSM_API + path

    def _do():
        with httpx.Client(headers=HEADERS, timeout=60.0) as c:
            r = c.get(url)
        if r.status_code in (429, 502, 503, 504):
            raise FetchError(f"HTTP {r.status_code}")
        r.raise_for_status()
        return r.json()

    data = _retry(_do, attempts, base_delay, "osm-api")
    time.sleep(1.0)  # be polite
    return data


def index_elements(elements: list[dict]) -> tuple[dict, dict, dict]:
    nodes, ways, rels = {}, {}, {}
    for e in elements:
        {"node": nodes, "way": ways, "relation": rels}[e["type"]][e["id"]] = e
    return nodes, ways, rels


def way_coords(way: dict, nodes: dict) -> list[tuple[float, float]] | None:
    """Coordinates of a way from either Overpass `out geom` or node index."""
    if way.get("geometry"):
        return [(p["lon"], p["lat"]) for p in way["geometry"] if p]
    pts = []
    for nid in way.get("nodes", []):
        n = nodes.get(nid)
        if n is None or "lat" not in n:
            return None
        pts.append((n["lon"], n["lat"]))
    return pts


def _rings_to_polys(lines: list[LineString]) -> list[Polygon]:
    if not lines:
        return []
    merged = linemerge(lines)
    return list(polygonize(merged))


def assemble_relation(rel: dict, nodes: dict, ways: dict) -> tuple[Polygon | MultiPolygon | None, list[str]]:
    """Assemble outer/inner way members of a boundary/multipolygon relation."""
    problems: list[str] = []
    outers, inners = [], []
    for m in rel.get("members", []):
        if m["type"] != "way":
            continue
        w = ways.get(m["ref"])
        coords = None
        if m.get("geometry"):  # Overpass `out geom` inline member geometry
            coords = [(p["lon"], p["lat"]) for p in m["geometry"] if p]
        elif w is not None:
            coords = way_coords(w, nodes)
        if not coords or len(coords) < 2:
            problems.append(f"way {m['ref']} missing geometry")
            continue
        (inners if m.get("role") == "inner" else outers).append(LineString(coords))
    outer_polys = _rings_to_polys(outers)
    inner_polys = _rings_to_polys(inners)
    if not outer_polys:
        problems.append("no closed outer ring")
        return None, problems
    # polygonize returns faces; faces formed by holes are removed below.
    geom = unary_union(outer_polys)
    if inner_polys:
        geom = geom.difference(unary_union(inner_polys))
    if not geom.is_valid:
        geom = geom.buffer(0)
    return geom, problems


# ---------------------------------------------------------------- districts
_DISTRICTS = None
# city districts are checked before the city itself (most specific wins)
_PRIORITY = {"davlatobod": 0, "yangi-namangan": 0, "namangan-shahri": 1}


def district_of(lat: float | None, lng: float | None) -> str | None:
    """Point-in-polygon against data/clean/boundaries/districts.geojson."""
    global _DISTRICTS
    if lat is None or lng is None:
        return None
    if _DISTRICTS is None:
        import json
        from shapely.geometry import shape
        from shapely.prepared import prep
        from common import CLEAN
        p = CLEAN / "boundaries" / "districts.geojson"
        if not p.exists():
            raise FetchError("districts.geojson missing — run fetch_boundaries.py first")
        fc = json.loads(p.read_text(encoding="utf-8"))
        _DISTRICTS = sorted(
            [(f["properties"]["slug"], prep(shape(f["geometry"]))) for f in fc["features"]],
            key=lambda x: _PRIORITY.get(x[0], 2),
        )
        # order: city districts (0), city (1), regular districts (2)
    from shapely.geometry import Point
    pt = Point(lng, lat)
    for slug, g in _DISTRICTS:
        if g.contains(pt):
            return slug
    return None
