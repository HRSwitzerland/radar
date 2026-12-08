"""Einmaliger Test: Welche Urteilsquellen sind von GitHub aus erreichbar?"""
import json, urllib.request, ssl
UA = {"User-Agent": "Mozilla/5.0 (compatible; HR-Radar-Urteilsfeed; +https://hr-radar.ch)"}
def get(url, data=None, ctype=None):
    h = dict(UA)
    if ctype: h["Content-Type"] = ctype
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            b = r.read()
            print(f"== {url}\n   status {r.status}, {len(b)} bytes, type {r.headers.get('content-type')}")
            print("   " + b[:1500].decode("utf-8", "replace").replace("\n", "\n   "))
            return b
    except Exception as e:
        print(f"== {url}\n   FEHLER {e}")
for u in [
    "https://entscheidsuche.ch/docs/CH_BGer/",
    "https://entscheidsuche.ch/docs/Jobs/CH_BGer/",
    "https://entscheidsuche.ch/docs/Index/CH_BGer/",
    "https://www.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&mode=news",
    "https://www.bger.ch/robots.txt",
    "https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&type=show_document&highlight_docid=aza%3A%2F%2F01-12-2026-4A_418-2026",
    "https://caselaw.info/bger/news/",
    "https://bger-update.ch/",
]:
    get(u)
q = {"size": 5, "sort": [{"date": {"order": "desc"}}], "query": {"bool": {"filter": [{"term": {"hierarchy": "CH_BGer"}}]}}}
get("https://entscheidsuche.ch/_search.php", json.dumps(q).encode(), "application/json")
