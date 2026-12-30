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
    refs = set()
    p = os.path.join(OUT, "kantone_texte.jsonl.gz")
    if os.path.exists(p):
        for line in gzip.open(p, "rt", encoding="utf-8"):
            d = json.loads(line)
            refs.add(norm_ref(d.get("ref")))
    return refs


def main():
    modus = os.environ.get("MODUS", "probe")
    files = [f for f in dateien() if not NICHT.search(os.path.basename(f[0]))]
    print("Dateien (kantonal, gefiltert):", len(files), flush=True)
    for p, s in sorted(files, key=lambda x: -x[1]):
        print(f"  {p}  {s / 1e6:.0f} MB")
    have = bestand()
    print("Bestand entscheidsuche:", len(have), flush=True)
    out = []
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
                if modus == "holen" and neu:
                    out.append({"id": "ocl:" + str(row.get("decision_id")), "ref": row.get("docket_number") or "",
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
        print("Neu gespeichert:", len(out))


if __name__ == "__main__":
    sys.exit(main())
