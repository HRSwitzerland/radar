"""Zweite Quelle für kantonale Arbeitsrechtsurteile: der offene Datensatz von opencaselaw.ch
(Hugging Face, voilaj/swiss-caselaw, CC0). Ergänzt die Urteile von entscheidsuche.ch um solche, die dort fehlen.

Modi (Umgebungsvariable MODUS):
  probe  – listet die Dateien und zeigt pro kantonaler Datei Gerichte, Kammern und Trefferzahlen (nur Log)
  holen  – schreibt data/urteilsstatistik/kantone_ocl_texte.jsonl.gz im Format von kantone_texte.jsonl.gz
           (nur Urteile, die noch nicht im Bestand sind)
"""
import gzip
import json
import os
import re
import sys
import urllib.request
from collections import Counter

REPO = "voilaj/swiss-caselaw"
BASE = f"https://huggingface.co/datasets/{REPO}/resolve/main/"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "urteilsstatistik")
START = "1996-01-01"
SUCHE = re.compile(r"Arbeitsvertrag|Arbeitsverh[äa]ltnis|missbräuchliche\w* Kündigung|fristlose\w* (?:Kündigung|Entlassung)|"
                   r"contrat de travail|licenciement abusif|licenciement immédiat|congé abusif|"
                   r"contratto di lavoro|licenziamento abusivo|licenziamento immediato", re.I)
KERN = re.compile(r"Arbeitsvertrag|Arbeitsverh[äa]ltnis|Arbeitgeber|Arbeitnehmer|contrat de travail|employeur|travailleur|"
                  r"contratto di lavoro|datore di lavoro|lavoratore", re.I)
# Bundesgerichte, Verwaltungs- und Sozialversicherungsgerichte gehören nicht in diese Auswertung
NICHT = re.compile(r"^(bger|bge|bvger|bstger|bpatger|mkg|ecthr|hudoc|untb|unwgad|cjeu|icj|six_|ch_)|verwaltung|sozialvers|"
                   r"steuer|admin|baurek|strafg|straf_|_vg|_sv|_vwg|asyl", re.I)


# Zuordnung Datei/Kammer -> Hierarchie-Code wie bei entscheidsuche (nur obere kantonale Zivilinstanzen)
def hierarchie(datei, kammer, docket):
    b = os.path.basename(datei).replace(".parquet", "")
    k = (kammer or "").strip()
    d = (docket or "").strip()
    if b == "ge_gerichte":
        return "GE_CJ_003_ocl" if (k == "CAPH" or d.startswith("CAPH")) else None
    if b == "vd_gerichte":
        return "VD_TC_ocl" if k in ("CACI", "CREC", "CCIV") else None
    if b == "ti_gerichte":
        m = re.match(r"(\d\d)\.", d)
        return "TI_TRAC_ocl" if (m and int(m.group(1)) in (11, 12, 13, 15, 16, 17)) else None
    if b == "zh_obergericht":
        return "ZH_OG_ocl" if "Zivilkammer" in k else None
    if b == "ne_gerichte":
        return "NE_TC_ocl" if k in ("CACIV", "CCC", "CC", "CCIV") else None
    if b == "gr_gerichte":
        return "GR_KG_ocl" if k in ("ZK1", "ZK2", "ZF", "ZB") else None
    if b == "fr_gerichte":
        return "FR_TC_ocl" if (not k or "appel civil" in k) else None
    if b == "bs_appellationsgericht":
        return "BS_APG_ocl" if k in ("ZB", "BEZ", "ZK") else None
    if b == "bl_gerichte":
        return "BL_KG_ocl" if k in ("", "Kantonsgericht", "Kantonsgericht, Abteilung Zivilrecht") else None
    if b == "so_gerichte":
        return "SO_OG_ocl" if (k == "Zivilkammer" or k.startswith("ZK")) else None
    if b == "vs_gerichte":
        return "VS_BZG_ocl" if re.match(r"Kantonsgericht / [ZC]", k) else None
    if b in ("ag_gerichte", "ag_zivilgericht"):
        return "AG_OG_ocl" if (k in ("AGVE", "ZOR", "ZVE") or "Zivilkammer" in k) else None
    if b == "be_zivilstraf":
        return "BE_OG_ocl" if k == "ZK" else None
    if b == "zg_obergericht":
        return "ZG_OG_ocl" if k in ("Z1", "Z2", "Zivilabteilung", "BZ") else None
    if b == "tg_gerichte":
        return "TG_OG_ocl" if k.startswith("Obergericht") else None
    if b == "lu_gerichte":
        return "LU_KG_ocl" if (not k or "Kantonsgericht / 1" in k or "Obergericht" in k) else None
    if b == "ar_gerichte":
        return "AR_OG_ocl" if k in ("", "Obergericht") else None
    einfach = {"sg_kantonsgericht": "SG_KG", "sz_gerichte": "SZ_KG", "gl_gerichte": "GL_OG", "nw_gerichte": "NW_OG",
               "ow_gerichte": "OW_OG", "ur_gerichte": "UR_OG", "ai_gerichte": "AI_KG", "sh_obergericht": "SH_OG", "ju_gerichte": "JU_TC"}
    return einfach[b] + "_ocl" if b in einfach else None


KOPF_NEIN = re.compile(r"Steuer|Verwaltungsrecht|Verwaltungsgericht|Sozialversicher|Versicherungsgericht|Personalrekurs|Aufsichtsbeh|"
                       r"assicurazion|amministrativ|assurances? sociales|Submission|esecuzione e fallimenti|Schuldbetreibung|"
                       r"Invalidenleistung|berufliche[nr]? Vorsorge|Untersuchungshaft|Haftverl|Strafkammer|EO-Beschwerde|droit administratif", re.I)


def kopf_ok(datei, docket, t):
    """Zweite, inhaltliche Prüfung: Verwaltungs-, Sozialversicherungs-, Steuer- und Strafsachen sowie erste Instanzen weg."""
    b = os.path.basename(datei).replace(".parquet", "")
    d = (docket or "").strip()
    kopf = re.sub(r"\s+", " ", t[:900])
    if KOPF_NEIN.search(kopf):
        return False
    if b == "fr_gerichte":
        return d.startswith(("101 ", "102 "))
    if b == "bl_gerichte":
        return d.startswith("400") or "Zivilrecht" in kopf
    if b == "lu_gerichte":
        return not d.startswith("AR ")
    if b == "ar_gerichte":
        return not d.startswith("KG ")
    if b == "gl_gerichte":
        return "Obergericht" in kopf
    if b == "ow_gerichte":
        return not d.startswith("VVGE")
    if b == "sz_gerichte":
        return d.startswith("ZK")
    if b == "ai_gerichte":
        return False
    return True


ZAHL = re.compile(r"\b\d{1,3}(?:['’]\d{3})+(?:[.,]\d{2})?\b")


def norm_ref(r):
    return re.sub(r"[^0-9A-Za-z]", "", r or "").upper()


def dateien():
    url = f"https://huggingface.co/api/datasets/{REPO}/tree/main/data"
    with urllib.request.urlopen(url, timeout=60) as r:
        return [(x["path"], x.get("size", 0)) for x in json.load(r) if x["path"].endswith(".parquet")]


def laden(pfad):
    import pyarrow.parquet as pq
    ziel = "/tmp/ocl_" + os.path.basename(pfad)
    if not os.path.exists(ziel):
        urllib.request.urlretrieve(BASE + pfad, ziel)
    return pq.ParquetFile(ziel), ziel


def bestand():
    """Refs von entscheidsuche, dazu ein Index (Kanton, Datum) -> Frankenbeträge für den inhaltlichen Abgleich,
    weil GE und VD bei opencaselaw andere Nummern tragen (CAPH/…, P3…)."""
    refs, idx, rohrefs = set(), {}, set()
    p = os.path.join(OUT, "kantone_texte.jsonl.gz")
    if os.path.exists(p):
        for line in gzip.open(p, "rt", encoding="utf-8"):
            d = json.loads(line)
            refs.add(norm_ref(d.get("ref")))
            if re.match(r"C/\d+/\d{4}$", d.get("ref") or ""):
                rohrefs.add(d["ref"])
            kt = (d.get("hierarchy") or d.get("id") or "")[:2]
            z = set(ZAHL.findall(d.get("text") or ""))
            idx.setdefault((kt, (d.get("date") or "")[:10]), []).append(z)
            if len(z) >= 3:
                idx.setdefault((kt, "*"), []).append(z)
    return refs, idx, rohrefs


def doppelt(t, kt, datum, idx, rohrefs):
    kopf = t[:3000]
    for m in re.finditer(r"C/\d+/\d{4}", kopf):
        if m.group(0) in rohrefs:
            return True
    z = set(ZAHL.findall(t))
    # opencaselaw führt bei VD teils ein anderes Datum: dann über viele gemeinsame Frankenbeträge im ganzen Kanton
    if len(z) >= 3 and any(len(z & k) >= 4 and len(z & k) >= 0.5 * min(len(z), len(k)) for k in idx.get((kt, "*"), [])):
        return True
    kand = idx.get((kt, datum), [])
    if not kand:
        return False
    return any(len(z & k) >= 2 for k in kand) or (len(kand) == 1 and not z)


def main():
    modus = os.environ.get("MODUS", "probe")
    files = [f for f in dateien() if not NICHT.search(os.path.basename(f[0]))]
    print("Dateien (kantonal, gefiltert):", len(files), flush=True)
    for p, s in sorted(files, key=lambda x: -x[1]):
        print(f"  {p}  {s / 1e6:.0f} MB")
    have, idx, rohrefs = bestand()
    print("Bestand entscheidsuche:", len(have), flush=True)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from urteilsstatistik_kantone_auswerten import ist_arbeitsrecht
    gesehen = set()
    out = []
    if modus == "holen":
        files = [f for f in files if hierarchie(f[0], "", "") is not None or os.path.basename(f[0]) in (
            "ge_gerichte.parquet", "vd_gerichte.parquet", "ti_gerichte.parquet", "zh_obergericht.parquet", "ne_gerichte.parquet",
            "gr_gerichte.parquet", "bs_appellationsgericht.parquet", "so_gerichte.parquet", "vs_gerichte.parquet", "ag_gerichte.parquet",
            "ag_zivilgericht.parquet", "be_zivilstraf.parquet", "zg_obergericht.parquet", "tg_gerichte.parquet")]
        print("Dateien für holen:", len(files), flush=True)
    for p, s in files:
        try:
            pf, ziel = laden(p)
        except Exception as ex:
            print("  Fehler beim Laden", p, ex, flush=True)
            continue
        cols = ["decision_id", "court", "canton", "chamber", "docket_number", "decision_date", "language", "title",
                "legal_area", "full_text", "source_url", "pdf_url"]
        cols = [c for c in cols if c in pf.schema_arrow.names]
        stat = Counter()
        kammern = Counter()
        for batch in pf.iter_batches(batch_size=2000, columns=cols):
            for row in batch.to_pylist():
                d = (row.get("decision_date") or "")[:10] if isinstance(row.get("decision_date"), str) else str(row.get("decision_date") or "")[:10]
                if d < START:
                    continue
                t = row.get("full_text") or ""
                stat["gesamt"] += 1
                if not SUCHE.search(t[:20000]) or not KERN.search(t[:6000]):
                    continue
                stat["arbeit"] += 1
                kammern[(row.get("court"), (row.get("chamber") or "")[:60])] += 1
                neu = norm_ref(row.get("docket_number")) not in have
                stat["neu"] += neu
                if modus != "holen" or not neu:
                    continue
                hier = hierarchie(p, row.get("chamber"), row.get("docket_number"))
                if not hier:
                    stat["kein_gericht"] += 1
                    continue
                if not kopf_ok(p, row.get("docket_number"), t):
                    stat["kopf_nein"] += 1
                    continue
                if not ist_arbeitsrecht(t):
                    stat["kein_arbeitsrecht"] += 1
                    continue
                if doppelt(t, hier[:2], d, idx, rohrefs):
                    stat["doppelt"] += 1
                    continue
                import hashlib
                nr = hashlib.md5(re.sub(r"\W", "", t[200:3000]).encode()).hexdigest()  # gleiche Urteile unter zwei Nummern
                if nr in gesehen:
                    continue
                gesehen.add(nr)
                stat["neu_ok"] += 1
                ref = row.get("docket_number") or ""
                if hier.startswith("GE_"):
                    mc = re.search(r"C/\d+/\d{4}", re.sub(r"\s+", " ", t[:1500]))
                    if mc:
                        ref = mc.group(0)  # wie bei entscheidsuche und im Bundesgericht zitiert
                if True:
                    out.append({"id": "ocl:" + str(row.get("decision_id")), "ref": ref, "hierarchy": hier,
                                "date": d, "lang": row.get("language") or "", "court_ocl": row.get("court") or "",
                                "chamber": row.get("chamber") or "", "canton": (row.get("canton") or "").upper(),
                                "title": (row.get("title") or "")[:300], "laenge": len(t),
                                "text": t if len(t) <= 90000 else t[:30000] + "\n[…]\n" + t[-60000:],
                                "meta": {"att_content_url": row.get("pdf_url") or row.get("source_url") or "",
                                         "url": row.get("source_url") or "", "quelle": "opencaselaw"}})
        print(f"== {p}: {dict(stat)}", flush=True)
        for (c, ch), n in kammern.most_common(12):
            print(f"     {n:5d}  {c} | {ch}")
        try:
            os.remove(ziel)
        except OSError:
            pass
    if modus == "holen":
        with gzip.open(os.path.join(OUT, "kantone_ocl_texte.jsonl.gz"), "wt", encoding="utf-8") as f:
            for r in out:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print("Neu gespeichert:", len(out), "Grösse MB:", round(os.path.getsize(os.path.join(OUT, "kantone_ocl_texte.jsonl.gz")) / 1e6, 1))
        print("pro Gericht:", Counter(r["hierarchy"] for r in out).most_common())


if __name__ == "__main__":
    sys.exit(main())
