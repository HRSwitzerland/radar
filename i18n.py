"""Mehrsprachigkeit (Deutsch, Französisch, Italienisch, Englisch) für HR Radar.

build.py baut zuerst die deutsche Seite (Wurzel) und startet danach sich selbst mit HR_LANG=fr, it und en.
In jedem übersetzten Lauf
  * werden die Inhalte aus data/<sprache>/ über die deutschen Daten gelegt (nur übersetzte Einträge erscheinen),
  * landet jede Seite unter <sprache>/<gleicher Pfad>,
  * übersetzt das Wörterbuch data/<sprache>/ui.json alle festen Texte der Oberfläche (Navigation, Knöpfe, Rechner),
  * zeigen Verweise auf Bilder, Schriften und Downloads weiter auf die gemeinsamen Dateien in assets/.

Übersetzungsdateien (je Sprache in data/fr/, data/it/, data/en/):
  articles.json      {"articles": {id: {title, seo_title, teaser, summary, sections, takeaways, refs}}, "weeks": {id: {...}}, "newsletters": {...}, "termine": {...}}
  themen.json        {"themen": {slug: {title, seo_title, short, description, intro, sections, faq, checklist, ...}}}
  praxisfragen.json  {"fragen": {id: {title, seo_title, kurz, sections, checklist, fehler, refs}}}
  urteile.json       {"items": {az: {titel, seo, kern, praxis, thema}}}
  software.json      {"tools": {n: {d, p}}}
  ui.json            {"exact": {deutscher Text: Übersetzung}, "sub": {Teiltext: Übersetzung}}
"""
import json
import os
import re

LANGS = ["de", "fr", "it", "en"]          # Reihenfolge im Sprachmenü
LANG_NAMES = {"de": "Deutsch", "fr": "Français", "it": "Italiano", "en": "English"}
HREFLANG = {"de": "de-CH", "fr": "fr-CH", "it": "it-CH", "en": "en"}
OG_LOCALE = {"de": "de_CH", "fr": "fr_CH", "it": "it_CH", "en": "en_GB"}
LANG = os.environ.get("HR_LANG", "de")
if LANG not in LANGS:
    LANG = "de"
TR = LANG != "de"          # übersetzter Lauf (fr, it oder en)
FR = LANG == "fr"
IT = LANG == "it"
EN = LANG == "en"
PREFIX = (LANG + "/") if TR else ""
ROOT = os.path.dirname(os.path.abspath(__file__))
LANG_DIR = os.path.join(ROOT, "data", LANG) if TR else os.path.join(ROOT, "data", "fr")
FR_DIR = LANG_DIR  # alter Name, von Skripten noch verwendet

MONTHS_TR = {
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "it": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}
SHORT_MONTHS_TR = {
    "fr": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
    "it": ["gen.", "feb.", "mar.", "apr.", "mag.", "giu.", "lug.", "ago.", "set.", "ott.", "nov.", "dic."],
    "en": ["Jan.", "Feb.", "Mar.", "Apr.", "May", "Jun.", "Jul.", "Aug.", "Sep.", "Oct.", "Nov.", "Dec."],
}
WEEKDAYS_TR = {
    "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    "it": ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}
MONTHS_FR, SHORT_MONTHS_FR, WEEKDAYS_FR = MONTHS_TR["fr"], SHORT_MONTHS_TR["fr"], WEEKDAYS_TR["fr"]

# Rubriken je Sprache: key -> (Name, Kurzname, Beschreibung)
CATS_TR = {
    "fr": {
        "arbeitsrecht": ("Droit du travail & jugements", "Droit du travail", "Nouveaux arrêts du Tribunal fédéral, des tribunaux cantonaux et de la CEDH, expliqués pour la pratique RH."),
        "gesetze": ("Lois & politique", "Lois", "Modifications de lois, consultations, décisions du Parlement et droit européen ayant un effet en Suisse."),
        "lohn": ("Salaire & prévoyance", "Salaire", "Négociations salariales, AVS, LPP, salaires minimums, allocations familiales et tout ce qui touche au décompte de salaire."),
        "arbeitsmarkt": ("Marché du travail & recrutement", "Marché du travail", "Chômage, pénurie de main-d'œuvre qualifiée, marché de l'emploi et tendances du recrutement."),
        "gesundheit": ("Santé & management", "Santé", "Absences, santé psychique, GSE, management et culture d'entreprise."),
        "digital": ("RH-Tech & IA", "RH-Tech", "Intelligence artificielle, logiciels RH, données et gestion du personnel numérique."),
        "praxis": ("Pratique RH & autorités", "Pratique", "Obligation d'annoncer les postes vacants, autorisations, contingents et informations du SECO, du PFPDT et des cantons."),
        "legal": ("Legal & compliance", "Legal", "Modifications légales pour les entreprises et PME : droit des sociétés et des contrats, registres, protection des données, concurrence, blanchiment d'argent et compliance."),
    },
    "it": {
        "arbeitsrecht": ("Diritto del lavoro & sentenze", "Diritto del lavoro", "Nuove sentenze del Tribunale federale, dei tribunali cantonali e della CEDU, spiegate per la pratica HR."),
        "gesetze": ("Leggi & politica", "Leggi", "Modifiche di legge, consultazioni, decisioni del Parlamento e diritto europeo con effetti in Svizzera."),
        "lohn": ("Salario & previdenza", "Salario", "Trattative salariali, AVS, LPP, salari minimi, assegni familiari e tutto ciò che riguarda il conteggio del salario."),
        "arbeitsmarkt": ("Mercato del lavoro & recruiting", "Mercato del lavoro", "Disoccupazione, carenza di personale qualificato, mercato dell'impiego e tendenze del recruiting."),
        "gesundheit": ("Salute & leadership", "Salute", "Assenze, salute psichica, gestione della salute in azienda, leadership e cultura aziendale."),
        "digital": ("HR-Tech & IA", "HR-Tech", "Intelligenza artificiale, software HR, dati e gestione digitale del personale."),
        "praxis": ("Pratica HR & autorità", "Pratica", "Obbligo di annunciare i posti vacanti, permessi, contingenti e informazioni di SECO, IFPDT e cantoni."),
        "legal": ("Legal & compliance", "Legal", "Modifiche di legge per imprese e PMI: diritto societario e contrattuale, registri, protezione dei dati, concorrenza, riciclaggio di denaro e compliance."),
    },
    "en": {
        "arbeitsrecht": ("Employment law & rulings", "Employment law", "New rulings of the Federal Supreme Court, cantonal courts and the ECtHR, explained for HR practice."),
        "gesetze": ("Legislation & politics", "Legislation", "Legislative changes, consultations, parliamentary decisions and EU law with an impact in Switzerland."),
        "lohn": ("Pay & pensions", "Pay", "Pay rounds, AHV/OASI, BVG pensions, minimum wages, family allowances and everything about payroll."),
        "arbeitsmarkt": ("Labour market & recruiting", "Labour market", "Unemployment, skills shortages, the job market and recruiting trends."),
        "gesundheit": ("Health & leadership", "Health", "Absences, mental health, workplace health management, leadership and corporate culture."),
        "digital": ("HR tech & AI", "HR tech", "Artificial intelligence, HR software, data and digital people management."),
        "praxis": ("HR practice & authorities", "Practice", "Job vacancy reporting, permits, quotas and information from SECO, the FDPIC and the cantons."),
        "legal": ("Legal & compliance", "Legal", "Legal changes for companies and SMEs: company and contract law, registers, data protection, competition, anti-money laundering and compliance."),
    },
}
CATS_FR = CATS_TR["fr"]


def _load(name, default=None, lang=None):
    p = os.path.join(ROOT, "data", lang, name) if lang else os.path.join(LANG_DIR, name)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default if default is not None else {}


def data_path(name):
    """Pfad einer Datendatei; im übersetzten Lauf die Kopie in data/<sprache>/, falls vorhanden."""
    if TR and os.path.exists(os.path.join(LANG_DIR, name)):
        return os.path.join(LANG_DIR, name)
    return os.path.join(ROOT, "data", name)


def overlay(items, trans, key):
    """Legt Übersetzungen über eine Liste von Einträgen. Im übersetzten Lauf bleiben nur übersetzte Einträge."""
    if not TR:
        return items
    out = []
    for it in items:
        t = trans.get(it.get(key))
        if t:
            m = dict(it)
            m.update(t)
            out.append(m)
    return out


# ---------- Oberfläche ----------
_UI = _load("ui.json", {"exact": {}, "sub": {}}) if TR else {"exact": {}, "sub": {}}
_EXACT = _UI.get("exact", {})
_SUB = sorted(_UI.get("sub", {}).items(), key=lambda kv: -len(kv[0]))
_NUM = re.compile(r"\d+(?:['’.,]\d+)*[a-z]?(?![a-zäöü])")
ALL_KEPT = {}   # alle unverändert gebliebenen, nicht übersetzt wirkenden Texte (Kontrolle)
MISSING = set()   # deutsche Texte ohne Übersetzung (für check_fr.py)


def _tr_text(s):
    """Übersetzt einen Textabschnitt (Text zwischen Tags oder Attributwert)."""
    core = s.strip()
    if not core:
        return s
    lead, trail = s[: len(s) - len(s.lstrip())], s[len(s.rstrip()):]
    if core in _EXACT:
        return lead + _EXACT[core] + trail
    nums = _NUM.findall(core)
    if nums:
        norm = _NUM.sub("{n}", core)
        if norm in _EXACT:
            out = _EXACT[norm]
            for n in nums:
                out = out.replace("{n}", n, 1)
            return lead + out + trail
    out = core
    for de, fr in _SUB:
        if de in out:
            out = out.replace(de, fr)
    if out == core and _GERMAN.search(core) and not (_TARGET.search(core) and not re.search(r'[äöüß]', core)) and not re.fullmatch(r"(art\.|Art\.)[^a-z]*", core):
        MISSING.add(core)
    elif out == core and re.search(r"[A-Za-zÄÖÜäöü]{3}", core) and not _TARGET.search(core):
        ALL_KEPT[core] = ALL_KEPT.get(core, 0) + 1
    return lead + out + trail


_SPLIT = re.compile(r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<[^>]+>)", re.S)
_ATTR = re.compile(r'\b(title|alt|aria-label|placeholder|content|value|data-label|data-title)="([^"]*)"')
_JS_STR = re.compile(r"""(['"`])((?:\\.|(?!\1).)*?)\1""", re.S)


def _tr_attr(m):
    name, val = m.group(1), m.group(2)
    if name == "content" and (val.startswith(("http", "width=", "#", "index", "noindex", "summary", "@")) or "_" in val[:6]):
        return m.group(0)
    if not re.search(r"[A-Za-zÄÖÜäöüé]{2}", val) and not val.startswith("z.B."):
        return m.group(0)
    import html as _h
    return f'{name}="{_h.escape(_typo(legal_tr(_tr_text(_h.unescape(val)))), quote=True)}"'


_LD_KEYS = {"name", "description", "text", "knowsAbout", "about", "keywords", "alternateName", "headline",
            "articleSection", "genre", "jobTitle", "disambiguatingDescription", "abstract", "educationalLevel", "featureList", "audienceType"}


def _tr_ldjson(block):
    """Strukturierte Daten (JSON-LD) auf französischen Seiten mitübersetzen (ohne URLs, Daten, Namen von Typen)."""
    m = re.match(r'(<script[^>]*>)(.*)(</script>)$', block, re.S)
    if not m:
        return block
    try:
        data = json.loads(m.group(2))
    except Exception:
        return block

    def tr(v):
        if not isinstance(v, str) or v.startswith(("http", "/", "#")) or not re.search(r"[A-Za-zÄÖÜäöü]{2}", v):
            return v
        return _typo(legal_tr(_tr_text(v)))

    def walk(o, key=""):
        if isinstance(o, dict):
            return {k: walk(v, k) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v, key) for v in o]
        if key in _LD_KEYS and isinstance(o, str):
            if key == "keywords" and ", " in o:
                return ", ".join(tr(x) for x in o.split(", "))
            return tr(o)
        return o

    return m.group(1) + json.dumps(walk(data), ensure_ascii=False) + m.group(3)


# Einzelwörter, die in JSON-Daten (z.B. Gerichtsnamen) trotzdem übersetzt werden
_JS_WORDS = {"Bundesgericht"}


def _tr_script(block):
    if 'type="application/ld+json"' in block[:80]:
        return _tr_ldjson(block)
    def rep(m):
        q, s = m.group(1), m.group(2)
        if s in _JS_WORDS and s in _EXACT:
            return q + _EXACT[s] + q
        if not re.search(r"[A-Za-zÄÖÜäöü]{3}", s) or s.startswith(("http", ".", "#", "/")) or re.fullmatch(r"[\w.\-/:]+", s):
            return m.group(0)
        out = s
        if s.strip() in _EXACT:
            out = s.replace(s.strip(), _EXACT[s.strip()])
        else:
            for de, fr in _SUB:
                if de in out:
                    out = out.replace(de, fr)
        return q + out + q
    def rep_exact(m):
        s = m.group(1)
        k = s.strip()
        if k in _EXACT and re.search(r"[A-Za-zÄÖÜäöü]{2}", k) and (not re.fullmatch(r"[\w.\-/:]+", k) or k[:1].isupper()):
            return "'" + s.replace(k, _EXACT[k].replace("'", "\\'")) + "'"
        return m.group(0)
    # zuerst einfache Anführungszeichen zeilenweise (robust gegen Regex-Literale mit Anführungszeichen)
    block = re.sub(r"'((?:\\.|[^'\\\n])*)'", rep_exact, block)
    return _JS_STR.sub(rep, block)


_GERMAN = re.compile(r"[äöüÄÖÜß]|\b(der|die|das|und|für|mit|von|im|ist|sie|nicht|auf|zu|bei|oder|ein|eine|alle|alles|nach|wird|werden|bis|ihr|ihre|dem|den|vom|zum|zur|neu|neue|neuste|neusten|mehr|jahr|lohn|arbeit\w*|was|wie|wer|heute|muss|abonnieren|thema|themen|urteile?|karriere|weitere?|lesen|stellen?|jetzt|seite|zeigen|suchen|suche|beitr\w*|rubrik\w*|woche|wochen|aktuell\w*|recht|gesetze?|rechner|vorlagen?|kalender|anmelden|kostenlos|termine?|fristen?|quellen?)\b", re.I)
_FRENCH = re.compile(r"\b(les|la|le|du|et|pour|dans|une|est|des|aux|sur|avec|qui|que)\b|[éèêàçô]")
_TARGETS = {
    "fr": _FRENCH,
    "it": re.compile(r"\b(il|lo|gli|della|delle|degli|dei|del|e|per|nel|nella|una|uno|è|con|che|non|sul|sulla|alla|alle|ai|dal|dalla)\b|[àèéìòù]"),
    "en": re.compile(r"\b(the|and|for|with|of|to|in|on|is|are|your|you|this|that|from|by|an|new|all)\b", re.I),
}
_TARGET = _TARGETS.get(LANG, _FRENCH)

# Rechtsquellen: deutsche Abkürzungen auf die der Zielsprache umstellen (nur in Verweisen wie «Art. 335c OR»)
_LAWS_TR = {
    "fr": {"OR": "CO", "ZGB": "CC", "BV": "Cst.", "ArG": "LTr", "ArGV 1": "OLT 1", "ArGV 2": "OLT 2", "ArGV 3": "OLT 3",
           "AHVG": "LAVS", "AHVV": "RAVS", "IVG": "LAI", "EOG": "LAPG", "BVG": "LPP", "BVV 2": "OPP 2", "BVV 3": "OPP 3",
           "UVG": "LAA", "UVV": "OLAA", "KVG": "LAMal", "AVIG": "LACI", "AVIV": "OACI", "FamZG": "LAFam", "FamZV": "OAFam",
           "DSG": "LPD", "DSV": "OPDo", "GlG": "LEg", "AIG": "LEI", "VZAE": "OASA", "EntsG": "LDét", "MitwG": "Loi sur la participation",
           "BBG": "LFPr", "SchKG": "LP", "DBG": "LIFD", "StHG": "LHID", "KG": "LCart", "UWG": "LCD", "VVG": "LCA", "ATSG": "LPGA",
           "ZPO": "CPC", "StGB": "CP", "BGG": "LTF", "FZG": "LFLP", "EMRK": "CEDH", "OR-Entwurf": "P-CO"},
    "it": {"OR": "CO", "ZGB": "CC", "BV": "Cost.", "ArG": "LL", "ArGV 1": "OLL 1", "ArGV 2": "OLL 2", "ArGV 3": "OLL 3",
           "AHVG": "LAVS", "AHVV": "OAVS", "IVG": "LAI", "EOG": "LIPG", "BVG": "LPP", "BVV 2": "OPP 2", "BVV 3": "OPP 3",
           "UVG": "LAINF", "UVV": "OAINF", "KVG": "LAMal", "AVIG": "LADI", "AVIV": "OADI", "FamZG": "LAFam", "FamZV": "OAFami",
           "DSG": "LPD", "DSV": "OPDa", "GlG": "LPar", "AIG": "LStrI", "VZAE": "OASA", "EntsG": "LDist", "MitwG": "Legge sulla partecipazione",
           "BBG": "LFPr", "SchKG": "LEF", "DBG": "LIFD", "StHG": "LAID", "KG": "LCart", "UWG": "LCSl", "VVG": "LCA", "ATSG": "LPGA",
           "ZPO": "CPC", "StGB": "CP", "BGG": "LTF", "FZG": "LFLP", "EMRK": "CEDU", "OR-Entwurf": "AP-CO"},
    "en": {"OR": "CO", "ZGB": "CC", "BV": "Cst.", "DSG": "FADP", "DSV": "DPO", "GlG": "GEA", "EMRK": "ECHR", "StGB": "SCC",
           "ZPO": "CPC", "SchKG": "DEBA", "AIG": "FNIA", "KG": "CartA", "UWG": "UCA", "OR-Entwurf": "draft CO"},
}
_LAWS = _LAWS_TR.get(LANG, _LAWS_TR["fr"])
_LAW_KEYS = sorted(set(k for m in _LAWS_TR.values() for k in m), key=len, reverse=True)
_LAW_RX = re.compile(r"\b(Art\.|Artikel|Art)\s?(\d+[a-z]*(?:[–-]\d+[a-z]*)?(?:\s(?:Abs\.|al\.)\s?\d+)?(?:\s(?:lit\.|Bst\.)\s?[a-z])?(?:\s(?:und|bis|,)\s?\d+[a-z]*)*)\s(" + "|".join(map(re.escape, _LAW_KEYS)) + r")\b")
_ART_WORDS = {
    "fr": ("art.", [("Abs.", "al."), (" und ", " et "), (" bis ", " à "), ("Bst.", "let.")]),
    "it": ("art.", [("Abs.", "cpv."), (" und ", " e "), (" bis ", " a "), ("Bst.", "lett."), ("lit.", "lett."), ("al.", "cpv.")]),
    "en": ("Art.", [("Abs.", "para."), (" und ", " and "), (" bis ", " to "), ("Bst.", "let."), ("al.", "para.")]),
}


def legal_tr(s):
    """Rechtsverweise in die Zielsprache: «Art. 336c Abs. 1 OR» -> «art. 336c al. 1 CO» / «art. 336c cpv. 1 CO» / «Art. 336c para. 1 CO»."""
    if not TR:
        return s
    art, repl = _ART_WORDS.get(LANG, _ART_WORDS["fr"])

    def rep(m):
        num = m.group(2)
        for a, b in repl:
            num = num.replace(a, b)
        return f"{art} {num} {_LAWS.get(m.group(3), m.group(3))}"
    s = _LAW_RX.sub(rep, s)
    if LANG == "fr":
        s = re.sub(r"\bBGE (\d{3}) (I{1,3}|IV|V) (\d+)", r"ATF \1 \2 \3", s)
        s = re.sub(r"\bBGer (\d[A-Z]_\d+/\d{4})", r"TF \1", s)
        s = re.sub(r"\bBGer-Urteil\b", "arrêt du TF", s)
    elif LANG == "it":
        s = re.sub(r"\bBGE (\d{3}) (I{1,3}|IV|V) (\d+)", r"DTF \1 \2 \3", s)
        s = re.sub(r"\bBGer (\d[A-Z]_\d+/\d{4})", r"TF \1", s)
        s = re.sub(r"\bBGer-Urteil\b", "sentenza del TF", s)
    elif LANG == "en":
        s = re.sub(r"\bBGer (\d[A-Z]_\d+/\d{4})", r"FSC \1", s)
        s = re.sub(r"\bBGer-Urteil\b", "FSC ruling", s)
    return s


legal_fr = legal_tr  # alter Name


_PCT = re.compile(r"(\d)[ \u00a0\u202f]%(?![A-Za-z])")


def _typo(t):
    """Englisch: Prozentzeichen ohne Leerschlag («30%» statt «30 %»)."""
    return _PCT.sub(r"\1%", t) if LANG == "en" else t


def translate_html(content):
    import html as _h
    parts = _SPLIT.split(content)
    out = []
    skip = 0
    for p in parts:
        if not p:
            continue
        if p == "<!--notr-->":
            skip += 1
            out.append(p)
            continue
        if p == "<!--/notr-->":
            skip = max(0, skip - 1)
            out.append(p)
            continue
        if skip:
            out.append(p)
            continue
        if p.startswith("<script"):
            out.append(_tr_script(p))
        elif p.startswith("<style"):
            out.append(p)
        elif p.startswith("<"):
            if p.startswith("<input") and re.search(r'type="(radio|checkbox|hidden)"', p):
                # Werte von Auswahlfeldern sind Codes (z.B. «keine», «nach»), die das Skript liest: nie übersetzen
                out.append(_ATTR.sub(lambda m: m.group(0) if m.group(1) == "value" else _tr_attr(m), p))
            else:
                out.append(_ATTR.sub(_tr_attr, p))
        else:
            raw = _h.unescape(p)
            if re.search(r"[A-Za-zÄÖÜäöü]{2}", raw):
                t = _typo(legal_tr(_tr_text(raw)))
                out.append(_h.escape(t, quote=False) if t != raw else p)
            else:
                t = _typo(raw)
                out.append(_h.escape(t, quote=False) if t != raw else p)
    return "".join(out)


_REL = re.compile(r'((?:href|src|content|srcset|data-src)=")((?:\.\./)*)(assets/|apple-touch-icon\.png|favicon\.ico|feeds/|termine\.ics)')


def fix_paths(content, site_url):
    """Übersetzte Seiten liegen eine Ebene tiefer (<sprache>/): Verweise auf gemeinsame Dateien anpassen,
    absolute Seitenadressen auf die Fassung der Sprache zeigen lassen, Sprache setzen."""
    content = _REL.sub(lambda m: m.group(1) + "../" + m.group(2) + m.group(3), content)
    content = content.replace('url("../assets/', 'url("../../assets/')
    # absolute Adressen von Seiten (nicht von Dateien in assets/) auf /<sprache>/ umbiegen
    su = re.escape(site_url)
    others = "|".join(l + "/" for l in LANGS if l != "de")
    content = re.sub(su + r'(?!' + others + r'|assets/|apple-touch|favicon|llms\.txt|robots\.txt|[0-9a-f]{32}\.txt|[\w\-/]+\.csv)([\w\-./#?=&%]*)',
                     lambda m: site_url + PREFIX + m.group(1), content)
    content = content.replace('<html lang="de-CH">', f'<html lang="{HREFLANG[LANG]}">').replace('content="de_CH"', f'content="{OG_LOCALE[LANG]}"')
    content = content.replace('"inLanguage": "de-CH"', f'"inLanguage": "{HREFLANG[LANG]}"')
    # übersetzte Titel sind oft länger: den Markenzusatz weglassen, wenn der Titel sonst über 70 Zeichen hätte
    content = re.sub(r"<title>(.{58,}?) · HR Radar</title>", lambda m: f"<title>{m.group(1)}</title>" if len(m.group(1)) + 11 > 70 else m.group(0), content, count=1)
    return content


# ---------- Sprachverknüpfung (hreflang und Umschalter) ----------
_HREF = re.compile(r'href="(?![a-z]+:|#|/|\{)([^"#?]*)([#?][^"]*)?"')


def _fallback_links(c, full, root, lang):
    """Links auf übersetzte Seiten, die (noch) nicht übersetzt sind, zeigen auf die deutsche Fassung."""
    d = os.path.dirname(full)
    lang_root = os.path.join(root, lang)

    def rep(m):
        href, tail = m.group(1), m.group(2) or ""
        if not href or not (href.endswith(".html") or href.endswith("/") or href in ("./", "..")):
            return m.group(0)
        tgt = os.path.normpath(os.path.join(d, href))
        tgt_file = os.path.join(tgt, "index.html") if (href.endswith("/") or href in ("./", "..") or os.path.isdir(tgt)) else tgt
        if os.path.exists(tgt_file) or not tgt_file.startswith(lang_root + os.sep):
            return m.group(0)
        de_file = os.path.join(root, os.path.relpath(tgt_file, lang_root))
        if not os.path.exists(de_file):
            return m.group(0)
        new = os.path.relpath(de_file, d).replace(os.sep, "/")
        new = re.sub(r"(^|/)index\.html$", r"\1", new) or "./"
        return f'href="{new}{tail}"'
    return _HREF.sub(rep, c)


def link_languages(root, site_url):
    """Nach allen Läufen: jede Seite bekommt hreflang-Verweise auf ihre Gegenstücke, und das Sprachmenü
    zeigt auf die Gegenseite (oder die Startseite der anderen Sprache, falls es keine Übersetzung gibt)."""
    def page_url(rel):
        if rel.endswith("index.html"):
            rel = rel[: -len("index.html")]
        return site_url + rel
    others = [l for l in LANGS if l != "de"]
    # Weiterleitungsseiten der übersetzten Fassungen, deren Ziel (noch) nicht übersetzt ist, entfernen
    for lang in others:
        for dirpath, dirs, files in os.walk(os.path.join(root, lang)):
            for fn in files:
                if not fn.endswith(".html"):
                    continue
                full = os.path.join(dirpath, fn)
                with open(full, encoding="utf-8") as f:
                    c = f.read(2000)
                m = re.search(r'http-equiv="refresh" content="0; url=([^"]+)"', c)
                if m and not m.group(1).startswith("http"):
                    tgt = os.path.normpath(os.path.join(dirpath, m.group(1)))
                    if not os.path.exists(tgt if tgt.endswith(".html") else os.path.join(tgt, "index.html")):
                        os.remove(full)
    count = 0
    for dirpath, dirs, files in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        top = rel_dir.split(os.sep)[0]
        if top in (".git", "assets", "data", "scripts", "node_modules", "__pycache__", ".github", "vorschau") or "newsletter" + os.sep + "vorlagen" in rel_dir + os.sep:
            dirs[:] = []
            continue
        for fn in files:
            if not fn.endswith(".html"):
                continue
            rel = os.path.normpath(os.path.join(rel_dir, fn)).replace(os.sep, "/")
            cur = rel.split("/")[0] if rel.split("/")[0] in others else "de"
            base = rel[len(cur) + 1:] if cur != "de" else rel
            full = os.path.join(root, rel)
            with open(full, encoding="utf-8") as f:
                c = f.read()
            if "<!--LANGALT-->" not in c and "{{LANG_" not in c:
                continue
            paths = {l: (base if l == "de" else f"{l}/{base}") for l in LANGS}
            have = {l: os.path.exists(os.path.join(root, p)) for l, p in paths.items()}
            depth = rel.count("/")
            up = "../" * depth
            for l in LANGS:
                tgt = paths[l] if have[l] else ("index.html" if l == "de" else f"{l}/index.html")
                href = re.sub(r"index\.html$", "", up + tgt) or "./"
                if base == "404.html":  # 404 wird unter beliebigen Pfaden ausgeliefert: absolut verlinken
                    href = page_url(tgt)
                c = c.replace("{{LANG_" + l + "}}", href)
            alt = ""
            noindex = 'name="robots" content="noindex' in c
            if have["de"] and sum(have.values()) > 1 and not noindex:
                alt = "".join(f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="{page_url(paths[l])}">\n' for l in LANGS if have[l])
                alt += f'<link rel="alternate" hreflang="x-default" href="{page_url(paths["de"])}">\n'
            c = c.replace("<!--LANGALT-->", alt)
            if cur != "de":
                c = _fallback_links(c, full, root, cur)
            with open(full, "w", encoding="utf-8") as f:
                f.write(c)
            count += 1
    return count
