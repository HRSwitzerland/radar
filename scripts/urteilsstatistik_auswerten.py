"""Wertet die Rohdaten der Urteils-Statistik aus (data/urteilsstatistik/roh.jsonl.gz, texte.jsonl.gz)
und schreibt data/urteilsstatistik/urteile.json (ein Eintrag pro Urteil mit Ergebnis, Rollen, Themen,
Entschädigung, Dauer, Kosten). Manuelle Korrekturen: data/urteilsstatistik/korrekturen.json.

Aufruf: python3 scripts/urteilsstatistik_auswerten.py
"""
import gzip
import urteilsstatistik_entsch as ENT, json, os, re, sys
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


DISP2 = re.compile(r"(?:erkennt|verfügt|beschliesst|beschließt|prononce|d[ée]cide|ordonne|pronuncia|decide|dispone|ordina)[^:\n.]{0,80}:\s*(?=\s*1\.)", re.I)


def dispositiv(rec):
    t = rec.get("_text", "")
    ms = list(DISP.finditer(t))
    if ms:
        return re.sub(r"\s+", " ", t[ms[-1].end():ms[-1].end() + 900]).strip()
    tail_start = int(len(t) * 0.5)
    ms = list(DISP2.finditer(t, tail_start))
    if ms:
        return re.sub(r"\s+", " ", t[ms[-1].end():ms[-1].end() + 900]).strip()
    return rec.get("dispositiv", "")


def ergebnis(disp):
    MON_RX = r"(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)"
    d = disp[:600].lower()
    teile = [x.lower() for x in re.split(r"(?:^|\s)\d{1,2}\.\s+(?!" + MON_RX + r")(?=[A-ZÀ-ÜÉ])", " " + disp[:600])]
    teile = [x for x in teile if x.strip()][:5]
    rel = [x for x in teile if re.search(r"beschwerde|berufung|recours|ricorso|retrait|rückzug|abgeschrieben|rayée|stralciat", x)
           and not re.search(r"unentgeltlich|assistance judiciaire|assistenza giudiziaria|gesuch um|requête|domanda di", x)]
    rel = [x for x in rel if not re.search(r"vereinigt|jointes|riunit", x)]
    haupt = [x for x in rel if not re.search(r"subsidiäre verfassungsbeschwerde|recours constitutionnel subsidiaire|ricorso sussidiario|staatsrechtliche beschwerde|recours de droit public|ricorso di diritto pubblico", x)]
    VERB = r"gutgeheissen|abgewiesen|nicht eingetreten|\badmis|rejet|irrecevable|accolt|respint|inammissibil"
    ergeb = [x for x in haupt if re.search(VERB, x)]
    if len(ergeb) >= 2:
        return "kreuz"
    d1 = (haupt or rel or teile or [d])[0]
    if re.search(r"abgeschrieben|rayée? du rôle|stralciat|gegenstandslos|sans objet|privo di oggetto|retrait du recours|Rückzug", d1):
        return "abgeschrieben"
    teil = re.search(r"teilweise gutgeheissen|partiellement admis|parzialmente accolt|teilweise gutgeheißen", d1)
    gut = re.search(r"gutgeheissen|gutgeheißen|\badmis\b|\badmise\b|\badmet\b|accolt", d1)
    ab = re.search(r"abgewiesen|rejet[ée]|rejette|respint", d1)
    nicht = re.search(r"nicht eingetreten|irrecevable|inammissibil|non entr|n'entre pas en mati[èe]re|pas entr[ée] en mati[èe]re", d1)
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
FORM = re.compile(r"(?:Banque|Bank|Banca|Hôpital|Spital|Ospedale|Clinique|Klinik|Clinica|Hotel|Hôtel|Restaurant)\s+[A-Z]{1,2}\.?_{3,}|_{3,}\s*,?\s*(?:[A-Za-zÀ-ÿ&.\-]+\s){0,3}(Ltd\.?|AG|SA|S\.A\.|GmbH|Sàrl|S\.à r\.l\.|Sagl|SAGL|Ltd|Inc|LLC|KG|Stiftung|Fondation|Fondazione|Verein|Association|Associazione|Genossenschaft|Coopérative|Cooperativa|Holding|AG\.|SE)\b|"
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
    L = r"([A-Z]{1,2})\.?_{3,}"
    for rx, (r1, r2) in (
            (L + r"[^.]{0,80}?\b(?:arbeitete|war|ist|wurde)\b[^.]{0,90}?\b(?:bei|für|von)\b\s+(?:der|dem|die|den|einer|einem)?\s*(?:[A-ZÄÖÜ][\wäöü-]*\s){0,3}" + L, ("AN", "AG")),
            (L + r"[^.]{0,60}?\bstellte\b[^.]{0,60}?" + L, ("AG", "AN")),
            (L + r"[^.]{0,60}?\b(?:a été|avait été|fut|est) (?:engagée?|employée?|embauchée?|recrutée?)\b[^.]{0,80}?\b(?:par|chez|auprès de)\b\s+(?:la|le|l'|les)?\s*(?:[A-Z][\wéè-]*\s){0,3}" + L, ("AN", "AG")),
            (L + r"[^.]{0,60}?\b(?:a engagé|a employé|a embauché|engage|emploie)\b[^.]{0,40}?" + L, ("AG", "AN")),
            (L + r"[^.]{0,60}?\b(?:a travaillé|travaillait|était employée?)\b[^.]{0,90}?\b(?:pour|chez|auprès de|au service de|pour le compte de|à|au sein de)\b\s+(?:la|le|l'|les)?\s*(?:[A-Z][\wéè-]*\s){0,3}" + L, ("AN", "AG")),
            (L + r"[^.]{0,60}?\b(?:è stat[oa] assunt[oa]|lavorava|ha lavorato|era impiegat[oa])\b[^.]{0,90}?\b(?:da|per|presso|alle dipendenze di)\b\s+(?:la|il|lo|l')?\s*(?:[A-Z][\wàè-]*\s){0,3}" + L, ("AN", "AG")),
            (L + r"[^.]{0,60}?\bha assunto\b[^.]{0,40}?" + L, ("AG", "AN"))):
        for m in re.finditer(rx, text[:12000]):
            if m.group(1) != m.group(2):
                rolle.setdefault(m.group(1), r1)
                rolle.setdefault(m.group(2), r2)
            break
    for rx, rr in ((r"\b(?:Arbeitgeberin|Arbeitgeber|Arbeitgeberfirma|employeuse|employeur|datrice di lavoro|datore di lavoro)\s+(?:\w+\s)?" + L, "AG"),
                   (r"\b(?:Arbeitnehmerin|Arbeitnehmer|Angestellte|Angestellter|employée|employé|travailleuse|travailleur|lavoratrice|lavoratore|dipendente)\s+" + L, "AN")):
        for m in re.finditer(rx, text[:12000]):
            rolle.setdefault(m.group(1), rr)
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
    if not r_bf and re.search(r"Sindacat|Gewerkschaft|Syndicat|Erben des|hoirs de|eredi", bf):
        r_bf = "AN"
        r_bg = r_bg or "AG"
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
    ("bonus", r"Bonus|Gratifikation|gratification|tredicesima|13\. Monatslohn|13e salaire|Provision\b|commission sur", ["322a", "322b", "322c", "322d"]),
    ("lohn", r"Lohnforderung|Lohn\b|salaire|salario|Mindestlohn|salaire minimum", ["322", "323", "323b"]),
    ("lohnfortzahlung", r"Lohnfortzahlung|Krankheit|maladie|malattia|incapacité de travail|Arbeitsunfähigkeit|perte de gain|Taggeld", ["324a", "324b"]),
    ("ferien", r"Ferien|vacances|vacanze", ["329a", "329c", "329d"]),
    ("persoenlichkeit", r"Persönlichkeit|Mobbing|harcèlement|mobbing|molestie|Belästigung|personnalité|personalità", ["328", "328b"]),
    ("gleichstellung", r"Gleichstellung|Diskriminierung|égalité|discrimination|parità|discriminazione|Lohngleichheit", []),
    ("massenentlassung", r"Massenentlassung|licenciement collectif|licenziamento collettivo|Sozialplan|plan social", ["335d", "335e", "335f", "335g", "335h", "335i", "335j", "335k"]),
]


TEXT_RX = {  # spezifische Begriffe, die im Volltext gezählt werden (generische wie «Lohn» nicht)
    "fristlos": r"fristlos|licenciement imm[ée]diat|avec effet imm[ée]diat|licenziamento immediato|con effetto immediato",
    "missbraeuchlich": r"missbräuchlich|licenciement abusif|congé abusif|résiliation abusive|licenziamento abusivo|disdetta abusiva",
    "sperrfrist": r"Sperrfrist|temps inopportun|tempo inopportuno",
    "ueberstunden": r"Überstunden|Überzeit|heures supplémentaires|ore supplementari|lavoro straordinario",
    "konkurrenzverbot": r"Konkurrenzverbot|prohibition de concurrence|non-concurrence|divieto di concorrenza",
    "zeugnis": r"Arbeitszeugnis|certificat de travail|certificato di lavoro",
    "bonus": r"\bBonus|Gratifikation|gratification|tredicesima|13e salaire|13\. Monatslohn",
    "lohnfortzahlung": r"Lohnfortzahlung|Krankentaggeld|incapacité de travail|Arbeitsunfähigkeit|incapacità lavorativa",
    "ferien": r"Ferienlohn|Ferienanspruch|Ferientage|droit aux vacances|indemnité de vacances|vacances non prises|giorni di vacanza",
    "persoenlichkeit": r"Mobbing|harcèlement|molestie|sexuelle Belästigung|atteinte à la personnalité|Persönlichkeitsverletzung",
    "gleichstellung": r"Gleichstellungsgesetz|\bGlG\b|\bLEg\b|\bLPar\b|Lohngleichheit|discrimination salariale",
    "massenentlassung": r"Massenentlassung|licenciement collectif|licenziamento collettivo",
    "gav": r"Gesamtarbeitsvertrag|\bGAV\b|convention collective|\bCCT\b|contratto collettivo|\bCCL\b",
}


def themen(rec):
    g = rec.get("gegenstand", "")
    arts = rec.get("art", {})
    t = rec.get("_text", "")
    out = []
    for key, rx, artlist in THEMEN:
        n_txt = len(re.findall(TEXT_RX[key], t, re.I)) if key in TEXT_RX else 0
        if re.search(rx, g, re.I) or sum(arts.get(a, 0) for a in artlist) >= 3 or n_txt >= 5:
            out.append(key)
    if re.search(r"Gesamtarbeitsvertrag|convention collective|contratto collettivo|GAV|CCT|CCL", g) or len(re.findall(TEXT_RX["gav"], t)) >= 6:
        out.append("gav")
    if "sperrfrist" in out and "missbraeuchlich" in out and not re.search(r"missbräuchlich|abusi", g, re.I):
        out.remove("missbraeuchlich")
    return out


def verfahrensfall(rec, erg):
    """Rein prozessuale Erledigung (Kostenvorschuss, Rückzug, Frist, Streitwert, Begründungsmangel)."""
    g = rec.get("gegenstand", "")
    if erg == "abgeschrieben":
        return True
    if re.search(r"Kostenvorschuss|avance de frais|anticipo|Rückzug|retrait|ritiro|verspätet|tardi|unentgeltliche Rechtspflege|assistance judiciaire|Fristwiederherstellung|restitution", g, re.I):
        return True
    return erg == "nicht_eingetreten" and len(rec.get("_text", "")) < 9000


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
    m = re.search(r"(?:Gerichtskosten|Gerichtsgebühr|frais judiciaires|émolument judiciaire|spese giudiziarie|tassa di giustizia)[^.]{0,80}?(?:Fr\.|CHF)?\s*([\d'’ ]{3,9})\s*(?:\.--|\.–|fr\.|Fr\.|franchi|francs)?", disp, re.I)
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


MITT = re.compile(r"(?:wird den Parteien|est communiqué(?:e)? aux (?:parties|mandataires des parties)|Communique le présent arrêt aux (?:parties|mandataires des parties)|è comunicat[ao] (?:alle parti|ai patrocinatori delle parti))(?:,)?\s*(?:und|et|e)\s*(?:dem|der|à la|au|aux|al|alla|all')?\s*([^\n]{5,220}?)(?:\s+schriftlich mitgeteilt|\.\s|\s*\(|,\s*(?:dem|der|à|au|al)\s+(?:Bundesamt|Office|Ufficio))", re.I)
VI_TXT = re.compile(r"(?:Beschwerde gegen|Beschwerden gegen|recours contre|recours en matière civile contre|ricorso contro|ricorsi contro)\s[^\n]{10,300}", re.I)


def vi_fallback(r):
    t = r.get("_text", "")
    vi = r.get("vorinstanz", "") or ""
    if len(vi) < 20 or not re.search(r"\d{4}", vi[:260]):
        m = VI_TXT.search(t[:6000])
        if m:
            vi = m.group(0)
    m = MITT.search(re.sub(r"\s+", " ", t[-2500:]))
    gericht = m.group(1).strip() if m else ""
    return vi, gericht


def main():
    rows = lade("roh.jsonl.gz")
    texte = {r["ref"]: r["text"] for r in lade("texte.jsonl.gz")}
    korr = {}
    kp = os.path.join(D, "korrekturen.json")
    if os.path.exists(kp):
        korr = json.load(open(kp, encoding="utf-8"))
    out = []
    for r in rows:
        if re.search(r"Werklohn|Mäkler|courtage|rente de veuve|contrat d'entreprise|Werkvertrag", r.get("gegenstand", ""), re.I):
            continue
        r["_text"] = texte.get(r["ref"], "")
        r["dispositiv"] = dispositiv(r)
        e = ergebnis(r["dispositiv"])
        if e == "unklar":
            tail = re.sub(r"\s+", " ", r["_text"][-1600:])
            m = re.search(r"(?:^|\s)1\.\s", tail)
            if m:
                e = ergebnis(tail[m.start():])
        ro = rollen(r)
        vi_txt, gericht = vi_fallback(r)
        vi_d = vorinstanz_datum(vi_txt)
        rec = {"ref": r["ref"], "date": r["date"], "lang": r["lang"], "gegenstand": r.get("gegenstand", ""),
               "ergebnis": e, "beschwerde_von": ro["beschwerde_von"], "beide": ro["beide"], "themen": themen(r),
               "kanton": gericht_vi(gericht) or gericht_vi(vi_txt), "vorinstanz": gericht[:160], "vi_text": re.sub(r"\s+", " ", vi_txt)[:320], "vorinstanz_datum": vi_d,
               "dauer_monate": None, "kosten": kosten(r.get("dispositiv", "")), "entsch_kand": entschaedigung(r),
               "verfahren": verfahrensfall(r, e), "laenge": len(r["_text"])}
        if vi_d and r["date"]:
            d0, d1 = date.fromisoformat(vi_d), date.fromisoformat(r["date"])
            m = (d1 - d0).days / 30.44
            rec["dauer_monate"] = round(m, 1) if 0 < m < 60 else None
        th = rec["themen"]
        fb = "337c" if "fristlos" in th else "336a" if ("missbraeuchlich" in th or "sperrfrist" in th) else "glg" if "gleichstellung" in th else None
        b, _ = ENT.bestes(r["_text"], fb) if (fb or re.search(r"336a|337c", r["_text"])) else (None, [])
        rec["entsch"] = {"art": b["art"], "mt": b["v"], "quelle": "auto"} if b else None
        rec["merkmale"] = ENT.merkmale(r["_text"])
        rec.pop("entsch_kand", None)
        k_ = dict(korr.get(r["ref"], {}))
        mp_ = k_.pop("merkmale_patch", None)
        rec.update(k_)
        if mp_:
            rec["merkmale"] = {**(rec.get("merkmale") or {}), **mp_}
        out.append(rec)
    json.dump({"stand": date.today().isoformat(), "urteile": out}, open(os.path.join(D, "urteile.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    # Kurzbericht
    from collections import Counter
    print(len(out), "Urteile")
    print("Ergebnis:", Counter(x["ergebnis"] for x in out))
    print("Beschwerde von:", Counter(x["beschwerde_von"] for x in out))
    print("Themen:", Counter(t for x in out for t in x["themen"]))
    print("Verfahrensfälle:", sum(1 for x in out if x["verfahren"]), Counter(x["ergebnis"] for x in out if x["verfahren"]))
    print("ohne Thema:", sum(1 for x in out if not x["themen"]))
    print("Kanton:", Counter(x["kanton"] for x in out).most_common(30))
    print("Entschädigung:", Counter((x["entsch"] or {}).get("art") for x in out if x.get("entsch")), sum(1 for x in out if x.get("entsch")))
    print("mit Dauer:", sum(1 for x in out if x["dauer_monate"]), "mit Kosten:", sum(1 for x in out if x["kosten"]))


if __name__ == "__main__":
    main()
