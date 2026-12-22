"""Zweisprachigkeit (Deutsch/Französisch) für HR Radar.

build.py baut zuerst die deutsche Seite (Wurzel) und startet danach sich selbst mit HR_LANG=fr.
Im französischen Lauf
  * werden die Inhalte aus data/fr/ über die deutschen Daten gelegt (nur übersetzte Einträge erscheinen),
  * landet jede Seite unter fr/<gleicher Pfad>,
  * übersetzt das Wörterbuch data/fr/ui.json alle festen Texte der Oberfläche (Navigation, Knöpfe, Rechner),
  * zeigen Verweise auf Bilder, Schriften und Downloads weiter auf die gemeinsamen Dateien in assets/.

Übersetzungsdateien (alle in data/fr/):
  articles.json      {"articles": {id: {title, seo_title, teaser, summary, sections, takeaways, refs}}, "weeks": {id: {...}}}
  themen.json        {"themen": {slug: {title, seo_title, short, description, intro, sections, faq, checklist, ...}}}
  praxisfragen.json  {"fragen": {id: {title, seo_title, kurz, sections, checklist, fehler, refs}}}
  urteile.json       {"items": {az: {titel, seo, kern, praxis, thema}}}
  software.json      {"tools": {n: {d, p}}}
  <andere>.json      vollständige Kopie der deutschen Datei (vorlagen, familienzulagen, feiertage_2027, leitentscheide)
  ui.json            {"exact": {deutscher Text: französischer Text}, "sub": {Teiltext: Übersetzung}}
"""
import json
import os
import re

LANG = os.environ.get("HR_LANG", "de")
FR = LANG == "fr"
PREFIX = "fr/" if FR else ""
ROOT = os.path.dirname(os.path.abspath(__file__))
FR_DIR = os.path.join(ROOT, "data", "fr")

MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
SHORT_MONTHS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
WEEKDAYS_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]

# Rubriken auf Französisch: key -> (Name, Kurzname, Beschreibung)
CATS_FR = {
    "arbeitsrecht": ("Droit du travail & jugements", "Droit du travail", "Nouveaux arrêts du Tribunal fédéral, des tribunaux cantonaux et de la CEDH, expliqués pour la pratique RH."),
    "gesetze": ("Lois & politique", "Lois", "Modifications de lois, consultations, décisions du Parlement et droit européen ayant un effet en Suisse."),
    "lohn": ("Salaire & prévoyance", "Salaire", "Négociations salariales, AVS, LPP, salaires minimums, allocations familiales et tout ce qui touche au décompte de salaire."),
    "arbeitsmarkt": ("Marché du travail & recrutement", "Marché du travail", "Chômage, pénurie de main-d'œuvre qualifiée, marché de l'emploi et tendances du recrutement."),
    "gesundheit": ("Santé & management", "Santé", "Absences, santé psychique, GSE, management et culture d'entreprise."),
    "digital": ("RH-Tech & IA", "RH-Tech", "Intelligence artificielle, logiciels RH, données et gestion du personnel numérique."),
    "praxis": ("Pratique RH & autorités", "Pratique", "Obligation d'annoncer les postes vacants, autorisations, contingents et informations du SECO, du PFPDT et des cantons."),
    "legal": ("Legal & compliance", "Legal", "Modifications légales pour les entreprises et PME : droit des sociétés et des contrats, registres, protection des données, concurrence, blanchiment d'argent et compliance."),
}


def _load(name, default=None):
    p = os.path.join(FR_DIR, name)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default if default is not None else {}


def data_path(name):
    """Pfad einer Datendatei; im französischen Lauf die Kopie in data/fr/, falls vorhanden."""
    if FR and os.path.exists(os.path.join(FR_DIR, name)):
        return os.path.join(FR_DIR, name)
    return os.path.join(ROOT, "data", name)


def overlay(items, trans, key):
    """Legt Übersetzungen über eine Liste von Einträgen. Im französischen Lauf bleiben nur übersetzte Einträge."""
    if not FR:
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
_UI = _load("ui.json", {"exact": {}, "sub": {}}) if FR else {"exact": {}, "sub": {}}
_EXACT = _UI.get("exact", {})
_SUB = sorted(_UI.get("sub", {}).items(), key=lambda kv: -len(kv[0]))
_NUM = re.compile(r"\d+(?:['’.,]\d+)*[a-z]?(?![a-zäöü])")
ALL_KEPT = {}   # alle unverändert gebliebenen, nicht französisch wirkenden Texte (Kontrolle)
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
    if out == core and _GERMAN.search(core) and not (_FRENCH.search(core) and not re.search(r'[äöüß]', core)) and not re.fullmatch(r"(art\.|Art\.)[^a-z]*", core):
        MISSING.add(core)
    elif out == core and re.search(r"[A-Za-zÄÖÜäöü]{3}", core) and not _FRENCH.search(core):
        ALL_KEPT[core] = ALL_KEPT.get(core, 0) + 1
    return lead + out + trail


_SPLIT = re.compile(r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<[^>]+>)", re.S)
_ATTR = re.compile(r'\b(title|alt|aria-label|placeholder|content|value|data-label|data-title)="([^"]*)"')
_JS_STR = re.compile(r"""(['"`])((?:\\.|(?!\1).)*?)\1""", re.S)


def _tr_attr(m):
    name, val = m.group(1), m.group(2)
    if name == "content" and (val.startswith(("http", "width=", "#", "index", "noindex", "summary", "@")) or "_" in val[:6]):
        return m.group(0)
    if not re.search(r"[A-Za-zÄÖÜäöüé]{2}", val):
        return m.group(0)
    import html as _h
    return f'{name}="{_h.escape(legal_fr(_tr_text(_h.unescape(val))), quote=True)}"'


_LD_KEYS = {"name", "description", "text", "knowsAbout", "about", "keywords", "alternateName", "headline",
            "articleSection", "genre", "jobTitle", "disambiguatingDescription", "abstract", "educationalLevel"}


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
        return legal_fr(_tr_text(v))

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


def _tr_script(block):
    if 'type="application/ld+json"' in block[:80]:
        return _tr_ldjson(block)
    def rep(m):
        q, s = m.group(1), m.group(2)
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

# Rechtsquellen: deutsche Abkürzungen auf die französischen umstellen (nur in Verweisen wie «Art. 335c OR»)
_LAWS = {"OR": "CO", "ZGB": "CC", "BV": "Cst.", "ArG": "LTr", "ArGV 1": "OLT 1", "ArGV 2": "OLT 2", "ArGV 3": "OLT 3",
         "AHVG": "LAVS", "AHVV": "RAVS", "IVG": "LAI", "EOG": "LAPG", "BVG": "LPP", "BVV 2": "OPP 2", "BVV 3": "OPP 3",
         "UVG": "LAA", "UVV": "OLAA", "KVG": "LAMal", "AVIG": "LACI", "AVIV": "OACI", "FamZG": "LAFam", "FamZV": "OAFam",
         "DSG": "LPD", "DSV": "OPDo", "GlG": "LEg", "AIG": "LEI", "VZAE": "OASA", "EntsG": "LDét", "MitwG": "Loi sur la participation",
         "BBG": "LFPr", "SchKG": "LP", "DBG": "LIFD", "StHG": "LHID", "KG": "LCart", "UWG": "LCD", "VVG": "LCA", "ATSG": "LPGA",
         "ZPO": "CPC", "StGB": "CP", "BGG": "LTF", "FZG": "LFLP", "EMRK": "CEDH", "OR-Entwurf": "P-CO"}
_LAW_RX = re.compile(r"\b(Art\.|Artikel|Art)\s?(\d+[a-z]*(?:[–-]\d+[a-z]*)?(?:\s(?:Abs\.|al\.)\s?\d+)?(?:\s(?:lit\.|Bst\.)\s?[a-z])?(?:\s(?:und|bis|,)\s?\d+[a-z]*)*)\s(" + "|".join(sorted(map(re.escape, _LAWS), key=len, reverse=True)) + r")\b")


def legal_fr(s):
    def rep(m):
        num = m.group(2).replace("Abs.", "al.").replace(" und ", " et ").replace(" bis ", " à ").replace("Bst.", "let.")
        return f"art. {num} {_LAWS[m.group(3)]}"
    s = _LAW_RX.sub(rep, s)
    s = re.sub(r"\bBGE (\d{3}) (I{1,3}|IV|V) (\d+)", r"ATF \1 \2 \3", s)
    s = re.sub(r"\bBGer (\d[A-Z]_\d+/\d{4})", r"TF \1", s)
    s = re.sub(r"\bBGer-Urteil\b", "arrêt du TF", s)
    return s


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
            out.append(_ATTR.sub(_tr_attr, p))
        else:
            raw = _h.unescape(p)
            if re.search(r"[A-Za-zÄÖÜäöü]{2}", raw):
                t = legal_fr(_tr_text(raw))
                out.append(_h.escape(t, quote=False) if t != raw else p)
            else:
                out.append(p)
    return "".join(out)


_REL = re.compile(r'((?:href|src|content|srcset|data-src)=")((?:\.\./)*)(assets/|apple-touch-icon\.png|favicon\.ico|feeds/|termine\.ics)')


def fix_paths(content, site_url):
    """Französische Seiten liegen eine Ebene tiefer (fr/): Verweise auf gemeinsame Dateien anpassen,
    absolute Seitenadressen auf die französische Fassung zeigen lassen, Sprache setzen."""
    content = _REL.sub(lambda m: m.group(1) + "../" + m.group(2) + m.group(3), content)
    content = content.replace('url("../assets/', 'url("../../assets/')
    # absolute Adressen von Seiten (nicht von Dateien in assets/) auf /fr/ umbiegen
    su = re.escape(site_url)
    content = re.sub(su + r'(?!fr/|assets/|apple-touch|favicon|llms\.txt|robots\.txt|[0-9a-f]{32}\.txt)([\w\-./#?=&%]*)',
                     lambda m: site_url + "fr/" + m.group(1), content)
    content = content.replace('<html lang="de-CH">', '<html lang="fr-CH">').replace('content="de_CH"', 'content="fr_CH"')
    content = content.replace('"inLanguage": "de-CH"', '"inLanguage": "fr-CH"')
    return content


# ---------- Sprachverknüpfung (hreflang und Umschalter) ----------
_HREF = re.compile(r'href="(?![a-z]+:|#|/|\{)([^"#?]*)([#?][^"]*)?"')


def _fallback_links(c, full, root):
    """Links auf französische Seiten, die (noch) nicht übersetzt sind, zeigen auf die deutsche Fassung."""
    d = os.path.dirname(full)
    fr_root = os.path.join(root, "fr")

    def rep(m):
        href, tail = m.group(1), m.group(2) or ""
        if not href or not (href.endswith(".html") or href.endswith("/") or href in ("./", "..")):
            return m.group(0)
        tgt = os.path.normpath(os.path.join(d, href))
        tgt_file = os.path.join(tgt, "index.html") if (href.endswith("/") or href in ("./", "..") or os.path.isdir(tgt)) else tgt
        if os.path.exists(tgt_file) or not tgt_file.startswith(fr_root + os.sep):
            return m.group(0)
        de_file = os.path.join(root, os.path.relpath(tgt_file, fr_root))
        if not os.path.exists(de_file):
            return m.group(0)
        new = os.path.relpath(de_file, d).replace(os.sep, "/")
        new = re.sub(r"(^|/)index\.html$", r"\1", new) or "./"
        return f'href="{new}{tail}"'
    return _HREF.sub(rep, c)


def link_languages(root, site_url):
    """Nach beiden Läufen: jede Seite bekommt hreflang-Verweise auf ihr Gegenstück und der Umschalter
    DE/FR zeigt auf die Gegenseite (oder die Startseite der anderen Sprache, falls es keine Übersetzung gibt)."""
    def page_url(rel):
        if rel.endswith("index.html"):
            rel = rel[: -len("index.html")]
        return site_url + rel
    # Französische Weiterleitungsseiten, deren Ziel (noch) nicht übersetzt ist, entfernen;
    # Links darauf zeigen dann auf die deutsche Weiterleitung.
    for dirpath, dirs, files in os.walk(os.path.join(root, "fr")):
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
        if top in (".git", "assets", "data", "scripts", "node_modules", "__pycache__", ".github", "vorschau") or rel_dir.startswith(os.path.join("newsletter", "vorlagen")):
            dirs[:] = []
            continue
        for fn in files:
            if not fn.endswith(".html"):
                continue
            rel = os.path.normpath(os.path.join(rel_dir, fn)).replace(os.sep, "/")
            is_fr = rel.startswith("fr/")
            base = rel[3:] if is_fr else rel
            de_path, fr_path = base, "fr/" + base
            full = os.path.join(root, rel)
            with open(full, encoding="utf-8") as f:
                c = f.read()
            if "<!--LANGALT-->" not in c and "{{LANGALT}}" not in c:
                continue
            has_de = os.path.exists(os.path.join(root, de_path))
            has_fr = os.path.exists(os.path.join(root, fr_path))
            depth = rel.count("/")
            up = "../" * depth
            other = (fr_path if has_fr else "fr/index.html") if not is_fr else (de_path if has_de else "index.html")
            href = up + other
            href = re.sub(r"index\.html$", "", href) or "./"
            if base == "404.html":  # 404 wird unter beliebigen Pfaden ausgeliefert: absolut verlinken
                href = page_url(other)
            c = c.replace("{{LANGALT}}", href)
            alt = ""
            noindex = 'name="robots" content="noindex' in c
            if has_de and has_fr and not noindex:
                alt = (f'<link rel="alternate" hreflang="de-CH" href="{page_url(de_path)}">\n'
                       f'<link rel="alternate" hreflang="fr-CH" href="{page_url(fr_path)}">\n'
                       f'<link rel="alternate" hreflang="x-default" href="{page_url(de_path)}">\n')
            c = c.replace("<!--LANGALT-->", alt)
            if is_fr:
                c = _fallback_links(c, full, root)
            with open(full, "w", encoding="utf-8") as f:
                f.write(c)
            count += 1
    return count
