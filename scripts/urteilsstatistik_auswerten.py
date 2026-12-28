"""Wertet die Rohdaten der Urteils-Statistik aus (data/urteilsstatistik/roh.jsonl.gz, texte.jsonl.gz)
und schreibt data/urteilsstatistik/urteile.json (ein Eintrag pro Urteil mit Ergebnis, Rollen, Themen,
Entschädigung, Dauer, Kosten). Manuelle Korrekturen: data/urteilsstatistik/korrekturen.json.

Aufruf: python3 scripts/urteilsstatistik_auswerten.py
"""
import gzip, json, os, re, sys
from datetime import date

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = os.path.join(ROOT, "data", "urteilsstatistik")

MONATE = {"januar": 1, "jänner": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8, "september": 9,
          "oktober": 10, "november": 11, "dezember": 12,
          "janvier": 1, "février": 2, "mars": 3, "avril": 4, "juin": 6, "juillet": 7, "août": 8, "septembre": 9,
          "octobre": 10, "novembre": 11, "décembre": 12,
          "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8, "settembre": 9,
          "ottobre": 10, "dicembre": 12}
ZAHL = {"ein": 1, "einem": 1, "einen": 1, "eines": 1, "eins": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "anderthalb": 1.5, "eineinhalb": 1.5,
        "zweieinhalb": 2.5, "dreieinhalb": 3.5, "viereinhalb": 4.5, "halben": 0.5,
        "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6,
        "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6}


def lade(name):
    p = os.path.join(D, name)
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in gzip.open(p, "rt", encoding="utf-8")]


# ---------- Ergebnis aus dem Dispositiv ----------
DISP = re.compile(r"(?:Demnach (?:erkennt|verfügt|beschliesst) (?:das Bundesgericht|die Präsidentin|der Präsident|der Instruktionsrichter|die Instruktionsrichterin|die Abteilung)|"
                  r"Par ces motifs,? (?:le Tribunal f[ée]d[ée]ral|la Pr[ée]sidente|le Pr[ée]sident|le Juge pr[ée]sident|la Juge pr[ée]sidente|la Cour) (?:prononce|d[ée]cide|ordonne)|"
                  r"Per questi motivi,? (?:il Tribunale federale|la Presidente|il Presidente|il Giudice presidente) (?:pronuncia|decide|dispone|ordina))\s*:?", re.I)


def dispositiv(rec):
    t = rec.get("_text", "")
    ms = list(DISP.finditer(t))
    if ms:
        return re.sub(r"\s+", " ", t[ms[-1].end():ms[-1].end() + 900]).strip()
    return rec.get("dispositiv", "")


def ergebnis(disp):
    d = disp[:600].lower()
    teile = re.split(r"(?:^|\s)\d\.\s", " " + d)
    teile = [x for x in teile if x.strip()]
    d1 = teile[0] if teile else d
    if re.search(r"vereinigt|jointes|riunit|joint", d1) and len(teile) > 1:
        d1 = teile[1]
    if re.search(r"abgeschrieben|rayée? du rôle|stralciat|gegenstandslos|sans objet|privo di oggetto", d1):
        return "abgeschrieben"
    teil = re.search(r"teilweise gutgeheissen|partiellement admis|parzialmente accolt|teilweise gutgeheißen", d1)
    gut = re.search(r"gutgeheissen|gutgeheißen|\badmis\b|\badmise\b|accolt", d1)
    ab = re.search(r"abgewiesen|rejet[ée]|respint", d1)
    nicht = re.search(r"nicht eingetreten|irrecevable|inammissibil|non entr", d1)
    # mehrere Beschwerden (z.B. beide Parteien): Mischform
    mehrere = len(re.findall(r"beschwerde\s+(?:im verfahren\s+)?\d[a-z]_|recours\s+\d[a-z]_|ricorso\s+\d[a-z]_", d)) >= 2
    if mehrere and (gut or teil) and (ab or nicht):
        return "teilweise"
    if teil:
        return "teilweise"
    if gut and not re.search(r"nicht gutgeheissen", d1):
        return "gutgeheissen"
    if ab:
        return "abgewiesen"
    if nicht:
        return "nicht_eingetreten"
    return "unklar"


# ---------- Rollen: wer ist Arbeitgeber, wer hat Beschwerde geführt ----------
ROLLE = re.compile(r"\b([A-Z]{1,2})\.?_{3,}[^()]{0,120}?\((?:[^()]{0,40}?)(?:nachfolgend|im Folgenden|fortan|hiernach|ci-après|ci-dessous|ci-apr[èe]s|di seguito|in seguito|qui di seguito|seguito)?\s*:?\s*"
                   r"(?:die|der|das|l'|la|le|il|lo|la\s)?\s*([A-Za-zÀ-ÿ]+)", re.S)
AG_W = re.compile(r"^(arbeitgeber\w*|employeu?r\w*|employeuse|datore|datrice|arbeitgeberin|unternehm\w*|firma|gesellschaft|soci[ée]t[ée]|societ[àa]|bank|banque|klinik|spital|h[ôo]pital|schule|école|stiftung|fondation|fondazione|beklagte|défenderesse|convenuta)$", re.I)
AN_W = re.compile(r"^(arbeitnehmer\w*|employ[ée]e?|travailleu\w+|travailleur|lavorat\w+|dipendente|angestellte\w*|mitarbeiter\w*|collaborat\w+|kläger\w*|demandeu\w+|attore|attrice|lehrling|apprenti\w*|handelsreisende\w*)$", re.I)
FORM = re.compile(r"_{3,}\s*(?:[A-Za-zÀ-ÿ&.\-]+\s){0,3}(AG|SA|S\.A\.|GmbH|Sàrl|S\.à r\.l\.|Sagl|SAGL|Ltd|Inc|LLC|KG|Stiftung|Fondation|Fondazione|Verein|Association|Associazione|Genossenschaft|Coopérative|Cooperativa|Holding|AG\.|SE)\b|"
                  r"\b(Kanton|Canton|Cantone|Gemeinde|Commune|Comune|Stadt|Ville|Città|République|Repubblica|Etat de|État de|Staat)\b")


def parteien(rubrum):
    r = re.sub(r"\s+", " ", rubrum)
    m = re.search(r"(?:Verfahrensbeteiligte|Participants à la procédure|Parties|Partecipanti al procedimento|Parti)\s*:?\s*(.*)$", r)
    teil = m.group(1) if m else r[-1500:]
    sp = re.split(r"\s(?:gegen|contre|contro)\s", teil, maxsplit=1)
    bf, bg = (sp[0], sp[1]) if len(sp) == 2 else (teil, "")
    return bf, bg


def buchst(seg):
    m = re.search(r"\b([A-Z]{1,2})\.?_{3,}", seg)
    return m.group(1) if m else None


def rollen(rec):
    bf, bg = parteien(rec.get("rubrum", ""))
    text = rec.get("sachverhalt", "") + " " + rec.get("vorinstanz", "") + " " + (rec.get("_text", "")[:9000])
    rolle = {}
    for m in ROLLE.finditer(text):
        b, w = m.group(1), m.group(2)
        if AG_W.match(w):
            rolle.setdefault(b, "AG")
        elif AN_W.match(w):
            rolle.setdefault(b, "AN")
    # Mehrere Beschwerdeführende (z.B. A und B gegen C) sind selten; massgebend ist der erste Buchstabe
    b_bf, b_bg = buchst(bf), buchst(bg)
    r_bf = rolle.get(b_bf)
    r_bg = rolle.get(b_bg)
    # Rechtsform als zweites Indiz
    if not r_bf and FORM.search(bf):
        r_bf = "AG"
    if not r_bg and FORM.search(bg):
        r_bg = "AG"
    if r_bf and not r_bg:
        r_bg = "AN" if r_bf == "AG" else "AG"
    if r_bg and not r_bf:
        r_bf = "AN" if r_bg == "AG" else "AG"
    if r_bf == r_bg:
        r_bf = None
    # beide Parteien haben Beschwerde geführt (Rubrum mit zwei Verfahren)
    beide = bool(re.search(r"Beschwerdeführer(?:in)? und Beschwerdegegner|recourante? et intimée?|ricorrente e opponente", rec.get("rubrum", ""), re.I))
    return {"beschwerde_von": r_bf, "beide": beide}


# ---------- Themen ----------
THEMEN = [
    ("fristlos", r"fristlos|licenciement imm[ée]diat|résiliation imm[ée]diate|licenziamento immediato|disdetta immediata|justes motifs|giusti motivi|wichtige[nm]? Gr[üu]nd", ["337", "337a", "337b", "337c", "337d"]),
    ("missbraeuchlich", r"missbräuchlich|abusi[fv]|abusiv", ["336", "336a", "336b"]),
    ("sperrfrist", r"Sperrfrist|temps inopportun|tempo inopportuno|336c", ["336c", "336d"]),
    ("ueberstunden", r"Überstunden|Überzeit|heures supplémentaires|travail supplémentaire|ore supplementari|lavoro straordinario", ["321c"]),
    ("konkurrenzverbot", r"Konkurrenzverbot|prohibition de concurrence|divieto di concorrenza|clause de non-concurrence", ["340", "340a", "340b", "340c"]),
    ("zeugnis", r"Arbeitszeugnis|certificat de travail|certificato di lavoro", ["330a"]),
    ("bonus", r"Bonus|Gratifikation|gratification|tredicesima|13\. Monatslohn|13e salaire|Provision|commission", ["322a", "322b", "322c", "322d"]),
    ("lohn", r"Lohnforderung|Lohn\b|salaire|salario|Mindestlohn|salaire minimum", ["322", "323", "323b"]),
    ("lohnfortzahlung", r"Lohnfortzahlung|Krankheit|maladie|malattia|incapacité de travail|Arbeitsunfähigkeit|perte de gain|Taggeld", ["324a", "324b"]),
    ("ferien", r"Ferien|vacances|vacanze", ["329a", "329c", "329d"]),
    ("persoenlichkeit", r"Persönlichkeit|Mobbing|harcèlement|mobbing|molestie|Belästigung|personnalité|personalità", ["328", "328b"]),
    ("gleichstellung", r"Gleichstellung|Diskriminierung|égalité|discrimination|parità|discriminazione|Lohngleichheit", []),
    ("massenentlassung", r"Massenentlassung|licenciement collectif|licenziamento collettivo|Sozialplan|plan social", ["335d", "335e", "335f", "335g", "335h", "335i", "335j", "335k"]),
]


def themen(rec):
    g = rec.get("gegenstand", "")
    arts = rec.get("art", {})
    out = []
    for key, rx, artlist in THEMEN:
        if re.search(rx, g, re.I) or sum(arts.get(a, 0) for a in artlist) >= 3:
            out.append(key)
    if "sperrfrist" in out and "missbraeuchlich" in out and not re.search(r"missbräuchlich|abusi", g, re.I):
        out.remove("missbraeuchlich")
    return out


# ---------- Dauer, Kosten ----------
DATUM = re.compile(r"(\d{1,2})\.?\s*(?:er|°)?\s+([A-Za-zÀ-ÿä]+)\s+(\d{4})")


def vorinstanz_datum(vi):
    for m in DATUM.finditer(vi[:260]):
        mo = MONATE.get(m.group(2).lower())
        if mo:
            try:
                return date(int(m.group(3)), mo, int(m.group(1))).isoformat()
            except ValueError:
                pass
    return None


def kosten(disp):
    m = re.search(r"(?:Gerichtskosten|frais judiciaires|spese giudiziarie)[^.]{0,80}?(?:Fr\.|CHF)?\s*([\d'’ ]{3,9})\s*(?:\.--|\.–|fr\.|Fr\.|franchi|francs)?", disp, re.I)
    if not m:
        return None
    try:
        v = int(re.sub(r"[^\d]", "", m.group(1)))
        return v if 100 <= v <= 100000 else None
    except ValueError:
        return None


def gericht_vi(vi):
    v = vi.lower()
    for key, rx in (("ZH", r"zürich|zurich"), ("BE", r"\bbern|berne"), ("LU", r"luzern|lucerne"), ("UR", r"\buri\b"), ("SZ", r"schwyz"),
                    ("OW", r"obwalden"), ("NW", r"nidwalden"), ("GL", r"glarus"), ("ZG", r"\bzug\b|zoug"), ("FR", r"freiburg|fribourg"),
                    ("SO", r"solothurn|soleure"), ("BS", r"basel-stadt|bâle-ville|basilea città"), ("BL", r"basel-landschaft|bâle-campagne"),
                    ("SH", r"schaffhausen"), ("AR", r"appenzell ausserrhoden"), ("AI", r"appenzell innerrhoden"), ("SG", r"st\. gallen|saint-gall"),
                    ("GR", r"graubünden|grisons|grigioni"), ("AG", r"aargau|argovie"), ("TG", r"thurgau|thurgovie"), ("TI", r"ticino|tessin"),
                    ("VD", r"vaud|waadt"), ("VS", r"valais|wallis"), ("NE", r"neuchâtel|neuenburg"), ("GE", r"genève|genf|ginevra"), ("JU", r"jura")):
        if re.search(rx, v[:260]):
            return key
    return None


# ---------- Entschädigung in Monatslöhnen (336a / 337c Abs. 3) ----------
MON = re.compile(r"(\d+(?:[.,]\d+)?|ein(?:en|em|es)?|eineinhalb|anderthalb|zwei(?:einhalb)?|drei(?:einhalb)?|vier(?:einhalb)?|fünf|sechs|un|une|deux|trois|quatre|cinq|six|una|uno|due|tre|quattro|cinque|sei)"
                 r"(?:\s+(?:et demi|e mezzo|und einem halben))?\s+(?:Monatsl[öo]hne?n?|Monatsgeh[äa]lter\w*|Monatssal[äa]r\w*|mois de salaire|salaires? mensuels?|mensilit[àa]|salari mensili)", re.I)


def zahl(s):
    s = s.lower().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return ZAHL.get(s)


def entschaedigung(rec):
    kand = []
    for satz in rec.get("saetze", []):
        if not re.search(r"336a|337c|Entschädigung|indemnit|indennit|Strafe|pénal|penal", satz, re.I):
            continue
        for m in MON.finditer(satz):
            v = zahl(m.group(1))
            if v and 0.5 <= v <= 6:
                kand.append(v)
    return kand


def main():
    rows = lade("roh.jsonl.gz")
    texte = {r["ref"]: r["text"] for r in lade("texte.jsonl.gz")}
    korr = {}
    kp = os.path.join(D, "korrekturen.json")
    if os.path.exists(kp):
        korr = json.load(open(kp, encoding="utf-8"))
    out = []
    for r in rows:
        r["_text"] = texte.get(r["ref"], "")
        r["dispositiv"] = dispositiv(r)
        e = ergebnis(r["dispositiv"])
        ro = rollen(r)
        vi_d = vorinstanz_datum(r.get("vorinstanz", ""))
        rec = {"ref": r["ref"], "date": r["date"], "lang": r["lang"], "gegenstand": r.get("gegenstand", ""),
               "ergebnis": e, "beschwerde_von": ro["beschwerde_von"], "beide": ro["beide"], "themen": themen(r),
               "kanton": gericht_vi(r.get("vorinstanz", "")), "vorinstanz_datum": vi_d,
               "dauer_monate": None, "kosten": kosten(r.get("dispositiv", "")), "entsch_kand": entschaedigung(r)}
        if vi_d and r["date"]:
            d0, d1 = date.fromisoformat(vi_d), date.fromisoformat(r["date"])
            m = (d1 - d0).days / 30.44
            rec["dauer_monate"] = round(m, 1) if 0 < m < 60 else None
        rec.update(korr.get(r["ref"], {}))
        out.append(rec)
    json.dump({"stand": date.today().isoformat(), "urteile": out}, open(os.path.join(D, "urteile.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    # Kurzbericht
    from collections import Counter
    print(len(out), "Urteile")
    print("Ergebnis:", Counter(x["ergebnis"] for x in out))
    print("Beschwerde von:", Counter(x["beschwerde_von"] for x in out))
    print("Themen:", Counter(t for x in out for t in x["themen"]))
    print("ohne Thema:", sum(1 for x in out if not x["themen"]))
    print("Kanton:", Counter(x["kanton"] for x in out).most_common(30))
    print("mit Dauer:", sum(1 for x in out if x["dauer_monate"]), "mit Kosten:", sum(1 for x in out if x["kosten"]), "mit Entsch.-Kandidaten:", sum(1 for x in out if x["entsch_kand"]))


if __name__ == "__main__":
    main()
