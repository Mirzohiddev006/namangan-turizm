# Namangan turizmi

Namangan viloyati turizmi bo'yicha ma'lumot platformasi: tumanlar kesimida joylashtirish vositalari, xonalar fondi, turistik joylar. Har bir raqam manbasi bilan ko'rsatiladi.

**Stek:** React 19 · TypeScript · Vite · Tailwind v4 · shadcn/ui · HeroUI · React Bits · React Router 7 · Zustand · ECharts · Leaflet + OpenStreetMap · React Three Fiber (3D) · SheetJS + jsPDF (eksport). Backend yo'q: ma'lumot `frontend/src/data/site-data.json` ichida (Python skriptlari yig'adi).

## Vercel
Repozitoriya Vercel'ga ulangan bo'lsa, har bir push avtomatik deploy bo'ladi. `vercel.json` o'rnatish (`cd frontend && npm ci`), build (`npm run build`) va chiqish papkasini (`frontend/dist`) o'zi belgilaydi. Qo'shimcha sozlama va kalit kerak emas.

## Lokal ishga tushirish
```bash
cd frontend
npm ci
npm run dev        # http://localhost:5173
npm run build && npm run preview
npm test           # Vitest
CHROMIUM_PATH=... npm run e2e   # Playwright (ixtiyoriy)
```

## Ma'lumotni yangilash (Python)
```bash
pip install httpx pandas shapely rapidfuzz pdfplumber pillow
python scripts/fetch_stats.py        # namstat.uz, siat.stat.uz
python scripts/fetch_boundaries.py   # OSM chegaralari
python scripts/fetch_wiki.py         # Vikipediya obidalari
python scripts/fetch_osm_pois.py     # mehmonxonalar (OSM; oddiy internetli kompyuterda)
python scripts/dedupe.py
python scripts/build_data.py         # frontend/src/data/site-data.json ni qayta yig'adi
```
Qoida: topilmagan qiymat — `null` ("Ma'lumot yo'q"); hech narsa o'ylab topilmaydi. Hisobot: `docs/DATA_REPORT.md`.

## Atribusiya
Chegaralar © OpenStreetMap contributors (ODbL). Obidalar — Vikipediya (CC BY-SA). Rasmlar — Wikimedia Commons; mualliflar `docs/IMAGE_CREDITS.md` va saytning "Manbalar" sahifasida.
