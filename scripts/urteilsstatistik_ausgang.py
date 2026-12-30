"""Ausgang der Urteile zur missbräuchlichen und zur fristlosen Kündigung: gab es eine Entschädigung oder nichts?

Kombiniert drei Signale: (1) erkannte Entschädigung (entsch), (2) klare Schlussformeln im hinteren Teil
des Urteilstexts («n'était pas abusif», «fristlose Kündigung war gerechtfertigt», «licenziamento ingiustificato»),
(3) wer das Rechtsmittel eingelegt hat und wie es ausging (nur wenn Text und Betrag nichts Klares ergeben). Ergebnis: data/urteilsstatistik/ausgang.json.
Die Schlussformeln wurden an Stichproben geprüft; Lehrsätze («Le congé est abusif lorsque…») zählen nicht.
"""
import gzip
import json
import os
import re

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "urteilsstatistik")

NEG = {
    "336a": re.compile(r"(nicht (?:als )?missbräuchlich|keine Missbräuchlichkeit|kein\w* missbräuchliche\w* Kündigung|"
                       r"(?:congé|licenciement)\w*[^.]{0,40}n'(?:est|était|a) (?:pas|nullement|point) (?:été )?abusi\w*|"
                       r"ne (?:peut|saurait) (?:pas )?être (?:considéré|qualifié) (?:comme |d')?abusi\w*|"
                       r"débout\w*[^.]{0,80}indemnité pour licenciement abusif|"
                       r"(?:licenziamento|disdetta)[^.]{0,40}non (?:è|era) (?:stato |stata )?abusiv\w*)", re.I),
    "337c": re.compile(r"(?<!un)(?<!nicht )(?:fristlose (?:Kündigung|Entlassung) (?:war|ist|erweist sich) (?:\w+ ){0,3}(?:gerechtfertigt|zulässig|berechtigt)|"
                       r"zu Recht fristlos|"
                       r"(?:licenciement|résiliation) (?:immédiat\w*|avec effet immédiat) (?:était|est|se révèle|apparaît|se justifiait) (?:\w+ ){0,3}justifié|"
                       r"suffit à justifier le licenciement|"
                       r"(?:licenziamento|disdetta) (?:immediat[oa]|in tronco) (?:era|è) (?:\w+ ){0,2}giustificat)", re.I),
}
POS = {
    "336a": None,  # Lehrsätze sind zu häufig; ein Zuspruch zählt nur über die erkannte Entschädigung oder den Verfahrensausgang
    "337c": re.compile(r"((?:fristlose (?:Kündigung|Entlassung)) (?:war|ist|erweist sich) (?:\w+ ){0,3}(?:ungerechtfertigt|nicht gerechtfertigt)|"
                       r"kein wichtiger Grund (?:vorgelegen|vorlag|gegeben)|"
                       r"(?:licenciement|résiliation) (?:immédiat\w*|avec effet immédiat) (?:était|est|s'avère|se révèle|apparaît) (?:\w+ ){0,3}injustifié|"
                       r"(?:licenziamento|disdetta) (?:immediat[oa]|in tronco)[^.]{0,40}(?:non era giustificat|ingiustificat))", re.I),
}
THEMA = {"336a": "missbraeuchlich", "337c": "fristlos"}


def ausgang(x, text, art, von_key):
    e = x.get("entsch")
    if e and e.get("art") == art and (e.get("mt") or 0) > 0:
        return "ja"
    t = re.sub(r"\s+", " ", text or "")
    tail = t[int(len(t) * 0.45):]
    ln = [m.start() for m in NEG[art].finditer(tail)]
    lp = [m.start() for m in POS[art].finditer(tail)] if POS[art] else []
    v, r = x.get(von_key), x.get("ergebnis")
    an_gewinnt = (v == "AG" and r in ("abgewiesen", "nicht_eingetreten")) or (v == "AN" and r == "gutgeheissen")
    an_verliert = (v == "AN" and r in ("abgewiesen", "nicht_eingetreten")) or (v == "AG" and r == "gutgeheissen")
    if ln and (not lp or max(ln) > max(lp)):
        return "nichts"
    if lp or an_gewinnt:
        return "ja"
    if an_verliert:
        return "nichts"
    return None


def main():
    U = json.load(open(os.path.join(R, "urteile.json"), encoding="utf-8"))["urteile"]
    K = json.load(open(os.path.join(R, "kantone.json"), encoding="utf-8"))["urteile"]
    meta = {("t", x["ref"]): (x, "beschwerde_von", "bger") for x in U}
    meta.update({("k", x["id"]): (x, "berufung_von", "kant") for x in K})
    out = []
    for f, tag in (("texte.jsonl.gz", "t"), ("kantone_texte.jsonl.gz", "k")):
        p = os.path.join(R, f)
        if not os.path.exists(p):
            continue
        for line in gzip.open(p, "rt", encoding="utf-8"):
            d = json.loads(line)
            key = (tag, d["ref"] if tag == "t" else d.get("id"))
            if key not in meta:
                continue
            x, vk, src = meta[key]
            for art, th in THEMA.items():
                if th in (x.get("themen") or []):
                    a = ausgang(x, d.get("text"), art, vk)
                    if a:
                        out.append({"ref": x["ref"], "date": x["date"], "src": src, "art": art, "ausgang": a})
    json.dump({"urteile": out}, open(os.path.join(R, "ausgang.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    for art in THEMA:
        ja = sum(1 for o in out if o["art"] == art and o["ausgang"] == "ja")
        ni = sum(1 for o in out if o["art"] == art and o["ausgang"] == "nichts")
        print(f"{art}: ja {ja}, nichts {ni}, Anteil nichts {100 * ni / max(1, ja + ni):.0f} %")


if __name__ == "__main__":
    main()
