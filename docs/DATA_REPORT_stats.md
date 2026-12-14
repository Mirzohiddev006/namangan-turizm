# Data report — official statistics (stage 2)

Prepared 2026-12-14 by `scripts/fetch_stats.py` (+ `scripts/parse_namstat.py`, `data/manual/namstat_transcription.json`).
Re-run: `python -I scripts/fetch_stats.py` (use `--offline` to re-parse without network, `--refresh` to re-download).

## 1. Sources used

| Source | What | Files (data/raw/stats/) |
|---|---|---|
| namstat.uz press releases, "Turizm va dam olish" (found via `/uz/default/press-relizlar` year pages 2018–2026) | district tables / charts for 2020–2025 | `namstat/Turizim2020_uzb.pdf`, `Turizim2021.pdf`, `Turizim2022.pdf`, `Turizim2023.pdf`, `Turizm2024_avgust.pdf`, `Turizim2025.pdf` |
| namstat.uz "Demografik holat" release (2026-01-28) | permanent population by district, 1 Jan 2026 | `namstat/Demografiya2025_dekabr.pdf` (p.2) |
| namstat.uz "Xizmatlar" release (2026-01-20) | services by district (total only — no accommodation breakdown) | `namstat/Xizmatlar2025_dekabr.pdf` |
| stat.uz MHOBT/SOATO classifier (xlsx, version 20.04.2022) | unit names (lat/cyr/ru), SOATO codes | `soato/soato-20_04_2022_p90343.xlsx` |
| gov.uz/oz/namangan/departments/regional | list of district/city hokimliks (cross-check) | `govuz/govuz_namangan_departments_regional.html` |
| siat.stat.uz → api.siat.stat.uz SDMX JSON (`/sdmx/{id}/table/download/?download_format=json` returns metadata whose `file` field is the JSON data URL) | 24 tourism indicators | `siat/meta_{id}.json` (staff e-mail field removed), `siat/d{id}.json` |

All downloads are listed with URL, fetched_at and sha256 in `data/raw/stats/manifest.json`.

## 2. Administrative units (data/clean/districts.json)

UNITS in `scripts/common.py` **match** the official SOATO classifier exactly: 11 districts (codes 1714204…1714242),
Namangan city (1714401) and its two city districts Davlatobod (1714401365) and Yangi Namangan (1714401367).
All 14 also appear in the gov.uz list of hokimliks. No differences, `common.py` not edited.
Minor spelling: namstat tables write "Davlatabod T" (SOATO/UNITS: Davlatobod).
Population (1 Jan 2026, namstat demography release p.2) is available for Namangan shahri and the 11 districts;
Davlatobod and Yangi Namangan have **no separate population** in that release (null).

## 3. District-level tourism data found (data/clean/district_stats.json)

Each record: `district_slug` (or `"region"`), `year`, `indicator`, `category`, `value`, `raw_value`, `unit`, `source_*`, `page`,
`table_caption`, `method` (`pdf_text_layer` | `manual_transcription` | `computed`), `note`, `indicator_in_spec_enum`.

`category` is needed because namstat publishes separate tables per accommodation type:
`hotel_similar` (mehmonxona va shunga o‘xshash), `specialized` (ixtisoslashtirilgan: sanatoriums, rest homes…),
`individual` (individual va boshqa), `other_accommodation` (2023 only: hostels/dormitories), `hotel_similar_small_business` (2020: table covers small enterprises & microfirms only),
`tour_firms`, and `all` = computed sum of hotel_similar + specialized + individual (2024–2025 only; '-' counted as 0).
For a DB with UNIQUE(district, year, indicator) use `category == "all"` where present, otherwise pick one category explicitly.

| Year | Release | District data | Method |
|---|---|---|---|
| 2025 | Turizim2025.pdf p.1,3,4,5 | tour firms, served persons, vouchers; objects, guests, rooms, beds for 3 accommodation types (14 units) | text layer |
| 2024 | Turizm2024_avgust.pdf p.1–4 | same as 2025 | text layer |
| 2023 | Turizim2023.pdf p.3,5,7,9,10 | object counts per type, tour firms (charts) | manual transcription |
| 2022 | Turizim2022.pdf p.3,5,7 | object counts (hotel, specialized); tour firms from text | manual transcription |
| 2021 | Turizim2021.pdf p.3,5,7 | object counts (hotel, specialized); tour firms from text | manual transcription |
| 2020 | Turizim2020_uzb.pdf p.3,5,6 | small-business hotels and specialized: objects, rooms, beds, guests, overnights; tour firms (only rows listed: Namangan sh, Mingbuloq) | text layer |

`-` cells are stored as `value: null`, `raw_value: "-"` (statistical convention: phenomenon absent).
Values with "ming" (thousand) in region-level chart call-outs were multiplied by 1000 (noted per record).

### Not found at district level
* guests_domestic / guests_foreign — only region-level 2020 hotel guests by origin (p.2 of 2020 release) → stored as `region` rows.
* overnights — only 2020 (district tables); 2021–2023 region totals only; 2024–2025 not published.
* tourism_services_volume — no district breakdown anywhere; region-level "accommodation and food services" is in region_stats (siat 1223).
* vouchers by district 2023 (p.4 chart in "ming birlik" with unclear units) — not transcribed.
* data.egov.uz — TLS connection reset by peer on every request (host reachable through proxy, server drops the handshake); no dataset could be checked.
* siat.stat.uz: of the requested indicators only 3962 (specialized facilities) and 1223 (accommodation & food services volume) have a Namangan row; 862, 875, 840, 849, 3337, 3338, 3340, 3341, 3315 are national only. Extra indicator 864 (hotel-type objects) has a Namangan row. Uzbekistan totals for all 24 indicators are kept.

## 4. Discrepancies and source problems

* 2025 release: total row of the hotel table says **33** but the district rows sum to 36 and the text and siat 864 say 36; specialized total row says **36**, district rows sum to 38, text and siat 3962 say 38. Stored as published, with notes; `all` region totals are computed from district rows.
* 2021 specialized chart: total label 11, district labels sum to 12, text says 13 (stored, `confidence: low`).
* 2023 specialized chart: legend colours appear swapped; series assigned to 2023 because it sums to 50 and matches the text shares (`confidence: medium`).
* Revisions: siat 864 gives hotel-type objects 2021=29, 2022=26, 2023=26 vs 20/22/22 in the original releases; siat 3962 gives specialized 2022=27 vs 18. Use siat for region time series, namstat for district splits.
* 2020 hotel table covers small enterprises & microfirms only (32 objects vs 35 in release text, 36 in siat 864).
* 2024: Pop hotel row has 10 objects/10 rooms but '-' guests; Kosonsoy tour firm '-' served but 95 vouchers.
* siat 1223 Namangan 2010–2015 values are ~100× smaller than 2016+ (unit/method break in source, not adjusted). siat metadata units "thousand units" for 862/864/849 do not fit regional values — kept as published, flagged.
* namstat services release gives accommodation & food services 2025 = 23 631,5 bln so‘m for the region vs siat 1223 = 23 293,9 (not stored; noted).

## Coverage (auto-generated)

<!-- AUTO:stats-coverage START (generated by scripts/fetch_stats.py; do not edit by hand) -->
_Generated: 2026-12-14T17:50:39+00:00_

Grid: 14 units × 6 years (2020–2025) = 84 cells per indicator. 'numeric' = a non-null value in any category; 'reported' also counts cells printed as '-' (phenomenon absent).

| indicator | numeric | reported (incl. '-') | numeric % | reported % | years with district data |
|---|---:|---:|---:|---:|---|
| accommodation_count | 71 | 71 | 84.5% | 84.5% | 2020, 2021, 2022, 2023, 2024, 2025 |
| rooms | 40 | 40 | 47.6% | 47.6% | 2020, 2024, 2025 |
| beds | 40 | 40 | 47.6% | 47.6% | 2020, 2024, 2025 |
| guests_total | 39 | 40 | 46.4% | 47.6% | 2020, 2024, 2025 |
| guests_domestic | 0 | 0 | 0.0% | 0.0% | — |
| guests_foreign | 0 | 0 | 0.0% | 0.0% | — |
| overnights | 11 | 12 | 13.1% | 14.3% | 2020 |
| tourism_services_volume | 0 | 0 | 0.0% | 0.0% | — |
| tour_operators | 28 | 46 | 33.3% | 54.8% | 2020, 2021, 2022, 2023, 2024, 2025 |
| vouchers_sold | 9 | 28 | 10.7% | 33.3% | 2024, 2025 |
| tour_firm_served_persons | 10 | 30 | 11.9% | 35.7% | 2020, 2024, 2025 |

district_stats.json records: 846 (text-layer 601, manual 125, computed 120).
region_stats.json records: 705 (Namangan region: 43 indicator-years from 3 indicators).
namstat files: Demografiya2025_dekabr.pdf, Turizim2020_uzb.pdf, Turizim2021.pdf, Turizim2022.pdf, Turizim2023.pdf, Turizim2025.pdf, Turizm2024_avgust.pdf, Xizmatlar2025_dekabr.pdf
data.egov.uz probes: https://data.egov.uz/: ConnectError: [Errno 104] Connection reset by peer; https://data.egov.uz/api/v1/dataset/search?search=turizm: ConnectError: [Errno 104] Connection reset by peer
UNITS vs SOATO differences: none
Fetch problems: none
<!-- AUTO:stats-coverage END -->
