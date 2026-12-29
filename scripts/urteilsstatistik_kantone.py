"""Holt veröffentlichte arbeitsrechtliche Urteile kantonaler Gerichte ab 1996 von entscheidsuche.ch
für die Urteils-Statistik (zweiter Teil neben dem Bundesgericht).

Läuft in .github/workflows/urteilsstatistik.yml nach dem Bundesgerichtsteil.
Ergebnis: data/urteilsstatistik/kantone_roh.jsonl.gz, kantone_texte.jsonl.gz und kantone_info.json
(inkl. Übersicht, welche Gerichte wie viele Treffer haben).
"""
import gzip, json, os, re, sys, time, urllib.request
from datetime import date

API = "https://entscheidsuche.ch/_search.php"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "urteilsstatistik")
UA = {"User-Agent": "HR-Radar-Urteilsstatistik (+https://hr-radar.ch)", "Content-Type": "application/json"}
START = "1996-01-01"
SUCHE = ('"Arbeitsvertrag" OR "Arbeitsverhältnis" OR "missbräuchliche Kündigung" OR "fristlose Kündigung" OR '
         '"contrat de travail" OR "licenciement abusif" OR "licenciement immédiat" OR '
         '"contratto di lavoro" OR "licenziamento abusivo" OR "licenziamento immediato"')
# Nur kantonale Zivil-Rechtsmittelinstanzen (Arbeitsrecht nach OR); Verwaltungs- und Sozialversicherungsgerichte
# sind bewusst weggelassen (öffentliches Personalrecht folgt anderen Regeln).
ZIVIL = ["GE_CJ", "VD_TC", "ZH_OG", "ZH_HG", "BS_APG", "BE_OG", "TI_TRAC", "FR_TC", "BL_KG", "AG_OG", "SO_OG",
         "GR_KG", "NE_TC", "SZ_KG", "ZG_OG", "AR_OG", "SG_KG", "LU_KG", "TG_OG", "SH_OG", "NW_OG", "UR_OG",
         "GL_OG", "JU_TC", "VS_BZG", "VS_TC", "OW_OG", "AI_KG", "SG_HG", "BE_HG", "AG_HG"]
KERN = re.compile(r"Arbeitsvertrag|Arbeitsverh[äa]ltnis|Arbeitgeber|Arbeitnehmer|contrat de travail|employeur|travailleur|"
                  r"contratto di lavoro|datore di lavoro|lavoratore", re.I)


def post(q, versuche=4):
    for i in range(versuche):
        try:
            req = urllib.request.Request(API, data=json.dumps(q).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as ex:
            print("  Fehler:", ex, file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise SystemExit("entscheidsuche.ch nicht erreichbar")


def basis(von=START, bis=None):
    rng = {"gte": von}
    if bis:
        rng["lt"] = bis
    return {"bool": {"must": [{"query_string": {"query": SUCHE}}],
                     "filter": [{"range": {"date": rng}}] + ([] if os.environ.get("NUR_UEBERSICHT") else [{"terms": {"hierarchy": ZIVIL}}]),
                     "must_not": [{"prefix": {"hierarchy": "CH_"}}]}}


def text_bereinigen(t):
    t = re.sub(r"[ \t\u00a0]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


SATZ = re.compile(r"[^.;\n]{0,300}(?:Monatsl[öo]hn|Monatsgeh|mois de salaire|salaires? mensuels?|mensilit|salari mensili|336a|337c|Entschädigung|indemnité|indennità)[^.;\n]{0,250}", re.I)


def kuerzen(t):
    """Kopf (Parteien, Gegenstand, Vorinstanz), alle Sätze zu Entschädigungen und Schluss (Dispositiv)."""
    if len(t) <= 10000:
        return t
    mitte = " … ".join(m.group(0).strip() for m in SATZ.finditer(t[4000:-3500]))[:3000]
    return t[:4000] + "\n[…]\n" + mitte + "\n[…]\n" + t[-3500:]


def arbeitsrechtlich(t):
    """Grobfilter auf den Kopf des Urteils: privates Arbeitsrecht, keine Sozialversicherung/Verwaltung/Miete."""
    sys.path.insert(0, os.path.dirname(__file__))
    from urteilsstatistik_kantone_auswerten import ist_arbeitsrecht
    return ist_arbeitsrecht(t)


def volltexte(rows):
    """Für die arbeitsrechtlichen Urteile den ganzen Text holen (Begründung mit Entschädigung steht oft in der Mitte)."""
    keep = [r for r in rows if arbeitsrechtlich(r["text"])]
    print(f"Arbeitsrechtlich: {len(keep)} von {len(rows)}; hole Volltexte", flush=True)
    by = {r["id"]: r for r in keep}
    ids = list(by)
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        hits = post({"size": 40, "query": {"ids": {"values": chunk}}})["hits"]["hits"]
        for h in hits:
            src = h.get("_source") or {}
            att = src.get("attachment") or {}
            t = text_bereinigen(att.get("content", ""))
            meta = {k: v for k, v in src.items() if k not in ("attachment", "abstract", "title") and isinstance(v, (str, int, list)) and len(str(v)) < 400}
            meta.update({"att_" + k: v for k, v in att.items() if k != "content" and isinstance(v, (str, int)) and len(str(v)) < 400})
            by[h["_id"]]["meta"] = meta
            if t:
                by[h["_id"]]["laenge"] = len(t)
                by[h["_id"]]["text"] = t if len(t) <= 90000 else t[:30000] + "\n[…]\n" + t[-60000:]
        if i % 400 == 0:
            print(f"  Volltexte {i}/{len(ids)}", flush=True)
    return keep


def main():
    os.makedirs(OUT, exist_ok=True)
    info = {"stand": date.today().isoformat(), "ab": START}
    # 1) Übersicht nach Gericht (Aggregation; fällt das Proxy-Skript darauf nicht ein, zählen wir selbst)
    try:
        agg = post({"size": 0, "query": basis(), "aggs": {"h": {"terms": {"field": "hierarchy", "size": 400}}}})
        info["total_hits"] = agg.get("hits", {}).get("total")
        info["gerichte"] = {b["key"]: b["doc_count"] for b in agg.get("aggregations", {}).get("h", {}).get("buckets", [])}
    except SystemExit:
        info["gerichte"] = {}
    print("Treffer gesamt:", info.get("total_hits"), "Gerichte:", len(info.get("gerichte", {})), flush=True)
    if os.environ.get("VOLL_AUS_BESTAND"):
        rows = [json.loads(l) for l in gzip.open(os.path.join(OUT, "kantone_texte.jsonl.gz"), "rt", encoding="utf-8")]
        rows = volltexte(rows)
        with gzip.open(os.path.join(OUT, "kantone_texte.jsonl.gz"), "wt", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        info = json.load(open(os.path.join(OUT, "kantone_info.json"), encoding="utf-8"))
        info["urteile_arbeitsrecht"] = len(rows)
        json.dump(info, open(os.path.join(OUT, "kantone_info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Fertig:", len(rows))
        return
    if os.environ.get("NUR_UEBERSICHT"):
        json.dump(info, open(os.path.join(OUT, "kantone_info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return
    # 2) Volltexte holen, Jahr für Jahr in Halbmonaten (Seitenlimit der Suche)
    rows = []
    gesehen = set()
    j0 = int(START[:4])
    for j in range(j0, date.today().year + 1):
        for m in range(1, 13):
            for von_t, bis_t in ((1, 16), (16, 0)):
                von = date(j, m, von_t)
                bis = date(j, m, 16) if bis_t else date(j + (m == 12), m % 12 + 1, 1)
                if von > date.today():
                    break
                start = 0
                while True:
                    q = {"size": 100, "from": start, "query": basis(von.isoformat(), bis.isoformat()),
                         "_source": ["reference", "date", "language", "hierarchy", "attachment.content", "title", "canton"]}
                    hits = post(q)["hits"]["hits"]
                    for h in hits:
                        s = h.get("_source") or {}
                        if h["_id"] in gesehen:
                            continue
                        gesehen.add(h["_id"])
                        t = text_bereinigen((s.get("attachment") or {}).get("content", ""))
                        if not t or not KERN.search(t[:6000]):
                            continue
                        ref = s.get("reference") or [""]
                        ref = ref[0] if isinstance(ref, list) else ref
                        hier = s.get("hierarchy") or ""
                        hier = hier if isinstance(hier, str) else "/".join(hier) if isinstance(hier, list) else str(hier)
                        title = s.get("title") or ""
                        title = title.get("de") or next(iter(title.values()), "") if isinstance(title, dict) else (title[0] if isinstance(title, list) and title else str(title))
                        rows.append({"id": h["_id"], "ref": ref, "date": s.get("date", ""), "lang": s.get("language", ""),
                                     "hierarchy": hier, "canton": s.get("canton", ""), "title": title[:300],
                                     "laenge": len(t), "text": kuerzen(t)})
                    if len(hits) < 100 or start >= 9800:
                        break
                    start += 100
        print(f"{j}: bisher {len(rows)} Urteile", flush=True)
    rows = volltexte(rows)
    rows.sort(key=lambda r: (r["date"], r["id"]))
    with gzip.open(os.path.join(OUT, "kantone_texte.jsonl.gz"), "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    info["urteile"] = len(rows)
    zaehl = {}
    for r in rows:
        zaehl[r["hierarchy"]] = zaehl.get(r["hierarchy"], 0) + 1
    info["gespeichert_nach_gericht"] = dict(sorted(zaehl.items(), key=lambda x: -x[1]))
    json.dump(info, open(os.path.join(OUT, "kantone_info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Fertig:", len(rows))


if __name__ == "__main__":
    main()
