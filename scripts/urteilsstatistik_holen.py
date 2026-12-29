"""Holt arbeitsrechtliche Bundesgerichtsurteile (private Arbeitsverträge, Abteilungen 4A/4D)
ab 1996 von entscheidsuche.ch (bis 2007: Dossiers 4C/4P nach altem OG) und speichert kompakte Auszüge für die Urteils-Statistik.

Läuft als GitHub Action (.github/workflows/urteilsstatistik.yml, manuell oder monatlich).
Ergebnis: data/urteilsstatistik/roh.jsonl.gz (ein Urteil pro Zeile). Die Auswertung macht
scripts/urteilsstatistik_auswerten.py.
"""
import gzip, json, os, re, sys, time, urllib.request
from datetime import date

API = "https://entscheidsuche.ch/_search.php"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "urteilsstatistik")
UA = {"User-Agent": "HR-Radar-Urteilsstatistik (+https://hr-radar.ch)", "Content-Type": "application/json"}
START_JAHR = 1996
ABT = ("4A", "4D", "4C", "4P")
ARBEIT = re.compile(r"Arbeitsvertrag|Arbeitsverhältnis|Arbeitsrecht|Arbeitgeber|Arbeitnehmer|contrat de travail|droit du travail|"
                    r"contratto di lavoro|diritto del lavoro|Kündigung|licenciement|licenziamento|Lohn|salaire|salario|Konkurrenzverbot|"
                    r"prohibition de concurrence|Arbeitszeugnis|certificat de travail|Gleichstellung|égalité", re.I)
# Gegenstand muss eindeutig arbeitsrechtlich sein (sonst landen z.B. Mietrecht-Fälle mit «Kündigung» darin)
GEG_ARBEIT = re.compile(r"Arbeitsvertrag|Arbeitsverh|Arbeitsrecht|Arbeitszeugnis|Konkurrenzverbot|Lohn|Gleichstellungsgesetz|Gleichstellung der Geschlecht|"
                        r"Lehrvertrag|Handelsreisend|Heimarbeit|Personalverleih|Gesamtarbeitsvertrag|Arbeitgeber|Arbeitnehmer|"
                        r"contrat de travail|droit du travail|certificat de travail|prohibition de concurrence|salaire|égalité entre femmes|"
                        r"contrat d'apprentissage|location de services|convention collective|travailleur|employeur|"
                        r"contratto di lavoro|diritto del lavoro|certificato di lavoro|divieto di concorrenza|salario|parità dei sessi|"
                        r"contratto collettivo|lavoratore|datore di lavoro", re.I)


def post(q, versuche=4):
    for i in range(versuche):
        try:
            req = urllib.request.Request(API, data=json.dumps(q).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as ex:  # Netz- oder Serverfehler: kurz warten, erneut versuchen
            print("  Fehler:", ex, "- neuer Versuch", file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise SystemExit("entscheidsuche.ch nicht erreichbar")


def monate():
    heute = date.today()
    for j in range(START_JAHR, heute.year + 1):
        for m in range(1, 13):
            if date(j, m, 1) > heute:
                return
            bis = date(j + (m == 12), m % 12 + 1, 1)
            yield date(j, m, 1).isoformat(), bis.isoformat()


def liste(von, bis):
    """Phase 1: alle BGer-Entscheide eines Monats, nur Aktenzeichen und Datum."""
    out, start = [], 0
    while True:
        q = {"size": 500, "from": start, "_source": ["reference", "date", "language"],
             "sort": [{"date": {"order": "asc"}}],
             "query": {"bool": {"filter": [{"term": {"hierarchy": "CH_BGer"}},
                                            {"range": {"date": {"gte": von, "lt": bis}}}]}}}
        hits = post(q)["hits"]["hits"]
        out += hits
        if len(hits) < 500:
            return out
        start += 500


def text_bereinigen(t):
    t = re.sub(r"[ \t\u00a0]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def abschnitt(t, muster, laenge):
    m = re.search(muster, t, re.S | re.I)
    return re.sub(r"\s+", " ", t[m.end():m.end() + laenge]).strip() if m else ""


def gegenstand(t):
    m = re.search(r"\n(?:Gegenstand|Objet|Oggetto)\s*\n(.+?)(?:\n\s*\n|Beschwerde gegen|Recours contre|Ricorso contro|Recours en matière)", t, re.S)
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip(" ,")[:250]
    # ältere Urteile (bis ca. 2003): «betreffend Arbeitsvertrag» / «concernant contrat de travail»
    m = re.search(r"\b(?:betreffend|concernant|concernente|en matière de|Gegenstand:?|Objet:?)\s+(.{4,220}?)(?:\n\s*\n|\(|Berufung|Recours|Ricorso|staatsrechtliche|Sachverhalt|Faits|Fatti|$)", t[:4000], re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip(" ,")[:250] if m else ""


DISP = r"(?:Demnach erkennt das Bundesgericht|Par ces motifs,? le Tribunal f[ée]d[ée]ral (?:prononce|d[ée]cide)|Per questi motivi,? il Tribunale federale (?:pronuncia|decide|dispone))\s*:?"
SATZ_ENTSCH = re.compile(r"[^.;]{0,260}(?:Monatsl[öo]hn|Monatsgeh|Monatssal|mois de salaire|salaires? mensuels?|mensilit|salari mensili)[^.;]{0,200}", re.I)
ART = re.compile(r"(?i)art\.\s*(\d{3}[a-z]?)\s*(?:Abs\.\s*\d+\s*|al\.\s*\d+\s*|cpv\.\s*\d+\s*)?(?:lit\.\s*[a-z]\s*|let\.\s*[a-z]\s*)?(?:OR|CO)\b")


def auszug(ref, s):
    t = text_bereinigen((s.get("attachment") or {}).get("content", ""))
    if not t:
        return None
    geg = gegenstand(t)
    if not GEG_ARBEIT.search(geg):
        return None
    i_geg = max(t.find("\nGegenstand"), t.find("\nObjet"), t.find("\nOggetto"))
    rubrum = re.sub(r"\s+", " ", t[:i_geg if i_geg > 0 else 2500])[-2200:]
    vorinstanz = abschnitt(t, r"(?:Beschwerde gegen (?:den|das|die)|Berufung gegen (?:den|das|die)|recours en réforme contre (?:l'arr[êe]t|le jugement)|recours de droit public contre (?:l'arr[êe]t|le jugement)|ricorso per riforma contro (?:la sentenza|il giudizio)|Recours contre (?:l'arr[êe]t|le jugement|la d[ée]cision)|Ricorso contro (?:la sentenza|il giudizio|la decisione))", 320)
    dispositiv = abschnitt(t, DISP, 900)
    erw_start = re.search(r"\n(?:Erwägungen|Considérant en droit|Considerando in diritto|Considérants|Erwägung)\s*:?\s*\n", t)
    erw = t[erw_start.end():] if erw_start else t
    saetze = [re.sub(r"\s+", " ", m.group(0)).strip() for m in SATZ_ENTSCH.finditer(erw)][:12]
    arts = {}
    for m in ART.finditer(t):
        arts[m.group(1)] = arts.get(m.group(1), 0) + 1
    sach = re.sub(r"\s+", " ", t[i_geg:i_geg + 2600]) if i_geg > 0 else ""
    return {"ref": ref, "date": s.get("date", ""), "lang": s.get("language", ""), "gegenstand": geg,
            "rubrum": rubrum, "vorinstanz": vorinstanz, "dispositiv": dispositiv, "saetze": saetze,
            "art": arts, "sachverhalt": sach, "laenge": len(t), "_text": t}


def main():
    os.makedirs(OUT, exist_ok=True)
    ids = []
    diag = {}
    for von, bis in monate():
        hits = liste(von, bis)
        n0 = len(ids)
        bsp = []
        for h in hits:
            refs = ((h.get("_source") or {}).get("reference") or [""])
            refs = refs if isinstance(refs, list) else [refs]
            ref = next((r for r in refs if re.match(r"\s*4[ADCP][._ -]\s?\d+/\d{4}", r or "")), refs[0] if refs else "")
            if len(bsp) < 3 and ref and ref[:1] == "4":
                bsp.append(ref)
            m = re.match(r"\s*(4[ADCP])[._ -]\s?(\d+/\d{4})", ref or "")
            if m:
                sep = "." if m.group(1) in ("4C", "4P") else "_"
                ids.append((h["_id"], m.group(1) + sep + m.group(2)))
        if von[:4] in ("2006", "2007") or von.endswith("-01-01"):
            diag[von] = {"treffer": len(hits), "bsp": bsp}
        print(f"{von}: {len(hits)} BGer-Entscheide, davon {len(ids) - n0} aus 4A/4D/4C/4P", flush=True)
    print(f"Total 4A/4D/4C/4P: {len(ids)}", flush=True)
    rows, gesehen = [], set()
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        q = {"size": 40, "query": {"ids": {"values": [c[0] for c in chunk]}}}
        for h in post(q)["hits"]["hits"]:
            s = h["_source"]
            ref = s.get("reference") or [""]
            ref = ref[0] if isinstance(ref, list) else ref
            if ref in gesehen:
                continue
            gesehen.add(ref)
            a = auszug(ref, s)
            if a:
                rows.append(a)
        if i % 800 == 0:
            print(f"  Volltexte {i}/{len(ids)}, arbeitsrechtlich bisher {len(rows)}", flush=True)
    rows.sort(key=lambda r: (r["date"], r["ref"]))
    with gzip.open(os.path.join(OUT, "roh.jsonl.gz"), "wt", encoding="utf-8") as f, \
            gzip.open(os.path.join(OUT, "texte.jsonl.gz"), "wt", encoding="utf-8") as ft:
        for r in rows:
            t = r.pop("_text")
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            ft.write(json.dumps({"ref": r["ref"], "text": t}, ensure_ascii=False) + "\n")
    json.dump({"stand": date.today().isoformat(), "quelle": "entscheidsuche.ch (offene Daten des Bundesgerichts)",
               "urteile": len(rows), "abteilungen": list(ABT), "ab": START_JAHR, "diagnose": diag},
              open(os.path.join(OUT, "roh_info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Fertig: {len(rows)} arbeitsrechtliche Urteile gespeichert")


if __name__ == "__main__":
    main()
