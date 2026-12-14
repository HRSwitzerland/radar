"""Holt neue Bundesgerichtsurteile im Volltext von entscheidsuche.ch (offene Daten)
und legt die für HR und Legal relevanten in data/urteile/ ab.

Läuft als GitHub Action (.github/workflows/urteile.yml). Die Redaktionsläufe lesen
data/urteile/index.json und die Volltexte, weil bger.ch automatische Abrufe blockiert.
"""
import json, os, re, sys, urllib.request
from datetime import date, timedelta

API = "https://entscheidsuche.ch/_search.php"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "urteile")
TAGE_HOLEN = 45      # Entscheiddaten der letzten 45 Tage abfragen (entscheidsuche.ch übernimmt Urteile teils mit Wochen Verzögerung)
TAGE_BEHALTEN = 60   # ältere Dateien wieder entfernen
UA = {"User-Agent": "HR-Radar-Urteilsfeed (+https://hr-radar.ch)", "Content-Type": "application/json"}

# Abteilung -> Stichwörter (leer = alle Entscheide dieser Abteilung behalten)
ARBEIT = r"Arbeitsvertrag|Arbeitsverhältnis|Arbeitgeber|Arbeitnehmer|Kündigung|Lohn|Personalrecht|Anstellung|Arbeitsgesetz|Mindestlohn|Gesamtarbeitsvertrag|Arbeitszeit|Gleichstellung|Diskriminierung"
LEGAL = r"Aktiengesellschaft|Gesellschaft mit beschränkter Haftung|Verantwortlichkeit|Verwaltungsrat|Organisationsmangel|Handelsregister|Kartell|Wettbewerb|Lauterkeit|UWG|Datenschutz|Marke|Patent|Urheberrecht|Geldwäscherei|Fusion"
REGELN = {
    "4A": ARBEIT + "|" + LEGAL,
    "4D": ARBEIT,
    "8C": ARBEIT + r"|Unfallversicherung|Arbeitslosenversicherung|Kurzarbeit|Insolvenzentschädigung",
    "9C": r"berufliche Vorsorge|BVG|Pensionskasse|Vorsorgeeinrichtung|Freizügigkeit|AHV-Beitr|Beitragspflicht|Familienzulage|Erwerbsersatz|Mutterschaft|Vaterschaft|Mehrwertsteuer",
    "2C": ARBEIT + r"|Mehrwertsteuer|Kartell|Wettbewerbskommission|Datenschutz|Arbeitsbewilligung|Grenzgänger",
    "1C": ARBEIT + r"|Datenschutz|Öffentlichkeitsprinzip",
    "8D": ARBEIT,
}

def suche(von):
    treffer, start = [], 0
    while True:
        q = {"size": 100, "from": start, "sort": [{"date": {"order": "desc"}}],
             "query": {"bool": {"filter": [{"term": {"hierarchy": "CH_BGer"}},
                                            {"range": {"date": {"gte": von}}}]}}}
        req = urllib.request.Request(API, data=json.dumps(q).encode(), headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            hits = json.load(r)["hits"]["hits"]
        treffer += hits
        if len(hits) < 100 or start > 2000:
            return treffer
        start += 100

def text_bereinigen(t):
    t = re.sub(r"[ \t ]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()

def gegenstand(t):
    m = re.search(r"\nGegenstand\s*\n(.+?)(?:\n\s*\n|Beschwerde gegen|Recours contre|Ricorso contro)", t, re.S)
    if not m:
        m = re.search(r"\n(?:Objet|Oggetto)\s*\n(.+?)(?:\n\s*\n|Recours contre|Ricorso contro)", t, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip(" ,")[:200] if m else ""

def ergebnis(t):
    m = re.search(r"Demnach erkennt das Bundesgericht:\s*(.{0,400})", t, re.S) or \
        re.search(r"Par ces motifs, le Tribunal fédéral (?:prononce|décide)\s*:\s*(.{0,400})", t, re.S) or \
        re.search(r"Per questi motivi, il Tribunale federale (?:pronuncia|decide)\s*:\s*(.{0,400})", t, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip()[:300] if m else ""

def main():
    os.makedirs(OUT, exist_ok=True)
    idx_pfad = os.path.join(OUT, "index.json")
    alt = {}
    if os.path.exists(idx_pfad):
        for e in json.load(open(idx_pfad, encoding="utf-8")).get("urteile", []):
            alt[e["ref"]] = e
    heute = date.today()
    hits = suche((heute - timedelta(days=TAGE_HOLEN)).isoformat())
    print(f"{len(hits)} BGer-Entscheide seit {heute - timedelta(days=TAGE_HOLEN)} bei entscheidsuche.ch")
    neu = 0
    for h in hits:
        s = h["_source"]
        ref = (s.get("reference") or [""])[0]
        m = re.match(r"(\d[A-Z])_\d+/\d{4}$", ref)
        if not m or m.group(1) not in REGELN:
            continue
        inhalt = text_bereinigen((s.get("attachment") or {}).get("content", ""))
        geg = gegenstand(inhalt)
        if not inhalt or not re.search(REGELN[m.group(1)], geg + "\n" + inhalt[:4000]):
            continue
        if re.match(r"(Miet|Pacht|Bail|Locazione|Affitto)", geg) and not re.search(r"Arbeit|travail|lavoro", geg):
            continue
        datei = ref.replace("/", "-") + ".txt"
        if ref not in alt:
            neu += 1
        alt[ref] = {
            "ref": ref, "date": s.get("date", ""), "abteilung": m.group(1),
            "sprache": s.get("language", ""),
            "titel": (s.get("title") or {}).get("de", ""),
            "gegenstand": geg, "ergebnis": ergebnis(inhalt),
            "volltext": "data/urteile/" + datei,
            "quelle": (s.get("attachment") or {}).get("content_url", ""),
            "bger_url": "https://www.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&type=show_document&highlight_docid=aza%3A%2F%2F"
                        + s.get("date", "")[8:10] + "-" + s.get("date", "")[5:7] + "-" + s.get("date", "")[:4] + "-" + ref.replace("/", "-"),
            "erfasst": alt.get(ref, {}).get("erfasst", heute.isoformat()),
        }
        with open(os.path.join(OUT, datei), "w", encoding="utf-8") as f:
            f.write(inhalt + "\n")
    grenze = (heute - timedelta(days=TAGE_BEHALTEN)).isoformat()
    behalten = {r: e for r, e in alt.items() if e["date"] >= grenze}
    for r, e in alt.items():
        if r not in behalten:
            p = os.path.join(OUT, os.path.basename(e["volltext"]))
            if os.path.exists(p):
                os.remove(p)
    liste = sorted(behalten.values(), key=lambda e: (e["erfasst"], e["date"]), reverse=True)
    json.dump({"stand": heute.isoformat(), "quelle": "entscheidsuche.ch (offene Daten, Volltexte des Bundesgerichts)",
               "hinweis": "Automatisch erzeugt von scripts/urteile_feed.py. 'erfasst' = Tag, an dem das Urteil hier erstmals auftauchte.",
               "urteile": liste}, open(idx_pfad, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{neu} neue relevante Urteile, {len(liste)} im Index")
    for e in liste[:40]:
        print(f"  {e['erfasst']}  {e['date']}  {e['ref']:<14} {e['gegenstand'][:90]}")

if __name__ == "__main__":
    sys.exit(main())
