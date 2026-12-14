"""Wikimedia Commons helpers: polite, rate-limit aware requests."""
from __future__ import annotations
import re, time, html
import httpx
from common import USER_AGENT

API = "https://commons.wikimedia.org/w/api.php"
_client = httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60, follow_redirects=True)
_last = 0.0

def get(url, params=None, tries=25):
    global _last
    for i in range(tries):
        wait = 1.0 - (time.time() - _last)
        if wait > 0: time.sleep(wait)
        try:
            r = _client.get(url, params=params)
        except httpx.HTTPError:
            time.sleep(5 * (i + 1)); continue
        _last = time.time()
        if r.status_code == 200: return r
        if r.status_code in (429, 503):
            ra = r.headers.get("Retry-After")
            time.sleep(min(int(ra) + 5 if ra and ra.isdigit() else 10 * 2 ** i, 900)); continue
        r.raise_for_status()
    raise RuntimeError("gave up: " + url)

def api(**p):
    p.setdefault("format", "json")
    return get(API, p).json()

def strip(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()

def cat_files(cat, depth=0):
    out = []
    for typ in ("file", "subcat"):
        cont = {}
        while True:
            d = api(action="query", list="categorymembers", cmtitle=cat, cmtype=typ, cmlimit=500, **cont)
            for m in d["query"]["categorymembers"]:
                if typ == "file": out.append(m["title"])
                elif depth > 0: out += cat_files(m["title"], depth - 1)
            if "continue" in d: cont = d["continue"]
            else: break
    return out

def info(titles):
    res = {}
    for i in range(0, len(titles), 40):
        d = api(action="query", titles="|".join(titles[i:i+40]), prop="imageinfo|categories", cllimit="max",
                iiprop="url|size|mime|extmetadata", iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl|ImageDescription|ObjectName|Credit|NonFree|Restrictions")
        for p in d["query"]["pages"].values():
            ii = (p.get("imageinfo") or [None])[0]
            if not ii: continue
            m = ii.get("extmetadata", {})
            g = lambda k: strip(m.get(k, {}).get("value", ""))
            res[p["title"]] = dict(title=p["title"], width=ii["width"], height=ii["height"], mime=ii["mime"], url=ii["url"].split("?")[0],
                page=ii["descriptionurl"].split("?")[0], author=g("Artist"), license=g("LicenseShortName"), license_url=g("LicenseUrl"),
                desc=g("ImageDescription"), nonfree=g("NonFree"), cats=[c["title"] for c in p.get("categories", [])])
    return res

OK = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [234]\.0|CC BY(-SA)? [234]\.0 .*)", re.I)
def license_ok(l):
    l = l.strip()
    if re.search(r"NC|ND|GFDL|fair", l, re.I): return False
    return bool(re.match(r"^(CC0.*|Public domain.*|PD.*|CC BY(-SA)? (2\.0|2\.5|3\.0|4\.0).*)$", l, re.I))
