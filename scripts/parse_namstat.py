"""Parse namstat.uz tourism press-release PDFs into district-level records.

Text-layer tables (2020, 2024, 2025 releases) are parsed with pdfplumber
word positions: each text line of the district list is split into a label and
numeric cells; digit groups separated by a narrow gap (< 4.5pt, the thousands
separator) are merged so "74 855" stays one number. Every row must yield the
expected number of cells, otherwise parsing fails loudly (no guessing).

Chart-only pages (2021-2023 releases) cannot be parsed; values visible on
them were transcribed by hand into data/manual/namstat_transcription.json
(with page numbers) and are merged by merge_manual().

Run directly only on trusted paths:  python -I scripts/parse_namstat.py <pdf>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, norm  # noqa: E402

import pdfplumber  # noqa: E402

SOURCE_NAME = "Namangan viloyati statistika boshqarmasi (namstat.uz) — press-reliz"
MANUAL = ROOT / "data" / "manual" / "namstat_transcription.json"

# Row label (normalised) -> slug. "namangan" alone is Namangan tumani: in these
# tables it appears under "Tumanlar:" after "Namangan sh".
LABELS = {
    "namangan viloyati": "region",
    "viloyat boyicha": "region",
    "namangan sh": "namangan-shahri",
    "namangan shahri": "namangan-shahri",
    "davlatabod t": "davlatobod",
    "davlatobod": "davlatobod",
    "yangi namangan t": "yangi-namangan",
    "yangi namangan": "yangi-namangan",
    "mingbuloq": "mingbuloq",
    "kosonsoy": "kosonsoy",
    "namangan": "namangan-tumani",
    "norin": "norin",
    "pop": "pop",
    "toraqorgon": "toraqorgon",
    "uychi": "uychi",
    "uchqorgon": "uchqorgon",
    "chortoq": "chortoq",
    "choptoq": "chortoq",  # typo in 2021/2022 charts
    "chust": "chust",
    "yangiqorgon": "yangiqorgon",
}

# Table specs: (pdf file, page, year, caption, category, [(indicator, unit) per numeric column])
ACC = [("accommodation_count", "units"), ("guests_total", "persons"), ("rooms", "units"), ("beds", "units")]
FIRMS = [("tour_operators", "units"), (None, None), ("tour_firm_served_persons", "persons"), (None, None),
         ("vouchers_sold", "units"), (None, None)]  # None = share-% columns, skipped
TABLES = [
    ("Turizim2025.pdf", 1, 2025, "Turistik firma va tashkilotlar faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2025-yil uchun)", "tour_firms", FIRMS),
    ("Turizim2025.pdf", 3, 2025, "Mehmonxona va shunga oʻxshash joylashtirish vositalari faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2025-yil uchun)", "hotel_similar", ACC),
    ("Turizim2025.pdf", 4, 2025, "Ixtisoslashtirilgan joylashtirish vositalari faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2025-yil uchun)", "specialized", ACC),
    ("Turizim2025.pdf", 5, 2025, "Individual va boshqa joylashtirish vositalari faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2025-yil uchun)", "individual", ACC),
    ("Turizm2024_avgust.pdf", 1, 2024, "Turistik firma va tashkilotlar faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2024-yil uchun)", "tour_firms", FIRMS),
    ("Turizm2024_avgust.pdf", 2, 2024, "Mehmonxona va shunga oʻxshash joylashtirish vositalari faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2024-yil uchun)", "hotel_similar", ACC),
    ("Turizm2024_avgust.pdf", 3, 2024, "Ixtisoslashtirilgan joylashtirish vositalari faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2024-yil uchun)", "specialized", ACC),
    ("Turizm2024_avgust.pdf", 4, 2024, "Individual va boshqa joylashtirish vositalari faoliyati koʻrsatkichlarini hududlar kesimida taqsimlanishi (2024-yil uchun)", "individual", ACC),
    ("Turizim2020_uzb.pdf", 3, 2020, "2020- yilda hududlar boʻyicha kichik korxona va mikrofirmalarning mehmonxona va shunga oʻxshash joylashtirish vositalari faoliyati", "hotel_similar_small_business",
     [("accommodation_count", "units"), ("accommodation_objects", "units"), ("rooms", "units"), ("beds", "units"), ("guests_total", "persons"), ("overnights", "units")]),
    ("Turizim2020_uzb.pdf", 5, 2020, "2020- yilda ixtisoslashtirilgan joylashtirish vositalari faoliyati", "specialized",
     [("accommodation_count", "units"), ("rooms", "units"), ("beds", "units"), ("guests_total", "persons"), ("overnights", "units")]),
    ("Turizim2020_uzb.pdf", 6, 2020, "2020- yilda turistik firma va tashkilotlarning faoliyati", "tour_firms",
     [("tour_operators", "units"), ("tour_firm_served_persons", "persons"), (None, None), (None, None), (None, None)]),
]

# Tables whose district list ends before Yangiqo'rg'on (only listed rows exist).
STOP = {("Turizim2020_uzb.pdf", 6): "mingbuloq"}


def label_slug(text: str) -> str | None:
    t = norm(text).replace("‘", "").replace("ʻ", "")
    t = re.sub(r"\s+", " ", t).strip()
    return LABELS.get(t)


def to_number(raw: str):
    """'74 855' -> 74855; '100,0' -> 100.0; '-' -> None. Anything else -> raises."""
    s = raw.replace(" ", " ").strip()
    if s in {"-", "–", "—", ""}:
        return None
    s = s.replace(" ", "")
    if re.fullmatch(r"\d+", s):
        return int(s)
    if re.fullmatch(r"\d+[.,]\d+", s):
        return float(s.replace(",", "."))
    raise ValueError(f"unparseable cell {raw!r}")


def parse_page(pdf_path: Path, page_no: int, n_cols: int, stop_after: str = "yangiqorgon") -> list[tuple[str, str, list[str]]]:
    """Return [(label, slug, [raw cell strings])] for the district list on a page."""
    with pdfplumber.open(pdf_path) as pdf:
        pg = pdf.pages[page_no - 1]
        words = pg.extract_words(x_tolerance=1)
    # Group words into lines (tolerance 3pt).
    lines: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1][0]["top"] - w["top"]) <= 3:
            lines[-1].append(w)
        else:
            lines.append([w])
    # Find label x-limit: words left of first numeric column belong to the label.
    out = []
    started = False
    pending = None  # label printed on its own line (2020 p.3 Yangiqo'rg'on)
    for ln in lines:
        ln.sort(key=lambda w: w["x0"])
        label_words, nums = [], []
        for w in ln:
            is_num = re.fullmatch(r"[\d.,]+|[-–—]", w["text"]) is not None
            if is_num and (label_words or pending):
                nums.append(w)
            elif not nums:
                label_words.append(w)
        label = " ".join(w["text"] for w in label_words)
        slug = label_slug(label) if label_words else None
        if slug == "region":
            started = True
        if not started:
            continue
        if slug is not None and not nums:
            pending = (label, slug)
            continue
        if slug is None and nums and pending and not label_words:
            label, slug = pending
        pending = None
        if slug is None or not nums:
            continue
        # Merge digit groups separated by a narrow gap (thousands separator).
        cells: list[list[dict]] = []
        for w in nums:
            if (cells and re.fullmatch(r"\d{3}", w["text"]) and re.fullmatch(r"[\d ]+", " ".join(x["text"] for x in cells[-1]))
                    and w["x0"] - cells[-1][-1]["x1"] < 4.5):
                cells[-1].append(w)
            else:
                cells.append([w])
        raw = [" ".join(x["text"] for x in c) for c in cells]
        if len(raw) != n_cols:
            raise ValueError(f"{pdf_path.name} p{page_no} row {label!r}: {len(raw)} cells, expected {n_cols}: {raw}")
        out.append((label, slug, raw))
        if slug == stop_after:
            break
    return out


def parse_all(raw_dir: Path, url_for: dict[str, str], fetched_at: dict[str, str]) -> list[dict]:
    recs = []
    for fname, page, year, caption, category, cols in TABLES:
        path = raw_dir / fname
        if not path.exists():
            print(f"[parse_namstat] missing {path}, skipped", file=sys.stderr)
            continue
        rows = parse_page(path, page, len(cols), STOP.get((fname, page), "yangiqorgon"))
        for label, slug, raw in rows:
            for (indicator, unit), cell in zip(cols, raw):
                if indicator is None:
                    continue
                value = to_number(cell)
                note = None
                if value is None and cell.strip() in {"-", "–", "—"}:
                    note = "source cell '-' (statistical convention: phenomenon absent); stored as null"
                recs.append({
                    "district_slug": slug, "year": year, "indicator": indicator, "category": category,
                    "value": value, "raw_value": cell, "unit": unit,
                    "source_name": SOURCE_NAME, "source_url": url_for.get(fname),
                    "fetched_at": fetched_at.get(fname), "page": page, "table_caption": caption,
                    "source_row_label": label, "method": "pdf_text_layer", "note": note,
                })
    recs += parse_2020_origin(raw_dir / "Turizim2020_uzb.pdf", url_for, fetched_at)
    return recs


def parse_2020_origin(path: Path, url_for, fetched_at) -> list[dict]:
    """2020 release p.2: hotel guests by origin (region level)."""
    if not path.exists():
        return []
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[1].extract_text() or ""
    cap = "2020 - yilda turish muddati boʻyicha mehmonxona va shunga oʻxshash joylashtirish vositalarida joylashtirilgan shaxslarning taqsimlanishi (kishi)"
    m_uz = re.search(r"O‘zbekistondan (\d+)", text)
    m_cis = re.search(r"MDH\s*\n?\s*(\d+)", text)
    m_far = re.search(r"Uzoq xorijiy\s*\n?\s*(\d+)", text)
    base = {"district_slug": "region", "year": 2020, "category": "hotel_similar", "unit": "persons",
            "source_name": SOURCE_NAME, "source_url": url_for.get(path.name), "fetched_at": fetched_at.get(path.name),
            "page": 2, "table_caption": cap, "method": "pdf_text_layer"}
    out = []
    if m_uz:
        out.append({**base, "indicator": "guests_domestic", "value": int(m_uz.group(1)), "raw_value": m_uz.group(1),
                    "source_row_label": "O‘zbekistondan", "note": "Jami column; table total 'Joylashtirilgan shaxslar, jami' = 32078 (p.3 small-business table shows 32011)"})
    if m_cis and m_far:
        v = int(m_cis.group(1)) + int(m_far.group(1))
        out.append({**base, "indicator": "guests_foreign", "value": v, "raw_value": f"{m_cis.group(1)} + {m_far.group(1)}",
                    "source_row_label": "MDH mamlakatlaridan + Uzoq xorijiy mamlakatlardan",
                    "note": "computed: CIS + far-abroad rows (Jami column)"})
    return out


def merge_manual(recs: list[dict], url_for: dict[str, str], fetched_at: dict[str, str]) -> list[dict]:
    if not MANUAL.exists():
        return recs
    man = json.loads(MANUAL.read_text(encoding="utf-8"))
    key = {(r["district_slug"], r["year"], r["indicator"], r["category"]) for r in recs}
    for doc in man["documents"]:
        for t in doc["tables"]:
            for slug, val in t["values"].items():
                k = (slug, t["year"], t["indicator"], t["category"])
                if k in key:
                    continue  # parsed text layer wins
                recs.append({
                    "district_slug": slug, "year": t["year"], "indicator": t["indicator"], "category": t["category"],
                    "value": val, "raw_value": None if val is None else str(val), "unit": t["unit"],
                    "source_name": SOURCE_NAME, "source_url": url_for.get(doc["file"], doc["url"]),
                    "fetched_at": fetched_at.get(doc["file"], man.get("transcribed_at")),
                    "page": t["page"], "table_caption": t["caption"], "source_row_label": None,
                    "method": "manual_transcription", "confidence": t.get("confidence", "high"), "note": t.get("note"),
                })
    return recs


if __name__ == "__main__":
    p = Path(sys.argv[1])
    for spec in TABLES:
        if spec[0] == p.name:
            for row in parse_page(p, spec[1], len(spec[5]), STOP.get((spec[0], spec[1]), "yangiqorgon")):
                print(spec[1], row)
