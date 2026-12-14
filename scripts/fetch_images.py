"""Fetch freely-licensed Namangan photos from Wikimedia Commons into frontend/public/img.

Idempotent / resumable: existing JPEGs are skipped; metadata comes from Commons
imageinfo extmetadata (author, licence, licence URL, source page). Files deleted
from frontend/public/img after visual review are dropped from images.json on the
next run (run with --no-download to only rebuild the JSON/credits).

Usage: python3 -I scripts/fetch_images.py [--no-download]
"""
from __future__ import annotations
import io, json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image
from common import ROOT, now_iso
from commons_lib import get, info, license_ok

IMG = ROOT / "frontend" / "public" / "img"
OUT_JSON = ROOT / "frontend" / "src" / "data" / "images.json"
CREDITS = ROOT / "docs" / "IMAGE_CREDITS.md"
CACHE = Path(tempfile.gettempdir()) / "namangan_img_cache"
MAX_BYTES = 350_000

# (commons file title, slug, tags, district_slug|None, caption_uz|None)
# district_slug only where the file title or its Commons categories say so.
SEL = json.loads((Path(__file__).with_name("images_selection.json")).read_text(encoding="utf-8"))
HERO_W, STD_W = 1600, 960


def thumb_url(url: str, w: int) -> str:
    base, name = url.rsplit("/", 1)
    pre, rest = base.split("/commons/", 1)
    return f"{pre}/commons/thumb/{rest}/{name}/{w}px-{name}"


def encode(im: Image.Image) -> bytes:
    im = im.convert("RGB")
    for q in (82, 78, 74, 70, 65, 60):
        b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
        if b.tell() <= MAX_BYTES: break
    return b.getvalue()


def main() -> None:
    download = "--no-download" not in sys.argv
    IMG.mkdir(parents=True, exist_ok=True); CACHE.mkdir(exist_ok=True)
    meta = info(["File:" + s["file"] for s in SEL])
    rows = []
    for s in SEL:
        m = meta.get("File:" + s["file"])
        if not m: print("missing", s["file"]); continue
        if not license_ok(m["license"]) or m["nonfree"]:
            print("licence rejected", s["file"], m["license"]); continue
        path = IMG / f"{s['slug']}.jpg"
        if not path.exists():
            if not download or s.get("dropped"): continue
            w = HERO_W if s.get("hero_try") else STD_W
            fw = 1920 if w == HERO_W else 960   # Commons only serves standard thumb sizes
            c = CACHE / f"{s['slug']}_{fw}"
            if not c.exists():
                c.write_bytes(get(m["url"] if m["width"] <= fw else thumb_url(m["url"], fw)).content)
            im0 = Image.open(c); im0.thumbnail((w, w * 4)); path.write_bytes(encode(im0))
            print("saved", path.name, path.stat().st_size)
        if not path.exists(): continue
        im = Image.open(path)
        if not s.get("hero") and im.width > STD_W:   # non-hero images are kept at 960px
            im.thumbnail((STD_W, STD_W * 4)); path.write_bytes(encode(im)); im = Image.open(path)
        elif s.get("hero") and im.width > HERO_W:
            im.thumbnail((HERO_W, HERO_W)); path.write_bytes(encode(im)); im = Image.open(path)
        rows.append(dict(
            slug=s["slug"], file=f"/img/{s['slug']}.jpg", title=m["title"][5:].rsplit(".", 1)[0],
            caption_uz=s.get("caption_uz"), tags=s["tags"], district_slug=s.get("district"),
            hero=bool(s.get("hero")), width=im.width, height=im.height, bytes=path.stat().st_size,
            author=m["author"], license=m["license"], license_url=m["license_url"] or None,
            source_url=m["page"], fetched_at=now_iso()))
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Image credits", "", "All photos are from Wikimedia Commons under the licences shown. "
             "Author and licence data are taken from Commons imageinfo metadata.", "",
             "| Thumbnail | File | Author | License | Source |", "|---|---|---|---|---|"]
    for r in rows:
        lic = f"[{r['license']}]({r['license_url']})" if r["license_url"] else r["license"]
        au = r["author"].replace("|", "/")
        lines.append(f"| ![]({'../frontend/public' + r['file']}) | `{r['file']}` | {au} | {lic} | [Commons]({r['source_url']}) |")
    CREDITS.parent.mkdir(exist_ok=True)
    CREDITS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(rows), "images,", sum(r["bytes"] for r in rows), "bytes")


if __name__ == "__main__":
    main()
