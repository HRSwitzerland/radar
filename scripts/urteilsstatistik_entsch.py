"""Automatische Erkennung der zugesprochenen Entschädigung (in Monatslöhnen) nach Art. 336a OR,
Art. 337c Abs. 3 OR und Art. 5 GlG aus dem Urteilstext. Wird von urteilsstatistik_auswerten.py genutzt."""
import re

WORT = {"un": 1, "une": 1, "ein": 1, "einen": 1, "einem": 1, "uno": 1, "una": 1, "un'": 1,
        "deux": 2, "zwei": 2, "due": 2, "trois": 3, "drei": 3, "tre": 3, "quatre": 4, "vier": 4, "quattro": 4,
        "cinq": 5, "fünf": 5, "cinque": 5, "six": 6, "sechs": 6, "sei": 6,
        "demi": 0.5, "halben": 0.5, "mezzo": 0.5, "anderthalb": 1.5, "eineinhalb": 1.5, "zweieinhalb": 2.5, "dreieinhalb": 3.5,
        "viereinhalb": 4.5, "fünfeinhalb": 5.5}
NUM = r"(\d(?:[.,]\d{1,2})?|" + "|".join(sorted(WORT, key=len, reverse=True)).replace("'", "'") + r")"
MON = re.compile(r"(?<![\w])" + NUM + r"(\s+et\s+demi|\s+e\s+mezzo)?\s*(?:mois(?:\s+(?:de|du)\s+(?:son\s+|leur\s+)?salaire)?|Monatsl[öo]hne?n?|Monatsgeh[äa]lt(?:er|ern)?|Monatssal[äa]r(?:e|en)?|mensilit[àa]|salari\s+mensili|mesi\s+di\s+salario)", re.I)
KW = re.compile(r"336a|337c|art\.\s*5\s*(?:al\.|Abs\.|cpv\.)?\s*\d?\s*(?:LEg|GlG|LPar)|Entschädigung|indemnit|indennit|pénalité|Pönale|Strafzahlung", re.I)
VERWEIS = re.compile(r"fixera librement|peut (?:condamner|allouer|accorder)|le juge peut|kann (?:das Gericht |der Richter )?.{0,40}zusprechen|large pouvoir d.appréciation|pouvoir d.appréciation|Ermessen (?:des|der) |può (?:riconoscere|assegnare)|arrêts? \d|\barrêt [A-Z0-9]|sentenz|Urteile? \d|Urteil [0-9]|\bBGE\b|\bATF\b|casuistique|précédent|Kasuistik|jurisprudence|Rechtsprechung|giurisprudenza|témoin|Zeug(?:e|in)|testimon|plus d'un mois|mehr als (?:einen|ein) Monat|le plus souvent|in der Regel|d'ordinaire", re.I)
GESETZ = re.compile(r"maximum correspondant|un maximum|Sont réservés|En cas de congé abusif au sens|doit faire opposition|au maximum|überschreiten|nicht übersteig|ne peut (?:toutefois )?(?:pas )?(?:dépasser|excéder)|sans (?:toutefois )?(?:dépasser|excéder)|n'excéd|au plus\b|maximum (?:de|légal)|nicht übersteigen|höchstens|maximal|bis zu sechs|bis maximal|non può (?:superare|eccedere)|al massimo|fino a sei|pouvant atteindre|jusqu'à six|plafon", re.I)
ANTRAG = re.compile(r"^\s*(?:Paiement|Zahlung|Pagamento)\b|»|envisager|^\s*«|«\s*Condamner|\bCondamner [A-Z]|conclu\b|justifierait|rechtfertigen würde|giustificherebbe|acte déposé|a assigné|ouvert action|saisi le Tribunal|a introduit|Klage (?:ein|erhob)|erhob .{0,40}Klage|reichte .{0,60}Klage|rivendicat|reclamat|chiest[oa]|convenuto in giudizio|petizione|Klagebegehren|Rechtsbegehren|Berufungsanträge|tendant|de l'avis de|revêtirait|ouvrirait|\bserait\b|wäre\b|würde|sarebbe|\\w+rebbe\\b|pourrait|könnte|potrebbe|conclu(?:ait|ant|t|ent|aient|sions)|réclam|requiert|requis|requérai|demandai|a demandé|demande que|demandant|prétend|soutient|fait valoir|estime|selon (?:elle|lui|la recourante|le recourant)|devrait|aurait dû|reproche|critique|sollicit|verlangt|beantragt|zuzusprechen|geltend|fordert|rügt|macht .{0,40} geltend|chiesto|chiede|domand|postul|pretend|sostiene|propos|offert|offr", re.I)
POS = re.compile(r"correspond|équival|représent|abouti|entsprechend|corrispondent|calcul|portant|allou|fix(?:é|e|ant|ait|er)|arrêt[ée]|confirm|accord|octroy|condamn|retenu|réduit|ramen|port[ée] (?:l'indemnité|à)|astreint|due?\b|justifi|approprié|équitable|zugesprochen|festgesetzt|festgelegt|bestätigt|verpflichtet|herabgesetzt|reduziert|angemessen|sprach|gewährt|bemessen|riconosc|fissat|concess|accordat|confermat|condannat|ridott|stabilit|attribuit", re.I)
PERSON = re.compile(r"\b(?:par année|pro Dienstjahr|pro Jahr|per anno|concurrence|Konkurrenz|concorrenza|peine conventionnelle|Konventionalstrafe|pena convenzionale|Gesamtarbeitsvertrag|CCT|CCL|GAV|indemnité de départ|Abgangsentschädigung|severance|Ferien|vacances|vacanze|délai de congé|Kündigungsfrist|337c al\. 1|337c Abs\. 1|al\. 1 CO\)|art\. 49|Genugtuung|tort moral|torto morale)", re.I)


def zahl(s, halb=False):
    s = s.lower()
    v = WORT.get(s)
    if v is None:
        try:
            v = float(s.replace(",", "."))
        except ValueError:
            return None
    return v + (0.5 if halb else 0)


def saetze(t):
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\b(art|Art|al|Abs|cpv|let|lit|ch|Ziff|n|no|consid|E|ATF|BGE|p|S|cf|vgl|resp|bzw|Fr|fr|Me|Dr|ss|ff|s|act|op|cit|lett|cons|Mio|Prof|lic|iur|sel|Nr|bzw|ca|env|etc)\.", r"\1§", t)
    t = re.sub(r"(\d)\.(\d)", r"\1§\2", t)
    return [x.replace("§", ".") for x in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-ÜÉ«\"(])", t)]


def art_aus(s, fallback=None):
    if re.search(r"337c", s):
        return "337c"
    if re.search(r"336a", s):
        return "336a"
    if re.search(r"LEg|GlG|LPar|discrimin|Diskrimin", s, re.I):
        return "glg"
    if re.search(r"injustifi|immédiat|fristlos|immediat|ungerechtfertigt", s, re.I):
        return "337c"
    if re.search(r"abusi|missbräuch", s, re.I):
        return "336a"
    return fallback


RECHT = re.compile(r"\bEN DROIT\b|\bE N D R O I T\b|Considérant en droit|considérant en droit|\bEn droit\s*:|\bErwägungen\s*:?|\bErwägung(?:en)?\b\s+\d|Das Obergericht zieht in Erwägung|in Erwägung, dass|Considerando in diritto|in diritto\s*:|\bDiritto\b")
NAH = re.compile(r"Entschädigung|indemnit|indennit|Pönale|Strafzahlung|pénalité|337c (?:al\.|Abs\.|cpv\.) 3|336a|LEg|GlG|LPar", re.I)


GERICHT_SUBJ = re.compile(r"\b(?:Tribunal|tribunal|premiers? juges?|première juge|Cour|cour cantonale|Arbeitsgericht|Vorinstanz|Erstinstanz|Pretor[ae]?|Pretura|Zivilgericht|Bezirksgericht|Einzelgericht|Einzelrichter\w*|Gericht|giudice|Giudice)\b")


def kandidaten(text, fallback_art=None, kantonal=False):
    out = []
    grenze = 0
    if kantonal:
        m0 = RECHT.search(text)
        if m0 and m0.start() < len(text) * 0.85:
            grenze = len(saetze(text[:m0.start()]))
    ss = saetze(text)
    n = len(ss)
    for i, s in enumerate(ss):
        if len(s) > (600 if kantonal else 900) or not KW.search(s):
            continue
        ms = list(MON.finditer(s))
        if not ms:
            continue
        if VERWEIS.search(s):
            continue
        if PERSON.search(s) and not re.search(r"336a|337c al\. 3|337c Abs\. 3|LEg|GlG", s):
            continue
        if GESETZ.search(s) and not re.search(r"fix[ée]e?s? à|allou|arrêt[ée]|zugesprochen|festgesetzt|riconosciut|fissat|confirm|bestätigt", s, re.I):
            continue
        gesetz = bool(GESETZ.search(s)) and not re.search(r"soit le maximum|au maximum légal|fixée au maximum|d\.h\. das Maximum|also das Maximum|ossia il massimo", s, re.I)
        if i < grenze and not GERICHT_SUBJ.search(s):
            continue  # Sachverhalt: nur Feststellungen von Gerichten, keine Parteistandpunkte
        antrag = bool(ANTRAG.search(re.sub(r"pouv\w+ (?:en outre |encore |donc |ainsi )?prétendre|peut prétendre|pouvait réclamer|a droit|avait droit|Anspruch hat|hatte Anspruch|ha diritto|aveva diritto", "", s)))
        pos = bool(POS.search(s))
        if len(ms) > 1:  # mehrere Monatsangaben: die dem Entschädigungs-Stichwort nächste nehmen
            kws = [k.start() for k in NAH.finditer(s)]
            if kws:
                ms = [min(ms, key=lambda mm: min(abs(mm.start() - k) for k in kws))]
        for m in ms:
            v = zahl(m.group(1), bool(m.group(2)) or bool(re.match(r"\s*(?:de salaire\s*)?et demi|\s*e mezzo", s[m.end():m.end() + 20])))
            if v is None or not (0 < v <= 6):
                continue
            if gesetz and v == 6:
                continue
            if re.match(r"\s*(?:d['’]|de (?!salaire|son salaire)|du (?!salaire)|d'absence|di (?!salario))", s[m.end():m.end() + 25]) and not re.search(r"salaire|Monatsl|salari|mensilit|Monatsgeh", m.group(0), re.I):
                continue  # «six mois d'absence», «deux mois de délai»: keine Monatslöhne
            if re.match(r"\s*(?:brut|net|brutto|netto)?\s*(?:von|de|di|à|a)\s*(?:CHF|Fr\.|fr\.|francs)", s[m.end():m.end() + 25]):
                continue  # «einem Monatslohn von Fr. …» ist ein Lohnbetrag, keine Anzahl
            # «un peu plus d'un mois» / «environ» -> Näherung
            vor = s[max(0, m.start() - 30):m.start()].lower()
            if re.search(r"un peu plus d|knapp über|etwas mehr als|poco più d", vor):
                v += 0.1
            if re.search(r"un peu moins d|knapp|etwas weniger als|poco meno d|presque|quasi|près de", vor):
                v -= 0.2
            out.append({"i": i, "rel": i / max(n, 1), "v": round(v, 1), "antrag": antrag, "pos": pos,
                        "art": art_aus(s, fallback_art), "satz": s[:400]})
    return out


def bestes(text, fallback_art=None, kantonal=False):
    """Letzte Feststellung eines Gerichts (nicht Antrag, nicht Gesetzeszitat)."""
    k = kandidaten(text, fallback_art, kantonal)
    gut = [x for x in k if x["pos"] and not x["antrag"] and x["art"]]
    if not gut:
        return None, k
    return gut[-1], k


# ---------- Fallmerkmale für den Entschädigungs-Schätzer ----------
JAHR = r"((?:19[5-9]\d|20[0-2]\d))"
START = re.compile(r"(?:engag[ée]+|embauch[ée]+|angestellt|eingestellt|in die Dienste|entr[ée]+ (?:au|à son) service|a commencé (?:à travailler|son activité)|"
                   r"(?:hat|ist) .{0,40}?(?:Stelle|Arbeit) angetreten|arbeitete (?:seit|ab)|assunt[oa]|alle (?:sue )?dipendenze (?:di .{0,40}?)?(?:dal|dall')|"
                   r"travaill(?:e|ait) (?:depuis|dès)|lavora(?:va)? (?:dal|dall'))[^.]{0,90}?(?:depuis|dès|à partir|le|du|seit|ab|per|am|vom|im|dal|il|nel|l')\s[^.]{0,25}?" + JAHR, re.I)
ENDE = re.compile(r"(?:licenci|résili|congé|kündig|Kündigung|entlass|licenzi|disdett)[^.]{0,120}?" + JAHR, re.I)
ALTER = re.compile(r"(?:âgée? de|im Alter von|age de|di anni|all'età di|età di)\s*(\d{2})\s*(?:ans|Jahren|anni)|(\d{2})[- ]?jährig|(\d{2}) ans(?:,| au moment| lors)", re.I)
GEB = re.compile(r"(?:née?|geboren|Jahrgang|nat[oa])\s[^.]{0,20}?" + JAHR, re.I)
ANC = re.compile(r"(\d{1,2}(?:[.,]5)?)\s*(?:ans|années|Jahre|Dienstjahre|anni)\s*(?:de service|d'ancienneté|d'activité|de travail|Dienst|im Betrieb|Betriebszugehörigkeit|di servizio|di attività|di lavoro)", re.I)
LOHN = re.compile(r"(?:salaire mensuel(?: brut| net)?|Monatslohn|Monatsgehalt|monatliche[nr]? (?:Brutto|Netto)?lohn|salario mensile(?: lordo| netto)?)[^.\d]{0,40}?(\d{1,3}(?:['’ ]\d{3})+|\d{4,6})", re.I)

FAKTOREN = {
    "rache": r"représailles|Rachekündigung|congé-représailles|ritorsiv|Vergeltung|336 al\. 1 let\. d|336 Abs\. 1 lit\. d",
    "krankheit": r"incapacité de travail|Arbeitsunfähigkeit|maladie|Krankheit|incapacità lavorativa|malattia|burn-?out|dépression|Depression",
    "schwanger": r"grossesse|Schwangerschaft|gravidanza|maternité|Mutterschaft",
    "gewerkschaft": r"syndica|Gewerkschaft|représentant du personnel|Personalvertret|sindaca|commission du personnel",
    "persoenlichkeit": r"harcèlement|Mobbing|atteinte à la personnalité|Persönlichkeitsverletzung|molestie|humili|demütig|blâm",
    "mitverschulden": r"faute concomitante|Mitverschulden|colpa concomitante|Selbstverschulden|faute de l.employée?\\b|faute du travailleur",
    "verdacht": r"soupçon|Verdacht|sospett|accusation|Vorwurf|vol\b|Diebstahl|furto",
    "anhoerung": r"sans (?:l'|avoir )?entendu|sans avertissement|ohne Anhörung|ohne Verwarnung|keine Verwarnung|senza (?:essere )?sentit|senza avvertimento|brutal|brusque|abrupt|brüsk",
}


def merkmale(text):
    t = re.sub(r"\s+", " ", text)
    kopf = t[:int(len(t) * 0.6)] if len(t) > 6000 else t
    out = {}
    m = START.search(kopf)
    s_j = int(m.group(1)) if m else None
    e_j = None
    if m:
        for m2 in ENDE.finditer(kopf, m.end()):
            j = int(m2.group(1))
            if s_j <= j <= s_j + 45:
                e_j = j
                break
    m = ANC.search(kopf)
    if m:
        out["dienstjahre"] = float(m.group(1).replace(",", "."))
    elif s_j and e_j:
        out["dienstjahre"] = float(e_j - s_j)
    m = ALTER.search(kopf)
    if m:
        a = int(next(g for g in m.groups() if g))
        if 16 <= a <= 70:
            out["alter"] = a
    elif e_j:
        m = GEB.search(kopf)
        if m and 16 <= e_j - int(m.group(1)) <= 70:
            out["alter"] = e_j - int(m.group(1))
    if "alter" in out and out.get("dienstjahre") is not None and out["dienstjahre"] > out["alter"] - 14:
        out.pop("dienstjahre")  # unplausibel (mehr Dienstjahre als möglich)
    m = LOHN.search(kopf)
    if m:
        v = int(re.sub(r"\D", "", m.group(1)))
        if 1500 <= v <= 60000:
            out["lohn"] = v
    out["jahr_kuendigung"] = e_j
    out["faktoren"] = [k for k, rx in FAKTOREN.items() if len(re.findall(rx, t, re.I)) >= (2 if k in ("krankheit", "verdacht", "rache", "persoenlichkeit", "gewerkschaft") else 1)]
    return out

# ---------- Entschädigung nur in Franken: über den Monatslohn in Monatslöhne umrechnen ----------
CHF_AMT = re.compile(r"(?:CHF|Fr\.|SFr\.)\s?(\d{1,3}(?:['’ ]\d{3})+|\d{3,6})(?:[.,]\d{2})?|(\d{1,3}(?:['’ ]\d{3})+|\d{3,6})(?:[.,]\d{2})?\s?(?:fr\.|francs|CHF|Franken)", re.I)
CHF_KW = re.compile(r"indemnit[ée]s?\s(?:pour (?:licenciement|congé|résiliation)|(?:fondée |basée )?(?:sur|selon|au sens de|en vertu de) l'art(?:icle)?\.? 33[67]|de l'art\.? 33[67])|"
                    r"336a|337c (?:al\.|Abs\.|cpv\.) ?3|Entschädigung (?:gemäss|nach|wegen|aus|im Sinne von) (?:Art\. ?)?33[67]|"
                    r"Entschädigung wegen (?:missbräuchlicher|ungerechtfertigter)|Pönale|pénalité|"
                    r"indennit[àa] (?:per (?:licenziamento|disdetta)|ai sensi dell'art\.? 33[67])", re.I)


def chf_monate(text, fallback_art=None, kantonal=False):
    """Entschädigung, die nur in Franken genannt ist, in Monatslöhne umrechnen. Nur wenn der Betrag genau
    (±7 %) einem Vielfachen eines halben Monatslohns entspricht (mit oder ohne 13. Monatslohn)."""
    m = merkmale(text)
    lohn = m.get("lohn")
    if not lohn or not (1500 <= lohn <= 40000):
        return None
    grenze = 0
    if kantonal:
        m0 = RECHT.search(text)
        if m0 and m0.start() < len(text) * 0.85:
            grenze = len(saetze(text[:m0.start()]))
    best = None
    for i, s in enumerate(saetze(text)):
        if len(s) > 700 or not CHF_KW.search(s) or MON.search(s):
            continue
        if VERWEIS.search(s) or (PERSON.search(s) and not re.search(r"336a|337c (?:al\.|Abs\.) ?3", s)):
            continue
        if i < grenze and not GERICHT_SUBJ.search(s):
            continue
        if ANTRAG.search(s) or not POS.search(s):
            continue
        for a in CHF_AMT.finditer(s):
            near = [k for k in CHF_KW.finditer(s) if abs(k.start() - a.start()) < 160]
            if not near:
                continue
            betrag = int(re.sub(r"\D", "", a.group(1) or a.group(2)))
            for basis in (lohn, lohn * 13 / 12):
                v = betrag / basis
                ziel = round(v * 2) / 2
                if 0.5 <= ziel <= 6 and abs(v - ziel) <= 0.07 * ziel:
                    best = {"i": i, "v": ziel, "art": art_aus(s, fallback_art), "betrag": betrag, "lohn": lohn, "satz": s[:400], "pos": True, "antrag": False}
                    break
    return best if best and best["art"] else None

