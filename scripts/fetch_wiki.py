"""Wikipedia / Wikidata / Wikimedia Commons via official MediaWiki APIs.

(a) uz.wikipedia "Vikipediya:Viki yodgorliklarni sevadi Oʻzbekiston/Roʻyxat/Namangan viloyati"
    (Wiki Loves Monuments heritage list) — action=parse (wikitext + rendered HTML).
(b) www.wikidata.org/w/api.php wbgetentities for the list's Q-ids and for any
    `wikidata` ids found in data/clean/places_osm.json (labels, P625, P18, P373, sitelinks).
(c) commons.wikimedia.org/w/api.php imageinfo (extmetadata) for every P18 image.

No SPARQL (query.wikidata.org is not used).

Outputs: data/raw/wiki/*.json, data/clean/places_wiki.json, data/clean/images_commons.json
"""
from __future__ import annotations

import html
import json
import re
import sys
from urllib.parse import quote, unquote

from common import CLEAN, RAW, UNITS, norm, now_iso, write_json
from http_util import get_json
from osm_util import district_of

UZWIKI_API = "https://uz.wikipedia.org/w/api.php"
WD_API = "https://www.wikidata.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WLM_PAGE = "Vikipediya:Viki yodgorliklarni sevadi Oʻzbekiston/Roʻyxat/Namangan viloyati"
WLM_URL = "https://uz.wikipedia.org/wiki/" + quote(WLM_PAGE.replace(" ", "_"))
RAW_DIR = RAW / "wiki"
LANGS = ["uz", "ru", "en"]

# WLM `type` → SPEC §3 kind. Original value kept in `wlm_type`.
WLM_KIND = {"archeology": "historic", "architecture": "historic", "sight": "attraction",
            "monumental": "historic", "history": "historic"}


def strip_tags(s: str | None) -> str | None:
    if s is None:
        return None
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").strip()
    return s or None


def section_to_slug(title: str) -> str | None:
    if norm(title) == "namangan":
        return "namangan-shahri"
    for u in UNITS:
        if norm(u["name_uz"]) == norm(title):
            return u["slug"]
    return None


# ------------------------------------------------------------------ (a) WLM list
def fetch_wlm() -> tuple[list[dict], str]:
    fetched_at = now_iso()
    wt = get_json(UZWIKI_API, {"action": "parse", "format": "json", "formatversion": 2,
                               "prop": "wikitext|revid", "page": WLM_PAGE})
    ht = get_json(UZWIKI_API, {"action": "parse", "format": "json", "formatversion": 2,
                               "prop": "text|revid", "page": WLM_PAGE})
    meta = {"source_name": "Wikipedia (uz): Viki yodgorliklarni sevadi — Namangan viloyati",
            "source_url": WLM_URL, "fetched_at": fetched_at}
    write_json(RAW_DIR / "wlm_namangan_wikitext.json", {"_meta": meta, **wt})
    write_json(RAW_DIR / "wlm_namangan_html.json", {"_meta": meta, **ht})
    revid = ht["parse"].get("revid")

    # wikitext: ordered wdid list + JSON array of {type, year, id}
    wikitext = wt["parse"]["wikitext"]
    m = re.search(r"\|wdid=([^|]+)\|", wikitext)
    wdids = [x.strip() for x in m.group(1).split(",")] if m else []
    m = re.search(r"\|years=\s*(\[.*\])\s*\}\}", wikitext, re.S)
    years = json.loads(m.group(1)) if m else []
    by_id = {}
    for i, y in enumerate(years):
        by_id[y["id"]] = {**y, "wdid_by_position": wdids[i] if i < len(wdids) else None}

    page = ht["parse"]["text"]
    heads = [(mm.start(), strip_tags(mm.group(1))) for mm in re.finditer(r"<h2 id=\"(?!mw-toc)[^\"]*\"[^>]*>(.*?)</h2>", page, re.S)]
    recs, seen, dup = [], set(), 0
    for mm in re.finditer(r'<table id="(UZ-NG-\d+)" class="monument"', page):
        hid, start = mm.group(1), mm.start()
        if hid in seen:  # the rendered list repeats a few IDs verbatim
            dup += 1
            continue
        seen.add(hid)
        end = page.find("</table>", start)
        b = page[start:end]
        section = None
        for pos, title in heads:
            if pos < start:
                section = title
        name = strip_tags(re.search(r'class="monument-name"[^>]*>(.*?)</span>', b, re.S).group(1)) if 'monument-name' in b else None
        addr = re.search(r"Manzil:</i>(.*?)<br", b, re.S)
        desc = re.search(r"Tavsifi:</i>(.*?)<br", b, re.S)
        qid = re.search(r"www\.wikidata\.org/wiki/(Q\d+)", b)
        img = re.search(r'href="/wiki/Fayl:([^"]+)"', b)
        image = unquote(img.group(1)).replace("_", " ") if img else None
        if image and "without photo" in image.lower():
            image = None
        y = by_id.get(hid, {})
        recs.append({
            "heritage_id": hid,
            "name": name,
            "address": strip_tags(addr.group(1)) if addr else None,
            "period": strip_tags(desc.group(1)) if desc else None,
            "wlm_type": y.get("type"),
            "wikidata": qid.group(1) if qid else y.get("wdid_by_position"),
            "list_section": section,
            "list_image": image,
            "source_name": meta["source_name"],
            "source_url": f"https://uz.wikipedia.org/w/index.php?title={quote(WLM_PAGE.replace(' ', '_'))}&oldid={revid}#{hid}"
            if revid else f"{WLM_URL}#{hid}",
            "fetched_at": fetched_at,
        })
    print(f"WLM list: {len(recs)} unique monuments, {dup} repeated tables skipped "
          f"(wdid list {len(wdids)}, years {len(years)})")
    return recs, fetched_at


# ------------------------------------------------------------------ (b) Wikidata
def fetch_entities(qids: list[str]) -> dict:
    out = {}
    qids = sorted(set(q for q in qids if q and re.fullmatch(r"Q\d+", q)))
    raw_all = {}
    for i in range(0, len(qids), 50):
        chunk = qids[i:i + 50]
        d = get_json(WD_API, {"action": "wbgetentities", "format": "json", "ids": "|".join(chunk),
                              "props": "labels|descriptions|claims|sitelinks", "languages": "|".join(LANGS),
                              "sitefilter": "uzwiki|ruwiki|enwiki"})
        for q, ent in d.get("entities", {}).items():
            raw_all[q] = ent
        print(f"  wikidata {i + len(chunk)}/{len(qids)}")
    write_json(RAW_DIR / "wikidata_entities.json",
               {"_meta": {"source_name": "Wikidata", "source_url": WD_API, "fetched_at": now_iso()}, "entities": raw_all})
    for q, ent in raw_all.items():
        if "missing" in ent:
            continue
        claims = ent.get("claims", {})

        def val(p):
            for c in claims.get(p, []):
                dv = c.get("mainsnak", {}).get("datavalue")
                if dv:
                    return dv["value"]
            return None

        coord = val("P625")
        labels = {k: v["value"] for k, v in ent.get("labels", {}).items()}
        sitelinks = ent.get("sitelinks", {})
        wp = None
        for site, lang in (("uzwiki", "uz"), ("ruwiki", "ru"), ("enwiki", "en")):
            if site in sitelinks:
                wp = f"{lang}:{sitelinks[site]['title']}"
                break
        out[q] = {
            "labels": labels,
            "description_uz": ent.get("descriptions", {}).get("uz", {}).get("value"),
            "lat": coord["latitude"] if coord else None,
            "lng": coord["longitude"] if coord else None,
            "image": val("P18"),
            "commons_category": val("P373"),
            "wikipedia": wp,
            "instance_of": [c["mainsnak"]["datavalue"]["value"]["id"] for c in claims.get("P31", [])
                            if c.get("mainsnak", {}).get("datavalue")],
        }
    return out


def fetch_article_coords(titles_by_lang: dict[str, set[str]]) -> dict[str, tuple[float, float]]:
    """GeoData `prop=coordinates` (primary) for Wikipedia articles. Key: 'lang:Title'."""
    out, raw = {}, []
    for lang, titles in titles_by_lang.items():
        api = f"https://{lang}.wikipedia.org/w/api.php"
        tl = sorted(titles)
        for i in range(0, len(tl), 50):
            d = get_json(api, {"action": "query", "format": "json", "formatversion": 2, "prop": "coordinates",
                               "coprimary": "primary", "titles": "|".join(tl[i:i + 50]), "redirects": 1})
            raw.append({"lang": lang, "response": d})
            q = d.get("query", {})
            back = {r["to"]: r["from"] for r in q.get("redirects", [])}
            back.update({n["to"]: n["from"] for n in q.get("normalized", [])})
            for pg in q.get("pages", []):
                if pg.get("coordinates"):
                    c = pg["coordinates"][0]
                    t = pg["title"]
                    out[f"{lang}:{back.get(t, t)}"] = (c["lat"], c["lon"])
    write_json(RAW_DIR / "wikipedia_coordinates.json",
               {"_meta": {"source_name": "Wikipedia GeoData API", "source_url": "https://{lang}.wikipedia.org/w/api.php",
                          "fetched_at": now_iso()}, "responses": raw})
    print(f"  article coordinates found: {len(out)}")
    return out


# ------------------------------------------------------------------ (c) Commons
def _clean(u: str | None) -> str | None:
    return u.split("?utm_")[0] if u else None


def fetch_commons(files: dict[str, str]) -> list[dict]:
    """files: {file_name: wikidata_qid}"""
    names = sorted(files)
    out, raw_pages = [], []
    for i in range(0, len(names), 50):
        chunk = names[i:i + 50]
        d = get_json(COMMONS_API, {"action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo",
                                   "titles": "|".join("File:" + n for n in chunk),
                                   "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1280,
                                   "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|Credit|UsageTerms|AttributionRequired"})
        pages = d.get("query", {}).get("pages", [])
        raw_pages += pages
        norm_map = {n["to"]: n["from"] for n in d.get("query", {}).get("normalized", [])}
        fetched_at = now_iso()
        for p in pages:
            if p.get("missing") or not p.get("imageinfo"):
                continue
            ii = p["imageinfo"][0]
            em = ii.get("extmetadata", {})
            title = p["title"]
            orig = norm_map.get(title, title)[5:]
            out.append({
                "wikidata": files.get(orig) or files.get(title[5:]),
                "file": title[5:],
                "url": _clean(ii.get("thumburl") or ii.get("url")),
                "original_url": _clean(ii.get("url")),
                "width": ii.get("thumbwidth") or ii.get("width"),
                "height": ii.get("thumbheight") or ii.get("height"),
                "author": strip_tags(em.get("Artist", {}).get("value")),
                "license": em.get("LicenseShortName", {}).get("value"),
                "license_url": em.get("LicenseUrl", {}).get("value"),
                "provider": "commons",
                "source_name": "Wikimedia Commons",
                "source_url": ii.get("descriptionurl"),
                "fetched_at": fetched_at,
            })
        print(f"  commons {i + len(chunk)}/{len(names)}")
    write_json(RAW_DIR / "commons_imageinfo.json",
               {"_meta": {"source_name": "Wikimedia Commons", "source_url": COMMONS_API, "fetched_at": now_iso()},
                "pages": raw_pages})
    return out


def main() -> int:
    wlm, fetched_at = fetch_wlm()
    osm_qids = []
    osm_path = CLEAN / "places_osm.json"
    if osm_path.exists():
        osm_qids = [p["wikidata"] for p in json.loads(osm_path.read_text(encoding="utf-8")) if p.get("wikidata")]
        print(f"OSM wikidata ids: {len(osm_qids)}")
    else:
        print("places_osm.json not found — only WLM Q-ids are resolved")
    ents = fetch_entities([r["wikidata"] for r in wlm] + osm_qids)

    # Wikipedia GeoData for items lacking P625
    need: dict[str, set[str]] = {}
    for q in [r["wikidata"] for r in wlm]:
        e = ents.get(q or "")
        if e and e.get("lat") is None and e.get("wikipedia"):
            lang, title = e["wikipedia"].split(":", 1)
            need.setdefault(lang, set()).add(title)
    art_coords = fetch_article_coords(need) if need else {}

    places = []
    for r in wlm:
        e = ents.get(r["wikidata"] or "", {})
        lab = e.get("labels", {})
        lat, lng = e.get("lat"), e.get("lng")
        coord_source = "wikidata:P625" if lat is not None else None
        if lat is None and e.get("wikipedia") in art_coords:
            lat, lng = art_coords[e["wikipedia"]]
            coord_source = "wikipedia:" + e["wikipedia"]
        sec_slug = section_to_slug(r["list_section"]) if r["list_section"] else None
        geo_slug = district_of(lat, lng) if lat is not None else None
        # list section is the primary district; the city section is refined by coordinates
        if sec_slug == "namangan-shahri" and geo_slug in ("davlatobod", "yangi-namangan", "namangan-shahri"):
            slug = geo_slug
        else:
            slug = sec_slug or geo_slug
        places.append({
            "kind": WLM_KIND.get(r["wlm_type"] or "", "historic"),
            "name": r["name"],
            "name_uz": lab.get("uz") or r["name"],
            "name_ru": lab.get("ru"),
            "name_en": lab.get("en"),
            "lat": lat, "lng": lng,
            "coord_source": coord_source,
            "district_slug": slug,
            "district_slug_by_coords": geo_slug,
            "address": r["address"],
            "description": e.get("description_uz"),
            "period": r["period"],
            "heritage_id": r["heritage_id"],
            "wlm_type": r["wlm_type"],
            "wikidata": r["wikidata"],
            "wikipedia": e.get("wikipedia"),
            "image": e.get("image") or r["list_image"],
            "commons_category": e.get("commons_category"),
            "instance_of": e.get("instance_of") or [],
            "source_name": r["source_name"],
            "source_url": r["source_url"],
            "fetched_at": r["fetched_at"],
        })
    write_json(CLEAN / "places_wiki.json", places)
    print(f"wrote places_wiki.json ({len(places)})")

    # Wikidata enrichment for OSM objects (consumed by dedupe.py)
    osm_enrich = {q: {**ents[q], "source_name": "Wikidata", "source_url": f"https://www.wikidata.org/wiki/{q}",
                      "fetched_at": fetched_at} for q in set(osm_qids) if q in ents}
    write_json(CLEAN / "wikidata_osm.json", osm_enrich)

    files: dict[str, str] = {}
    for p in places:
        if p["image"]:
            files.setdefault(p["image"].replace("_", " "), p["wikidata"])
    for q, e in osm_enrich.items():
        if e.get("image"):
            files.setdefault(e["image"].replace("_", " "), q)
    images = fetch_commons(files) if files else []
    write_json(CLEAN / "images_commons.json", images)
    print(f"wrote images_commons.json ({len(images)} of {len(files)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
