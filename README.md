# Namangan turizm atlasi

Bitta faylli sayt: `site/index.html` — barcha ma'lumot va kod ichida, backend va tashqi kutubxona yo'q.

## Vercel'ga chiqarish
1. vercel.com → **Add New → Project** → shu GitHub repozitoriyani tanlang (branch: `claude/determined-maxwell-tncxja`).
2. Framework: **Other**. Build command bo'sh. `vercel.json` chiqish papkasini (`site`) o'zi belgilaydi.
3. **Deploy**. Domen: Project → Settings → Domains.

## Ma'lumotni yangilash
```bash
pip install httpx pandas shapely rapidfuzz pdfplumber
python scripts/fetch_stats.py        # namstat.uz, siat.stat.uz
python scripts/fetch_boundaries.py   # OSM chegaralari
python scripts/fetch_wiki.py         # Vikipediya obidalari
python scripts/fetch_osm_pois.py     # mehmonxonalar (OSM; oddiy internetli kompyuterda)
python scripts/dedupe.py
python scripts/build_site.py         # site/index.html ni qayta yig'adi
```
Hisobot: `docs/DATA_REPORT.md`. Qoida: topilmagan qiymat — `null` ("Ma'lumot yo'q"); hech narsa o'ylab topilmaydi.

## Atribusiya
Chegaralar © OpenStreetMap contributors (ODbL). Obidalar — Vikipediya (CC BY-SA). Rasmlar — Wikimedia Commons (muallif va litsenziya sahifada ko'rsatilgan).
