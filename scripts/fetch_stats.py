"""Fetch and parse official tourism statistics for Namangan region.

Sources
  * namstat.uz  — tourism press releases (PDF), demography release (district population),
                  services release (region accommodation & food services volume)
  * siat.stat.uz / api.siat.stat.uz — SDMX JSON downloads for tourism indicators
  * stat.uz     — MHOBT/SOATO classifier (xlsx) for unit names and codes
  * gov.uz      — Namangan regional hokimliklar list (cross-check of units)
  * data.egov.uz — probed only (search for a Namangan tourism dataset)

Outputs
  data/raw/stats/**              original files + data/raw/stats/manifest.json (url, fetched_at, sha256)
  data/clean/districts.json      14 units verified against SOATO + gov.uz, population (1 Jan 2026)
  data/clean/district_stats.json namstat district (and "region") records
  data/clean/region_stats.json   siat.stat.uz series (Namangan + Uzbekistan total)
  docs/DATA_REPORT_stats.md      auto-generated coverage block (between markers)

Usage
  python -I scripts/fetch_stats.py            # download missing files, parse, write outputs
  python -I scripts/fetch_stats.py --refresh  # re-download everything
  python -I scripts/fetch_stats.py --offline  # parse already-downloaded files only

Idempotent: existing raw files are reused (their original fetched_at is kept in the manifest);
clean outputs are fully regenerated on each run.
"""
from __future__ import annotations

import argparse
import hashlib
import html as htmlmod
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CLEAN, RAW, ROOT, UNITS, INDICATORS, USER_AGENT, norm, now_iso, write_json  # noqa: E402
import parse_namstat  # noqa: E402

import httpx  # noqa: E402

STATS = RAW / "stats"
MANIFEST = STATS / "manifest.json"
REPORT = ROOT / "docs" / "DATA_REPORT_stats.md"

NAMSTAT = "https://namstat.uz"
PRESS_INDEX = f"{NAMSTAT}/uz/default/press-relizlar"
# Fixed extra namstat files (not tourism releases but used for districts / cross-checks).
NAMSTAT_EXTRA = [
    "/images/Pres-Reliz/2025/Demografiya2025_dekabr.pdf",
    "/images/Pres-Reliz/2025/Xizmatlar2025_dekabr.pdf",
]
SOATO_URL = "https://stat.uz/img/news/soato-20_04_2022_p90343.xlsx"
SOATO_PAGE = "https://stat.uz/uz/interaktiv-xizmatlar/statistik-klassifikasiyalar"
GOVUZ_URL = "https://gov.uz/oz/namangan/departments/regional"
SIAT_META = "https://api.siat.stat.uz/sdmx/{id}/table/download/?download_format=json&lang=uz"
SIAT_PAGE = "https://siat.stat.uz/data/{id}/"
# Requested indicators + related ones found on https://siat.stat.uz/data/ (tourism section).
SIAT_IDS = [862, 875, 840, 849, 3337, 3338, 3340, 3341, 3962, 1223, 3315,
            864, 799, 801, 835, 848, 856, 858, 863, 957, 974, 1038, 3339, 3342]
EGOV_PROBES = ["https://data.egov.uz/", "https://data.egov.uz/api/v1/dataset/search?search=turizm"]

NAMANGAN_CODE = "1714"
UZ_CODE = "1700"


# ----------------------------------------------------------------------------- download

class Fetcher:
    def __init__(self, refresh: bool, offline: bool):
        self.refresh, self.offline = refresh, offline
        self.manifest: dict = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
        self.client = None if offline else httpx.Client(
            headers={"User-Agent": USER_AGENT}, timeout=60, follow_redirects=True)
        self.problems: list[str] = []

    def get_text(self, url: str) -> str | None:
        if self.offline:
            return None
        try:
            r = self.client.get(url)
            r.raise_for_status()
            return r.text
        except Exception as e:  # network errors are reported, never fatal
            self.problems.append(f"GET {url}: {e}")
            return None

    def download(self, url: str, dest: Path) -> Path | None:
        rel = str(dest.relative_to(STATS))
        if dest.exists() and not self.refresh:
            if rel not in self.manifest:
                mtime = datetime.fromtimestamp(dest.stat().st_mtime, timezone.utc).replace(microsecond=0)
                self._record(rel, url, dest, mtime.isoformat())
            return dest
        if self.offline:
            return dest if dest.exists() else None
        try:
            r = self.client.get(url)
            r.raise_for_status()
        except Exception as e:
            self.problems.append(f"GET {url}: {e}")
            return dest if dest.exists() else None
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
        self._record(rel, url, dest, now_iso())
        return dest

    def _record(self, rel, url, dest, fetched_at):
        self.manifest[rel] = {"url": url, "fetched_at": fetched_at, "bytes": dest.stat().st_size,
                              "sha256": hashlib.sha256(dest.read_bytes()).hexdigest()}

    def info(self, rel: str) -> dict:
        return self.manifest.get(rel, {})

    def save_manifest(self):
        write_json(MANIFEST, dict(sorted(self.manifest.items())))


def discover_namstat_tourism(f: Fetcher) -> list[str]:
    """Scan namstat press-release year pages for tourism PDFs (Turizm*/Turizim*)."""
    paths: set[str] = set()
    index = f.get_text(PRESS_INDEX)
    if index:
        year_pages = sorted(set(re.findall(r'href="(/uz/default/press-relizlar/\d+-[^"]+)"', index)))
        for yp in year_pages:
            page = f.get_text(NAMSTAT + yp)
            if not page:
                continue
            for href in re.findall(r'href="([^"]+\.pdf)"', page, flags=re.I):
                if re.search(r"/Turiz", href, flags=re.I):
                    paths.add(href.replace(NAMSTAT, ""))
    if not paths:  # offline / site down: reuse what is in the manifest
        paths = {v["url"].replace(NAMSTAT, "") for k, v in f.manifest.items()
                 if k.startswith("namstat/") and re.search(r"Turiz", k, re.I)}
    return sorted(paths)


def fetch_all(f: Fetcher) -> dict:
    out = {"namstat": {}, "siat": [], "egov": []}
    for p in discover_namstat_tourism(f) + NAMSTAT_EXTRA:
        url = NAMSTAT + p
        dest = STATS / "namstat" / Path(p).name
        if f.download(url, dest):
            out["namstat"][dest.name] = url
    f.download(SOATO_URL, STATS / "soato" / Path(SOATO_URL).name)
    f.download(GOVUZ_URL, STATS / "govuz" / "govuz_namangan_departments_regional.html")
    for sid in SIAT_IDS:
        meta_path = STATS / "siat" / f"meta_{sid}.json"
        f.download(SIAT_META.format(id=sid), meta_path)
        if not meta_path.exists():
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if "user" in meta:  # drop staff e-mail from stored metadata
            meta.pop("user")
            write_json(meta_path, meta)
        file_url = meta.get("file", "").split("?")[0]
        if file_url:
            f.download(file_url, STATS / "siat" / f"d{sid}.json")
            out["siat"].append(sid)
    if not f.offline:
        for u in EGOV_PROBES:
            try:
                r = f.client.get(u)
                out["egov"].append(f"{u}: HTTP {r.status_code}")
            except Exception as e:
                out["egov"].append(f"{u}: {type(e).__name__}: {e}")
    return out


# ----------------------------------------------------------------------------- districts

SOATO_SLUG = {
    "1714401": "namangan-shahri", "1714401365": "davlatobod", "1714401367": "yangi-namangan",
    "1714236": "chortoq", "1714237": "chust", "1714207": "kosonsoy", "1714204": "mingbuloq",
    "1714212": "namangan-tumani", "1714216": "norin", "1714219": "pop", "1714224": "toraqorgon",
    "1714234": "uchqorgon", "1714229": "uychi", "1714242": "yangiqorgon",
}


def read_soato(path: Path) -> dict[str, dict]:
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True)
    rows = {}
    for row in wb.worksheets[0].iter_rows(values_only=True):
        code = str(row[0]) if row[0] is not None else ""
        if code in SOATO_SLUG or code == NAMANGAN_CODE:
            rows[code] = {"name_lat": row[1], "center_lat": row[2], "name_cyr": row[3], "name_ru": row[5]}
    return rows


def read_population(path: Path) -> dict[str, tuple[float, str]]:
    """Demography release p.2: 'Doimiy aholi soni, ming kishi (1 yanvar holatiga)', 2026 column."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[1].extract_text() or ""
    pop = {}
    for line in text.splitlines():
        m = re.match(r"^(.+?)\s+(\d[\d ]*,\d)\s+(\d[\d ]*,\d)\s+(\d+,\d)$", line.strip())
        if not m:
            continue
        lab = norm(m.group(1)).replace("‘", "")
        lab = {"namangan viloyati": "region", "namangan shahri": "namangan-shahri"}.get(lab, lab)
        slug = lab if lab in ("region", "namangan-shahri") else parse_namstat.LABELS.get(lab)
        if slug:
            pop[slug] = (float(m.group(3).replace(" ", "").replace(",", ".")), line.strip())
    return pop


def build_districts(f: Fetcher) -> tuple[list[dict], list[str]]:
    soato_rel = f"soato/{Path(SOATO_URL).name}"
    soato = read_soato(STATS / soato_rel) if (STATS / soato_rel).exists() else {}
    demo_rel = "namstat/Demografiya2025_dekabr.pdf"
    pop = read_population(STATS / demo_rel) if (STATS / demo_rel).exists() else {}
    gov_rel = "govuz/govuz_namangan_departments_regional.html"
    gov_txt = (STATS / gov_rel).read_text(encoding="utf-8", errors="ignore") if (STATS / gov_rel).exists() else ""
    gov_txt = htmlmod.unescape(gov_txt)
    by_slug = {v: k for k, v in SOATO_SLUG.items()}
    recs, diffs = [], []
    for u in UNITS:
        code = by_slug.get(u["slug"])
        s = soato.get(code or "", {})
        p = pop.get(u["slug"])
        stem = u["name_uz"].replace(" tumani", "").replace(" shahri", "")
        gov_hit = bool(re.search(re.escape(stem).replace("ʻ", ".").replace("'", ".") + r"\s+(tumani|shahar)", gov_txt.replace("‘", "'").replace("’", "'")))
        if s and norm(s["name_lat"]).replace(" shahri", "") not in (norm(u["name_uz"]), norm(stem)):
            diffs.append(f"{u['slug']}: SOATO name '{s['name_lat']}' vs UNITS '{u['name_uz']}'")
        recs.append({
            "slug": u["slug"], "name_uz": u["name_uz"],
            "name_uz_soato": s.get("name_lat"), "name_uz_cyrl": s.get("name_cyr"), "name_ru": s.get("name_ru"),
            "unit_type": u["unit_type"], "parent": u["parent"],
            "soato_code": code if s else None,
            "admin_center": s.get("center_lat"),
            "population": round(p[0] * 1000) if p else None,
            "population_thousand": p[0] if p else None,
            "population_date": "2026-01-01" if p else None,
            "population_year": 2026 if p else None,
            "population_note": ("Published row 'Namangan shahri'; the release has no separate rows for Davlatobod / Yangi Namangan, "
                                "so this figure is assumed (not stated) to cover the whole city including both city districts")
            if u["slug"] == "namangan-shahri" and p else None if p else (
                "Not published separately: namstat demography release reports Namangan shahri including its city districts"
                if u["parent"] == "namangan-shahri" else "not found"),
            "population_source_name": "Namangan viloyati statistika boshqarmasi — 'Demografik holat' press-reliz (2026-y. 28.01), p.2, 'Doimiy aholi soni, ming kishi (1 yanvar holatiga)'" if p else None,
            "population_source_url": f.info(demo_rel).get("url") if p else None,
            "population_fetched_at": f.info(demo_rel).get("fetched_at") if p else None,
            "verified_in_govuz_hokimliklar": gov_hit,
            "source_name": "O‘zbekiston Respublikasi MHOBT (SOATO) idoraviy tasniflagichi, stat.uz (fayl 20.04.2022)",
            "source_url": f.info(soato_rel).get("url", SOATO_URL),
            "source_page": SOATO_PAGE,
            "fetched_at": f.info(soato_rel).get("fetched_at"),
            "crosscheck_source_url": f.info(gov_rel).get("url", GOVUZ_URL),
            "crosscheck_fetched_at": f.info(gov_rel).get("fetched_at"),
        })
    # Units present in SOATO but missing from UNITS
    for code, slug in SOATO_SLUG.items():
        if slug not in {u["slug"] for u in UNITS}:
            diffs.append(f"SOATO {code} not in UNITS")
    extra = [k for k in re.findall(r"(1714(?:2\d\d|401\d{3}))\b", " ".join(soato)) if k not in SOATO_SLUG]
    diffs += [f"unmapped SOATO code {c}" for c in extra]
    return recs, diffs


# ----------------------------------------------------------------------------- siat

def build_region_stats(f: Fetcher) -> list[dict]:
    out = []
    for sid in SIAT_IDS:
        rel = f"siat/d{sid}.json"
        p = STATS / rel
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))[0]
        md = {m.get("name_en"): m.get("value_en") for m in d["metadata"]}
        md_uz = {m.get("name_en"): m.get("value_uz") for m in d["metadata"]}
        name_en = md.get("Indicator name") or md.get("Data set name")
        name_uz = md_uz.get("Indicator name") or md_uz.get("Data set name")
        code = md.get("Indicator identification number (code)") or md.get("Datasets Identification Number (code)")
        unit = md.get("Unit of measurement")
        info = f.info(rel)
        for row in d["data"]:
            if row["Code"] == NAMANGAN_CODE:
                geo = "namangan"
            elif row["Code"] == UZ_CODE:
                geo = "uzbekistan"
            elif len(d["data"]) > 1 and not re.fullmatch(r"17\d\d", row["Code"]):
                geo = "uzbekistan"  # breakdown by type (H.*, A.*) is national
            else:
                continue
            for k, v in row.items():
                if not re.fullmatch(r"(19|20)\d\d", k):
                    continue
                note = None
                if sid == 1223 and geo == "namangan" and int(k) <= 2015:
                    note = "2010-2015 values are ~100x smaller than 2016+; probable unit/methodology break in source — not adjusted"
                if sid in (864, 862, 849, 863, 957) and unit and "thousand" in unit.lower():
                    note = (note + "; " if note else "") + "metadata unit says 'thousand' but values look like plain units for regional rows — check"
                out.append({
                    "geo": geo, "geo_code": row["Code"], "breakdown": row.get("Klassifikator_en") if not re.fullmatch(r"17\d\d", row["Code"]) else None,
                    "siat_id": sid, "indicator_code": code, "indicator_name_en": name_en, "indicator_name_uz": name_uz,
                    "year": int(k), "value": v, "unit": unit,
                    "source_name": "Milliy statistika qo‘mitasi — SIAT (siat.stat.uz)",
                    "source_url": SIAT_PAGE.format(id=sid), "download_url": info.get("url"),
                    "fetched_at": info.get("fetched_at"), "note": note,
                })
    return out


# ----------------------------------------------------------------------------- district stats

def build_district_stats(f: Fetcher) -> list[dict]:
    url_for, fetched = {}, {}
    for rel, m in f.manifest.items():
        if rel.startswith("namstat/"):
            url_for[Path(rel).name] = m["url"]
            fetched[Path(rel).name] = m["fetched_at"]
    recs = parse_namstat.parse_all(STATS / "namstat", url_for, fetched)
    recs = parse_namstat.merge_manual(recs, url_for, fetched)
    recs += totals(recs)
    annotate(recs)
    for r in recs:
        r["indicator_in_spec_enum"] = r["indicator"] in INDICATORS
    recs.sort(key=lambda r: (r["year"], r["indicator"], r["category"], r["district_slug"]))
    return recs


SUM_CATS = ("hotel_similar", "specialized", "individual")


def totals(recs: list[dict]) -> list[dict]:
    """category='all' = hotel_similar + specialized + individual, only for 2024-2025 where all three
    district tables exist ('-' counted as 0). Computed, flagged in note."""
    out = []
    idx = {(r["district_slug"], r["year"], r["indicator"], r["category"]): r for r in recs}
    for year in (2024, 2025):
        for ind in ("accommodation_count", "rooms", "beds", "guests_total"):
            for slug in [u["slug"] for u in UNITS]:
                parts = [idx.get((slug, year, ind, c)) for c in SUM_CATS]
                if any(p is None for p in parts):
                    continue
                vals = [p["value"] if p["value"] is not None else 0 for p in parts]
                if any(p["value"] is None and p["raw_value"].strip() not in "-–—" for p in parts):
                    continue
                src = parts[0]
                out.append({**{k: src[k] for k in ("year", "indicator", "unit", "source_name", "source_url", "fetched_at")},
                            "district_slug": slug, "category": "all", "value": sum(vals),
                            "raw_value": None, "page": [p["page"] for p in parts],
                            "table_caption": "computed: sum of hotel_similar + specialized + individual district tables",
                            "source_row_label": src["source_row_label"], "method": "computed",
                            "note": "sum of three category tables; '-' counted as 0"})
            # region = sum of districts (published total rows are internally inconsistent for 2025)
            ds = [r for r in out if r["year"] == year and r["indicator"] == ind and r["category"] == "all"]
            if len(ds) == len(UNITS):
                out.append({**{k: ds[0][k] for k in ("year", "indicator", "unit", "source_name", "source_url", "fetched_at", "page")},
                            "district_slug": "region", "category": "all", "value": sum(r["value"] for r in ds),
                            "raw_value": None, "table_caption": "computed: sum of 14 unit 'all' values",
                            "source_row_label": None, "method": "computed",
                            "note": "sum over units, not the published 'Namangan viloyati' rows"})
    return out


KNOWN_ISSUES = {
    ("region", 2025, "accommodation_count", "hotel_similar"):
        "Published total row says 33, but district rows sum to 36 and the release text and siat.stat.uz (864) say 36.",
    ("region", 2025, "accommodation_count", "specialized"):
        "Published total row says 36, but district rows sum to 38 and the release text and siat.stat.uz (3962) say 38.",
    ("pop", 2024, "guests_total", "hotel_similar"):
        "Source shows '-' guests although 10 objects with 10 rooms are listed.",
    ("chust", 2024, "tour_operators", "tour_firms"):
        "Source shows 1 firm but '-' for its share column.",
    ("kosonsoy", 2024, "tour_firm_served_persons", "tour_firms"):
        "Source shows '-' served persons but 95 vouchers sold.",
    ("region", 2020, "accommodation_count", "hotel_similar_small_business"):
        "Table covers small enterprises and microfirms only (caption); release text says 35 hotel-type objects in 2020, siat.stat.uz 864 says 36.",
}


def annotate(recs):
    for r in recs:
        msg = KNOWN_ISSUES.get((r["district_slug"], r["year"], r["indicator"], r["category"]))
        if msg:
            r["note"] = (r["note"] + "; " if r.get("note") else "") + msg
        if r["category"] == "hotel_similar_small_business" and r["district_slug"] != "region":
            r["note"] = (r["note"] + "; " if r.get("note") else "") + "small enterprises & microfirms only (table caption)"


# ----------------------------------------------------------------------------- coverage report

def coverage(recs: list[dict], years: list[int]) -> list[tuple]:
    slugs = [u["slug"] for u in UNITS]
    rows = []
    for ind in INDICATORS + ["tour_firm_served_persons"]:
        numeric, reported = set(), set()
        for r in recs:
            if r["indicator"] != ind or r["district_slug"] not in slugs or r["year"] not in years:
                continue
            reported.add((r["district_slug"], r["year"]))
            if r["value"] is not None:
                numeric.add((r["district_slug"], r["year"]))
        den = len(slugs) * len(years)
        yrs = sorted({y for _, y in reported})
        rows.append((ind, len(numeric), len(reported), den, yrs))
    return rows


def write_report_block(recs, region, fetch_info, districts_diffs, problems):
    years = list(range(2020, 2026))
    cov = coverage(recs, years)
    lines = ["<!-- AUTO:stats-coverage START (generated by scripts/fetch_stats.py; do not edit by hand) -->",
             f"_Generated: {now_iso()}_", "",
             f"Grid: 14 units × {len(years)} years ({years[0]}–{years[-1]}) = {14 * len(years)} cells per indicator. "
             "'numeric' = a non-null value in any category; 'reported' also counts cells printed as '-' (phenomenon absent).", "",
             "| indicator | numeric | reported (incl. '-') | numeric % | reported % | years with district data |",
             "|---|---:|---:|---:|---:|---|"]
    for ind, n, rep, den, yrs in cov:
        lines.append(f"| {ind} | {n} | {rep} | {100 * n / den:.1f}% | {100 * rep / den:.1f}% | {', '.join(map(str, yrs)) or '—'} |")
    n_region = len({(r['siat_id'], r['year']) for r in region if r['geo'] == 'namangan'})
    lines += ["", f"district_stats.json records: {len(recs)} "
              f"(text-layer {sum(r['method'] == 'pdf_text_layer' for r in recs)}, manual {sum(r['method'] == 'manual_transcription' for r in recs)}, "
              f"computed {sum(r['method'] == 'computed' for r in recs)}).",
              f"region_stats.json records: {len(region)} (Namangan region: {n_region} indicator-years from "
              f"{len({r['siat_id'] for r in region if r['geo'] == 'namangan'})} indicators).",
              f"namstat files: {', '.join(sorted(fetch_info.get('namstat', {})))}",
              f"data.egov.uz probes: {'; '.join(fetch_info.get('egov', [])) or 'not run (offline)'}",
              f"UNITS vs SOATO differences: {'; '.join(districts_diffs) or 'none'}",
              f"Fetch problems: {'; '.join(problems) or 'none'}",
              "<!-- AUTO:stats-coverage END -->"]
    block = "\n".join(lines)
    text = REPORT.read_text(encoding="utf-8") if REPORT.exists() else "# Data report — official statistics\n"
    if "<!-- AUTO:stats-coverage START" in text:
        text = re.sub(r"<!-- AUTO:stats-coverage START.*?<!-- AUTO:stats-coverage END -->", lambda _: block, text, flags=re.S)
    else:
        text = text.rstrip() + "\n\n## Coverage (auto-generated)\n\n" + block + "\n"
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(text, encoding="utf-8")


# ----------------------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="re-download all files")
    ap.add_argument("--offline", action="store_true", help="no network; parse existing raw files")
    ap.add_argument("--no-report", action="store_true", help="do not touch docs/DATA_REPORT_stats.md")
    args = ap.parse_args(argv)

    f = Fetcher(args.refresh, args.offline)
    info = fetch_all(f)
    f.save_manifest()

    districts, diffs = build_districts(f)
    write_json(CLEAN / "districts.json", districts)
    recs = build_district_stats(f)
    write_json(CLEAN / "district_stats.json", recs)
    region = build_region_stats(f)
    write_json(CLEAN / "region_stats.json", region)
    write_json(STATS / "fetch_log.json", {"run_at": now_iso(), **info, "problems": f.problems, "units_diff": diffs})
    if not args.no_report:
        write_report_block(recs, region, info, diffs, f.problems)
    print(f"districts={len(districts)} district_stats={len(recs)} region_stats={len(region)} "
          f"problems={len(f.problems)} units_diff={diffs or 'none'}")


if __name__ == "__main__":
    main()
