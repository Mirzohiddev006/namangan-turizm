# Data report: geo, POIs and wiki (stage 2)

Generated 2026-12-14. Scripts are in `scripts/`. Every record has `source_name`, `source_url` and `fetched_at`. Missing values are `null`.

## 1. Run status

| Script | Status | Output |
|---|---|---|
| `fetch_boundaries.py` | **OK** using the fallback source (see below) | `data/clean/boundaries/{region,districts}.geojson`, `match_report.json`, `frontend/public/geo/namangan-districts.geojson` |
| `fetch_osm_pois.py` | **BLOCKED**: overpass-api.de unreachable | nothing written (`places_osm.json` is missing) |
| `fetch_wiki.py` | **OK** | `places_wiki.json` (274), `images_commons.json` (5), `wikidata_osm.json` (empty) |
| `dedupe.py` | **OK** (Wikipedia input only) | `places.json` (274), `dedupe_report.json` |
| `fetch_google.py` | skipped because `GOOGLE_MAPS_API_KEY` is not set | — |
| `fetch_yandex.py` | skipped because `YANDEX_PLACES_KEY` is not set | — |

**Overpass problem:** the proxy allows `overpass-api.de`, but every connection fails during the TLS handshake with "connection reset" (agent proxy: `ws_closed_mid_exchange`). The scripts made 4 attempts with backoff of 15/30/60 s, several times between 17:40 and 17:55 UTC. Mirrors such as `lz4.`/`z.overpass-api.de` are blocked by policy (403).
- For boundaries, `fetch_boundaries.py` fell back to the OSM API v0.6 (`www.openstreetmap.org/api/0.6/relation/{id}/full`). That took 15 requests, the region relation plus its `subarea` relations, which the API's usage policy allows.
- For POIs there is **no** fallback, on purpose. The OSM API `/map` call only returns 50k nodes, and a 0.1°×0.05° box over Namangan city already exceeds that. Downloading the whole region through it would be a bulk download, which the OSM API usage policy forbids. To get the POIs, re-run `python scripts/fetch_osm_pois.py` once Overpass is reachable, or run it on a machine with direct internet. Then re-run `fetch_wiki.py`, which resolves the OSM wikidata ids and their Commons images, and then `dedupe.py`.

**Wikimedia rate limit:** the shared egress IP often gets `429` with `retry-after: ~30–60 s`. `http_util.get_json` makes requests one at a time, at least 1.5 s apart, and waits for the time given in `Retry-After`. A full `fetch_wiki.py` run takes about 4 minutes.

## 2. Administrative boundaries

Source: OSM relation 178017 (`admin_level=4`, "Namangan Viloyati"). It has 14 `subarea` members.

| slug | OSM relation | admin_level | area km² (geodesic, WGS84) | wikidata |
|---|---|---|---|---|
| namangan-shahri | 15550186 | **5** | 184.0 | Q492552 |
| davlatobod | 14348867 | 6 (subarea of the city) | 54.3 | — |
| yangi-namangan | 14354025 | 6 (subarea of the city) | 82.1 | — |
| chortoq | 15550826 | 6 | 388.8 | Q1646766 |
| chust | 15551712 | 6 | 898.2 | Q1646762 |
| kosonsoy | 15551388 | 6 | 471.8 | Q1646781 |
| mingbuloq | 15544194 | 6 | 615.4 | Q1646679 |
| namangan-tumani | 15550188 | 6 | 199.9 | Q1646771 |
| norin | 15544193 | 6 | 208.6 | Q1646722 |
| pop | 15551713 | 6 | 2995.2 | Q1646754 |
| toraqorgon | 15551387 | 6 | 278.8 | Q2399879 |
| uchqorgon | 15544192 | 6 | 297.6 | Q1646776 |
| uychi | 15550187 | 6 | 307.0 | Q1646758 |
| yangiqorgon | 15550827 | 6 | 491.2 | Q1646697 |

- **Matching:** all 14 of 14 UNITS matched exactly on `name`/`name:uz` after `norm()`. No units are unmatched, and no OSM relations are unmatched.
- **How the city is mapped:** Namangan shahri has `admin_level=5`, and Davlatobod and Yangi Namangan have `admin_level=6` as subareas of the city. Davlatobod lies 99.8% inside the city polygon and Yangi Namangan lies 100% inside it. The two city districts cover 136.4 of the city's 184.0 km², so **47.6 km² of the city belongs to neither city district**. This is the "old" city area, which has no separate unit in OSM. There are no admin_level 8/9 relations among the subareas. Overpass was not available, so the area query for levels 7–10 inside the region could not run.
- The 12 top-level units (the city plus 11 districts) add up to 7336.5 km². The region polygon is 7336.6 km², so the units tile it with no gap. The official area (about 7.4 thousand km²) is a little larger. That is expected, because these are OSM boundaries, not official ones.
- **Overlap in the file:** `districts.geojson` contains all 14 features, so the city polygon overlaps the two city-district polygons. For the frontend choropleth, use the `unit_type` and `parent` properties to choose either the city or its two districts.
- Simplification is `simplify(0.001°, preserve_topology=True)` and coordinates are rounded to 5 decimals. Each polygon is simplified on its own, so slivers or gaps of up to about 100 m can appear along shared borders.
- Sizes: `districts.geojson` is **53.2 KB** and `region.geojson` is **15.9 KB**, about 69 KB together, well under the 300 KB target. `frontend/public/geo/namangan-districts.geojson` is an identical copy of `districts.geojson`.
- The raw files are in `data/raw/osm/boundaries_osmapi_relation_*.json`, about 4.5 MB.

## 3. Places (`data/clean/places.json`)

There are 274 places, all from the uz.wikipedia "Viki yodgorliklarni sevadi — Namangan viloyati" heritage list. That page has 276 tables, but 2 IDs (UZ-NG-0134 and UZ-NG-0137) appear twice word for word and were dropped as repeats.

**By kind:** historic 258 (WLM types archeology 152, architecture 98 and monument 8), attraction 16 (WLM type `sight`). No hotels or other accommodation have been loaded yet, because that needs OSM, Google or Yandex.

**By district:** namangan-shahri 38 · chust 35 · pop 32 · uchqorgon 26 · yangiqorgon 26 · uychi 25 · norin 24 · kosonsoy 21 · toraqorgon 17 · chortoq 12 · namangan-tumani 12 · mingbuloq 6 · davlatobod 0 · yangi-namangan 0.
- The district comes from the list section, which is an h2 heading. The city section ("Namangan") is refined by coordinates when they exist. Only 1 of the city's 38 items has coordinates, so the city-district split is effectively unknown.
- There is one conflict: "Sirli masjid" is listed under Namangan tumani, but its coordinates fall inside the city polygon. Its `district_slug_by_coords` field records this.

**Field coverage for the wiki places:**

| Field | Filled | Note |
|---|---|---|
| address (WLM "Manzil") | 274/274 | mostly the village or street |
| period (WLM "Tavsifi") | 274/274 | often "Aniqlanmagan" (undetermined) |
| wikidata | 274/274 | |
| wikipedia article | 172/274 | uz sitelink |
| lat/lng | **8/274** | 6 from Wikidata P625 and 2 from Wikipedia GeoData |
| image (P18 → Commons) | 5/274 | |

**Hotel coverage (phone / website / address / stars / opening_hours / images):** cannot be measured, because there are **0 hotels** with OSM unavailable and no Google or Yandex keys. These numbers will come from `places_osm.json` on the next run.

## 4. Images (`data/clean/images_commons.json`)

There are 5 Commons files. Each has a 1280 px thumbnail URL, the original URL, the author (`Artist`), `LicenseShortName` and `LicenseUrl` (all 5 are CC BY-SA 4.0), and the Commons file page as `source_url`.

## 5. Dedupe rules (`dedupe.py`)

Two records are treated as one place if either condition holds:
- the rapidfuzz `token_set_ratio` of their normalized names is ≥ 85 **and** they are less than 100 m apart; or
- they have the same Wikidata id.

Before comparing, names are normalized: Cyrillic is transliterated to Latin (Uzbek and Russian letters), apostrophes and diacritics are removed with `norm()`, x/kh are unified to h, and generic words such as tumani, mehmonxona, hotel, гостиница and qishloq are dropped.

When merged records disagree, the first non-null value wins in this source order: official > admin > osm > google > yandex > wikipedia. `field_sources` records which source each field came from. `sources[]` keeps `{source, external_id, url, fetched_at[, expires_at]}`. Each place's `id` is the first 12 hex characters of the sha1 of its primary source and external id.

## 6. Google / Yandex (implemented, not run)

- `fetch_google.py` uses Places API (New) `places:searchText`, restricted to each district's bounding-box rectangle, with up to 3 pages per query and the `X-Goog-FieldMask` header. The `--nearby` flag switches to `searchNearby` with circles. Only `place_id` is stored permanently, in `google_place_ids.json`. Every other field carries `expires_at = fetched_at + 30 days`, and `--purge-expired` deletes expired data.
- `fetch_yandex.py` queries `search-maps.yandex.ru/v1/` with `type=biz` and the region bbox (`results=50`, `skip` up to 1000, `rspn=1`). The cache lasts at most 30 days via `expires_at` and is removed with `--purge-expired`. Only `org_id` and the Yandex Maps link are kept long term. Results carry the attribution "Данные © Яндекс".
- Both scripts exit with code 0 and a clear message when their key is missing.

## 7. Licences and attribution

- **OpenStreetMap** data is © OpenStreetMap contributors and licensed under the **ODbL 1.0**. Anything shown from it (boundaries, and POIs once loaded) must credit "© OpenStreetMap contributors" with a link to https://www.openstreetmap.org/copyright. Derived databases must stay under ODbL (share-alike). The GeoJSON `metadata.attribution` field already contains this credit.
- **Wikipedia** text is CC BY-SA 4.0. Every place links to the exact list revision (`oldid`).
- **Wikidata** is CC0.
- **Commons** images use each file's own licence. Show the author and the licence with a link wherever an image appears.

## 8. Notes / changes needed

- `common.USER_AGENT` has no URL or email. Wikimedia's User-Agent policy asks for contact information, and the strict 429s may be partly caused by this. Recommendation: set `USER_AGENT` to include the project's repository URL. `common.py` was not changed.
- Re-running the pipeline once Overpass is reachable needs no code changes: `fetch_osm_pois.py` → `fetch_wiki.py` → `dedupe.py`.
- New helper modules: `scripts/osm_util.py` (Overpass/OSM API with retries, relation→polygon assembly, `district_of()` point-in-polygon) and `scripts/http_util.py` (polite Wikimedia GET).
