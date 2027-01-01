#!/usr/bin/env python3
"""Erzeugt die statische Newsplattform «HR Radar» aus data/articles.json.

Aufruf:  python3 build.py
Erzeugt: index.html, artikel/, rubrik/, woche/, rechner/, aenderungen.html, archiv.html, suche.html,
         newsletter.html, ueber.html, search.json, feed.xml, feeds/<rubrik>.xml
"""
import hashlib
import html
import re
import urllib.parse
import json
import os
import random
import shutil
import sys
from datetime import date, datetime, timedelta
from email.utils import format_datetime

import tools
import urteile
import statistik
import newsletter as nl

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(ROOT, "data", "articles.json"), encoding="utf-8"))
SITE = DATA.get("site", {})
SITE_NAME = SITE.get("name", "HR Radar")
SITE_URL = SITE.get("url", "https://hrswitzerland.github.io/radar/").rstrip("/") + "/"
NL_ACTION = SITE.get("newsletter_form_action", "")
SUPPORT_URL = SITE.get("support_url", "")
GOATCOUNTER = SITE.get("goatcounter", "")  # z.B. "hrradar" fuer https://hrradar.goatcounter.com
# GoatCounter nur laden, wenn der Browser nicht ausgeschlossen ist (nicht-zaehlen.html setzt localStorage "skipgc").
GC_LOADER = ("<script>(function(){try{if(localStorage.getItem('skipgc')==='t')return}catch(e){}var s=document.createElement('script');"
             f"s.async=true;s.src='https://gc.zgo.at/count.js';s.setAttribute('data-goatcounter','https://{GOATCOUNTER}.goatcounter.com/count');"
             "document.head.appendChild(s)})();</script>")
PUBLISHER = SITE.get("publisher", "[Name, Adresse und E-Mail ergänzen]")
HAS_PUBLISHER = bool(PUBLISHER.strip()) and not PUBLISHER.strip().startswith("[")
CONTACT_EMAIL = SITE.get("contact_email", "")
e = html.escape
CONTACT_LINK = f'<a href="mailto:{e(CONTACT_EMAIL)}">{e(CONTACT_EMAIL)}</a>' if CONTACT_EMAIL else ""
# Beschreibung des Herausgebers ohne Namen (site.publisher_about), z.B. auf der Redaktionsseite.
PUBLISHER_ABOUT = SITE.get("publisher_about", "")
_TH_PATH = os.path.join(ROOT, "data", "themen.json")
THEMEN = json.load(open(_TH_PATH, encoding="utf-8")).get("themen", []) if os.path.exists(_TH_PATH) else []
import i18n
FR = i18n.FR
TR = i18n.TR  # übersetzter Lauf (fr, it, en)
LANG = i18n.LANG
BASE_URL = SITE_URL  # Wurzel der Website (gemeinsame Dateien in assets/)
if TR:
    _FA = i18n._load("articles.json", {})
    DATA["articles"] = i18n.overlay(DATA["articles"], _FA.get("articles", {}), "id")
    DATA["weeks"] = i18n.overlay(DATA.get("weeks", []), _FA.get("weeks", {}), "id")
    _FN = _FA.get("newsletters", {})
    DATA["newsletters"] = [dict(i, **_FN[i["id"]]) for i in DATA.get("newsletters", []) if i["id"] in _FN]
    NL_ACTION = SITE.get(f"newsletter_form_action_{LANG}", "")  # eigene Brevo-Liste und eigenes Formular je Sprache
    _TT = _FA.get("termine", {})
    DATA["termine"] = [dict(t, label=_TT.get(t["label"], t["label"])) for t in DATA.get("termine", [])]
    if _FA.get("kennzahlen"):
        DATA["kennzahlen"] = _FA["kennzahlen"]
    THEMEN = i18n.overlay(THEMEN, i18n._load("themen.json", {}).get("themen", {}), "slug")
    for _k in ("tagline",):
        if _FA.get("site", {}).get(_k):
            SITE[_k] = _FA["site"][_k]
    if _FA.get("site", {}).get("publisher_about"):
        PUBLISHER_ABOUT = _FA["site"]["publisher_about"]
SITEMAP = {}   # url -> lastmod
LASTMOD = {}   # path -> lastmod (für Artikel)
DEFAULT_DESC = "HR Radar ist die Plattform für HR in der Schweiz: tägliche News zu Arbeitsrecht, Lohn und Sozialversicherungen, dazu Fristenkalender, Rechner, Vorlagen, Themenseiten und Karriere. Für HR- und Legal-Verantwortliche, immer mit Quellen."

# Rubriken: key -> (Name, Kurzname, Beschreibung)
CATS = {
    "arbeitsrecht": ("Arbeitsrecht & Urteile", "Arbeitsrecht", "Neue Urteile des Bundesgerichts, kantonaler Gerichte und des EGMR, eingeordnet für die HR-Praxis."),
    "gesetze": ("Gesetze & Politik", "Gesetze", "Gesetzesänderungen, Vernehmlassungen, Parlamentsentscheide und EU-Recht mit Wirkung auf die Schweiz."),
    "lohn": ("Lohn & Vorsorge", "Lohn", "Lohnrunden, AHV, BVG, Mindestlöhne, Familienzulagen und alles rund um die Lohnabrechnung."),
    "arbeitsmarkt": ("Arbeitsmarkt & Recruiting", "Arbeitsmarkt", "Arbeitslosigkeit, Fachkräftemangel, Stellenmarkt und Trends in der Personalgewinnung."),
    "gesundheit": ("Gesundheit & Führung", "Gesundheit", "Absenzen, psychische Gesundheit, BGM, Führung und Unternehmenskultur."),
    "digital": ("HR-Tech & KI", "HR-Tech", "Künstliche Intelligenz, HR-Software, Daten und die digitale Personalarbeit."),
    "praxis": ("HR-Praxis & Behörden", "Praxis", "Stellenmeldepflicht, Bewilligungen, Kontingente und Hinweise von SECO, EDÖB und Kantonen."),
    "legal": ("Legal & Compliance", "Legal", "Gesetzesänderungen für Unternehmen und KMU: Gesellschafts- und Vertragsrecht, Register, Datenschutz, Wettbewerb, Geldwäscherei und Compliance."),
}
ORDER = list(CATS)
PALETTE = {
    "arbeitsrecht": ("#5a46d6", "#efebff"),
    "gesetze": ("#d9452f", "#ffece6"),
    "lohn": ("#1f8a62", "#e3f6ec"),
    "arbeitsmarkt": ("#2b7bbd", "#e4f1fb"),
    "gesundheit": ("#c2417a", "#fde8f1"),
    "digital": ("#0f8b8d", "#dff5f4"),
    "praxis": ("#b9780a", "#fff3d6"),
    "legal": ("#3d5a80", "#e6edf6"),
}
_I = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
ICONS = {
    "arbeitsrecht": _I + '<path d="M12 3v18M5 21h14M7 7h10M7 7l-3 7a3 3 0 0 0 6 0L7 7zM17 7l-3 7a3 3 0 0 0 6 0l-3-7z"/></svg>',
    "gesetze": _I + '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/></svg>',
    "lohn": _I + '<circle cx="12" cy="12" r="9"/><path d="M15 9.5c-.5-1-1.6-1.5-3-1.5-1.7 0-3 .8-3 2s1.3 1.8 3 2 3 .8 3 2-1.3 2-3 2c-1.4 0-2.5-.5-3-1.5M12 6v2M12 16v2"/></svg>',
    "arbeitsmarkt": _I + '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-6"/><path d="M16 8h4v4"/></svg>',
    "gesundheit": _I + '<path d="M20.8 5.6a5 5 0 0 0-7.1 0L12 7.3l-1.7-1.7a5 5 0 1 0-7.1 7.1L12 21.5l8.8-8.8a5 5 0 0 0 0-7.1z"/></svg>',
    "digital": _I + '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 9h6v6H9zM9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/></svg>',
    "praxis": _I + '<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0M16 4a3 3 0 0 1 0 6M21 20a6 6 0 0 0-4-5.6"/></svg>',
    "legal": _I + '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18M11 13v2h2v-2"/></svg>',
}
BULB = _I + '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z"/></svg>'
LINK = _I + '<path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1 1"/><path d="M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1-1"/></svg>'
NEWSPAPER = _I + '<path d="M4 5h13v14a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2z"/><path d="M17 9h3v10a2 2 0 0 1-2 2M8 9h5M8 13h5M8 17h3"/></svg>'
BOOK = _I + '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5M8 7h7M8 11h7"/></svg>'
SEARCH = _I + '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>'
MOON = _I + '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'
SUN = _I + '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
LOGO = '<svg class="logo-mark" viewBox="0 0 40 40" aria-hidden="true"><rect x="5" y="6" width="31" height="8.5" rx="2" fill="#5a46d6"/><rect x="8.5" y="8.3" width="12" height="3.9" rx="1" fill="#fbf8f1"/><circle cx="31" cy="10.25" r="1.7" fill="#fbf8f1"/><rect x="3" y="15.8" width="31" height="8.5" rx="2" fill="#217b5d"/><rect x="6.5" y="18.1" width="12" height="3.9" rx="1" fill="#fbf8f1"/><circle cx="29" cy="20.05" r="1.7" fill="#fbf8f1"/><rect x="6" y="25.6" width="31" height="8.5" rx="2" fill="#ff6f59"/><rect x="9.5" y="27.9" width="12" height="3.9" rx="1" fill="#fbf8f1"/><circle cx="32" cy="29.85" r="1.7" fill="#fbf8f1"/></svg>'  # Ordnerstapel (seit 24.12.2026)
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
SHORT_MONTHS = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
WAVE = '<svg class="wave" viewBox="0 0 1200 46" preserveAspectRatio="none" aria-hidden="true"><path d="M0 46 V20 C 150 0 300 40 450 22 S 750 0 900 20 S 1100 40 1200 18 V46 Z" fill="currentColor"/></svg>'
WAVE_FLIP = WAVE.replace('class="wave"', 'class="wave flip"')
if TR:
    CATS = i18n.CATS_TR[LANG]
    MONTHS, SHORT_MONTHS, WEEKDAYS = i18n.MONTHS_TR[LANG], i18n.SHORT_MONTHS_TR[LANG], i18n.WEEKDAYS_TR[LANG]


NL_JS_TXT = json.dumps({
    "de": ["Alle # Rubriken", "Keine Rubrik gewählt", "# von $ Rubriken", ", mit Eilmeldungen", ", ohne Eilmeldungen"],
    "fr": ["Les # rubriques", "Aucune rubrique choisie", "# rubriques sur $", ", avec flashs info", ", sans flashs info"],
    "it": ["Tutte le # rubriche", "Nessuna rubrica scelta", "# rubriche su $", ", con notizie flash", ", senza notizie flash"],
    "en": ["All # sections", "No section selected", "# of $ sections", ", with breaking news", ", without breaking news"],
}[LANG], ensure_ascii=False)

# Cache-Busting: neue CSS-Version wird sofort geladen
import hashlib as _hl
CSS_VER = _hl.md5(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "style.css"), "rb").read()).hexdigest()[:8]

# Sprachleiste (ohne JavaScript): alle vier Sprachen direkt sichtbar, Links füllt i18n.link_languages()
LANG_MENU = ('<!--notr--><div class="lang-bar"><div class="wrap"><nav class="lang-nav" aria-label="Sprache · Langue · Lingua · Language">'
             + "".join(f'<a href="{{{{LANG_{l}}}}}" hreflang="{i18n.HREFLANG[l]}" lang="{l}" aria-label="{i18n.LANG_NAMES[l]}"{" aria-current=\"true\"" if l == LANG else ""}><span class="ln-full">{i18n.LANG_NAMES[l]}</span><span class="ln-short">{l.upper()}</span></a>' for l in i18n.LANGS)
             + '</nav></div></div><!--/notr-->')

# Newsletter-Dankeschön: bis Ende Februar 2027 Jahreswechsel-Checkliste und Fristenkalender, ab 1. März nur noch der Fristenkalender
GIFT_SWITCH = "2027-03-01"


def gift_slugs():
    return ["hr-fristenkalender-2027"] if date.today().isoformat() >= GIFT_SWITCH else ["jahreswechsel-checkliste-2027", "hr-fristenkalender-2027"]


def pdf_href(path):
    """PDF in der Sprache der Seite (FR/IT/EN mit Sprachkürzel im Dateinamen)."""
    return path.replace(".pdf", f"-{LANG}.pdf") if TR else path


def tag_q(t):
    """Suchanker für ein Schlagwort: in der Sprachfassung übersetzt und URL-kodiert."""
    from urllib.parse import quote
    return quote(i18n._tr_text(t) if TR else t, safe="")


def job_meta(j):
    """Firma · Ort · Datum, leere Teile weglassen (kein führendes « · »)."""
    teile = []
    if j.get("c"): teile.append(f"<b>{e(j['c'])}</b>")
    if j.get("o"): teile.append(e(j["o"]))
    if j.get("d"): teile.append(d_short(j["d"]))
    return " · ".join(teile)

def d_short(iso):
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"


def d_long(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    if FR:
        return f"{'1er' if d == 1 else d} {MONTHS[m - 1]} {y}"
    if i18n.IT:
        return f"{'1°' if d == 1 else d} {MONTHS[m - 1]} {y}"
    if i18n.EN:
        return f"{d} {MONTHS[m - 1]} {y}"
    return f"{d}. {MONTHS[m - 1]} {y}"


def d_day(iso):
    dt = datetime.strptime(iso, "%Y-%m-%d")
    if FR or i18n.IT:
        return f"{WEEKDAYS[dt.weekday()].capitalize()} {d_long(iso)}"
    return f"{WEEKDAYS[dt.weekday()]}, {d_long(iso)}"


def reading_time(a):
    text = " ".join([a.get("teaser", ""), a.get("summary", "")] + [s.get("p", "") for s in a.get("sections", [])] + a.get("takeaways", []))
    return max(1, round(len(text.split()) / 200))


def articles():
    # Neueste zuerst; am selben Tag zählt die Reihenfolge in articles.json (oben = neuer).
    idx = {a["id"]: i for i, a in enumerate(DATA["articles"])}
    return sorted(DATA["articles"], key=lambda a: (a["published"], a.get("featured", False), -idx[a["id"]]), reverse=True)


def by_cat(k):
    return [a for a in articles() if a["category"] == k]


def page_url(path):
    path = i18n.PREFIX + path.replace(os.sep, "/")
    if path == "index.html":
        return SITE_URL
    if path.endswith("/index.html"):
        return SITE_URL + path[: -len("index.html")]
    return SITE_URL + path


# Suchmaschinen-Titel und -Beschreibungen für Seiten, deren Anzeigetitel kurz ist.
SEO_OVERRIDES = {
    "suche.html": ("Suche: HR-News, Urteile und Gesetze finden · HR Radar",
                   "Durchsuche alle Beiträge von HR Radar zu Arbeitsrecht, Lohn, Sozialversicherungen, Gesetzen und Legal & Compliance in der Schweiz."),
    "ueber.html": ("Über HR Radar: News für HR und Legal in der Schweiz",
                   "Was HR Radar ist, wie die Beiträge entstehen und wer dahinter steht: werktäglich eingeordnete News zu Arbeitsrecht, HR und Legal in der Schweiz."),
    "redaktion.html": ("So arbeitet die Redaktion · HR Radar",
                       "Wer hinter HR Radar steht und wie die Beiträge entstehen: Quellen, Prüfung, KI-Unterstützung, Neutralität und Korrekturen."),
    "archiv.html": ("Archiv: alle HR-News und Urteile · HR Radar",
                    "Alle Beiträge von HR Radar nach Datum: Bundesgerichtsurteile, Gesetzesänderungen, Lohn und Sozialversicherungen, Arbeitsmarkt und Legal."),
    "newsletter.html": ("HR-Newsletter Schweiz: jeden Dienstag · HR Radar",
                        "Kostenloser HR-Newsletter: jeden Dienstag die wichtigsten News zu Arbeitsrecht, HR und Legal in der Schweiz, nur aus deinen Rubriken."),
    "hintergrund.html": ("Hintergrund: HR- und Rechtsthemen vertieft · HR Radar",
                         "Ausführliche Hintergrundartikel zu Arbeitsrecht, HR-Praxis und Legal in der Schweiz: Rechtslage, Rechtsprechung, typische Fehler und Checklisten."),
    "unterstuetzen.html": ("HR Radar unterstützen: werbefrei und unabhängig",
                           "HR Radar ist kostenlos und werbefrei. Mit einem freiwilligen Beitrag unterstützt du die Newsplattform für HR und Legal in der Schweiz."),
    "aenderungen.html": ("Das ändert sich 2026/2027: Fristen für HR und KMU",
                         "Zeitleiste aller Inkrafttreten und Fristen für HR, Lohn und Unternehmen in der Schweiz: Gesetze, Sozialversicherungen, Register und Meldepflichten."),
    "rechner/index.html": ("HR-Rechner Schweiz: Lohn, Kündigungsfrist, Lohnfortzahlung",
                           "Kostenlose HR-Rechner für die Schweiz: Brutto-Netto-Lohn und Arbeitgeberkosten, Kündigungsfrist und Sperrfrist, Lohnfortzahlung bei Krankheit, Ferien pro rata und BVG-Check."),
    "rechner/brutto-netto.html": ("Brutto-Netto-Rechner Schweiz 2027: Lohn und Arbeitgeberkosten",
                                  "Nettolohn und Lohnnebenkosten berechnen: AHV/IV/EO, ALV, NBU/BU, Krankentaggeld, FAK nach Kanton und BVG, mit den Werten 2026 und 2027. Kostenlos, ohne Anmeldung."),
    "rechner/kuendigung.html": ("Kündigungsfrist-Rechner Schweiz mit Sperrfrist (OR)",
                                "Kündigungsfrist berechnen: Ende des Arbeitsverhältnisses mit Probezeit und Sperrfristen bei Krankheit, Unfall, Schwangerschaft und Militärdienst (OR)."),
    "rechner/lohnfortzahlung.html": ("Lohnfortzahlung bei Krankheit berechnen: Berner Skala",
                                     "Wie lange muss der Lohn bei Krankheit bezahlt werden? Rechner nach Berner, Zürcher und Basler Skala (Art. 324a OR), mit Dienstjahren."),
    "rechner/ferien.html": ("Ferienanspruch pro rata berechnen (Schweiz)",
                            "Ferientage bei Eintritt oder Austritt unter dem Jahr und bei Teilzeit berechnen: Rechner nach Art. 329a OR, mit 4, 5 oder 6 Wochen Ferien."),
    "rechner/bvg.html": ("BVG-Rechner: koordinierter Lohn und Altersgutschrift",
                         "Ist der Lohn BVG-pflichtig? Koordinierten Lohn und minimale Altersgutschriften berechnen, mit den Grenzbeträgen 2026 und 2027."),
}
for _k, (_long, _short, _d) in CATS.items():
    SEO_OVERRIDES[f"rubrik/{_k}.html"] = (f"{_long}: aktuelle News Schweiz · {SITE_NAME}"[:70],
                                          f"{_long} – aktuelle News für HR und Legal in der Schweiz: {_d}")

# Keyword-Plan (Stand 1.12.2026): jede Hauptseite zielt auf einen eigenen Suchbegriff, damit sich die Seiten
# in Google nicht gegenseitig Konkurrenz machen. Startseite = «HR-News Schweiz», News = «HR aktuell / Personalwesen»,
# Rubriken = Themenbegriffe (z.B. «Arbeitsrecht News Schweiz»), Werkzeuge = Aufgabe («Fristenkalender», «HR-Vorlagen»).
# «Arbeitsrecht aktuell» bewusst nicht als Haupttitel: der Begriff ist durch arbeitsrecht-aktuell.ch besetzt.
RUBRIK_SEO = {
    "arbeitsrecht": ("Arbeitsrecht News Schweiz: Bundesgerichtsurteile für HR", "Arbeitsrecht: Urteile und News",
                     "Arbeitsrecht News aus der Schweiz: neue Urteile des Bundesgerichts, kantonaler Gerichte und des EGMR, verständlich zusammengefasst und eingeordnet für Arbeitgeber und HR."),
    "gesetze": ("Gesetzesänderungen für HR: neue Gesetze und Vorlagen · HR Radar", "Gesetze und Politik: Was sich für HR ändert",
                "Gesetzesänderungen im Arbeitsrecht und Personalwesen: neue Gesetze, Verordnungen, Vernehmlassungen und Parlamentsentscheide mit Folgen für Arbeitgeber in der Schweiz."),
    "lohn": ("Lohn, AHV und BVG: News zu Löhnen und Vorsorge · HR Radar", "Lohn und Vorsorge: AHV, BVG, Mindestlöhne",
             "News zu Lohn und Sozialversicherungen in der Schweiz: Lohnrunden, Mindestlöhne, AHV, BVG und Pensionskasse, Familienzulagen und Lohnabrechnung für HR und Payroll."),
    "arbeitsmarkt": ("Arbeitsmarkt Schweiz aktuell: Arbeitslosigkeit, Recruiting", "Arbeitsmarkt Schweiz und Recruiting",
                     "Arbeitsmarkt Schweiz aktuell: Arbeitslosenquote, Stellenmarkt, Fachkräftemangel, Stellenabbau und Trends im Recruiting, eingeordnet für HR."),
    "gesundheit": ("Gesundheit am Arbeitsplatz: Absenzen, BGM, Führung · HR Radar", "Gesundheit am Arbeitsplatz und Führung",
                   "Gesundheit am Arbeitsplatz: Absenzen und Krankheitsfälle, psychische Gesundheit, betriebliches Gesundheitsmanagement (BGM), Führung und Unternehmenskultur."),
    "digital": ("KI im HR: News zu HR-Tech und Digitalisierung · HR Radar", "HR-Tech und KI im HR",
                "KI im HR und HR-Tech: künstliche Intelligenz im Recruiting, HR-Software, People Analytics, Datenschutz und die digitale Personalarbeit in der Schweiz."),
    "praxis": ("HR-Praxis: Stellenmeldepflicht, Bewilligungen, Behörden", "HR-Praxis und Behörden",
               "HR-Praxis in der Schweiz: Stellenmeldepflicht, Arbeitsbewilligungen und Kontingente, Massenentlassungen sowie Hinweise von SECO, EDÖB und kantonalen Ämtern."),
    "legal": ("Wirtschaftsrecht aktuell: Compliance-News für Unternehmen", "Legal und Compliance für Unternehmen",
              "Wirtschaftsrecht und Compliance aktuell: Rechtsänderungen für Unternehmen und KMU in der Schweiz, von Gesellschaftsrecht und Transparenzregister bis Datenschutz und Kartellrecht."),
}
for _k, (_t, _h, _d) in RUBRIK_SEO.items():
    SEO_OVERRIDES[f"rubrik/{_k}.html"] = (_t, _d)
SEO_OVERRIDES.update({
    "news.html": ("HR-News Schweiz: aktuell aus dem Personalwesen · HR Radar",
                  "HR-News aus der Schweiz, täglich aktuell: Arbeitsrecht und Bundesgerichtsurteile, neue Gesetze, Lohn und Sozialversicherungen, Arbeitsmarkt, Gesundheit und HR-Tech. Verständlich zusammengefasst, immer mit Quellen."),
    "aenderungen.html": ("Fristenkalender HR 2026/2027: Inkrafttreten und Fristen",
                         "Fristenkalender für HR und Unternehmen: alle Inkrafttreten, Fristen und Stichtage 2026/2027 in der Schweiz, nach Monat geordnet, zum Drucken und als Kalender-Abo."),
    "karriere.html": ("Karriere im HR: Jobs, Weiterbildung und Studium · HR Radar",
                      "Karriere im HR in der Schweiz: aktuelle HR-Jobs, HR-Weiterbildung vom HR-Assistenten bis zum eidg. Diplom und MAS sowie HR-Studium an Fachhochschulen und Universitäten."),
    "stellen.html": ("HR-Jobs Schweiz: aktuelle HR-Stellen · HR Radar",
                     "Aktuelle HR-Jobs in der Schweiz: HR Business Partner, HR-Leitung, Payroll, Recruiting und People & Culture, direkt von den Karriereseiten der Arbeitgeber."),
    "vorlagen/index.html": ("HR-Vorlagen kostenlos: Kündigung, Verwarnung (Word, PDF)",
                            "Kostenlose HR-Vorlagen als Word und PDF: Kündigung, Verwarnung, Freistellung, Arbeitsbestätigung, Aufhebungsvereinbarung, Gesprächsleitfaden (Schweiz)."),
    "hintergrund.html": ("Arbeitsrecht und HR erklärt: Hintergrund und Analysen · HR Radar",
                         "Ausführliche Hintergrundartikel zu Arbeitsrecht, HR-Praxis und Legal in der Schweiz: Rechtslage, Rechtsprechung, Praxisbeispiele, typische Fehler und Checklisten."),
    "arbeitsrecht-newsletter.html": ("Arbeitsrecht-Newsletter Schweiz: kostenlos, jeden Dienstag",
                                     "Kostenloser Arbeitsrecht-Newsletter für die Schweiz: jeden Dienstag neue Bundesgerichtsurteile, Gesetzesänderungen und was sie für Arbeitgeber bedeuten."),
    "newsletter.html": ("HR-Newsletter Schweiz: kostenlos, jeden Dienstag · HR Radar",
                        "Kostenloser HR- und Arbeitsrecht-Newsletter für die Schweiz: jeden Dienstag neue Urteile, neue Gesetze, Lohn und Sozialversicherungen. Themen frei wählbar."),
})
SEO_OVERRIDES["woche/index.html"] = ("Wochenrückblicke: die HR-Woche in der Schweiz · HR Radar",
                                     "Jeden Freitag der Wochenrückblick von HR Radar: die wichtigsten Urteile, Gesetzesänderungen und HR-News der Woche, kurz eingeordnet.")

DESC_MAX = 158


def _short_desc(d):
    if len(d) <= DESC_MAX:
        return d
    cut = d[:DESC_MAX].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + " …"


def seo_postprocess(path, content):
    if path in SEO_OVERRIDES:
        t, d = SEO_OVERRIDES[path]
        content = re.sub(r"<title>.*?</title>", f"<title>{e(t)}</title>", content, count=1, flags=re.S)
        content = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")[^"]*"', lambda m: m.group(1) + e(d) + '"', content)
    content = re.sub(r'(<a [^>]*href="[^"]*assets/downloads/[^"]*"[^>]*?) download>', r'\1 download rel="nofollow">', content)
    content = re.sub(r'(<meta name="description" content=")([^"]*)"', lambda m: m.group(1) + e(_short_desc(html.unescape(m.group(2)))) + '"', content, count=1)
    if "application/ld+json" not in content and 'content="noindex' not in content and "</head>" in content:
        t = re.search(r"<title>(.*?)</title>", content, re.S)
        d = re.search(r'<meta name="description" content="([^"]*)"', content)
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": html.unescape(t.group(1)) if t else SITE_NAME,
              "description": html.unescape(d.group(1)) if d else DEFAULT_DESC, "url": page_url(path), "inLanguage": "de-CH",
              "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL}}
        content = content.replace("</head>", ld_script(ld) + "</head>", 1)
    return content


_INDEX_HREF = re.compile(r'href="((?:' + re.escape(SITE_URL) + r')?(?:\.\./)*)((?:[\w-]+/)*)index\.html(#[^"]*)?"')


def clean_index_links(html):
    """Interne Links auf .../index.html zeigen auf die Verzeichnisadresse (= kanonische URL)."""
    def rep(m):
        target = (m.group(1) + m.group(2)) or "./"
        return f'href="{target}{m.group(3) or ""}"'
    return _INDEX_HREF.sub(rep, html)


def write(path, content):
    if path.endswith(".html"):
        content = clean_index_links(content)
        content = seo_postprocess(path, content)
    if path.endswith(".html") and "<!--SEO:CANON-->" in content:
        url = page_url(path)
        content = content.replace("<!--SEO:CANON-->", f'<link rel="canonical" href="{e(url)}">\n<meta property="og:url" content="{e(url)}">')
        if 'name="robots" content="noindex' not in content and path != "404.html":
            SITEMAP[url] = LASTMOD.get(path, DATA.get("updated", date.today().isoformat()))
    if TR and path.endswith(".html"):
        content = i18n.fix_paths(i18n.translate_html(content), BASE_URL)
    full = os.path.join(ROOT, i18n.PREFIX + path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


# ---------- Farben: helle und dunkle Variante pro Rubrik, mit Kontrastprüfung ----------
DARK_BG, DARK_INK, LIGHT_INK = "#17141f", "#f3f0fa", "#2b2540"
MIN_CONTRAST = 4.5  # WCAG AA für normalen Text


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02x}" for c in rgb)


def _mix(a, b, t):
    """t = Anteil von a (0..1)."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(ra[i] * t + rb[i] * (1 - t) for i in range(3)))


def contrast(a, b):
    def lum(h):
        out = []
        for c in _rgb(h):
            c = c / 255
            out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def dark_variant(fg):
    """Dunkler Hintergrund und helle Akzentfarbe für den Dunkelmodus, so gewählt, dass Text lesbar bleibt."""
    bg_d = _mix(fg, DARK_BG, 0.2)
    t = 0.45
    fg_d = _mix(fg, "#ffffff", 1 - t)
    while contrast(fg_d, bg_d) < MIN_CONTRAST and t > 0:
        t -= 0.05
        fg_d = _mix(fg, "#ffffff", 1 - t)
    return fg_d, bg_d


def light_variant(fg, bg):
    """Akzentfarbe im hellen Modus, bei Bedarf abgedunkelt, damit sie auf dem Rubrik-Hintergrund lesbar ist."""
    t, out = 1.0, fg
    while contrast(out, bg) < MIN_CONTRAST and t > 0:
        t -= 0.05
        out = _mix(fg, LIGHT_INK, t)
    return out


def palette_css():
    light = "".join(f"--cc-{k}:{light_variant(fg, bg)};--cb-{k}:{bg};" for k, (fg, bg) in PALETTE.items())
    dark = "".join(f"--cc-{k}:{dark_variant(fg)[0]};--cb-{k}:{dark_variant(fg)[1]};" for k, (fg, bg) in PALETTE.items())
    return (f"<style>:root{{{light}}}"
            f"@media (prefers-color-scheme: dark){{:root:not([data-theme=\"light\"]){{{dark}}}}}"
            f":root[data-theme=\"dark\"]{{{dark}}}</style>")


def check_contrast():
    """Bricht den Build ab, wenn Text auf einer Rubrikfarbe in Hell oder Dunkel schlecht lesbar wäre."""
    problems = []
    for k, (fg, bg) in PALETTE.items():
        fd, bd = dark_variant(fg)
        for name, a, b in (("hell: Titel auf Rubrikfarbe", LIGHT_INK, bg), ("hell: Akzent auf Rubrikfarbe", light_variant(fg, bg), bg),
                           ("dunkel: Titel auf Rubrikfarbe", DARK_INK, bd), ("dunkel: Akzent auf Rubrikfarbe", fd, bd)):
            if contrast(a, b) < MIN_CONTRAST:
                problems.append(f"{k} ({name}): Kontrast {contrast(a, b):.2f} < {MIN_CONTRAST}")
    if problems:
        raise SystemExit("FEHLER Kontrast:\n  " + "\n  ".join(problems))


def cat_style(k):
    if k not in PALETTE:
        return ""
    return f"--catc:var(--cc-{k});--catb:var(--cb-{k});"


def tag(k, up):
    return f'<a class="tag" href="{up}rubrik/{k}.html" style="{cat_style(k)}">{e(CATS[k][1])}</a>'


OG_ART_DIR = f"assets/og/{LANG}/artikel" if TR else "assets/og/artikel"
OG_VERSION = "2"  # erhöhen, wenn sich die Gestaltung in og.py ändert: dann werden alle Bilder neu erzeugt
_OG_MAN = os.path.join(ROOT, OG_ART_DIR, "manifest.json")
OG_MANIFEST = json.load(open(_OG_MAN, encoding="utf-8")) if os.path.exists(_OG_MAN) else {}


def article_og(a):
    """Vorschaubild pro Artikel (assets/og/artikel/<id>.png). Wird nur neu gezeichnet, wenn sich Titel,
    Rubrik, Datum oder Hinweise ändern. Ohne Pillow bleibt es beim Rubrikbild."""
    k = a["category"]
    sig = json.dumps([OG_VERSION, a["title"], k, a["published"], a.get("effective", ""), a.get("type", ""), bool(a.get("alert"))], ensure_ascii=False)
    key = hashlib.md5(sig.encode("utf-8")).hexdigest()[:10]
    rel = f"{OG_ART_DIR}/{a['id']}.png"
    full = os.path.join(ROOT, rel)
    if OG_MANIFEST.get(a["id"]) != key or not os.path.exists(full):
        try:
            import og
            fg, bg = PALETTE[k]
            pills = []
            if a.get("alert"):
                pills.append(({"de": "Eilmeldung", "fr": "Flash info", "it": "Notizia flash", "en": "Breaking"}[LANG], "#2b2540", "#ff6f59"))
            if a.get("type") == "hintergrund":
                pills.append(({"de": "Hintergrund", "fr": "Analyse", "it": "Approfondimento", "en": "In depth"}[LANG], "#ffd76e", "#2b2540"))
            if a.get("effective"):
                pills.append(({"de": "gilt ab ", "fr": "dès le ", "it": "dal ", "en": "from "}[LANG] + d_short(a['effective']), "#c0392b", "#ffe8e2"))
            og.render(full, a["title"], CATS[k][0], d_short(a["published"]), light_variant(fg, bg), bg, pills)
            OG_MANIFEST[a["id"]] = key
        except Exception as ex:
            print(f"Hinweis: Vorschaubild für {a['id']} nicht erzeugt ({ex}), Rubrikbild wird verwendet.")
            return og_image(k)
    return f"{SITE_URL}{rel}?v={key}"


def save_og_manifest():
    os.makedirs(os.path.dirname(_OG_MAN), exist_ok=True)
    with open(_OG_MAN, "w", encoding="utf-8") as f:
        json.dump(OG_MANIFEST, f, ensure_ascii=False, indent=0, sort_keys=True)
        f.write("\n")


def og_image(cat=None):
    if cat and os.path.exists(os.path.join(ROOT, "assets", "og", f"{cat}.png")):
        return f"{SITE_URL}assets/og/{cat}.png"
    return f"{SITE_URL}assets/og/default.png"


def ld_script(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def breadcrumb(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


PUBLISHER_LD = {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL,
                "logo": {"@type": "ImageObject", "url": SITE_URL + "assets/og/logo.png"},
                "publishingPrinciples": SITE_URL + "redaktion.html",
                "description": "Unabhängige Plattform für HR und Arbeitsrecht in der Schweiz: News, Bundesgerichtsurteile, Themenseiten, Rechner und Vorlagen für HR-Verantwortliche.",
                "areaServed": {"@type": "Country", "name": "Schweiz"},
                "knowsAbout": ["Arbeitsrecht Schweiz", "Human Resources", "Sozialversicherungen", "Bundesgerichtsurteile Arbeitsrecht", "Lohn und Lohnadministration"],
                "sameAs": ["https://x.com/hrradar_ch"]}
if CONTACT_EMAIL:
    PUBLISHER_LD["email"] = CONTACT_EMAIL


JOBS_MIN = 15
try:
    JOBS_N = len(json.load(open(os.path.join(ROOT, "data", "stellen.json"), encoding="utf-8")).get("jobs", []))
except Exception:
    JOBS_N = 0
JOBS_ON = JOBS_N >= JOBS_MIN


# Seiten (Hauptmenü-Bereiche), auf denen die Rubrikenleiste nicht erscheint,
# damit sie nicht wie ein Untermenü dieser Bereiche wirkt.
TOOLS_GROUP = {"rechner", "vorlagen", "software", "feiertage", "familienzulagen"}
NO_CATS_BAR = {"kcheck", "vorlagen", "leitentscheide", "feiertage", "familienzulagen", "aenderungen", "tools", "rechner", "praxis", "urteile", "software", "karriere", "newsletter", "ueber"}


FOOT_LINKS = [("thema/arbeitsrecht-schweiz.html", "Arbeitsrecht Schweiz"), ("newsletter.html", "HR-Newsletter"), ("arbeitsrecht-newsletter.html", "Arbeitsrecht-Newsletter"), ("tools.html", "Tools"), ("thema/index.html", "Themen"), ("praxis/index.html", "Praxisfragen"), ("hintergrund.html", "Hintergrund"), ("woche/index.html", "Wochenrückblick"), ("archiv.html", "Archiv"),
              ("vorlagen/index.html", "Vorlagen"), ("urteile/index.html", "Urteile"), ("software/index.html", "HR-Software"), ("feiertage.html", "Feiertage"), ("familienzulagen.html", "Familienzulagen"),
              ("karriere.html", "Karriere im HR")] + ([("stellen.html", "HR-Jobs")] if JOBS_ON else []) + [("weiterbildung.html", "HR-Weiterbildung"), ("ausbildung.html", "HR-Studium")] + \
             [("suche.html", "Suche"), ("feed.xml", "RSS-Feed"), ("ueber.html", "Über"), ("redaktion.html", "Redaktion")] + ([("unterstuetzen.html", "Unterstützen")] if SUPPORT_URL else []) + \
             ([("impressum.html", "Impressum"), ("datenschutz.html", "Datenschutz")] if HAS_PUBLISHER else [])
# Vorlagen gibt es auf Deutsch und in jeder Sprache mit data/<lang>/vorlagen.json
VORLAGEN_ON = not TR or os.path.exists(os.path.join(i18n.LANG_DIR, "vorlagen.json"))
if not VORLAGEN_ON:
    FOOT_LINKS = [x for x in FOOT_LINKS if not x[0].startswith("vorlagen/")]


def nav_menus(up):
    """Untermenüs der Hauptnavigation (Desktop: beim Überfahren oder Klick auf den Pfeil)."""
    neu = ' <span class="nav-new">Neu</span>'
    th = {t["slug"] for t in THEMEN}
    jahr = neuerungen_year()
    def col(title, links):
        items = "".join(f'<li><a href="{up}{h}">{l}</a></li>' for h, l in links if h)
        return f'<div class="nav-col"><p class="nav-col-h">{title}</p><ul>{items}</ul></div>'
    news = col("Aktuell", [("news.html", "Alle News"), ("woche/index.html", "Wochenrückblick"), ("hintergrund.html", "Hintergrund"), ("archiv.html", "Archiv")]) + \
        col("Rubriken", [(f"rubrik/{k}.html", e(CATS[k][1])) for k in ORDER]) + \
        col("Wissen", [("thema/index.html", "Themen A–Z"), ("thema/arbeitsrecht-schweiz.html", "Arbeitsrecht Schweiz"), ("praxis/index.html", "Praxisfragen")])
    aend = col("Fristen und Werte", [("aenderungen.html", "Fristenkalender"), (f"thema/neuerungen-{jahr}.html", f"Neuerungen {jahr}"),
                                     (f"thema/jahreswechsel-checkliste-{jahr}.html" if f"jahreswechsel-checkliste-{jahr}" in th else "", f"Jahreswechsel-Checkliste {jahr}"),
                                     ("thema/sozialversicherungen-lohn.html" if "sozialversicherungen-lohn" in th else "", "Sozialversicherungen: Werte"),
                                     ("familienzulagen.html", "Familienzulagen"), ("feiertage.html", "Feiertage")])
    tools_ = col("Rechner", [(f"rechner/{k}.html", ("Kündigungscheck" + neu) if k == "entschaedigung" else e(t)) for k, t, _, _ in tools.RECHNER]) + \
        col("Mehr", [("vorlagen/index.html" if VORLAGEN_ON else "", "Vorlagen"), ("praxis/index.html", "Praxisfragen"), ("software/index.html", "HR-Software"), ("tools.html", "Alle Tools")])
    urt = col("Urteile", [("urteile/statistik.html", "Urteils-Statistik" + neu), ("rechner/entschaedigung.html", "Kündigungscheck"),
                          ("leitentscheide.html", "Leitentscheide"), ("urteile/index.html", "Alle Urteile"), ("arbeitsrecht-newsletter.html", "Arbeitsrecht-Newsletter")])
    kar = col("Karriere", [("karriere.html", "Karriere im HR"), ("stellen.html" if JOBS_ON else "", "HR-Jobs"),
                           ("weiterbildung.html", "HR-Weiterbildung"), ("ausbildung.html", "HR-Ausbildung und Studium")])
    return {"news": news, "aenderungen": aend, "tools": tools_, "urteile": urt, "karriere": kar}


def layout(title, body, depth=0, desc="", active="", article=False, noindex=False, ld=None, og_type="website", cat=None, extra_head="", show_cats=None, og=None):
    up = "../" * depth
    if show_cats is None:
        show_cats = active not in NO_CATS_BAR
    menus = nav_menus(up)
    def nav(href, label, key, cls=""):
        cur = ' aria-current="page"' if key == active or (key == "tools" and active in TOOLS_GROUP) else ""
        c = f' class="{cls}"' if cls else ""
        a = f'<a href="{up}{href}"{cur}{c}>{label}</a>'
        if key not in menus:
            return a
        return (f'<div class="nav-item">{a}<button type="button" class="nav-caret" aria-expanded="false" aria-controls="sub-{key}" aria-label="Untermenü {label}">'
                f'<svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
                f'<div class="nav-sub" id="sub-{key}">{menus[key]}</div></div>')
    if title == SITE_NAME:
        full_title = f"{SITE_NAME}: Wissen, News und Werkzeuge für HR in der Schweiz"
    elif len(title) + len(SITE_NAME) + 3 <= 65:
        full_title = f"{title} · {SITE_NAME}"
    else:
        full_title = title
    desc = desc or DEFAULT_DESC
    ld_html = "".join(ld_script(x) for x in (ld or []))
    cur = lambda key: ' aria-current="page"' if active == key else ""
    cats_nav = "".join(f'<a href="{up}rubrik/{k}.html" style="{cat_style(k)}"{cur("rubrik-" + k)}>{e(CATS[k][1])}</a>' for k in ORDER) + \
        f'<span class="cats-sep" aria-hidden="true"></span><a href="{up}hintergrund.html" class="plain"{cur("hintergrund")}>Hintergrund</a><a href="{up}thema/index.html" class="plain"{cur("themen")}>Themen</a>'
    return f"""<!DOCTYPE html>
<html lang="de-CH">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
{GC_LOADER if GOATCOUNTER and not noindex else ""}
<meta name="description" content="{e(desc)}">
{'<meta name="robots" content="noindex, nofollow">' if noindex else '<meta name="robots" content="index, follow, max-image-preview:large">'}
<!--SEO:CANON-->
<meta property="og:site_name" content="{e(SITE_NAME)}">
<meta property="og:locale" content="de_CH">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title if title != SITE_NAME else full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{og or og_image(cat)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@hrradar_ch">
<meta name="twitter:title" content="{e(title if title != SITE_NAME else full_title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{og or og_image(cat)}">
<meta name="theme-color" content="#ffd76e">
<link rel="icon" href="{up}assets/og/favicon-192.png" sizes="192x192" type="image/png">
<link rel="icon" href="{up}assets/og/favicon.png" sizes="64x64" type="image/png">
<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
{extra_head}{palette_css()}{ld_html}
<!--LANGALT-->
<link rel="alternate" type="application/rss+xml" title="{e(SITE_NAME)}" href="{up}feed.xml">
<link rel="preload" href="{up}assets/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{up}assets/fonts/inter-tight-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/style.css?v={CSS_VER}">
<script>try{{var t=localStorage.getItem('hr-theme');if(t==='dark'||t==='light')document.documentElement.setAttribute('data-theme',t);}}catch(err){{}}</script>
</head>
<body>
<a class="skip-link" href="#inhalt">Zum Inhalt springen</a>
{'<div class="progress" id="progress" aria-hidden="true"></div>' if article else ''}
{LANG_MENU}
<header class="site-head">
  <div class="wrap head-row">
    <a class="logo" href="{up}index.html">{LOGO}<span class="logo-text">{e(SITE_NAME)}<small>Was HR heute wissen muss</small></span></a>
    <nav class="main" aria-label="Hauptnavigation">
      {nav("index.html", "Home", "home", "nav-home")}
      {nav("news.html", "News", "news")}
      {nav("rechner/entschaedigung.html", "Kündigungscheck", "kcheck", "nav-kc")}
      {nav("aenderungen.html", "Das ändert sich", "aenderungen")}
      {nav("tools.html", "Tools", "tools")}
      {nav("urteile/index.html", "Urteile", "urteile")}
      {nav("karriere.html", "Karriere", "karriere")}
      {nav("newsletter.html", "Newsletter", "newsletter", "cta")}
      <button type="button" class="icon-link theme-toggle" id="theme-toggle" aria-label="Dunkel- oder Hellmodus umschalten" title="Hell/Dunkel umschalten"><span class="t-moon">{MOON}</span><span class="t-sun">{SUN}</span></button>
      <a href="{up}suche.html" class="icon-link{' is-active' if active == 'suche' else ''}" aria-label="Suche">{SEARCH}</a>
    </nav>
  </div>
</header>
{f'''  <div class="cats-band"><div class="wrap"><span class="cats-label" aria-hidden="true">Rubriken</span><nav class="cats" aria-label="Rubriken">{cats_nav}</nav></div></div>
''' if show_cats else ""}
<main id="inhalt" tabindex="-1">
{body}
</main>
<footer class="site-foot">
  <div class="wrap">
    <div>
      <h2>{e(SITE_NAME)}</h2>
      <p>Das Wichtigste für HR- und Legal-Verantwortliche in der Schweiz. Verständlich zusammengefasst, eingeordnet und immer mit Quellen.</p>
      {f'<a class="btn foot-nl" href="{up}newsletter.html">Newsletter abonnieren</a>' if active != "newsletter" else ""}
      <ul class="foot-links">{"".join(f'<li><a href="{up}{href}">{label}</a></li>' for href, label in FOOT_LINKS)}</ul>
    </div>
    <div class="foot-themes-col">
      <h2>Themen</h2>
      <ul class="foot-themes">{"".join(f'<li><a href="{theme_href(t, up)}">{e(t.get("short") or t["title"].split(":")[0])}</a></li>' for t in THEMEN if not t["slug"].startswith("unterschied-"))}<li><a href="{up}thema/{neuerungen_slug()}.html">Neuerungen {neuerungen_year()}</a></li></ul>
    </div>
    <div>
      <h2>Gut zu wissen</h2>
      <p><b>Alle Angaben ohne Gewähr, keine Rechtsberatung.</b> Die Beiträge fassen öffentlich zugängliche Quellen zusammen. Massgebend sind die verlinkten Originalquellen. Inhalte werden mit KI-Unterstützung recherchiert und redaktionell zusammengestellt. <a href="{up}redaktion.html">So arbeitet die Redaktion</a></p>
    </div>
    <div>
      <h2>{"Impressum" if HAS_PUBLISHER else "Aktualität"}</h2>
      {f'<p>Herausgeber: {e(PUBLISHER)}</p>' if HAS_PUBLISHER else ""}
      {f'<p>Kontakt: {CONTACT_LINK}</p>' if HAS_PUBLISHER and CONTACT_LINK else ""}
      <p>Letzte Aktualisierung: {d_short(DATA["updated"])}</p>
    </div>
  </div>
</footer>
<script>
(function () {{
  var h = document.querySelector('.site-head'); if (!h) return;
  var mq = window.matchMedia('(max-width: 760px)'), last = window.scrollY, ticking = false;
  function upd() {{
    var y = window.scrollY, down = y > last;
    if (y > 64) h.classList.add('is-scrolled'); else if (y < 16) h.classList.remove('is-scrolled'); // Abstand verhindert Flackern, weil der Kopf beim Schrumpfen die Seite verschiebt
    var hide = mq.matches && down && y > h.offsetHeight + 60 && !h.contains(document.activeElement);
    if (mq.matches && !down && last - y > 4) hide = false;
    if (Math.abs(y - last) > 4 || y < 10) {{ h.classList.toggle('is-hidden', y >= 10 && hide); last = y; }}
    document.documentElement.style.setProperty('--sticky-top', (h.classList.contains('is-hidden') ? 0 : h.offsetHeight) + 'px');
    ticking = false;
  }}
  window.addEventListener('scroll', function () {{ if (!ticking) {{ ticking = true; requestAnimationFrame(upd); }} }}, {{ passive: true }});
  window.addEventListener('resize', upd); upd();
}})();
document.addEventListener('submit', function (ev) {{ var f = ev.target; if (f && /sibforms[.]com/.test(f.action || '') && f.id !== 'es-b-nlf') {{ try {{ localStorage.setItem('hrr_nl', '1'); }} catch (e) {{}} }} }}, true);
document.querySelectorAll('.nav-caret').forEach(function (b) {{
  var item = b.parentNode;
  b.addEventListener('click', function (ev) {{
    ev.stopPropagation();
    var open = !item.classList.contains('open');
    document.querySelectorAll('.nav-item.open').forEach(function (x) {{ x.classList.remove('open'); x.querySelector('.nav-caret').setAttribute('aria-expanded', 'false'); }});
    item.classList.toggle('open', open); b.setAttribute('aria-expanded', open ? 'true' : 'false');
  }});
}});
document.addEventListener('click', function (ev) {{
  if (!ev.target.closest('.nav-item')) document.querySelectorAll('.nav-item.open').forEach(function (x) {{ x.classList.remove('open'); x.querySelector('.nav-caret').setAttribute('aria-expanded', 'false'); }});
}});
document.addEventListener('keydown', function (ev) {{
  if (ev.key === 'Escape') document.querySelectorAll('.nav-item.open').forEach(function (x) {{ x.classList.remove('open'); var c = x.querySelector('.nav-caret'); c.setAttribute('aria-expanded', 'false'); c.focus(); }});
}});
var tt = document.getElementById('theme-toggle');
if (tt) {{
  tt.addEventListener('click', function () {{
    var root = document.documentElement, cur = root.getAttribute('data-theme');
    if (!cur) cur = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    var next = cur === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try {{ localStorage.setItem('hr-theme', next); }} catch (err) {{}}
  }});
}}
var pb = document.getElementById('print-btn');
if (pb) {{ pb.addEventListener('click', function () {{ try {{ window.print(); }} catch (err) {{}} }}); }}
var latestGrid = document.getElementById('latest'), latestMore = document.getElementById('latest-more');
function showAllLatest() {{ if (latestGrid) latestGrid.classList.remove('is-collapsed'); if (latestMore) latestMore.hidden = true; }}
if (latestGrid && latestMore && latestGrid.children.length > 6) {{
  latestGrid.classList.add('is-collapsed'); latestMore.hidden = false;
  latestMore.addEventListener('click', showAllLatest);
}}
var nlCount = document.querySelector('[data-nl-count]');
if (nlCount) {{
  var nlForm = nlCount.closest('form');
  var nlUpdate = function () {{
    var boxes = nlForm.querySelectorAll('.interest-grid input[type="checkbox"]'), n = 0;
    boxes.forEach(function (b) {{ if (b.checked) n++; }});
    var al = nlForm.querySelector('.alert-opt input');
    var L = {NL_JS_TXT};
    var t = n === boxes.length ? L[0].replace('#', n) : (n === 0 ? L[1] : L[2].replace('#', n).replace('$', boxes.length));
    nlCount.textContent = t + (al && al.checked ? L[3] : L[4]);
  }};
  nlForm.addEventListener('change', nlUpdate); nlUpdate();
}}
document.querySelectorAll('[data-filter]').forEach(function (group) {{
  var cards = document.querySelectorAll(group.getAttribute('data-filter'));
  group.querySelectorAll('.chip').forEach(function (b) {{
    b.addEventListener('click', function () {{
      group.querySelectorAll('.chip').forEach(function (x) {{ x.setAttribute('aria-pressed', String(x === b)); }});
      var c = b.getAttribute('data-cat');
      cards.forEach(function (card) {{ card.classList.toggle('hidden', c !== 'alle' && card.getAttribute('data-cat') !== c); }});
      showAllLatest();
    }});
  }});
}});
var bar = document.getElementById('progress');
if (bar) {{
  var onScroll = function () {{
    var h = document.documentElement, max = h.scrollHeight - h.clientHeight;
    bar.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + '%';
  }};
  window.addEventListener('scroll', onScroll, {{ passive: true }}); onScroll();
}}
document.querySelectorAll('[data-copy]').forEach(function (b) {{
  b.addEventListener('click', function () {{
    var src = document.querySelector(b.getAttribute('data-copy')); if (!src) return;
    var done = function () {{ b.querySelector('span').textContent = 'Link kopiert'; }};
    try {{ navigator.clipboard.writeText(src.value).then(done, function () {{ src.select(); }}); }} catch (err) {{ src.select(); }}
  }});
}});
var copy = document.getElementById('copy-link');
if (copy) {{
  copy.addEventListener('click', function () {{
    var done = function () {{ copy.querySelector('span').textContent = 'Link kopiert'; }};
    try {{ navigator.clipboard.writeText(location.href).then(done, function () {{}}); }} catch (err) {{}}
  }});
}}
</script>
</body>
</html>
"""


def tag_label(k):
    return f'<span class="tag" style="{cat_style(k)}">{e(CATS[k][1])}</span>'


def meta(a, up, long=False, rt=True, tag_link=True):
    eff = f'<span class="eff">gilt ab {d_short(a["effective"])}</span>' if a.get("effective") else ""
    when = (f'<span class="d-long">{d_long(a["published"])}</span><span class="d-short">{d_short(a["published"])}</span>'
            if long else d_short(a["published"]))
    rts = f'<span class="dot-sep">{reading_time(a)} Min.<span class="rt-word"> Lesezeit</span></span>' if rt else ""
    bg = '<span class="bg-badge">Hintergrund</span>' if a.get("type") == "hintergrund" else ""
    alert = '<span class="alert-badge">Eilmeldung</span>' if a.get("alert") else ""
    t = tag(a["category"], up) if tag_link else tag_label(a["category"])
    upd = (f'<span class="dot-sep upd">aktualisiert am <time datetime="{a["updated"][:10]}">{d_short(a["updated"][:10])}</time></span>'
           if long and a.get("updated") and a["updated"][:10] > a["published"][:10] else "")
    return f'<div class="meta">{alert}{bg}{t}<time datetime="{a["published"]}">{when}</time>{upd}{eff}{rts}</div>'


def card(a, up, size=""):
    href = f'{up}artikel/{a["id"]}.html'
    teaser = a["teaser"]
    if len(teaser) > 170:
        teaser = teaser[:170].rsplit(" ", 1)[0] + " …"
    return f"""<article class="card {size}" data-cat="{a['category']}" style="{cat_style(a['category'])}">
  <a class="card-link" href="{href}" tabindex="-1" aria-hidden="true"></a>
  <div class="card-body"><div class="card-top"><span class="icon" aria-hidden="true">{ICONS[a['category']]}</span>{meta(a, up, rt=False, tag_link=False)}</div><h3><a href="{href}">{e(a['title'])}</a></h3><p>{e(teaser)}</p><span class="more">Weiterlesen</span></div>
</article>"""


def mini_row(a, up):
    return f'<a class="mini-row" href="{up}artikel/{a["id"]}.html" style="{cat_style(a["category"])}"><span class="mini-ico" aria-hidden="true">{ICONS[a["category"]]}</span><span><span class="mini-cat">{e(CATS[a["category"]][1])}</span><b>{e(a["title"])}</b></span></a>'


def kennzahlen_panel():
    kz = DATA.get("kennzahlen")
    if not kz:
        return ""
    rows = "".join(
        f'<tr><th scope="row">{e(r["label"])}</th><td>{e(r["alt"])}</td><td class="{"chg" if r["alt"] != r["neu"] else ""}">{e(r["neu"])}</td></tr>'
        for r in kz["rows"])
    return f"""<div class="panel"><h3>{e(kz['title'])}</h3>
<table><thead><tr><th scope="col">Wert</th><th scope="col">bisher</th><th scope="col">neu</th></tr></thead><tbody>{rows}</tbody></table>
<p class="note">{e(kz.get('note', ''))}</p></div>"""


def cal(iso):
    y, m, d = iso.split("-")
    return f'<span class="cal" aria-hidden="true"><span class="m">{SHORT_MONTHS[int(m) - 1]}</span><span class="d">{int(d)}</span><span class="y">{y}</span></span>'


def termine_panel(limit=None):
    today = date.today().isoformat()
    ts = sorted([t for t in DATA.get("termine", []) if t["date"] >= today], key=lambda t: t["date"])
    if limit:
        ts = ts[:limit]
    if not ts:
        return ""
    lis = "".join(f'<li>{cal(t["date"])}<span><span class="sr-only">{d_short(t["date"])}: </span>{e(t["label"])}</span></li>' for t in ts)
    return f'<div class="panel"><h3>Termine und Fristen</h3><ul class="dates">{lis}</ul><p class="cal-link"><a href="aenderungen.html#kalender">Fristen im eigenen Kalender abonnieren</a></p></div>'


def chips(target, present):
    btns = ['<button type="button" class="chip" data-cat="alle" aria-pressed="true">Alle</button>']
    for k in ORDER:
        if k in present:
            btns.append(f'<button type="button" class="chip" data-cat="{k}" aria-pressed="false" style="{cat_style(k)}">{ICONS[k]}{e(CATS[k][1])}</button>')
    return f'<div class="chips" role="group" aria-label="Nach Rubrik filtern" data-filter="{target}">{"".join(btns)}</div>'


# ---------- Seiten ----------

# Startseite: Legal-Beiträge zurückhaltend zeigen (Entscheid Herausgeber, 27.11.2026).
# Legal ist nie Top-Thema; in den übrigen Blöcken gilt eine Obergrenze pro Block.
HOME_DAMPED = "legal"
HOME_MAX = {"side": 1, "latest": 2, "week": 0, "background": 1}


def capped(seq, n, max_damped):
    """Die ersten n Beiträge in Originalreihenfolge, davon höchstens max_damped aus HOME_DAMPED."""
    out, k = [], 0
    for a in seq:
        if a["category"] == HOME_DAMPED:
            if k >= max_damped:
                continue
            k += 1
        out.append(a)
        if len(out) == n:
            break
    return out


def build_news():
    """Seite «News»: alle aktuellen Beiträge (früher die Startseite)."""
    arts = articles()
    # Top-Thema: ein "featured"-Artikel nur, wenn er vom neuesten Erscheinungstag ist;
    # sonst der neueste Artikel. So bleibt kein älteres Top-Thema über neuen Beiträgen stehen.
    # Legal-Beiträge werden nie Top-Thema.
    cand = [a for a in arts if a["category"] != HOME_DAMPED] or arts
    lead = next((a for a in cand if a.get("featured") and a["published"] == arts[0]["published"]), cand[0])
    rest = [a for a in arts if a is not lead]
    # Jeder Beitrag erscheint auf der Startseite nur einmal als Karte:
    # Top-Thema, dann «Ebenfalls wichtig», dann Hintergrund-Block, dann «Neueste Beiträge».
    side = capped(rest, 4, HOME_MAX["side"])
    used = {a["id"] for a in [lead] + side}
    bg_items = capped([a for a in background_articles() if a["id"] not in used], 3, HOME_MAX["background"])
    used |= {a["id"] for a in bg_items}
    latest = capped([a for a in rest if a["id"] not in used], 12, HOME_MAX["latest"])
    used |= {a["id"] for a in latest}
    newest_day = arts[0]["published"]
    today_count = sum(1 for a in arts if a["published"] == newest_day)
    # «Die Rubriken»: kompaktes Verzeichnis, nur mit Beiträgen, die weiter oben noch nicht stehen.
    sections = ""
    for k in ORDER:
        all_k = by_cat(k)
        if not all_k:
            continue
        items = [a for a in all_k if a["id"] not in used][:3]
        lis = "".join(f'<li><a href="artikel/{a["id"]}.html">{e(a["title"])}</a><time datetime="{a["published"]}">{d_short(a["published"])}</time></li>' for a in items)
        inner = f'<ul class="cat-box-list">{lis}</ul>' if lis else f'<p class="cat-box-desc">{e(CATS[k][2])}</p>'
        sections += f"""<section class="cat-box" style="{cat_style(k)}"><h3><a href="rubrik/{k}.html"><span class="mini-ico" aria-hidden="true">{ICONS[k]}</span>{e(CATS[k][0])}</a></h3>{inner}<a class="see-all" href="rubrik/{k}.html">{f'Alle {len(all_k)} Beiträge' if len(all_k) > 1 else 'Zur Rubrik'}</a></section>"""
    tags = {}
    for a in arts:
        for t in a.get("tags", []):
            tags[t] = tags.get(t, 0) + 1
    tag_html = "".join(f'<a class="topic" href="suche.html#{tag_q(t)}">{e(t)}<span>{n}</span></a>' for t, n in sorted(tags.items(), key=lambda x: (-x[1], x[0]))[:18])
    # Chronologische Liste nach Erscheinungstag, jeder Beitrag genau einmal.
    from itertools import groupby
    rest_all = [x for x in arts if x is not lead]
    days_html, shown, n_days = "", 0, 0
    for day, grp in groupby(rest_all, key=lambda x: x["published"]):
        grp = list(grp)
        old = " nd-old" if shown >= 24 else ""
        shown += len(grp)
        label = d_day(day)
        rows = "".join(
            f'''<li class="nd-row" data-cat="{x['category']}" style="{cat_style(x['category'])}"><a href="artikel/{x['id']}.html">
  <span class="nd-cat"><i aria-hidden="true"></i>{e(CATS[x['category']][1])}{' · Hintergrund' if x.get('type') == 'hintergrund' else ''}</span>
  <b>{e(x['title'])}</b><span class="nd-teaser">{e(x['teaser'] if len(x['teaser']) <= 150 else x['teaser'][:150].rsplit(' ', 1)[0] + ' …')}</span></a></li>'''
            for x in grp)
        days_html += f'<section class="nd-day{old}"><h2 class="nd-date"><time datetime="{day}">{label}</time></h2><ul class="nd-list">{rows}</ul></section>'
        n_days += 1
        if n_days == 2:
            days_html += nl_inline("", "Willst du auf dem Laufenden bleiben?", "Jeden Dienstag die wichtigsten HR-News der Woche, kompakt und mit Quellen im Postfach. Kostenlos und jederzeit abbestellbar.", narrow=True)
    lt = lead["teaser"]
    body = f"""<section class="cat-hero np-hero" style="{cat_style("legal")}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{NEWSPAPER}</span>
  <div><span class="hand">Neu auf dem Radar</span><h1>HR-News Schweiz</h1><p class="lead">Jeden Werktag die wichtigsten Neuigkeiten zu Arbeitsrecht, Lohn, Sozialversicherungen und Arbeitsmarkt, kurz eingeordnet und immer mit Quellen.</p><p class="count">{d_day(newest_day)} · {today_count} {"neuer Beitrag" if today_count == 1 else "neue Beiträge"}</p></div>
  <div class="np-asides">{week_link()}{statistik.news_card("")}</div>
</div></section>
<section class="news-page"><div class="wrap">
  <a class="np-top" href="artikel/{lead['id']}.html" style="{cat_style(lead['category'])}">
    <span class="nd-cat"><span class="hn-pill">Top-Thema</span><i aria-hidden="true"></i>{e(CATS[lead['category']][1])} · {d_short(lead['published'])}</span>
    <b>{e(lead['title'])}</b><span class="nd-teaser">{e(lt)}</span><span class="more">Weiterlesen →</span></a>
  <div class="np-filter">{chips('.nd-row', {x['category'] for x in rest_all})}</div>
  <div class="np-days is-collapsed" id="newsdays">{days_html}</div>
  <p class="np-more"><button type="button" class="btn ghost" id="news-more">Ältere Beiträge anzeigen</button> <a class="more-link" href="archiv.html">Zum Archiv →</a></p>
</div></section>
<script>
(function () {{
  var box = document.getElementById('newsdays'), more = document.getElementById('news-more');
  function all() {{ box.classList.remove('is-collapsed'); more.hidden = true; }}
  if (!box.querySelector('.nd-old')) more.hidden = true;
  var iso = function (d) {{ return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }};
  var t = new Date(), y = new Date(); y.setDate(t.getDate() - 1);
  box.querySelectorAll('.nd-date time').forEach(function (el) {{
    var d = el.getAttribute('datetime');
    if (d === iso(t)) el.textContent = 'Heute · ' + el.textContent;
    else if (d === iso(y)) el.textContent = 'Gestern · ' + el.textContent;
  }});
  more.addEventListener('click', all);
  document.querySelectorAll('.np-filter .chip').forEach(function (b) {{
    b.addEventListener('click', function () {{
      all();
      setTimeout(function () {{ box.querySelectorAll('.nd-day').forEach(function (d) {{ d.hidden = !d.querySelector('.nd-row:not(.hidden)'); }}); }}, 0);
    }});
  }});
}})();
</script>"""
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": SITE_URL, "inLanguage": "de-CH",
           "description": DEFAULT_DESC, "publisher": PUBLISHER_LD},
          dict({"@context": "https://schema.org"}, **PUBLISHER_LD)]
    write("news.html", layout("Aktuelle HR-News aus der Schweiz", body, 0, active="news",
          desc="Alle aktuellen HR-News aus der Schweiz: Arbeitsrecht und Urteile, Gesetze, Lohn und Sozialversicherungen, Arbeitsmarkt, Gesundheit, HR-Tech, Praxis und Legal. Täglich neu, immer mit Quellen."))


def _hexmix(h, o, t):
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(o[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def binder_stack_svg():
    """Titelbild der Startseite: Stapel Bundesordner, beschriftet nach Themen, in den Rubrikfarben (alle Sprachen)."""
    labels = {"de": ["Arbeitsrecht", "Lohn & AHV", "Kündigung", "Datenschutz", "Sozialversicherungen"],
              "fr": ["Droit du travail", "Salaire & AVS", "Licenciement", "Protection des données", "Assurances sociales"],
              "it": ["Diritto del lavoro", "Salario & AVS", "Disdetta", "Protezione dei dati", "Assicurazioni sociali"],
              "en": ["Employment law", "Pay & pensions", "Dismissal", "Data protection", "Social insurance"]}[LANG]
    colors = ["#5a46d6", "#217b5d", "#ff6f59", "#3d5a80", "#2b6eaa"]
    tilt = [(-1.6, 40), (1.1, -10), (-0.8, 60), (1.4, 10), (-1.0, 45)]
    W, H = 820, 118
    defs = ['<filter id="b3sh" x="-10%" y="-30%" width="120%" height="180%"><feDropShadow dx="0" dy="16" stdDeviation="14" flood-color="#000" flood-opacity=".45"/></filter>'
            '<filter id="b3tex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="1.6 .12" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .09 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>'
            '<linearGradient id="b3ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4f4f7"/><stop offset=".45" stop-color="#b9b8c2"/><stop offset="1" stop-color="#6e6c7a"/></linearGradient>'
            '<radialGradient id="b3hole" cx=".45" cy=".35" r=".7"><stop offset="0" stop-color="#3a3548"/><stop offset="1" stop-color="#0d0b14"/></radialGradient>'
            '<linearGradient id="b3label" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbf8f1"/><stop offset="1" stop-color="#e9e4d8"/></linearGradient>']
    parts = []
    for i, (lab, c, (rot, dx)) in enumerate(zip(labels, colors, tilt)):
        defs.append(f'<linearGradient id="b3g{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_hexmix(c, "#ffffff", .22)}"/><stop offset=".18" stop-color="{c}"/>'
                    f'<stop offset=".85" stop-color="{_hexmix(c, "#000000", .22)}"/><stop offset="1" stop-color="{_hexmix(c, "#000000", .45)}"/></linearGradient>')
        fs = 44
        lw = 56 + len(lab) * 0.6 * fs
        if lw > 600:
            fs = round((600 - 56) / (len(lab) * 0.6), 1)
            lw = 600
        top = (f'<path d="M14 0 L{W} 0 L{W + 30} -46 L52 -46 Z" fill="{_hexmix(c, "#000000", .30)}"/><path d="M14 0 L{W} 0 L{W + 6} -9 L20 -9 Z" fill="{_hexmix(c, "#ffffff", .12)}"/>') if i == 0 else ""
        parts.append(f'<g transform="translate({dx} {118 + i * (H + 4)}) rotate({rot} {W // 2} {H // 2})" filter="url(#b3sh)">{top}'
                     f'<rect width="{W}" height="{H}" rx="6" fill="url(#b3g{i})"/><rect width="{W}" height="{H}" rx="6" fill="#fff" filter="url(#b3tex)"/>'
                     f'<rect width="{W}" height="3" fill="#fff" opacity=".18"/>'
                     f'<rect x="48" y="20" width="{lw:.0f}" height="{H - 40}" rx="6" fill="url(#b3label)" stroke="#000" stroke-opacity=".08"/>'
                     f'<text x="76" y="{H // 2 + round(fs / 3)}" font-size="{fs}" fill="#2b2540" style="font-family:var(--font-body);font-weight:800;letter-spacing:-.01em">{e(lab)}</text>'
                     f'<circle cx="{W - 110}" cy="{H // 2}" r="33" fill="url(#b3ring)"/><circle cx="{W - 110}" cy="{H // 2}" r="23" fill="url(#b3hole)"/></g>')
    return (f'<svg class="hh-binders" viewBox="0 -20 900 720" preserveAspectRatio="xMinYMid slice" aria-hidden="true" focusable="false">'
            f'<defs>{"".join(defs)}</defs>{"".join(parts)}</svg>')


def build_home():
    """Aufgeräumte Startseite: kurzer Einstieg, die neusten Schlagzeilen, Kacheln zu den wichtigsten Funktionen."""
    arts = articles()
    cand = [a for a in arts if a["category"] != HOME_DAMPED] or arts
    lead = next((a for a in cand if a.get("featured") and a["published"] == arts[0]["published"]), cand[0])
    news = [lead] + [a for a in arts if a is not lead][:3]
    newest_day = arts[0]["published"]
    today_count = sum(1 for a in arts if a["published"] == newest_day)

    def teaser(a, n=130):
        t = a["teaser"]
        return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " …"

    news_html = "".join(
        f'''<a class="hn-item{" hn-top" if i == 0 else ""}" href="artikel/{a["id"]}.html" style="{cat_style(a["category"])}">
  <span class="hn-meta">{'<span class="hn-pill">Top-Thema</span>' if i == 0 else ""}<span class="hn-cat">{e(CATS[a["category"]][1])}</span><time datetime="{a["published"]}">{d_short(a["published"])}</time></span>
  <b>{e(a["title"])}</b><span class="hn-teaser">{e(teaser(a, 170 if i == 0 else 120))}</span></a>'''
        for i, a in enumerate(news))
    calc_html = "".join(f'<li>{e(t)}</li>' for k, t, _, c in tools.RECHNER)
    n_bg = len(background_articles())
    up_html = "".join(f'<li><time datetime="{d}">{d_short(d)}</time>{e(l if len(l) <= 60 else l[:60].rsplit(" ", 1)[0] + " …")}</li>' for d, l in upcoming_list()[:2])
    kz = DATA.get("kennzahlen") or {}
    pick = ("AHV-Minimalrente / Monat", "BVG-Eintrittsschwelle", "Säule 3a mit PK")
    kz_rows = [r for r in kz.get("rows", []) if r["label"] in pick][:3]
    kz_html = "".join(f'<li><span>{e(r["label"].replace(" / Monat", ""))}</span><b>{e(r["neu"])}</b></li>' for r in kz_rows)
    try:
        vl = json.load(open(i18n.data_path("vorlagen.json"), encoding="utf-8"))["vorlagen"]
    except Exception:
        vl = []
    vor_html = "".join(f'<li>{e(v["title"])}</li>' for v in vl[:4])

    pf = praxisfragen()

    def tile(href, kicker, title, text, extra="", accent="arbeitsrecht"):
        return f'''<a class="hf-tile" href="{href}" style="{cat_style(accent)}"><span class="hf-kicker">{kicker}</span><h3>{title}</h3><p>{text}</p>{extra}<span class="more">Öffnen</span></a>'''

    tiles = "".join([
        tile("aenderungen.html", "Fristenkalender", "Das ändert sich", "Inkrafttreten, Fristen und Stichtage für HR, nach Monat geordnet.",
             f'<ul class="hf-list hf-dates">{up_html}</ul>' if up_html else "", "gesetze"),
        tile("thema/sozialversicherungen-lohn.html", "Zum Nachschlagen", e(kz.get("title", "Kennzahlen")).replace("Kennzahlen ab 1. Januar", "Kennzahlen"),
             "AHV, BVG, Säule 3a und UVG: alle Werte, bisher und neu.", f'<ul class="hf-list hf-kv">{kz_html}</ul>' if kz_html else "", "lohn"),
        tile("tools.html", "Werkzeuge", "Tools für HR", "Rechner für Lohn, Fristen und Ferien, Vorlagen als Word und PDF und eine Übersicht über HR-Software für die Schweiz.",
             '<ul class="hf-list"><li>Brutto-Netto- und Fristenrechner</li><li>Vorlagen: Kündigung, Verwarnung</li><li>HR-Software im Vergleich</li></ul>', "arbeitsrecht"),
        tile("hintergrund.html", "Vertiefung", "Hintergrund", "Ausführliche Beiträge zu Arbeitsrecht, HR-Praxis und Legal, vom Herausgeber geprüft.", "", "praxis"),
        tile("karriere.html", "Karriere", "Stellen und Weiterbildung", "HR-Jobs in der Schweiz und alle Wege der HR-Weiterbildung bis zur HR-Leitung.", "", "arbeitsmarkt"),
        (tile(f"praxis/{pf[0]['id']}.html", "Frage der Woche", e(pf[0]["title"]), e(pf[0]["kurz"][:120].rsplit(" ", 1)[0]) + " …", "", "gesundheit") if pf else
         tile("thema/index.html", "Nachschlagen", "Themen von A bis Z", "Kündigung, Lohnfortzahlung, Arbeitszeugnis und mehr: das Wichtigste pro Thema.", "", "digital")),
    ])
    body = f"""<section class="home-hero hh-v3"><div class="hh-stack">{binder_stack_svg()}</div><div class="wrap hh-inner"><div class="hh-text">
  <span class="hand">Die Plattform für HR in der Schweiz</span>
  <h1>Alles, was HR wissen muss</h1>
  <p class="lead">Jeden Werktag die wichtigsten News zu Arbeitsrecht, Lohn und Sozialversicherungen, dazu Fristenkalender, Rechner, Vorlagen und Karriere-Infos. Für HR- und Legal-Verantwortliche, kurz eingeordnet und immer mit Quellen.</p>
  <div class="hh-actions"><a class="btn hh-primary" href="news.html">Zu den News</a><a class="btn btn-ghost hh-ghost" href="newsletter.html">Newsletter abonnieren</a></div>
</div></div></section>
<section class="home-news"><div class="wrap">
  <div class="block-head"><div><span class="hand">Neu auf dem Radar</span><h2>Die neusten News</h2><p class="hn-sub">{d_day(newest_day)} · {today_count} {"neuer Beitrag" if today_count == 1 else "neue Beiträge"}</p></div><a class="more-link" href="news.html">Alle News →</a></div>
  <div class="hn-grid">{news_html}</div>
</div></section>
<section class="home-stat"><div class="wrap">{statistik.box("", "kuendigung")}</div></section>
<section class="home-features"><div class="wrap">
  <div class="block-head"><div><span class="hand">Mehr auf HR Radar</span><h2>Alles für den HR-Alltag</h2></div></div>
  <div class="hf-grid">{tiles}</div>
  <div class="hf-nl"><div><h3>Der Newsletter</h3><p>Jeden Dienstag die wichtigsten HR-News, nur zu den Themen, die du wählst. Kostenlos, jederzeit abbestellbar.</p></div><a class="btn" href="newsletter.html">Jetzt abonnieren</a></div>
  <div class="home-about"><h2>Über HR Radar</h2>
  <p>{e(SITE_NAME)} ist eine unabhängige Plattform für HR in der Schweiz. Die <a href="news.html">HR-News</a> bündeln täglich die wichtigsten Neuigkeiten für HR-Leitende, HR-Fachleute und Legal-Verantwortliche in der Schweiz: neue <a href="rubrik/arbeitsrecht.html">Urteile zum Arbeitsrecht</a> vom Bundesgericht und von kantonalen Gerichten, <a href="rubrik/gesetze.html">Gesetzesänderungen</a> und Vernehmlassungen, <a href="rubrik/lohn.html">Lohn, AHV und Pensionskasse</a>, den <a href="rubrik/arbeitsmarkt.html">Schweizer Arbeitsmarkt</a>, <a href="rubrik/gesundheit.html">Gesundheit am Arbeitsplatz</a>, <a href="rubrik/digital.html">HR-Tech und KI</a> sowie <a href="rubrik/legal.html">Rechtsänderungen für Unternehmen</a>. Jeder Beitrag fasst öffentliche Quellen wie Medienmitteilungen von Bund und Kantonen, Urteile, Studien und Medienberichte in eigenen Worten zusammen, verlinkt die Quellen und sagt, was die Neuigkeit für die HR-Praxis bedeutet.</p>
  <p>Dazu kommen die Zeitleiste <a href="aenderungen.html">«Das ändert sich»</a> mit allen Fristen und Inkrafttreten, <a href="rechner/index.html">Rechner</a> für Brutto-Netto-Lohn, Kündigungsfristen, Sperrfristen, Lohnfortzahlung und Ferien, <a href="thema/index.html">Themenseiten von A bis Z</a>, wöchentliche <a href="praxis/index.html">Praxisfragen</a>, eine Sammlung wichtiger <a href="urteile/index.html">Urteile des Bundesgerichts und kantonaler Gerichte</a>, <a href="hintergrund.html">Hintergrundartikel</a>, eine <a href="software/index.html">Übersicht über HR-Software für die Schweiz</a>, Informationen zu <a href="karriere.html">Jobs, Weiterbildung und Studium im HR</a> sowie der kostenlose <a href="newsletter.html">Newsletter</a> mit den Themen deiner Wahl.</p></div>
</div></section>"""
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": SITE_URL, "inLanguage": "de-CH",
           "description": DEFAULT_DESC, "publisher": PUBLISHER_LD},
          dict({"@context": "https://schema.org"}, **PUBLISHER_LD)]
    write("index.html", layout(SITE_NAME, body, 0, active="home", ld=ld, show_cats=False))


COFFEE = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5z"/><path d="M17 10h1.5a2.5 2.5 0 0 1 0 5H17"/><path d="M8 3v3M12 3v3"/></svg>'


def lead_hr(a):
    """Erster Praxis-Hinweis des Top-Themas («Das heisst für HR»), ohne den Vorspann."""
    if not a.get("takeaways"):
        return ""
    tip = re.sub(r"^\s*Das heisst für HR:\s*", "", a["takeaways"][0]).strip()
    if tip:
        tip = tip[0].upper() + tip[1:]
    return f'<div class="lead-hr"><b>Das heisst für HR</b><p>{e(tip)}</p></div>'


def nl_inline(up="", heading="Das Wichtigste der Woche im Postfach",
              text="Kompakt und mit Link zu jedem Beitrag. Kostenlos und jederzeit abbestellbar.", narrow=False):
    """Kompakte Newsletter-Anmeldung (alle Rubriken und Eilmeldungen; Themenwahl auf newsletter.html).
    narrow=True: einspaltig für schmale Spalten (Artikel, Themenseiten), ohne eigenen Abschnitt."""
    if not NL_ACTION:
        return ""
    topics = "".join(f'<input type="hidden" name="{nl.ATTR[k]}" value="1">' for k in CATS)
    dse = f" <a href='{up}datenschutz.html'>Datenschutz</a>" if HAS_PUBLISHER else ""
    box = f"""<div class="nl-box{' nl-box-narrow' if narrow else ''}" id="newsletter">
  <div><span class="hand">Newsletter · jeden Dienstag</span><h2>{e(heading)}</h2><p>{e(text)}</p></div>
  <form class="nl-inline" action="{e(NL_ACTION)}" method="post">
    <div class="nl-row"><label class="sr-only" for="nl-email-inline">E-Mail-Adresse</label><input type="email" id="nl-email-inline" name="EMAIL" required autocomplete="email" placeholder="name@firma.ch"><button class="btn" type="submit">Abonnieren</button></div>
    <label class="consent"><input type="checkbox" name="OPT_IN" value="1" required><span>Ich bin einverstanden, dass meine E-Mail-Adresse für den Newsletter gespeichert und vom Versanddienst Brevo verarbeitet wird. Abmelden ist jederzeit möglich.{dse}</span></label>
    {topics}<input type="hidden" name="{nl.ALERT_ATTR}" value="1">
    <input type="text" name="email_address_check" value="" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">
    <input type="hidden" name="locale" value="{LANG}"><input type="hidden" name="html_type" value="simple">
    <p class="nl-small">Du erhältst alle Rubriken und seltene Eilmeldungen. <a href="{up}newsletter.html#anmelden">Themen selbst wählen</a></p>
  </form>
</div>"""
    return box if narrow else f'<section class="nl-band"><div class="wrap">{box}</div></section>'


def nl_nudge(up="", href=None, text="Jeden Dienstag die wichtigsten HR-News der Woche kompakt im Postfach. Kostenlos und jederzeit abbestellbar."):
    """Kurzer Newsletter-Hinweis mitten im Inhalt (eine Zeile, Button zur Anmeldung)."""
    if not NL_ACTION:
        return ""
    href = href or f"{up}newsletter.html#anmelden"
    return (f'<aside class="nl-nudge" aria-label="Newsletter"><div><b>Willst du auf dem Laufenden bleiben?</b> '
            f'<span>{e(text)}</span></div><a class="btn" href="{href}">Newsletter abonnieren</a></aside>')


def support_box(up, heading="Hat dir dieser Beitrag geholfen?"):
    """Dezenter Unterstuetzen-Kasten. Erscheint erst, wenn site.support_url gesetzt ist."""
    if not SUPPORT_URL:
        return ""
    return f"""<aside class="support-box" aria-label="HR Radar unterstützen"><span class="icon">{COFFEE}</span><div><h2>{e(heading)}</h2><p>{e(SITE_NAME)} ist kostenlos, werbefrei und unabhängig. Wenn du die Arbeit daran unterstützen möchtest, freuen wir uns über einen Kaffee.</p></div><a class="btn" href="{e(SUPPORT_URL)}" target="_blank" rel="noopener">Einen Kaffee spendieren</a></aside>"""


def build_support():
    if not SUPPORT_URL:
        return
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Unterstützen</span></span>
<h1>{e(SITE_NAME)} unterstützen</h1>
<p class="lead">{e(SITE_NAME)} ist kostenlos, ohne Werbung und ohne Paywall. Jeden Werktag fassen wir zusammen, was HR- und Legal-Verantwortliche in der Schweiz wissen müssen, immer mit Quellen.</p>
<p>Recherche, Hosting, Newsletter-Versand und die Pflege der Themenseiten und Rechner kosten Zeit und etwas Geld. Wenn dir {e(SITE_NAME)} im Arbeitsalltag hilft, kannst du die Arbeit mit einem freiwilligen Beitrag unterstützen. Jeder Betrag hilft, auch ein einzelner Kaffee.</p>
<p><a class="btn red" href="{e(SUPPORT_URL)}" target="_blank" rel="noopener">Einen Kaffee spendieren</a></p>
<h2>Gut zu wissen</h2>
<ul><li>Die Zahlung läuft über Buy Me a Coffee. Wir sehen keine Kartendaten.</li><li>Der Beitrag ist freiwillig und an keine Gegenleistung gebunden. Alle Inhalte bleiben für alle frei zugänglich.</li><li>{e(SITE_NAME)} ist keine gemeinnützige Organisation. Beiträge sind deshalb nicht steuerlich abziehbar.</li></ul>
<p>Andere Wege, uns zu helfen: <a href="newsletter.html">Newsletter abonnieren</a> und {e(SITE_NAME)} Kolleginnen und Kollegen weiterempfehlen.</p>
</div>"""
    write("unterstuetzen.html", layout("Unterstützen", body, 0, show_cats=False, desc=f"{SITE_NAME} ist kostenlos und werbefrei. Mit einem freiwilligen Beitrag unterstützt du die Arbeit an der Newsplattform für HR und Legal in der Schweiz."))


def build_jobs():
    path = os.path.join(ROOT, "data", "stellen.json")
    data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"jobs": []}
    jobs = data.get("jobs", [])
    firms = sorted({j["c"] for j in jobs if j.get("c")})
    rows = "".join(
        f'<!--notr--><li class="job" data-q="{e((j["t"] + " " + j["c"] + " " + j["o"]).lower())}"><a href="{e(j["u"])}" target="_blank" rel="noopener nofollow{' sponsored' if j.get('s') == 'Jooble' else ''}">'
        f'<span class="job-t">{e(j["t"])}</span><span class="job-m">{job_meta(j)}</span></a></li><!--/notr-->'
        for j in jobs)
    empty = '<p class="job-empty">Im Moment sind keine passenden HR-Stellen erfasst. Die Liste wird täglich aktualisiert.</p>'
    upd = f' Stand: {d_short(data["updated"])}.' if data.get("updated") else ""
    body = f"""<div class="narrow page">
<div class="crumbs"><a href="karriere.html">Karriere im HR</a> › Stellen</div>
<h1>HR-Stellen in der Schweiz</h1>
<p class="lead">Offene Stellen im HR: HR Business Partner, HR-Leitung, Payroll, Recruiting, People &amp; Culture. Direkt von den Karriereseiten der Arbeitgeber, täglich aktualisiert.</p>
<div class="search-box job-search">{SEARCH}<input type="search" id="job-q" placeholder="Filtern nach Titel, Firma oder Ort, z.B. Payroll, Basel" aria-label="Stellen filtern"></div>
<div class="job-chips" aria-label="Schnellfilter">{"".join(f'<button type="button" class="topic job-chip" data-f="{e(x)}">{e(x)}</button>' for x in ("Zürich", "Basel", "Bern", "Luzern", "Zug", "St. Gallen", "Aargau", "Genf", "Lausanne", "HR Business Partner", "Leiter HR", "Payroll", "Recruit", "Generalist"))}</div>
<p class="job-count" id="job-count">{len(jobs)} {"Stelle" if len(jobs) == 1 else "Stellen"} bei {len(firms)} {"Arbeitgeber" if len(firms) == 1 else "Arbeitgebern"}.{upd}</p>
{f'<ul class="jobs" id="jobs">{rows}</ul>' if jobs else empty}
<div class="job-none" id="job-none" hidden><p>Keine Stelle passt zu «<span id="job-none-q"></span>».</p><button type="button" class="btn ghost" id="job-reset">Filter zurücksetzen</button></div>
<p class="job-more-row" id="job-more-row" hidden><button type="button" class="btn ghost" id="job-more">Weitere Stellen anzeigen</button></p>
<div class="job-note"><h2>So funktioniert die Liste</h2>
<p>Wir zeigen ausschliesslich Stellen, welche die Arbeitgeber selbst auf ihren Karriereseiten veröffentlichen, und verlinken direkt auf das Originalinserat. Die Bewerbung läuft beim Arbeitgeber; {e(SITE_NAME)} erhält keine Bewerbungsdaten. Ein Teil der Stellen stammt aus der Jobsuchmaschine Jooble, der Rest direkt aus den Bewerbungssystemen der Arbeitgeber. Angaben ohne Gewähr, massgebend ist das Inserat des Arbeitgebers.</p>
<p>Du möchtest, dass deine HR-Stellen hier erscheinen? {f'Schreib uns an {CONTACT_LINK}.' if CONTACT_LINK else '<a href="ueber.html">Melde dich bei uns.</a>'}</p>
<p>Passend dazu: <a href="weiterbildung.html">Weiterbildung im HR</a> · <a href="thema/arbeitsvertrag.html">Arbeitsvertrag</a> · <a href="thema/probezeit.html">Probezeit</a> · <a href="thema/kuendigung.html">Kündigungsfristen</a> · <a href="rechner/index.html">Rechner</a></p></div>
</div>
<script>
(function () {{
  var q = document.getElementById('job-q'), list = document.getElementById('jobs'), cnt = document.getElementById('job-count');
  if (!q || !list) return;
  var items = list.querySelectorAll('.job'), base = cnt.textContent, PAGE = 30, shown = PAGE;
  var none = document.getElementById('job-none'), noneQ = document.getElementById('job-none-q'), moreRow = document.getElementById('job-more-row'), more = document.getElementById('job-more');
  function apply() {{
    var t = q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean), n = 0;
    items.forEach(function (li) {{ var ok = t.every(function (w) {{ return li.dataset.q.indexOf(w) > -1; }}); if (ok) n++; li.hidden = !(ok && (t.length || n <= shown)); }});
    cnt.textContent = t.length ? n + ' von ' + items.length + ' Stellen' : base;
    none.hidden = !(t.length && n === 0); noneQ.textContent = q.value.trim();
    var rest = items.length - shown;
    moreRow.hidden = t.length > 0 || rest <= 0;
    more.textContent = 'Weitere ' + Math.min(PAGE, rest) + ' von ' + rest + ' Stellen anzeigen';
  }}
  document.querySelectorAll('.job-chip').forEach(function (b) {{ b.addEventListener('click', function () {{ q.value = q.value.trim().toLowerCase() === b.dataset.f.toLowerCase() ? '' : b.dataset.f; apply(); }}); }});
  q.addEventListener('input', apply);
  more.addEventListener('click', function () {{ shown += PAGE; apply(); }});
  document.getElementById('job-reset').addEventListener('click', function () {{ q.value = ''; apply(); q.focus(); }});
  apply();
  if (location.hash.length > 1) {{ q.value = decodeURIComponent(location.hash.slice(1)); q.dispatchEvent(new Event('input')); }}
}})();
</script>"""
    write("stellen.html", layout("HR-Stellen Schweiz", body, 0, active="karriere", noindex=not JOBS_ON,
          desc="Aktuelle HR-Stellen in der Schweiz: HR Business Partner, HR-Leitung, Payroll, Recruiting und People & Culture, direkt von den Karriereseiten der Arbeitgeber."))


def build_career():
    path = os.path.join(ROOT, "data", "stellen.json")
    data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"jobs": []}
    jobs = data.get("jobs", [])
    top = "".join(
        f'<li class="job"><a href="{e(j["u"])}" target="_blank" rel="noopener nofollow{" sponsored" if j.get("s") == "Jooble" else ""}"><span class="job-t">{e(j["t"])}</span>'
        f'<span class="job-m">{job_meta(j)}</span></a></li>'
        for j in jobs[:4])
    chips = "".join(f'<a class="topic" href="stellen.html#{e(x)}">{e(x)}</a>' for x in ("Zürich", "Basel", "Bern", "Luzern", "Genf", "HR Business Partner", "Leiter HR", "Payroll", "Recruit", "Generalist"))
    jobs_block = (f"""<p class="job-count">{len(jobs)} offene HR-Stellen in der ganzen Schweiz, täglich aktualisiert.</p>
<div class="job-chips">{chips}</div>
<ul class="jobs">{top}</ul>
<p><a class="btn" href="stellen.html">Alle {len(jobs)} HR-Stellen ansehen</a></p>""" if JOBS_ON else
        '<p>Die Stellenliste wird gerade aufgebaut und erscheint hier, sobald genügend Inserate vorliegen.</p>')
    steps = [
        ("1", "Einstieg", "HR-Assistent/in mit Zertifikat HRSE", "Grundlagen der Personaladministration, rund ein Semester. Zulassung zur Berufsprüfung."),
        ("2", "Fachausweis", "HR-Fachfrau/HR-Fachmann mit eidg. Fachausweis", "Der zentrale Berufsabschluss im HR, drei Fachrichtungen, «Professional Bachelor»."),
        ("3", "Diplom", "Leiter/in Human Resources mit eidg. Diplom", "Für HR-Leitung und Strategie, höhere Fachprüfung, «Professional Master»."),
        ("+", "Hochschule", "CAS, DAS und MAS in HRM oder Arbeitsrecht", "Berufsbegleitend an ZHAW, FHNW, BFH und weiteren, vor allem mit Hochschulabschluss."),
    ]
    steps_html = "".join(f'<a class="career-step" href="weiterbildung.html"><span class="step-no">{n}</span><span class="step-k">{e(k)}</span><b>{e(h)}</b><span>{e(p)}</span></a>' for n, k, h, p in steps)
    faqs = [("unterschied-leiter-hr-mas-hrm", "Leiter/in HR mit eidg. Diplom oder MAS HRM?"),
            ("unterschied-arbeitszeugnis-arbeitsbestaetigung", "Arbeitszeugnis oder Arbeitsbestätigung?"),
            ("unterschied-befristet-unbefristet", "Befristeter oder unbefristeter Vertrag?"),
            ("unterschied-temporaer-festanstellung", "Temporärstelle oder Festanstellung?"),
            ("probezeit", "Probezeit: Dauer, Verlängerung, Kündigung"),
            ("arbeitsvertrag", "Arbeitsvertrag: was hineingehört"),
            ("konkurrenzverbot", "Konkurrenzverbot beim Stellenwechsel"),
            ("arbeitszeugnis", "Arbeitszeugnis richtig lesen und formulieren")]
    faqs_extra = '<li><a href="vorlagen/kuendigung-arbeitnehmer.html">Vorlage: Kündigung durch den Arbeitnehmer (Word/PDF)</a></li><li><a href="vorlagen/rueckzahlungsvereinbarung-weiterbildung.html">Vorlage: Rückzahlungsvereinbarung Weiterbildung</a></li>'
    slugs = {x["slug"] for x in THEMEN}
    faq_html = "".join(f'<li><a href="thema/{s}.html">{e(lbl)}</a></li>' for s, lbl in faqs if s in slugs) + faqs_extra
    tiles = f"""<div class="career-hub">
  <a class="hub-tile" href="stellen.html" style="{cat_style("arbeitsmarkt")}"><span class="hf-kicker">HR-Jobs</span><h2>Stellen im HR</h2><p>{f"{len(jobs)} offene HR-Stellen in der ganzen Schweiz, täglich aktualisiert: HR Business Partner, HR-Leitung, Payroll, Recruiting." if JOBS_ON else "Offene HR-Stellen in der ganzen Schweiz, direkt von den Karriereseiten der Arbeitgeber."}</p><span class="more">Zu den HR-Jobs →</span></a>
  <a class="hub-tile" href="weiterbildung.html" style="{cat_style("praxis")}"><span class="hf-kicker">Weiterbildung</span><h2>HR-Weiterbildung</h2><p>HR-Assistent/in, eidg. Fachausweis, eidg. Diplom, CAS und MAS: Abschlüsse, Kosten, Bundesbeiträge und ein Schulfinder mit über 60 Schulen.</p><span class="more">Zur Weiterbildung →</span></a>
  <a class="hub-tile" href="ausbildung.html" style="{cat_style("digital")}"><span class="hf-kicker">Ausbildung und Studium</span><h2>Lehre und Studium</h2><p>Kaufmännische Lehre, Bachelor mit HR-Vertiefung, Psychologie mit Arbeits- und Organisationspsychologie, Master und Recht.</p><span class="more">Zu Ausbildung und Studium →</span></a>
</div>"""
    body = f"""<section class="cat-hero" style="{cat_style("praxis")}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS["praxis"]}</span>
  <div><span class="hand">Karriere</span><h1>Karriere im HR: Jobs, Weiterbildung und Studium</h1><p class="lead">Alles für den nächsten Schritt im HR: offene Stellen in der ganzen Schweiz, die eidgenössischen HR-Abschlüsse und Hochschul-Weiterbildungen sowie die Studiengänge mit HR-Bezug.</p></div>
</div></section>
<div class="narrow page career">
{tiles}
<h2 id="weg">Der Weg im HR</h2>
<p>Die eidgenössischen HR-Abschlüsse bauen aufeinander auf. Daneben bieten Fachhochschulen berufsbegleitende CAS und MAS an.</p>
<div class="career-steps">{steps_html}</div>
<div class="pdf-cta"><div><b>Der Bund zahlt mit</b><p>Für Kurse, die auf eine eidgenössische Prüfung vorbereiten, übernimmt der Bund 50 Prozent der Kursgebühren, höchstens CHF 9'500 beim Fachausweis und CHF 10'500 beim Diplom. Voraussetzung: Du legst die Prüfung ab.</p></div><a class="btn red" href="weiterbildung.html">Alle Abschlüsse, Schulen und Kosten</a></div>
<h2 id="stellen">Neue HR-Stellen</h2>
{jobs_block}
<h2>Häufige Fragen rund um Stelle und Karriere</h2>
<ul class="edu-list">{faq_html}</ul>
</div>"""
    write("karriere.html", layout("Karriere im HR: Jobs, Weiterbildung und Studium", body, 0, active="karriere",
          desc="Karriere im HR in der Schweiz: aktuelle HR-Jobs, HR-Weiterbildung vom HR-Assistenten bis zum eidg. Diplom und MAS sowie HR-Studium an Fachhochschulen und Universitäten."))



# Inhaltliche Verwandtschaft zweier Beiträge: gemeinsame Tags und Rechtsgrundlagen zählen,
# gleiche Rubrik und Aktualität geben den Ausschlag bei Gleichstand.
def _relscore(a, b):
    ta = {t.lower() for t in a.get("tags", [])}; tb = {t.lower() for t in b.get("tags", [])}
    ra = {r.split()[0].lower() for r in a.get("refs", []) if r}; rb = {r.split()[0].lower() for r in b.get("refs", []) if r}
    ra = {x for x in ra if not x.startswith("art")}; rb = {x for x in rb if not x.startswith("art")}
    return 3 * len(ta & tb) + 2 * len(ra & rb) + (1 if a["category"] == b["category"] else 0)


def related_for(a, n=3, min_score=0):
    pool = [x for x in articles() if x["id"] != a["id"]]
    scored = sorted(pool, key=lambda x: (_relscore(a, x), x["published"]), reverse=True)
    return [x for x in scored if _relscore(a, x) >= min_score][:n]


# Erste Erwähnung eines Themas im Fliesstext verlinkt auf die Themenseite (höchstens 3 pro Beitrag).
INLINE_THEME_LINKS = [
    (r"Sperrfristen?", "sperrfristen"), (r"Probezeit", "probezeit"), (r"Arbeitszeugnis(?:se|ses)?", "arbeitszeugnis"),
    (r"Konkurrenzverbot(?:e|s)?", "konkurrenzverbot"), (r"Kurzarbeit(?:sentschädigung)?", "kurzarbeit"),
    (r"Quellensteuer", "quellensteuer"), (r"Stellenmeldepflicht", "stellenmeldepflicht"),
    (r"Massenentlassung(?:en)?", "massenentlassung"), (r"Änderungskündigung(?:en)?", "aenderungskuendigung"),
    (r"Aufhebungs(?:vertrag|vereinbarung)", "aufhebungsvertrag"), (r"Freistellung", "freistellung"),
    (r"fristlose(?:n)? Kündigung", "fristlose-kuendigung"), (r"missbräuchliche(?:n)? Kündigung", "missbraeuchliche-kuendigung"),
    (r"Lohnfortzahlung", "lohnfortzahlung-krankheit"), (r"Krankentaggeld(?:versicherung)?", "krankentaggeldversicherung"),
    (r"Arztzeugnis(?:se|ses)?", "arztzeugnis"), (r"Überstunden", "ueberstunden-ueberzeit"), (r"Überzeit", "ueberstunden-ueberzeit"),
    (r"Arbeitszeiterfassung", "arbeitszeiterfassung"), (r"Lohnausweis(?:es)?", "lohnausweis"),
    (r"Mindestl(?:ohn|öhne)", "mindestloehne"), (r"Lohngleichheit(?:sanalyse)?", "lohngleichheit"),
    (r"Transparenzregister", "transparenzregister"), (r"Homeoffice", "homeoffice"),
    (r"Scheinselbst(?:ä|a)ndigkeit", "scheinselbstaendigkeit"), (r"Spesen(?:reglement)?", "spesen"),
    (r"13\. Monatslohn(?:s|es)?", "dreizehnter-monatslohn-bonus"), (r"Gratifikation", "dreizehnter-monatslohn-bonus"),
    (r"(?:Mutterschafts|Vaterschafts)urlaub", "mutterschaft-vaterschaft"), (r"Ferienanspruch", "ferien"),
    (r"Kündigungsgespräch", "kuendigungsgespraech"), (r"Datenschutzgesetz", "datenschutz-arbeitsverhaeltnis"),
]
_INLINE_RX = [(re.compile(r"(?<![\w-])(" + p + r")(?![\w-])"), slug) for p, slug in INLINE_THEME_LINKS]


def link_themes_inline(paragraphs, up, limit=3):
    """paragraphs: bereits escapte Absätze. Gibt die Absätze mit höchstens `limit` Themenlinks zurück."""
    known = {t["slug"] for t in THEMEN}
    used, out = set(), []
    for p in paragraphs:
        for rx, slug in _INLINE_RX:
            if len(used) >= limit:
                break
            if slug in used or slug not in known:
                continue
            m = rx.search(p)
            if m:
                href = up + (THEME_ROOT_PAGES.get(slug) or f"thema/{slug}.html")
                p = p[:m.start()] + f'<a class="inline-theme" href="{href}">{m.group(1)}</a>' + p[m.end():]
                used.add(slug)
        out.append(p)
    return out


def article_links(html_text, a, up):
    """Interne Links aus a["links"]: [{"href": "...", "text": [Wortlaut je Sprache]}]; erste Fundstelle pro Absatz wird verlinkt."""
    for l in a.get("links", []):
        for t in l["text"]:
            et = e(t)
            i = html_text.find(et)
            if i >= 0 and '<a ' not in html_text[max(0, i - 80):i]:
                html_text = html_text[:i] + f'<a class="inline-tool" href="{up}{l["href"]}">{et}</a>' + html_text[i + len(et):]
                break
    return html_text


def build_article(a, draft=False):
    if not draft and len(a["title"]) > 60 and not a.get("seo_title"):
        print(f"Hinweis: {a['id']} hat einen Titel über 60 Zeichen ohne seo_title")
    up = "../"
    k = a["category"]
    _sl = a.get("sections", [])
    _paras = link_themes_inline([e(s['p']) for s in _sl], up)
    _paras = [article_links(x, a, up) for x in _paras]
    secs = "".join(f"<h2 id=\"abschnitt-{i + 1}\">{e(s['h'])}</h2><p>{_paras[i]}</p>" + (nl_nudge(up, "#newsletter") if not draft and i == 1 and len(_sl) >= 3 else "") for i, s in enumerate(_sl))
    tldr = f'<div class="tldr"><span class="hand">In 30 Sekunden</span><p>{e(a["summary"])}</p></div>' if a.get("sections") else f'<div class="body"><p>{e(a["summary"])}</p></div>'
    _tk = [re.sub(r"^\s*Das heisst für (HR|Legal|HR und Legal|Arbeitgeber)\s*[:–-]\s*", "", t) for t in a.get("takeaways", [])]
    takeaways = "".join(f"<li>{article_links(e(t[:1].upper() + t[1:]), a, up)}</li>" for t in _tk)
    _uidx = urteile.page_index(sys.modules[__name__])
    def _ref(r):
        d = _uidx.get(urteile.az_key(r))
        if d and d["href"] != f"artikel/{a['id']}.html":
            return f'<a class="ref" href="{up}{d["href"]}">{e(r)}</a>'
        return f'<span class="ref">{e(r)}</span>'
    refs = "".join(_ref(r) for r in a.get("refs", []))
    srcs = "".join(f'<li><a href="{e(s["url"])}" rel="noopener">{e(s["label"])}</a></li>' for s in a.get("sources", []))
    tags_html = "".join(f'<a class="topic" href="{up}suche.html#{tag_q(t)}">{e(t)}</a>' for t in a.get("tags", []))
    _all = {x["id"]: x for x in articles()}
    see = [_all[i] for i in a.get("see_also", []) if i in _all and i != a["id"]]
    if not see:
        see = related_for(a, n=2, min_score=6)
    if see:
        secs += '<div class="see-also"><span class="hand">Lies auch</span><ul>' + "".join(
            f'<li><a href="{up}artikel/{x["id"]}.html">{e(x["title"])}</a></li>' for x in see) + "</ul></div>"
    related = [x for x in related_for(a, n=6) if x not in see][:3]
    event = f'<p class="event">Ereignis vom {d_long(a["date"])}</p>' if a.get("date") and a["date"] != a["published"] else ""
    refs_block = f'<p class="refs-label">Rechtsgrundlagen und Stichworte</p><div class="refs">{refs}</div>' if refs else ""
    themes_html = "".join(f'<a class="topic theme-link" href="{up}{THEME_ROOT_PAGES.get(t["slug"]) or "thema/" + t["slug"] + ".html"}">Themenseite: {e(t.get("short") or t["title"].split(":")[0])}</a>' for t in themes_for(a))
    practice_h = "Das heisst für Legal" if k == "legal" else "Das heisst für HR"
    toc = ""
    if len(a.get("sections", [])) >= 4:
        toc_items = "".join(f'<li><a href="#abschnitt-{i + 1}">{e(s["h"])}</a></li>' for i, s in enumerate(a["sections"]))
        toc_items += f'<li><a href="#praxis">{practice_h}</a></li><li><a href="#q-h">Quellen</a></li>'
        toc = f'<nav class="toc" aria-labelledby="toc-h"><h2 id="toc-h">Inhalt</h2><ol>{toc_items}</ol></nav>'
    banner = '<div class="draft-banner"><b>Entwurf, nicht veröffentlicht.</b> Diese Vorschau ist nur über den direkten Link erreichbar und erscheint nirgends auf der Seite.</div>' if draft else ""
    body = f"""{banner}<article class="post" style="{cat_style(k)}">
  <div class="post-hero"><div class="narrow">
    <div class="crumbs"><a href="{up}news.html">News</a> › <a href="{up}rubrik/{k}.html">{e(CATS[k][0])}</a></div>
    {meta(a, up, True)}
    <h1>{e(a['title'])}</h1>
    <p class="lead">{e(a['teaser'])}</p>
    {event}
  </div></div>
  <div class="narrow">
    {tldr}
    {"" if draft else statistik.hinweis(up, statistik.artikel_variante(a))}
    {statistik.box(up, "gericht") if a["id"].startswith("urteils-statistik") and not draft else ""}
    {toc}
    <div class="body">{secs}</div>
    <div class="practice" id="praxis"><span class="icon">{BULB}</span><h2>{practice_h}</h2><ul>{takeaways}</ul></div>
    {"" if draft or not statistik.artikel_variante(a) or a["id"].startswith("urteils-statistik") else statistik.box(up, statistik.artikel_variante(a))}
    <section class="sources" aria-labelledby="q-h"><h2 id="q-h">Quellen</h2><!--notr--><ol>{srcs}</ol><!--/notr-->{refs_block}</section>
    <div class="post-foot"><div class="topics">{themes_html}{tags_html}</div><button class="btn ghost" id="copy-link" type="button">{LINK}<span>Link kopieren</span></button></div>
    {"" if draft else nl_inline(up, f"Neues zu {CATS[k][0]} jeden Dienstag im Postfach", "Die wichtigsten Urteile, Gesetzesänderungen und Fristen der Woche, kompakt und mit Quellen. Kostenlos und jederzeit abbestellbar.", narrow=True)}
    {support_box(up)}
  </div>
</article>
<section class="block band-soft"><div class="wrap"><div class="block-head"><div><span class="hand">Weiterlesen</span><h2>Das könnte dich auch interessieren</h2></div></div>
<div class="grid three">{"".join(card(x, up) for x in related)}</div></div></section>"""
    if draft:
        write(f"vorschau/{a['id']}.html", layout("Entwurf: " + a["title"], body, 1, desc=a["teaser"][:160], article=True, noindex=True))
    else:
        url = f"{SITE_URL}artikel/{a['id']}.html"
        og_url = article_og(a)
        mod = a.get("updated", a["published"])
        LASTMOD[f"artikel/{a['id']}.html"] = mod
        art_ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": a["title"] if len(a["title"]) <= 110 else a["title"][:110].rsplit(" ", 1)[0].rstrip(",;:"),
                  "description": a["teaser"], "datePublished": a["published"], "dateModified": mod,
                  "inLanguage": "de-CH", "articleSection": CATS[k][0], "keywords": ", ".join(a.get("tags", [])),
                  "image": [og_url], "mainEntityOfPage": url,
                  "author": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL}, "publisher": PUBLISHER_LD,
                  "isAccessibleForFree": True, "citation": [s["url"] for s in a.get("sources", [])]}
        crumbs = breadcrumb([("Aktuell", SITE_URL), (CATS[k][0], f"{SITE_URL}rubrik/{k}.html"), (a["title"], url)])
        extra = f'<meta property="article:published_time" content="{a["published"]}">\n<meta property="article:modified_time" content="{mod}">\n<meta property="article:section" content="{e(CATS[k][0])}">\n' + "".join(f'<meta property="article:tag" content="{e(t)}">\n' for t in a.get("tags", []))
        desc = (a["teaser"] if len(a["teaser"]) <= 160 else a["teaser"][:157].rsplit(" ", 1)[0] + " …")
        write(f"artikel/{a['id']}.html", layout(a.get("seo_title") or a["title"], body, 1, desc=desc, article=True, ld=[art_ld, crumbs], og_type="article", cat=k, extra_head=extra, og=og_url))


def build_category(k):
    up = "../"
    items = by_cat(k)
    body = f"""<section class="cat-hero" style="{cat_style(k)}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS[k]}</span>
  <div><span class="hand">Rubrik {e(CATS[k][1])}</span><h1>{e(RUBRIK_SEO.get(k, (0, CATS[k][0]))[1])}</h1><p class="lead">{e(CATS[k][2])}</p>{'<p class="lead"><a href="../thema/arbeitsrecht-schweiz.html">Arbeitsrecht Schweiz im Überblick</a>: Rechtsquellen, Arbeitsvertrag, Lohn, Arbeitszeit, Krankheit und Kündigung auf einer Seite.</p>' if k == "arbeitsrecht" else ""}<p class="count">{len(items)} Beiträge</p></div>
</div></section>
<section class="block"><div class="wrap">{statistik.hinweis(up, "kuendigung") if k == "arbeitsrecht" else ""}<h2 class="sr-only">Alle Beiträge der Rubrik</h2><div class="grid">{"".join(card(a, up) + (f'<div class="grid-span">{nl_inline(up, "Willst du auf dem Laufenden bleiben?", f"Neues zu {CATS[k][0]} und den anderen HR-Themen jeden Dienstag kompakt im Postfach. Kostenlos und jederzeit abbestellbar.", narrow=True)}</div>' if i == 5 and len(items) > 8 else "") for i, a in enumerate(items)) or '<p class="empty">Noch keine Beiträge in dieser Rubrik. Schau bald wieder vorbei.</p>'}</div></div></section>"""
    url = f"{SITE_URL}rubrik/{k}.html"
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": CATS[k][0], "description": CATS[k][2], "url": url, "inLanguage": "de-CH",
           "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE_URL}artikel/{a['id']}.html"} for i, a in enumerate(items[:20])]}},
          breadcrumb([("Aktuell", SITE_URL), (CATS[k][0], url)])]
    write(f"rubrik/{k}.html", layout(CATS[k][0], body, 1, desc=CATS[k][2] + " Alle Beiträge mit Quellen.", active="rubrik-" + k, ld=ld, cat=k))


def week_top(items, n=5):
    return sorted(items, key=lambda a: (a.get("featured", False), len(a.get("sources", [])), a["published"]), reverse=True)[:n]


def weeks_map():
    m = {}
    for a in articles():
        m.setdefault(tools.iso_week(a["published"]), []).append(a)
    return m


def home_extras():
    wm = weeks_map()
    wid = max(wm)
    mon, sun = tools.week_range(wid)
    top = capped(week_top(wm[wid], len(wm[wid])), 3, HOME_MAX["week"])
    lis ="".join(f'<li><a href="artikel/{a["id"]}.html">{e(a["title"])}</a></li>' for a in top)
    calc = "".join(f'<a class="tool-chip" href="rechner/{k}.html" style="{cat_style(c)}">{ICONS[c]}{e(t)}</a>' for k, t, _, c in tools.RECHNER)
    y, w = wid.split("-")
    return f"""<section class="block"><div class="wrap"><div class="extras">
  <div class="extra-card week-card"><span class="hand">Die Woche im HR</span><h3><a href="woche/{wid}.html">KW {int(w)}/{y}: Das Wichtigste</a></h3><ol>{lis}</ol><a class="more" href="woche/{wid}.html">Zum Wochenrückblick</a></div>
  <div class="extra-card tools-card"><span class="hand">Werkzeugkiste</span><h3>HR-Rechner</h3><p>Fristen, Lohnfortzahlung, Ferien und BVG in Sekunden berechnet.</p><div class="tool-chips">{calc}</div></div>
</div></div></section>"""


def week_link():
    wm = weeks_map()
    if not wm:
        return ""
    wid = max(wm)
    y, w = wid.split("-")
    return f'<a class="np-week" href="woche/{wid}.html"><span class="hand">Die Woche im HR</span><b>KW {int(w)}/{y}: Das Wichtigste</b><span>Zum Wochenrückblick →</span></a>'


def week_teaser():
    wm = weeks_map()
    if not wm:
        return ""
    wid = max(wm)
    top = week_top(wm[wid], len(wm[wid]))[:3]
    lis = "".join(f'<li><a href="artikel/{a["id"]}.html">{e(a["title"])}</a></li>' for a in top)
    y, w = wid.split("-")
    return f"""<section class="block"><div class="wrap"><div class="extras extras-one">
  <div class="extra-card week-card"><span class="hand">Die Woche im HR</span><h3><a href="woche/{wid}.html">KW {int(w)}/{y}: Das Wichtigste</a></h3><ol>{lis}</ol><a class="more" href="woche/{wid}.html">Zum Wochenrückblick</a> · <a class="more" href="woche/index.html">Alle Wochenrückblicke</a></div>
</div></div></section>"""


CAL_FILE = "termine.ics"


def _ics_text(t):
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _ics_fold(line):
    """Zeilen nach RFC 5545 auf höchstens 75 Bytes falten."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (75 if not parts else 74):
            parts.append(cur.decode("utf-8")); cur = b""
        cur += b
    parts.append(cur.decode("utf-8"))
    return "\r\n ".join(parts)


def build_calendar():
    """Abonnierbarer Kalender mit Inkrafttreten («gilt ab») und Terminen: termine.ics.
    Enthält kommende Einträge und die letzten 60 Tage, damit Abonnierte sie nicht sofort verlieren."""
    today = date.today()
    since = date.fromordinal(today.toordinal() - 60).isoformat()
    stamp = DATA["updated"].replace("-", "") + "T060000Z"
    events = []
    for a in articles():
        if a.get("effective") and a["effective"] >= since:
            events.append((a["effective"], f"{a['title']}", a["teaser"], f"{SITE_URL}artikel/{a['id']}.html", "a-" + a["id"]))
    for t in DATA.get("termine", []):
        if t["date"] >= since:
            uid = "t-" + hashlib.md5((t["date"] + t["label"]).encode("utf-8")).hexdigest()[:16]
            events.append((t["date"], t["label"], "", f"{SITE_URL}aenderungen.html", uid))
    events.sort()
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//{SITE_NAME}//Fristen und Termine//DE", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             f"X-WR-CALNAME:{_ics_text(SITE_NAME)}: Fristen und Termine", "X-WR-TIMEZONE:Europe/Zurich",
             f"X-WR-CALDESC:{_ics_text('Inkrafttreten, Fristen und Termine für HR in der Schweiz. Ohne Gewähr, massgebend sind die verlinkten Quellen.')}",
             "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    host = SITE_URL.split("//", 1)[-1].split("/", 1)[0]
    for d, title, desc, url, uid in events:
        start = date.fromisoformat(d)
        end = date.fromordinal(start.toordinal() + 1)
        text = (desc + "\n\n" if desc else "") + url
        lines += ["BEGIN:VEVENT", f"UID:{uid}@{host}", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
                  f"SUMMARY:{_ics_text(title)}", f"DESCRIPTION:{_ics_text(text)}", f"URL:{url}", "TRANSP:TRANSPARENT", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    with open(os.path.join(ROOT, i18n.PREFIX + CAL_FILE), "w", encoding="utf-8", newline="") as f:  # je Sprache ein Kalender
        f.write("\r\n".join(_ics_fold(l) for l in lines) + "\r\n")
    return len(events)


def cal_subscribe_box():
    https_url = SITE_URL + i18n.PREFIX + CAL_FILE
    webcal = "webcal://" + https_url.split("://", 1)[-1]
    google = "https://calendar.google.com/calendar/r?cid=" + webcal
    return f"""<section class="cal-sub no-print" id="kalender" aria-labelledby="kal-h">
  <h2 id="kal-h">Fristen im eigenen Kalender</h2>
  <p>Abonniere alle Inkrafttreten und Termine in Outlook, Apple Kalender oder Google Kalender. Neue Einträge erscheinen automatisch, ohne dass du etwas tun musst.</p>
  <div class="btn-row"><a class="btn" href="{webcal}">Kalender abonnieren</a><a class="btn ghost" href="{e(google)}" target="_blank" rel="noopener">In Google Kalender</a></div>
  <p class="cal-copy"><label for="cal-url">Link für Outlook im Web und andere Programme</label><span class="cal-copy-row"><input id="cal-url" type="text" readonly value="{https_url}"><button class="btn ghost" type="button" data-copy="#cal-url"><span>Link kopieren</span></button></span></p>
  <p class="hint">In Outlook: Kalender hinzufügen, «Aus dem Internet abonnieren» wählen und den Link einfügen.</p>
</section>"""


def build_changes():
    today = date.today().isoformat()
    entries = []
    for a in articles():
        if a.get("effective") and a["effective"] >= today:
            entries.append({"date": a["effective"], "label": a["title"], "href": f"artikel/{a['id']}.html", "cat": a["category"], "text": a["teaser"]})
    for t in DATA.get("termine", []):
        if t["date"] >= today:
            entries.append({"date": t["date"], "label": t["label"], "href": "", "cat": "", "text": ""})
    entries.sort(key=lambda x: (x["date"], x["href"] == ""))
    months = {}
    for en in entries:
        months.setdefault(en["date"][:7], []).append(en)
    blocks = ""
    for ym in sorted(months):
        y, m = ym.split("-")
        rows = ""
        for en in months[ym]:
            if en["href"]:
                rows += f'<li class="chg-item" style="{cat_style(en["cat"])}">{cal(en["date"])}<div><span class="mini-cat">{e(CATS[en["cat"]][1])} · gilt ab {d_short(en["date"])}</span><a href="{en["href"]}"><b>{e(en["label"])}</b></a><p>{e(en["text"])}</p></div></li>'
            else:
                rows += f'<li class="chg-item termin">{cal(en["date"])}<div><span class="mini-cat">Termin · {d_short(en["date"])}</span><b>{e(en["label"])}</b></div></li>'
        blocks += f'<section class="chg-month"><h2 class="hand">{MONTHS[int(m) - 1]} {y}</h2><ul class="chg-list">{rows}</ul></section>'
    body = f"""<section class="cat-hero chg-hero"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS['gesetze']}</span>
  <div><span class="hand">Fristenkalender</span><h1>Das ändert sich: Fristen und Inkrafttreten</h1><p class="lead">Alle kommenden Inkrafttreten, Fristen und Termine für HR auf einen Blick, nach Monat geordnet. Zum Ausdrucken für Lohnbuchhaltung und Geschäftsleitung.</p>{jahreswechsel_links()}
  <div class="btn-row no-print"><button class="btn" id="print-btn" type="button">Seite drucken</button><a class="btn ghost" href="rubrik/gesetze.html">Alle Gesetzesbeiträge</a></div></div>
</div></section>
<div class="narrow page">{cal_subscribe_box()}{blocks or '<p class="empty">Aktuell sind keine kommenden Änderungen erfasst.</p>'}
<p class="hint">Stand {d_long(DATA['updated'])}. Die Übersicht wird mit jedem neuen Beitrag automatisch aktualisiert. Massgebend sind die verlinkten Quellen.</p></div>"""
    write("aenderungen.html", layout("Das ändert sich", body, 0, desc="Alle kommenden Gesetzesänderungen, Inkrafttreten und Fristen für HR in der Schweiz auf einen Blick.", active="aenderungen"))


def build_weeks():
    up = "../"
    wm = weeks_map()
    intros = {w["id"]: w for w in DATA.get("weeks", [])}
    rows = ""
    for wid in sorted(wm, reverse=True):
        items = wm[wid]
        mon, sun = tools.week_range(wid)
        y, w = wid.split("-")
        top = week_top(items)
        ed = intros.get(wid, {})
        intro = ed.get("intro") or f"Diese Woche sind {len(items)} Beiträge erschienen. Hier die fünf wichtigsten im Überblick."
        top_html = "".join(f'<li class="wk-top" style="{cat_style(a["category"])}"><span class="wk-num">{i + 1}</span><div><span class="mini-cat">{e(CATS[a["category"]][1])}</span><a href="{up}artikel/{a["id"]}.html"><b>{e(a["title"])}</b></a><p>{e(a["summary"])}</p></div></li>' for i, a in enumerate(top))
        others = [a for a in items if a not in top]
        rest = f'<h2>Alle weiteren Beiträge der Woche</h2><div class="day-list">{"".join(mini_row(a, up) for a in others)}</div>' if others else ""
        title = f"Die Woche im HR: KW {int(w)}/{y}"
        body = f"""<div class="narrow page">
<div class="crumbs"><a href="{up}news.html">News</a> › <a href="index.html">Wochenrückblicke</a></div>
<span class="eyebrow"><span class="pill">KW {int(w)}/{y}</span>{d_short(mon.isoformat())} bis {d_short(sun.isoformat())}</span>
<h1>{e(ed.get('title') or 'Die Woche im HR')}</h1>
<p class="lead">{e(intro)}</p>
<h2 class="hand top5">Die Top {len(top)} der Woche</h2>
<ol class="wk-list">{top_html}</ol>
{rest}
</div>"""
        write(f"woche/{wid}.html", layout(title, body, 1, desc=intro[:160], active="woche"))
        first = ed.get("title") or (top[0]["title"] if top else "")
        rows += f'<a class="list-row" href="{wid}.html"><div class="meta"><span class="pill-s">KW {int(w)}/{y}</span><span>{d_short(mon.isoformat())} bis {d_short(sun.isoformat())}</span><span class="dot-sep">{len(items)} Beiträge</span></div><h3>{e(first)}</h3><p>{e(intro)}</p></a>'
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Wochenrückblick</span></span>
<h1>Die Woche im HR</h1>
<p class="lead">Keine Zeit, jeden Tag reinzuschauen? Jede Woche fassen wir die wichtigsten Beiträge zusammen. Die aktuelle Woche wird laufend ergänzt, am Freitag erscheint die Einordnung der Redaktion.</p>
<h2 class="sr-only">Alle Wochenrückblicke</h2>
{rows}
</div>"""
    write("woche/index.html", layout("Wochenrückblicke", body, 1, active="woche"))


THEME_TOOL_LINKS = {
    "arbeitszeugnis": [("software/zeugnisgenerator.html", "Zeugnisgeneratoren für die Schweiz", "Tools, die Zeugnisse aus Textbausteinen erstellen, mit Preisrahmen und Tipps.")],
    "unterschied-arbeitszeugnis-arbeitsbestaetigung": [("software/zeugnisgenerator.html", "Zeugnisgeneratoren für die Schweiz", "Tools für Arbeitszeugnisse und Arbeitsbestätigungen.")],
    "arbeitszeiterfassung": [("software/zeiterfassung.html", "Zeiterfassung: Software im Überblick", "Apps und Systeme für die Arbeitszeiterfassung in der Schweiz.")],
    "ueberstunden-ueberzeit": [("software/zeiterfassung.html", "Zeiterfassung: Software im Überblick", "Überstunden und Überzeit sauber erfassen.")],
    "sozialversicherungen-lohn": [("software/lohnsoftware.html", "Lohnsoftware Schweiz", "Swissdec-zertifizierte Programme für die Lohnbuchhaltung.")],
    "lohnausweis": [("software/lohnsoftware.html", "Lohnsoftware Schweiz", "Programme, die den Lohnausweis automatisch erstellen und per ELM übermitteln.")],
    "quellensteuer": [("software/lohnsoftware.html", "Lohnsoftware Schweiz", "Quellensteuer für alle Kantone automatisch abrechnen.")],
    "dreizehnter-monatslohn-bonus": [("software/lohnsoftware.html", "Lohnsoftware Schweiz", "Programme für die Lohnbuchhaltung im Überblick.")],
    "jahreswechsel-checkliste-2027": [("software/lohnsoftware.html", "Lohnsoftware Schweiz", "Swissdec-zertifizierte Programme für den Lohnabschluss.")],
    "datenschutz-arbeitsverhaeltnis": [("software/bewerbermanagement.html", "Bewerbermanagement-Software", "Systeme mit Hosting in der Schweiz und automatischen Löschfristen.")],
    "probezeit": [("software/hr-suite.html", "HR-Software und Personaladministration", "Onboarding, Personaldossier und Mitarbeiterportal.")],
    "arbeitsvertrag": [("software/hr-suite.html", "HR-Software und Personaladministration", "Personaldossier und Vertragsprozesse digital führen.")],
    "stellenmeldepflicht": [("software/bewerbermanagement.html", "Bewerbermanagement-Software", "Stellen ausschreiben und Bewerbungen verwalten.")],
    "ausbildung-hr": [("weiterbildung.html#schulfinder", "Schulfinder HR-Weiterbildung", "Schulen für HR-Assistent/in, HR-Fachleute und Leiter/in HR nach Region filtern.")],
    "unterschied-leiter-hr-mas-hrm": [("weiterbildung.html#schulfinder", "Schulfinder HR-Weiterbildung", "Alle Schulen für Leiter/in HR und die Hochschulen mit CAS und MAS.")],
}


def theme_tool_links(slug, up):
    links = THEME_TOOL_LINKS.get(slug)
    if not links:
        return ""
    cards = "".join(f'<a class="tool-card" href="{up}{h}" style="{cat_style("digital")}"><span class="mini-ico" aria-hidden="true">{ICONS["digital"]}</span><h3>{e(t)}</h3><p>{e(d)}</p><span class="more">Ansehen</span></a>' for h, t, d in links)
    return f'<h2>Passende Tools</h2><div class="tool-grid">{cards}</div>'


def build_tools_hub():
    """Seite «Tools»: Rechner, Vorlagen, HR-Software und Nachschlagewerke an einem Ort."""
    import json as _json
    import software
    V = _json.load(open(i18n.data_path("vorlagen.json"), encoding="utf-8"))["vorlagen"]
    def card(href, k, title, desc, more):
        return f'<a class="tool-card" href="{href}" style="{cat_style(k)}"><span class="mini-ico" aria-hidden="true">{ICONS[k]}</span><h3>{e(title)}</h3><p>{e(desc)}</p><span class="more">{more}</span></a>'
    rechner = "".join(card(f"rechner/{k}.html", c, t, d, "Rechner öffnen") for k, t, d, c in tools.RECHNER)
    vorl = "".join(card(f"vorlagen/{v['slug']}.html", "praxis", v["title"], v.get("description", "")[:150], "Vorlage öffnen") for v in V)
    n_sw = len(software.load(sys.modules[__name__])["tools"])
    sw = "".join(card(f"software/{slug}.html", "digital", name, intro[:150].rsplit(" ", 1)[0] + " …" if len(intro) > 150 else intro, "Tools vergleichen")
                 for _, slug, name, _, intro, _ in software.CATS)
    ref = card("feiertage.html", "praxis", "Feiertage nach Kanton", "Alle gesetzlichen und kantonalen Feiertage mit Arbeitstagen pro Monat.", "Feiertage ansehen") + \
        card("familienzulagen.html", "lohn", "Familienzulagen nach Kanton", "Kinder- und Ausbildungszulagen aller Kantone im Überblick.", "Zulagen ansehen") + \
        card("urteile/statistik.html", "arbeitsrecht", "Urteils-Statistik Arbeitsrecht", "Wer gewinnt vor Gericht? Erfolgsquoten, Entschädigungen in Monatslöhnen, Dauer und Kosten aus allen veröffentlichten Urteilen.", "Statistik ansehen")
    sec = lambda id_, h, p, cards, link: f'<section class="block tools-sec" id="{id_}"><div class="wrap"><div class="block-head"><div><h2>{h}</h2><p class="np-sub">{p}</p></div>{link}</div><div class="tool-grid">{cards}</div></div></section>'
    body = f"""<section class="cat-hero chg-hero"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS['digital']}</span>
  <div><span class="hand">Werkzeugkiste</span><h1>Tools für HR</h1><p class="lead">Rechner, Vorlagen, eine Übersicht über HR-Software und Nachschlagewerke für den HR-Alltag in der Schweiz, alles kostenlos.</p>
  <p class="tools-jump"><a href="#rechner">Rechner</a> · <a href="#vorlagen">Vorlagen</a> · <a href="#software">HR-Software</a> · <a href="#nachschlagen">Nachschlagen</a></p></div>
</div></section>
{sec("rechner", "Rechner", "Fristen, Lohn und Ferien in Sekunden berechnet, mit Rechtsgrundlagen.", rechner, '<a class="more-link" href="rechner/index.html">Alle Rechner →</a>')}
{sec("vorlagen", "Vorlagen", "Muster als Word und PDF, mit Hinweisen zur Verwendung.", vorl, '<a class="more-link" href="vorlagen/index.html">Alle Vorlagen →</a>')}
{sec("software", "HR-Software", f"{n_sw} Tools für Recruiting, Personaladministration, Lohn, Zeiterfassung, Zeugnisse und Schulung, mit Preisrahmen und Tipps.", sw, '<a class="more-link" href="software/index.html">Alle Tools mit Filter →</a>')}
{sec("nachschlagen", "Nachschlagen", "Werte und Daten, die im HR immer wieder gebraucht werden.", ref, "")}
{nl_inline("", "Willst du auf dem Laufenden bleiben?", "Neue Rechner, Vorlagen und die wichtigsten HR-News jeden Dienstag im Postfach. Kostenlos und jederzeit abbestellbar.")}"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Tools für HR", "url": SITE_URL + "tools.html", "inLanguage": "de-CH", "publisher": PUBLISHER_LD},
          breadcrumb([("Home", SITE_URL), ("Tools", SITE_URL + "tools.html")])]
    write("tools.html", layout("Tools für HR: Rechner, Vorlagen und HR-Software", body, 0, active="tools", ld=ld,
          desc="Kostenlose HR-Tools für die Schweiz: Brutto-Netto- und Fristenrechner, Vorlagen als Word und PDF, Übersicht über HR-Software, Feiertage und Familienzulagen."))


def build_calculators():
    up = "../"
    cards = ""
    for k, title, desc, c in tools.RECHNER:
        if k not in tools.CALCS:  # eigene Seite (z.B. Entschädigungs-Schätzer aus statistik.py)
            cards += f'<a class="tool-card" href="{k}.html" style="{cat_style(c)}"><span class="mini-ico" aria-hidden="true">{ICONS[c]}</span><h3>{e(title)}</h3><p>{e(desc)}</p><span class="more">Rechner öffnen</span></a>'
            continue
        form, js, refs = tools.CALCS[k]
        others = "".join(f'<a class="tool-chip" href="{kk}.html" style="{cat_style(cc)}">{ICONS[cc]}{e(tt)}</a>' for kk, tt, _, cc in tools.RECHNER if kk != k)
        related = [t for t in THEMEN if k in t.get("tools", [])]
        related_html = ("<h2>Mehr zum Thema</h2><div class=\"tool-chips\">" + "".join(f'<a class="tool-chip" href="{theme_href(t, up)}" style="{cat_style(t.get("category", "praxis"))}">{ICONS[t.get("category", "praxis")]}{e(t["title"])}</a>' for t in related) + "</div>") if related else ""
        body = f"""<section class="cat-hero" style="{cat_style(c)}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS[c]}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="{up}tools.html">Tools</a> › <a href="index.html">Rechner</a></div><h1>{e(title)}</h1><p class="lead">{e(desc)}</p></div>
</div></section>
<div class="narrow page calc-page" style="{cat_style(c)}">
{form}
<div class="calc-note"><p><b>Wichtig:</b> Der Rechner bildet die gesetzliche Grundregel ab und dient der ersten Orientierung. Vertrag, Reglement, GAV und Einzelfall können zu anderen Ergebnissen führen. Keine Rechtsberatung.</p>
<p class="refs-label">Rechtsgrundlagen</p><div class="refs">{"".join(f'<span class="ref">{e(r)}</span>' for r in refs)}</div></div>
{statistik.box(up, "kuendigung") if k == "kuendigung" else ""}
{related_html}
<h2>Weitere Rechner</h2><div class="tool-chips">{others}</div>
</div>
<script>{tools.JS_HELPERS}{js}</script>"""
        write(f"rechner/{k}.html", layout(title, body, 1, desc=desc, active="rechner"))
        cards += f'<a class="tool-card" href="{k}.html" style="{cat_style(c)}"><span class="mini-ico" aria-hidden="true">{ICONS[c]}</span><h3>{e(title)}</h3><p>{e(desc)}</p><span class="more">Rechner öffnen</span></a>'
    body = f"""<section class="cat-hero chg-hero"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS['digital']}</span>
  <div><span class="hand">Werkzeugkiste</span><h1>HR-Rechner</h1><p class="lead">Die häufigsten Fragen aus dem HR-Alltag in Sekunden beantwortet, mit Erklärung jedes Rechenschritts und den gesetzlichen Grundlagen.</p></div>
</div></section>
<section class="block"><div class="wrap"><h2 class="sr-only">Alle Rechner</h2><div class="tool-grid">{cards}</div></div></section>"""
    write("rechner/index.html", layout("HR-Rechner", body, 1, desc="Kostenlose HR-Rechner für die Schweiz: Brutto-Netto-Lohn, Kündigungsfrist und Sperrfrist, Lohnfortzahlung, Ferien pro rata, BVG.", active="rechner"))


def build_archive():
    days = {}
    for a in articles():
        days.setdefault(a["published"], []).append(a)
    blocks = ""
    for day in sorted(days, reverse=True):
        rows = "".join(mini_row(a, "") for a in days[day])
        blocks += f'<section class="day"><h2 class="hand">{d_day(day)}</h2><div class="day-list">{rows}</div></section>'
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Archiv</span>{len(DATA['articles'])} Beiträge</span>
<h1>Alle Beiträge nach Datum</h1>
<p class="lead">Jeden Tag kommt mindestens ein neuer Beitrag dazu. Hier findest du alles, was bisher erschienen ist.</p>
{blocks}
</div>"""
    write("archiv.html", layout("Archiv", body, 0, active="archiv"))


def top_tags(n):
    tags = {}
    for a in articles():
        for t in a.get("tags", []):
            tags[t] = tags.get(t, 0) + 1
    return [t for t, _ in sorted(tags.items(), key=lambda x: (-x[1], x[0]))[:n]]


def search_pages():
    """Weitere Seiten für die Suche: Themen, Urteile, Rechner, Vorlagen, HR-Software, Schulen, Übersichten."""
    import urteile
    import software
    me = sys.modules[__name__]
    P = []
    def add(u, t, x, c, cn, g=()):
        P.append({"u": u, "t": t, "x": (x or "")[:220], "c": c if c in PALETTE else "praxis", "cn": cn, "g": list(g), "r": [], "d": ""})
    for t in THEMEN:
        add(theme_href(t), t.get("seo_title") or t["title"], t.get("description"), t.get("category", "praxis"), "Thema", t.get("match", [])[:8] if isinstance(t.get("match"), list) else [])
    for k, t, d, c in tools.RECHNER:
        add(f"rechner/{k}.html", t, d, c, "Rechner", ["Rechner"])
    for v in (json.load(open(i18n.data_path("vorlagen.json"), encoding="utf-8"))["vorlagen"] if VORLAGEN_ON else []):
        add(f"vorlagen/{v['slug']}.html", v["title"], v.get("description"), "praxis", "Vorlage", ["Vorlage", "Muster"])
    for u in urteile.all_items(me):
        if u.get("auto"):
            continue
        add(u["href"], f'{u["az"]}: {u["titel"]}', u.get("kern"), "arbeitsrecht", "Urteil", [u.get("thema", ""), u.get("gericht", "")])
    cats = {c[0]: c for c in software.CATS}
    for s in software.load(me)["tools"]:
        add(f"software/{cats[s['c'][0]][1]}.html", s["n"], s["d"], "digital", "HR-Software", [cats[c][2] for c in s["c"]] + ["Software", "Tool"])
    wb = [x for x in THEMEN if x["slug"] == "weiterbildung-hr"]
    if wb:
        for sec in wb[0].get("sections", []):
            if sec.get("filter"):
                for i in sec.get("items", []):
                    add(theme_href(wb[0]) + "#schulfinder", i["t"], f'{sec["h"]}: {i.get("d", "")}', "karriere" if "karriere" in PALETTE else "praxis", "Schule", ["Weiterbildung", "Schule"])
    for u, t, x, c in [("tools.html", "Tools für HR", "Rechner, Vorlagen, HR-Software und Nachschlagewerke", "digital"),
                       ("software/index.html", "HR-Software Schweiz", "Bewerbermanagement, HR-Suiten, Lohnsoftware, Zeiterfassung, Zeugnisgeneratoren im Überblick", "digital"),
                       ("urteile/index.html", "Wichtige Urteile zum Arbeitsrecht", "Bundesgericht und kantonale Gerichte, nach Thema", "arbeitsrecht"),
                       ("feiertage.html", "Feiertage nach Kanton", "Gesetzliche und kantonale Feiertage mit Arbeitstagen", "praxis"),
                       ("familienzulagen.html", "Familienzulagen nach Kanton", "Kinder- und Ausbildungszulagen aller Kantone", "lohn"),
                       ("stellen.html", "HR-Jobs Schweiz", "Aktuelle Stellen im HR", "karriere" if "karriere" in PALETTE else "praxis"),
                       ("newsletter.html", "Newsletter", "Jeden Dienstag die wichtigsten HR-News", "praxis"),
                       ("aenderungen.html", "Das ändert sich: Fristenkalender HR", "Inkrafttreten und Fristen", "gesetze")]:
        add(u, t, x, c, "Übersicht")
    return P


def build_search():
    index = [{"id": a["id"], "t": a["title"], "x": a["teaser"], "c": a["category"], "cn": CATS[a["category"]][1],
              "g": a.get("tags", []), "r": a.get("refs", []), "d": a["published"]} for a in articles()]
    index = search_pages() + index
    if i18n.TR:
        def _fr(v):
            return i18n.legal_tr(i18n._tr_text(v)) if isinstance(v, str) and v else v
        for ent in index:
            for k in ("t", "x", "cn"):
                ent[k] = _fr(ent.get(k))
            for k in ("g", "r"):
                ent[k] = [_fr(v) for v in ent.get(k) or []]
    write("search.json", json.dumps(index, ensure_ascii=False))
    colors = json.dumps({k: [f"var(--cc-{k})", f"var(--cb-{k})"] for k in PALETTE})
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Suche</span></span>
<h1>Was suchst du?</h1>
<div class="search-box">{SEARCH}<input type="search" id="q" placeholder="z.B. Kündigung, BVG, KI, Art. 336 OR" aria-label="Website durchsuchen" autocomplete="off" autofocus></div>
<p class="search-status" id="status" aria-live="polite"></p>
<div class="search-suggest" id="suggest">
  <h2>Beliebte Stichworte</h2>
  <div class="topics">{"".join(f'<button type="button" class="topic" data-q="{e(t)}">{e(t)}</button>' for t in top_tags(14))}</div>
  <h2>Oder direkt zu einem Thema</h2>
  <div class="topics">{"".join(f'<a class="topic theme-link" href="{theme_href(t)}">{e(t.get("short") or t["title"].split(":")[0])}</a>' for t in [x for x in THEMEN if not x["slug"].startswith("unterschied-")][:8])}<a class="topic" href="thema/index.html">Alle Themen</a></div>
</div>
<div id="results" class="day-list"></div>
</div>
<script>
(function () {{
  var COLORS = {colors};
  var input = document.getElementById('q'), out = document.getElementById('results'), status = document.getElementById('status'), suggest = document.getElementById('suggest');
  suggest.querySelectorAll('button[data-q]').forEach(function (b) {{ b.addEventListener('click', function () {{ input.value = b.getAttribute('data-q'); render(); input.focus(); }}); }});
  var data = [];
  function norm(t) {{ return (t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ß/g, 'ss').replace(/ae/g, 'a').replace(/oe/g, 'o').replace(/ue/g, 'u'); }}
  function render() {{
    var q = norm(input.value.trim());
    out.textContent = '';
    if (!q) {{ status.textContent = data.length + ' Seiten durchsuchbar: Beiträge, Themen, Urteile, Rechner, Vorlagen, HR-Software und Schulen.'; suggest.hidden = false; return; }}
    var words = q.split(/\\s+/).filter(Boolean);
    var hits = data.map(function (a) {{
      var hay = a._h || (a._h = norm([a.t, a.x, a.cn, a.g.join(' '), a.r.join(' ')].join(' '))), tl = a._t || (a._t = norm(a.t));
      if (!words.every(function (w) {{ return hay.indexOf(w) !== -1; }})) return null;
      var s = (words.every(function (w) {{ return tl.indexOf(w) !== -1; }}) ? 4 : 0) + (a.u ? 2 : 0) + (tl.indexOf(q) === 0 ? 2 : 0);
      return {{ a: a, s: s }};
    }}).filter(Boolean).sort(function (x, y) {{ return y.s - x.s; }}).slice(0, 60).map(function (h) {{ return h.a; }});
    status.textContent = hits.length ? hits.length + ' Treffer' : 'Keine Treffer für «' + input.value.trim() + '». Versuch es mit einem anderen Begriff oder einem dieser Stichworte:';
    suggest.hidden = hits.length > 0;
    hits.forEach(function (a) {{
      var link = document.createElement('a');
      link.className = 'mini-row no-ico'; link.href = a.u || ('artikel/' + a.id + '.html');
      link.style.setProperty('--catc', COLORS[a.c][0]); link.style.setProperty('--catb', COLORS[a.c][1]);
      var wrap = document.createElement('span');
      var cat = document.createElement('span'); cat.className = 'mini-cat'; cat.textContent = a.cn;
      var b = document.createElement('b'); b.textContent = a.t;
      var p = document.createElement('span'); p.className = 'mini-teaser'; p.textContent = a.x;
      wrap.appendChild(cat); wrap.appendChild(b); wrap.appendChild(p); link.appendChild(wrap); out.appendChild(link);
    }});
  }}
  input.addEventListener('input', render);
  fetch('search.json').then(function (r) {{ return r.json(); }}).then(function (d) {{
    data = d;
    var qp = new URLSearchParams(location.search).get('q');
    if (qp) {{ input.value = qp; }} else if (location.hash) {{ input.value = decodeURIComponent(location.hash.slice(1)); }}
    render();
  }}).catch(function () {{ status.textContent = 'Die Suche konnte nicht geladen werden. Bitte lade die Seite neu.'; }});
}})();
</script>"""
    write("suche.html", layout("Suche", body, 0, active="suche", noindex=True))


def background_articles():
    return [a for a in articles() if a.get("type") == "hintergrund"]


def home_background(items=None):
    if items is None:
        items = capped(background_articles(), 3, HOME_MAX["background"])
    if not items:
        return ""
    return f"""<section class="block"><div class="wrap"><div class="bg-box">
<div class="block-head"><div><span class="hand">Tiefer eintauchen</span><h2>Hintergrund &amp; Analyse</h2></div><a class="see-all" href="hintergrund.html">Alle Hintergrundartikel</a></div>
<div class="grid three">{"".join(card(a, "") for a in items)}</div></div></div></section>"""


def build_background_page():
    items = background_articles()
    body = f"""<section class="cat-hero bg-hero"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{BOOK}</span>
  <div><span class="hand">Tiefer eintauchen</span><h1>Hintergrund &amp; Analyse</h1><p class="lead">Ausführliche Beiträge zu den grossen HR-Themen: Zusammenhänge, Rechtslage, Praxisbeispiele und Checklisten. Jeder Hintergrundartikel wird vor der Veröffentlichung redaktionell geprüft.</p><p class="count">{len(items)} Beiträge</p></div>
</div></section>
<section class="block"><div class="wrap"><h2 class="sr-only">Alle Hintergrundartikel</h2><div class="grid">{"".join(card(a, "") for a in items) or '<p class="empty">Der erste Hintergrundartikel erscheint in Kürze.</p>'}</div></div></section>"""
    write("hintergrund.html", layout("Hintergrund & Analyse", body, 0, desc="Ausführliche Hintergrundartikel zu HR-Themen in der Schweiz.", active="hintergrund"))


def build_drafts():
    ddir = os.path.join(ROOT, "data", "drafts")
    n = 0
    if os.path.isdir(ddir):
        for name in sorted(os.listdir(ddir)):
            if name.endswith(".json"):
                a = json.load(open(os.path.join(ddir, name), encoding="utf-8"))
                build_article(a, draft=True)
                n += 1
    return n


def upcoming_list():
    today = date.today().isoformat()
    items = [(a["effective"], a["title"]) for a in articles() if a.get("effective") and a["effective"] >= today]
    items += [(t["date"], t["label"]) for t in DATA.get("termine", []) if t["date"] >= today]
    return sorted(items)


def build_newsletter_archive():
    up = "../../"
    issues = sorted(DATA.get("newsletters", []), key=lambda i: i["date"], reverse=True)
    rows = ""
    for i in issues:
        html_web = nl.build_issue_html(i, articles(), CATS, PALETTE, ORDER, SITE_NAME, SITE_URL, upcoming_list(), personalized=False)
        ff = "".join(f'@font-face{{font-family:"{n}";font-weight:100 900;font-display:swap;src:url({up}assets/fonts/{f}) format("woff2")}}' for n, f in (("Inter Tight", "inter-tight-latin-wght-normal.woff2"), ("Inter", "inter-latin-wght-normal.woff2")))
        html_web = re.sub(r'<link[^>]+email-fonts\.css[^>]*>', lambda m: f"<style>{ff}</style>", html_web)
        html_web = html_web.replace('<a href="{{ unsubscribe }}" style="color:#6b6580;">Newsletter abbestellen</a>', f'<a href="{SITE_URL}newsletter.html" style="color:#6b6580;">Newsletter abonnieren</a>')
        nl_t = f"HR-Newsletter {i['label']}: {i.get('title') or 'Ausgabe'}"
        if len(nl_t) > 64:
            parts = (i.get("title") or "").split(", ")
            while parts and len(f"HR-Newsletter {i['label']}: " + ", ".join(parts)) > 64:
                parts.pop()
            nl_t = f"HR-Newsletter {i['label']}: " + ", ".join(parts) if parts else f"HR-Newsletter {i['label']} · {SITE_NAME}"
        nl_d = _short_desc(f"HR-Newsletter Schweiz vom {d_long(i['date'])}: " + (i.get("intro") or ""))
        head = (f'<title>{e(nl_t)}</title><meta name="description" content="{e(nl_d)}"><meta name="robots" content="index, follow">'
                f'<meta property="og:title" content="{e(nl_t)}"><meta property="og:description" content="{e(nl_d)}"><meta property="og:image" content="{og_image()}"><!--SEO:CANON--><!--LANGALT-->')
        html_web = re.sub(r"<title>.*?</title>", lambda m: head, html_web, count=1, flags=re.S)
        LASTMOD[f"newsletter/archiv/{i['id']}.html"] = i["date"]
        write(f"newsletter/archiv/{i['id']}.html", html_web)
        rows += f'<a class="list-row" href="newsletter/archiv/{i["id"]}.html"><div class="meta"><span class="pill-s">{e(i["label"])}</span><span>{d_long(i["date"])}</span></div><h3>{e(i.get("title") or "Newsletter")}</h3><p>{e(i.get("intro", ""))}</p></a>'
    return rows


NL_FAQ = [
    ("Was kostet der HR-Newsletter?", "Nichts. Der Newsletter von HR Radar ist kostenlos und werbefrei. Du kannst ihn jederzeit mit einem Klick abbestellen."),
    ("Wie oft erscheint der Newsletter?", "Einmal pro Woche, jeweils am Dienstagmorgen. Eilmeldungen verschicken wir nur bei sehr wichtigen Entscheiden, höchstens wenige Male pro Jahr, und nur, wenn du das wünschst."),
    ("Ist das auch ein Arbeitsrecht-Newsletter?", "Ja. Arbeitsrecht ist der Schwerpunkt: neue Urteile des Bundesgerichts mit Geschäftsnummer, Gesetzesänderungen und Vernehmlassungen, jeweils mit dem Abschnitt «Das heisst für HR». Wer nur Arbeitsrecht möchte, wählt bei der Anmeldung nur diese Rubrik."),
    ("Für wen ist der Newsletter gedacht?", "Für HR-Fachleute, HR-Leitungen, Payroll, Führungskräfte, Legal und Compliance in Schweizer Unternehmen sowie für alle, die sich auf eine HR-Weiterbildung vorbereiten."),
    ("Welche Themen kommen vor?", "Arbeitsrecht und Urteile, neue Gesetze und Parlamentsentscheide, Lohn, AHV, BVG und Sozialversicherungen, Arbeitsmarkt, Gesundheit am Arbeitsplatz, HR-Tech und KI, HR-Praxis sowie Wirtschaftsrecht. Du wählst selbst, welche Rubriken du erhältst."),
    ("Wer steht hinter dem Newsletter?", "HR Radar wird von einem HR-Leiter herausgegeben, der Rechtsanwalt und Betriebswirtschafter ist. Alle Beiträge nennen ihre Quellen. Wie wir arbeiten, steht auf der Seite «So arbeitet die Redaktion»."),
]
NL_FAQ_HTML = '<h2>Häufige Fragen zum HR-Newsletter</h2>' + "".join(
    f'<details class="faq-item"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in NL_FAQ)
NL_FAQ_LD = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in NL_FAQ]}
NL_INFO = """<h2>Das bekommst du jeden Dienstag</h2>
<ul class="edu-list">
<li><b>Arbeitsrecht und Urteile.</b> – Neue Entscheide kurz erklärt, mit Geschäftsnummer und dem, was sie für Arbeitgeber bedeuten.</li>
<li><b>Gesetze und Politik.</b> – Was das Parlament beschliesst, was in Kraft tritt und welche Fristen laufen.</li>
<li><b>Lohn und Sozialversicherungen.</b> – AHV, BVG, Familienzulagen, Mindestlöhne und neue Werte zum Jahreswechsel.</li>
<li><b>HR-Praxis.</b> – Checklisten, Vorlagen und Hintergrundartikel, die du direkt anwenden kannst.</li>
</ul>"""


def nl_latest_issue():
    issues = sorted(DATA.get("newsletters", []), key=lambda i: i["date"], reverse=True)
    return issues[0] if issues else None


def nl_more_links(page):
    last = nl_latest_issue()
    parts = []
    if last:
        parts.append(f'<a href="newsletter/archiv/{last["id"]}.html">Beispiel ansehen: die letzte Ausgabe ({e(last["label"])})</a>')
    if page == "newsletter":
        parts.append('<a href="arbeitsrecht-newsletter.html">Nur Arbeitsrecht? Zum Arbeitsrecht-Newsletter</a>')
    else:
        parts.append('<a href="newsletter.html">Alle Themen: zum HR-Newsletter Schweiz</a>')
    return '<p class="nl-more">' + " &nbsp;·&nbsp; ".join(parts) + "</p>"


AR_NL_FAQ = [
    ("Was kostet der Arbeitsrecht-Newsletter?", "Nichts. Der Arbeitsrecht-Newsletter von HR Radar ist kostenlos und werbefrei, ohne Abo und ohne Mindestlaufzeit. Abbestellen geht jederzeit mit einem Klick."),
    ("Welche Urteile kommen im Newsletter vor?", "Neue Urteile des Bundesgerichts, des Bundesverwaltungsgerichts und kantonaler Gerichte zum Arbeitsrecht und zu den Sozialversicherungen, jeweils mit Geschäftsnummer, Link zum Urteil und dem Abschnitt «Das heisst für HR»."),
    ("Wie oft erscheint der Arbeitsrecht-Newsletter?", "Jeden Dienstagmorgen mit allen Beiträgen der letzten sieben Tage. Bei sehr wichtigen Entscheiden gibt es auf Wunsch eine Eilmeldung, höchstens wenige Male pro Jahr."),
    ("Kann ich nur Arbeitsrecht abonnieren?", "Ja. Unter «Deine Themen» auf «Anpassen» klicken und nur «Arbeitsrecht & Urteile» (und bei Bedarf «Gesetze & Politik») ausgewählt lassen. Dann erhältst du nur diese Rubriken."),
    ("Für wen ist der Newsletter gedacht?", "Für HR-Leitungen, HR-Fachleute, Payroll, Führungskräfte sowie Juristinnen und Juristen in Schweizer Unternehmen, die das Arbeitsrecht aus Arbeitgebersicht im Blick behalten wollen."),
]


def build_arbeitsrecht_newsletter(form_html, notice):
    """Eigene Landingpage für die Suche «Arbeitsrecht Newsletter Schweiz» (gleiches Anmeldeformular)."""
    recent = sorted((a for a in articles() if a["category"] == "arbeitsrecht" and a.get("type") != "entwurf"),
                    key=lambda a: a["published"], reverse=True)[:6]
    rows = "".join(
        f'<a class="list-row" href="artikel/{a["id"]}.html"><div class="meta"><span>{d_long(a["published"])}</span></div><h3>{e(a["title"])}</h3><p>{e(a["teaser"])}</p></a>'
        for a in recent)
    faq_html = '<h2>Häufige Fragen zum Arbeitsrecht-Newsletter</h2>' + "".join(
        f'<details class="faq-item"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in AR_NL_FAQ)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in AR_NL_FAQ]}
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Newsletter</span>kostenlos, jeden Dienstag</span>
<h1>Arbeitsrecht-Newsletter Schweiz</h1>
<p class="lead">Der kostenlose Arbeitsrecht-Newsletter für Arbeitgeber und HR in der Schweiz: jeden Dienstag die neuen Urteile des Bundesgerichts und kantonaler Gerichte, Änderungen im OR und im Arbeitsgesetz und was das für deine Praxis heisst. Kurz eingeordnet, mit Quellen, ohne Abo und ohne Kosten.</p>
{notice}
{form_html}
<h2>Das steht im Arbeitsrecht-Newsletter</h2>
<ul class="edu-list">
<li><b>Neue Urteile.</b> – Bundesgericht, Bundesverwaltungsgericht und kantonale Gerichte, mit Geschäftsnummer und Link zum Entscheid.</li>
<li><b>Aus Arbeitgebersicht eingeordnet.</b> – Zu jedem Beitrag der Abschnitt «Das heisst für HR» mit konkreten Hinweisen für Kündigung, Lohnfortzahlung, Arbeitszeit und Zeugnisse.</li>
<li><b>Gesetze und Fristen.</b> – Was sich im Obligationenrecht, im Arbeitsgesetz und bei den Sozialversicherungen ändert und ab wann es gilt.</li>
<li><b>Kostenlos.</b> – Kein kostenpflichtiger Fachdienst, keine Werbung, jederzeit abbestellbar.</li>
</ul>
<h2>Zuletzt im Arbeitsrecht-Newsletter</h2>
<div class="list">{rows}</div>
{nl_more_links("arbeitsrecht")}
<p>Mehr zum Thema: <a href="thema/arbeitsrecht-schweiz.html">Arbeitsrecht Schweiz im Überblick</a> und die <a href="urteile/index.html">Sammlung wichtiger Urteile zum Arbeitsrecht</a>.</p>
{faq_html}
</div>"""
    write("arbeitsrecht-newsletter.html", layout("Arbeitsrecht-Newsletter", body, 0, active="newsletter", ld=[faq_ld],
          desc="Kostenloser Arbeitsrecht-Newsletter für die Schweiz: jeden Dienstag neue Urteile des Bundesgerichts, Gesetzesänderungen und was sie für Arbeitgeber bedeuten."))


def build_newsletter():
    archive_rows = build_newsletter_archive()
    interests = "".join(
        f'<label class="interest" style="{cat_style(k)}"><span class="mini-ico" aria-hidden="true">{ICONS[k]}</span><div><b>{e(v[0])}</b><span>{e(v[2])}</span></div><input type="checkbox" name="{nl.ATTR[k]}" value="1" checked></label>'
        for k, v in CATS.items())
    if NL_ACTION:
        action, notice, disabled = f'action="{e(NL_ACTION)}" method="post"', "", ""
    else:
        action = 'action="#" onsubmit="return false"'
        notice = '<p class="notice">Der Newsletter startet in Kürze. Bis dahin findest du alle Beiträge hier auf der Seite und im <a href="feed.xml">RSS-Feed</a>.</p>'
        if TR:
            notice = {"fr": '<p class="notice">La newsletter en français démarre prochainement. D\'ici là, tu trouves tous les articles ici sur le site et dans le <a href="feed.xml">flux RSS</a>.</p>',
                      "it": '<p class="notice">La newsletter in italiano parte a breve. Nel frattempo trovi tutti gli articoli qui sul sito e nel <a href="feed.xml">feed RSS</a>.</p>',
                      "en": '<p class="notice">The English newsletter starts soon. Until then you will find all articles here on the site and in the <a href="feed.xml">RSS feed</a>.</p>'}[LANG]
        disabled = " disabled"
    form_html = f"""<form class="nl" id="anmelden" {action}>
  <div class="field"><label for="nl-email">E-Mail-Adresse</label><input type="email" id="nl-email" name="EMAIL" required autocomplete="email" placeholder="vorname.name@firma.ch"></div>
  <div class="field"><label for="nl-name">Vorname (optional)</label><input type="text" id="nl-name" name="VORNAME" autocomplete="given-name"></div>
  <details class="nl-topics"><summary><span class="nl-topics-label">Deine Themen</span><span class="nl-topics-now" data-nl-count>Alle {len(CATS)} Rubriken, mit Eilmeldungen</span><span class="nl-topics-edit">Anpassen</span></summary>
  <fieldset><legend>Welche Rubriken interessieren dich?</legend><div class="interest-grid">{interests}</div></fieldset>
  <label class="interest alert-opt"><span class="mini-ico" aria-hidden="true">{ICONS['gesetze']}</span><div><b>Eilmeldungen</b><span>Sofort informiert bei sehr wichtigen Entscheiden, etwa einem wegweisenden Urteil oder einer kurzfristigen Gesetzesänderung. Höchstens wenige Male pro Jahr.</span></div><input type="checkbox" name="{nl.ALERT_ATTR}" value="1" checked></label>
  </details>
  <label class="consent"><input type="checkbox" id="nl-consent" name="OPT_IN" value="1" required><span>Ich möchte den Newsletter erhalten und bin einverstanden, dass meine E-Mail-Adresse, mein Vorname und meine Themenwahl dafür gespeichert und vom Versanddienst Brevo verarbeitet werden. Abmelden ist jederzeit über den Link in jeder E-Mail möglich.{" Mehr dazu in der <a href='datenschutz.html'>Datenschutzerklärung</a>." if HAS_PUBLISHER else ""}</span></label>
  <input type="text" name="email_address_check" value="" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">
  <input type="hidden" name="locale" value="{LANG}"><input type="hidden" name="html_type" value="simple">
  <div><button class="btn red" type="submit"{disabled}>Newsletter abonnieren</button></div>
  <p class="nl-hint">Nach dem Absenden erhältst du eine E-Mail mit einem Bestätigungslink. Erst nach dem Klick darauf ist die Anmeldung aktiv.</p>
</form>"""
    GIFT_NOTE = ('<p class="nl-gift"><b>Dankeschön:</b> Nach der Bestätigung erhältst du den HR-Fristenkalender 2027 als PDF: alle wichtigen Fristen des Jahres für HR, Lohn und Legal, zum Aufhängen und Abhaken.</p>'
                 if gift_slugs() == ["hr-fristenkalender-2027"] else
                 '<p class="nl-gift"><b>Dankeschön:</b> Nach der Bestätigung erhältst du die Jahreswechsel-Checkliste 2027 und den HR-Fristenkalender 2027 als PDF, zum Ausdrucken und Abhaken.</p>')
    archive = ''  # Liste bisheriger Ausgaben auf Wunsch entfernt; Archivseiten bleiben für Links aus den Mails erreichbar
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Newsletter</span>kostenlos, jeden Dienstag</span>
<h1>HR-Newsletter Schweiz: Arbeitsrecht, Lohn und HR-News</h1>
<p class="lead">Der kostenlose Newsletter für HR und Arbeitsrecht in der Schweiz: jeden Dienstagmorgen die wichtigsten Urteile, Gesetzesänderungen, Sozialversicherungswerte und HR-News der Woche. Kompakt, mit Link zu jedem Beitrag und nur aus den Rubriken, die du wählst.</p>
{notice}
{GIFT_NOTE}
{form_html}
{NL_INFO}
{nl_more_links("newsletter")}
{support_box("", "Gefällt dir HR Radar?")}
{NL_FAQ_HTML}
</div>"""
    write("newsletter.html", layout("Newsletter", body, 0, active="newsletter", ld=[NL_FAQ_LD], desc="Der HR Radar Newsletter: jeden Dienstag die wichtigsten News zu Arbeitsrecht, HR und Legal in der Schweiz, nur aus den Rubriken, die du wählst. Kostenlos, jederzeit abbestellbar."))
    build_arbeitsrecht_newsletter(form_html, notice)
    _gifts = {"jahreswechsel-checkliste-2027": ("Jahreswechsel-Checkliste 2027", "Alles, was HR, Lohn und Legal zum Jahreswechsel erledigen müssen, zum Ausdrucken und Abhaken."),
              "hr-fristenkalender-2027": ("HR-Fristenkalender 2027", "Alle wichtigen Fristen und Termine des Jahres für HR, Lohn und Legal, Monat für Monat.")}
    GIFT = "".join(f'<div class="pdf-cta"><div><b>Dein Dankeschön: {_gifts[g][0]}</b><p>{_gifts[g][1]}</p></div><a class="btn red" href="{pdf_href(f"assets/downloads/hr-radar-{g}.pdf")}" download>PDF herunterladen</a></div>' for g in gift_slugs())
    for slug, title, lead, text in (
        ("newsletter-danke", "Fast geschafft: Bitte bestätige deine Anmeldung",
         "Wir haben dir eine E-Mail mit einem Bestätigungslink geschickt.",
         "Klick auf den Link in dieser E-Mail, damit deine Anmeldung aktiv wird. Du findest die E-Mail nicht? Schau im Spam- oder Werbeordner nach. Die E-Mail kommt von newsletter@hr-radar.ch."),
        ("newsletter-bestaetigt", "Willkommen beim HR Radar Newsletter",
         "Deine Anmeldung ist bestätigt. Danke für dein Interesse!",
         "Die nächste Ausgabe kommt am Dienstagmorgen in dein Postfach, mit den Themen, die du gewählt hast. Bis dahin findest du alle aktuellen Beiträge hier auf der Seite.")):
        page = f"""<div class="narrow page"><span class="eyebrow"><span class="pill">Newsletter</span></span>
<h1>{e(title)}</h1><p class="lead">{e(lead)}</p><p>{e(text)}</p>
{GIFT if slug == "newsletter-bestaetigt" else ""}
<p><a class="btn" href="index.html">Zu den aktuellen Beiträgen</a> <a class="btn ghost" href="thema/index.html">Themen</a></p></div>
{'<script>try{{localStorage.setItem("hrr_nl","1")}}catch(e){{}}</script>' if slug == "newsletter-bestaetigt" else ""}"""
        write(f"{slug}.html", layout(title, page, 0, active="newsletter", noindex=True))


def build_legal():
    """Impressum und Datenschutzerklärung. Entstehen erst, wenn site.publisher (und site.contact_email) ausgefüllt sind.
    ENTWURF: Text vor dem Aktivieren rechtlich prüfen."""
    if not HAS_PUBLISHER:
        return
    mail = f'<a href="mailto:{e(CONTACT_EMAIL)}">{e(CONTACT_EMAIL)}</a>' if CONTACT_EMAIL else "über die oben genannte Adresse"
    stand = d_long(DATA["updated"])
    imp = f"""<div class="narrow page legal">
<span class="eyebrow"><span class="pill">Impressum</span></span>
<h1>Impressum</h1>
<h2>Herausgeber und verantwortlich für den Inhalt</h2>
<p>{e(PUBLISHER)}</p>
{f'<p>{e(SITE_NAME)} wird herausgegeben von {e(PUBLISHER_ABOUT)}. Mehr dazu unter <a href="redaktion.html">So arbeitet die Redaktion</a>.</p>' if PUBLISHER_ABOUT else ""}
<h2>Kontakt</h2>
<p>E-Mail: {mail}</p>
<p>Fragen, Hinweise auf Fehler oder Themenvorschläge? Schreib uns.</p>
<h2>Keine Rechtsberatung</h2>
<p>Die Beiträge dienen der allgemeinen Information und ersetzen keine Beratung im Einzelfall. Trotz sorgfältiger Prüfung wird keine Gewähr für Richtigkeit, Vollständigkeit und Aktualität übernommen. Massgebend sind die verlinkten Originalquellen.</p>
<h2>Links auf andere Websites</h2>
<p>Für Inhalte externer Websites, auf die verlinkt wird, sind ausschliesslich deren Betreiber verantwortlich.</p>
<h2>Urheberrecht</h2>
<p>Texte und Grafiken von {e(SITE_NAME)} sind urheberrechtlich geschützt. Zitate mit Quellenangabe und Link sind willkommen.</p>
</div>"""
    write("impressum.html", layout("Impressum und Kontakt", imp, 0, show_cats=False, desc=f"Impressum von {SITE_NAME}: Herausgeber, Kontakt, Haftungsausschluss und Hinweise zu Urheberrecht und Datenschutz."))
    dse = f"""<div class="narrow page legal">
<span class="eyebrow"><span class="pill">Datenschutz</span>Stand: {stand}</span>
<h1>Datenschutzerklärung</h1>
<p class="lead">Wir bearbeiten so wenige Personendaten wie möglich. Hier steht, welche Daten beim Besuch von {e(SITE_NAME)} und bei der Newsletter-Anmeldung anfallen und welche Rechte du hast.</p>
<h2>Verantwortlich</h2>
<p>{e(PUBLISHER)}<br>Kontakt: {mail}</p>
<h2>Besuch der Website</h2>
<p>Die Website wird über GitHub Pages (GitHub, Inc., USA) ausgeliefert. Dabei werden technisch notwendige Angaben wie IP-Adresse, Zeitpunkt, aufgerufene Seite und Browsertyp in Server-Protokollen erfasst, um die Seiten auszuliefern und den Betrieb zu sichern.</p>
<p>Schriften und alle übrigen Dateien werden direkt von dieser Website geladen, nicht von Drittanbietern.</p>
<h2>Reichweitenmessung</h2>
<p>Wir zählen Seitenaufrufe mit GoatCounter, um zu sehen, welche Beiträge gelesen werden. GoatCounter setzt keine Cookies und erstellt keine Nutzerprofile. Erfasst werden zum Beispiel aufgerufene Seite, Herkunftsseite, Browser, Bildschirmgrösse und Land.</p>
<h2>Newsletter</h2>
<p>Für den Newsletter bearbeiten wir deine E-Mail-Adresse, freiwillig deinen Vornamen, deine Themenwahl sowie Zeitpunkt und Bestätigung der Anmeldung. Grundlage ist deine Einwilligung, die du mit dem Bestätigungslink (Double-Opt-in) bestätigst. Versand und Verwaltung erfolgen über Brevo (Sendinblue SAS, Paris, Frankreich). Brevo erfasst standardmässig, ob ein Newsletter geöffnet und welche Links angeklickt werden. Du kannst den Newsletter jederzeit über den Link in jeder E-Mail abbestellen und deine Einwilligung damit widerrufen.</p>
<h2>Unterstützung</h2>
<p>Wenn du {e(SITE_NAME)} über Buy Me a Coffee unterstützt, bearbeitet dieser Anbieter die dafür nötigen Daten nach seiner eigenen Datenschutzerklärung. Kartendaten sehen wir nicht.</p>
<h2>Kontakt per E-Mail</h2>
<p>Wenn du uns schreibst, bearbeiten wir deine Angaben, um deine Anfrage zu beantworten.</p>
<h2>Bekanntgabe ins Ausland</h2>
<p>Einzelne Dienstleister bearbeiten Daten in der EU (Brevo) oder in den USA (GitHub). Für die USA stützt sich dieser Anbieter auf das Swiss-U.S. Data Privacy Framework oder auf Standardvertragsklauseln.</p>
<h2>Deine Rechte</h2>
<p>Du kannst Auskunft über deine Daten verlangen, ihre Berichtigung oder Löschung beantragen und eine Einwilligung jederzeit widerrufen. Schreib dafür an {mail}. Du hast zudem das Recht, dich beim Eidgenössischen Datenschutz- und Öffentlichkeitsbeauftragten (EDÖB) zu beschweren.</p>
</div>"""
    write("datenschutz.html", layout("Datenschutzerklärung", dse, 0, show_cats=False, desc=f"Datenschutzerklärung von {SITE_NAME}: welche Daten beim Besuch und beim Newsletter anfallen und welche Rechte du hast."))


def build_about():
    RUBRIK_WORT = {7: "Sieben", 8: "Acht", 9: "Neun", 10: "Zehn"}.get(len(CATS), str(len(CATS)))
    cats = "".join(f'<li style="{cat_style(k)}"><span class="mini-ico" aria-hidden="true">{ICONS[k]}</span><div><b>{e(v[0])}</b><span>{e(v[2])}</span></div></li>' for k, v in CATS.items())
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Über</span></span>
<h1>Was HR heute wissen muss</h1>
<p class="lead">{e(SITE_NAME)} ist die Newsplattform für HR-Leiterinnen, HR-Leiter und HR-Fachleute in der Schweiz. Jeden Werktag fassen wir zusammen, was sich bewegt: neue Urteile, Gesetze, Zahlen, Studien und Trends, dazu in der Rubrik Legal die wichtigsten Rechtsänderungen für Unternehmen und KMU.</p>
<h2>{RUBRIK_WORT} Rubriken</h2><ul class="cat-list">{cats}</ul>
<h2>Themenseiten</h2><p>Für die häufigsten Fragen gibt es <a href="thema/index.html">Themenseiten</a> mit den Grundlagen, häufigen Fragen, Rechnern und allen aktuellen Beiträgen.</p>
<h2>So entstehen die Beiträge</h2>
<p>Grundlage sind öffentlich zugängliche Quellen: Urteile, Medienmitteilungen von Bund und Kantonen, Studien, Fachpublikationen und Medienberichte. Die Inhalte werden mit KI-Unterstützung recherchiert, in eigenen Worten zusammengefasst und redaktionell zusammengestellt. Jeder Beitrag nennt seine Quellen, damit du das Original nachlesen kannst. Die Regeln dazu stehen unter <a href="redaktion.html">So arbeitet die Redaktion</a>.</p>
{f'<h2>Wer dahinter steht</h2><p>{e(SITE_NAME)} wird herausgegeben von {e(PUBLISHER_ABOUT)}.</p>' if PUBLISHER_ABOUT else ""}
<h2>Keine Rechtsberatung</h2>
<p>Die Beiträge dienen der allgemeinen Information und ersetzen keine Beratung im Einzelfall. Trotz sorgfältiger Prüfung wird keine Gewähr für Vollständigkeit, Richtigkeit und Aktualität übernommen.</p>
{f"<h2>Kontakt und Impressum</h2><p>Herausgeber: {e(PUBLISHER)}" + (f". Kontakt: {CONTACT_LINK}" if CONTACT_LINK else "") + '. Alle Angaben im <a href="impressum.html">Impressum</a>.</p>' if HAS_PUBLISHER else ""}
{'<h2>Datenschutz</h2><p>Alles Wichtige zum Umgang mit deinen Daten steht in der <a href="datenschutz.html">Datenschutzerklärung</a>.</p>' if HAS_PUBLISHER else ""}
{"" if HAS_PUBLISHER else "<h2>Datenschutz</h2><p>Wir zählen Seitenaufrufe anonym mit GoatCounter, um zu sehen, welche Beiträge gelesen werden. Dabei werden keine Cookies gesetzt und keine Personendaten gespeichert. Die Newsletter-Anmeldung läuft über Brevo, Beiträge zur Unterstützung über Buy Me a Coffee.</p>" if GOATCOUNTER else ""}
</div>"""
    write("ueber.html", layout("Über", body, 0, active="ueber"))


def build_redaktion():
    """Seite «So arbeitet die Redaktion»: Herausgeber (ohne Namen), Arbeitsweise, Quellen, KI, Korrekturen."""
    mail = CONTACT_LINK or "über die Kontaktadresse im Impressum"
    who = (f"<p>{e(SITE_NAME)} wird herausgegeben von {e(PUBLISHER_ABOUT)}. "
           "Der Herausgeber bestimmt die Ausrichtung, die Themenschwerpunkte und die Regeln, nach denen die Redaktion arbeitet.</p>") if PUBLISHER_ABOUT else ""
    support = (f"<p>{e(SITE_NAME)} ist kostenlos und werbefrei. Wer die Arbeit unterstützen möchte, kann das freiwillig tun: "
               '<a href="unterstuetzen.html">HR Radar unterstützen</a>.</p>') if SUPPORT_URL else ""
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Redaktion</span></span>
<h1>So arbeitet die Redaktion</h1>
<p class="lead">{e(SITE_NAME)} fasst jeden Werktag zusammen, was HR- und Legal-Verantwortliche in der Schweiz wissen müssen. Hier steht, wer dahinter steht und nach welchen Regeln die Beiträge entstehen.</p>
<h2>Wer dahinter steht</h2>
{who}
<p>Fragen, Hinweise und Themenvorschläge erreichen die Redaktion unter {mail}.</p>
<h2>Wie die Beiträge entstehen</h2>
<p>Grundlage sind öffentlich zugängliche Quellen: Gesetze und Verordnungen, Urteile des Bundesgerichts und kantonaler Gerichte, Medienmitteilungen von Bund, Kantonen und Behörden, Studien, Fachpublikationen und Medienberichte. Die Beiträge werden mit KI-Unterstützung recherchiert und geschrieben, in eigenen Worten und nach festen Regeln:</p>
<ul>
<li>Zahlen, Daten, Fristen, Gesetzesartikel und Geschäftsnummern werden an der Quelle geprüft, bei Rechtsthemen möglichst an der Primärquelle (Gesetz, Urteil, Behörde).</li>
<li>Was sich nicht an einer verlässlichen Quelle bestätigen lässt, lassen wir weg oder bezeichnen es ausdrücklich als offen.</li>
<li>Medienberichte werden nicht nacherzählt, sondern mit weiteren Quellen zusammengeführt und für die Praxis eingeordnet.</li>
<li>Jeder Beitrag nennt seine Quellen mit Link, damit du das Original nachlesen kannst.</li>
</ul>
<h2>Was du in jedem Beitrag findest</h2>
<ul>
<li><b>In 30 Sekunden:</b> das Wichtigste in wenigen Sätzen.</li>
<li><b>Das heisst für HR</b> bzw. <b>für Legal:</b> konkrete Hinweise für die Praxis.</li>
<li><b>Rechtsgrundlagen und Quellen:</b> Gesetzesartikel, Geschäftsnummern und Links zu den Originalen.</li>
<li><b>Datum:</b> wann der Beitrag erschienen ist und, falls vorhanden, ab wann eine Neuerung gilt.</li>
</ul>
<h2>Neutral und unabhängig</h2>
<p>Politische Vorlagen, Abstimmungen und Forderungen der Sozialpartner stellen wir sachlich dar, mit den Argumenten beider Seiten und ohne Abstimmungsempfehlung. Beiträge sind nicht gesponsert, und Unternehmen können keine Berichterstattung kaufen. Namen von Privatpersonen und Prozessparteien nennen wir nicht.</p>
{support}
<h2>Fehler und Korrekturen</h2>
<p>Trotz Sorgfalt können Fehler passieren. Hinweise darauf nehmen wir gern entgegen: {mail}. Wir prüfen sie und korrigieren Beiträge rasch.</p>
<h2>Keine Rechtsberatung</h2>
<p>Die Beiträge dienen der allgemeinen Information und ersetzen keine Beratung im Einzelfall. Massgebend sind Gesetz, Vertrag, Gesamtarbeitsvertrag und die verlinkten Originalquellen.</p>
<p>Weitere Angaben: <a href="ueber.html">Über {e(SITE_NAME)}</a>{' · <a href="impressum.html">Impressum</a> · <a href="datenschutz.html">Datenschutz</a>' if HAS_PUBLISHER else ""}</p>
</div>"""
    ld = [{"@context": "https://schema.org", "@type": "AboutPage", "name": "So arbeitet die Redaktion", "url": SITE_URL + "redaktion.html",
           "inLanguage": "de-CH", "publisher": PUBLISHER_LD}]
    write("redaktion.html", layout("So arbeitet die Redaktion", body, 0, show_cats=False, ld=ld,
                                   desc=f"Wer hinter {SITE_NAME} steht und wie die Beiträge entstehen: Quellen, Prüfung, KI-Unterstützung, Neutralität und Korrekturen."))


def rss(path, title, items):
    def rfc(iso):
        return format_datetime(datetime.strptime(iso, "%Y-%m-%d").replace(hour=6))
    entries = ""
    for a in items:
        link = f"{SITE_URL}{i18n.PREFIX}artikel/{a['id']}.html"
        desc = f"<p>{e(a['teaser'])}</p>"
        entries += f"""<item><title>{e(a['title'])}</title><link>{link}</link><guid isPermaLink="true">{link}</guid>
<pubDate>{rfc(a['published'])}</pubDate><category>{e(CATS[a['category']][0])}</category><description>{e(desc)}</description></item>
"""
    write(path, f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{e(i18n._tr_text(title) if TR else title)}</title><link>{SITE_URL}{i18n.PREFIX}</link>
<description>{ {"de": "Täglich das Wichtigste für HR-Profis in der Schweiz", "fr": "L'essentiel du jour pour les professionnels RH en Suisse", "it": "Ogni giorno l'essenziale per i professionisti HR in Svizzera", "en": "Daily essentials for HR professionals in Switzerland"}[LANG] }</description><language>{ {"de": "de-ch", "fr": "fr-ch", "it": "it-ch", "en": "en"}[LANG] }</language>
<lastBuildDate>{rfc(DATA['updated'])}</lastBuildDate>
{entries}</channel></rss>
""")


def build_feeds():
    arts = articles()[:80]
    rss("feed.xml", SITE_NAME, arts)
    for k, v in CATS.items():
        rss(f"feeds/{k}.xml", f"{SITE_NAME}: {v[0]}", [a for a in arts if a["category"] == k])


# ---------- Themenseiten (Landingpages) und SEO-Dateien ----------

def neuerungen_year():
    t = date.today()
    return t.year + 1 if t.month >= 9 else t.year


def jahreswechsel_links(up=""):
    y = neuerungen_year()
    have = {t["slug"] for t in THEMEN}
    links = [f'<a href="{up}thema/{neuerungen_slug()}.html">Neuerungen {y} im Überblick</a>']
    if f"jahreswechsel-checkliste-{y}" in have:
        links.append(f'<a href="{up}thema/jahreswechsel-checkliste-{y}.html">Jahreswechsel-Checkliste {y}</a>')
    return f'<p class="theme-note">Zum Jahreswechsel: {" · ".join(links)}</p>'


def neuerungen_slug():
    return f"neuerungen-{neuerungen_year()}"


def themes_for(a):
    if a.get("themen"):  # redaktionell festgelegte Themenseiten haben Vorrang vor der automatischen Zuordnung
        by_slug = {t["slug"]: t for t in THEMEN}
        return [by_slug[s] for s in a["themen"] if s in by_slug][:3]
    tags = {x.lower() for x in a.get("tags", [])}
    title = a["title"].lower()
    by_tag, by_word = [], []
    for t in THEMEN:
        m = t.get("match", {})
        if tags & {x.lower() for x in m.get("tags", [])}:
            by_tag.append(t)
        elif any(w.lower() in title for w in m.get("words", [])):
            by_word.append(t)
    return (by_tag + by_word)[:3]


# Themen, die als eigene Seite auf der ersten Ebene erscheinen (Karriere-Bereich);
# unter thema/<slug>.html bleibt nur eine Weiterleitung.
SCHOOL_REG = {"zh": "Zürich", "be": "Bern", "bs": "Basel", "ag": "Aargau/Solothurn", "zs": "Zentralschweiz", "os": "Ostschweiz", "ro": "Romandie"}
SCHOOL_FORM = {"p": "Präsenz", "b": "Blended", "o": "Online"}
SCHOOL_ABS = {"ass": "HR-Assistent/in", "fa": "HR-Fachleute", "sv": "Sozialversicherungen", "hfp": "Leiter/in HR", "hs": "Hochschule (CAS/MAS)"}


def school_attrs(sec, i):
    if not sec.get("filter") or "r" not in i:
        return ' data-nof="1"' if sec.get("filter") else ""
    a = i.get("a") or [sec["filter"]]
    return (f' class="sch" data-a="{" ".join(a)}" data-r="{" ".join(i["r"])}" data-f="{" ".join(i.get("f", []))}"'
            f' data-l="{" ".join(i.get("l", ["de"]))}" data-n="{e(i["t"].lower())}"')


def school_tags(i):
    if "r" not in i:
        return ""
    regs = ["schweizweit" if r == "ch" else SCHOOL_REG.get(r, r) for r in i["r"]]
    if len(i["r"]) >= 6:
        regs = ["viele Standorte"]
    tags = regs + [SCHOOL_FORM[f] for f in i.get("f", [])] + (["Französisch"] if "fr" in i.get("l", []) else [])
    return '<span class="sch-tags">' + "".join(f"<span>{e(x)}</span>" for x in tags) + "</span>" if tags else ""


def _chipgroup(name, label, opts):
    b = f'<button type="button" class="chip" data-k="{name}" data-v="" aria-pressed="true">Alle</button>'
    b += "".join(f'<button type="button" class="chip" data-k="{name}" data-v="{k}" aria-pressed="false">{e(v)}</button>' for k, v in opts.items())
    return f'<div class="sf-row"><span class="sf-label">{label}</span><div class="chips" role="group" aria-label="{label}">{b}</div></div>'


SCHOOL_FILTER = ('<div class="school-filter" id="schulfinder"><h2>Schule finden</h2>'
    '<p>Filtere die Schulen nach Abschluss, Region, Unterrichtsform und Sprache. Online-Angebote erscheinen bei jeder Region.</p>'
    '<input type="search" id="sf-q" class="ur-search" placeholder="Schule suchen, z.B. KV, NBW, Feusi">'
    + _chipgroup("a", "Abschluss", SCHOOL_ABS) + _chipgroup("r", "Region", SCHOOL_REG)
    + _chipgroup("f", "Unterricht", SCHOOL_FORM) + _chipgroup("l", "Sprache", {"de": "Deutsch", "fr": "Französisch"})
    + '<p class="sf-count" id="sf-count" aria-live="polite"></p></div>')

SCHOOL_FILTER_JS = r"""<script>(function(){var st={a:'',r:'',f:'',l:''},q=document.getElementById('sf-q'),cnt=document.getElementById('sf-count');
function has(el,k,v){return (' '+(el.getAttribute('data-'+k)||'')+' ').indexOf(' '+v+' ')>=0;}
function run(){var t=(q.value||'').trim().toLowerCase(),act=t||st.a||st.r||st.f||st.l,n=0;
document.body.classList.toggle('sf-on',!!act);
document.querySelectorAll('.tsec[data-sec]').forEach(function(s){var m=0;
s.querySelectorAll('li').forEach(function(li){var ok;
if(!li.classList.contains('sch')){ok=!act;}else{ok=(!st.a||has(li,'a',st.a))&&(!st.r||has(li,'r',st.r)||has(li,'r','ch'))&&(!st.f||has(li,'f',st.f))&&(!st.l||has(li,'l',st.l))&&(!t||li.getAttribute('data-n').indexOf(t)>=0||li.textContent.toLowerCase().indexOf(t)>=0);}
li.hidden=!ok;if(ok){m++;if(li.classList.contains('sch'))n++;}});
s.hidden=act&&!m;});
cnt.textContent=act?(n===1?'1 Schule gefunden':n+' Schulen gefunden'):'';}
document.querySelectorAll('.school-filter .chip').forEach(function(c){c.addEventListener('click',function(){var k=c.dataset.k;st[k]=c.dataset.v;
document.querySelectorAll('.school-filter .chip[data-k="'+k+'"]').forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false');});run();});});
q.addEventListener('input',run);run();})();</script>"""


THEME_ROOT_PAGES = {"weiterbildung-hr": "weiterbildung.html", "ausbildung-hr": "ausbildung.html"}
# Frühere Themenadressen, die auf eine neue Seite weiterleiten.
THEME_REDIRECTS = {"unterschied-hr-fachfrau-leiter-hr": "unterschied-leiter-hr-mas-hrm.html"}


def theme_href(t, up=""):
    root = THEME_ROOT_PAGES.get(t["slug"])
    return f"{up}{root}" if root else f"{up}thema/{t['slug']}.html"


def theme_articles(t):
    return [a for a in articles() if t in themes_for(a) or t["slug"] in [x["slug"] for x in themes_for(a)]]


def build_themes():
    up = "../"
    import tools
    import urteile
    import faelle
    calc = {r[0]: r for r in tools.RECHNER}
    theme_cards = []
    cards = ""
    for t in THEMEN:
        root = THEME_ROOT_PAGES.get(t["slug"])
        up = "" if root else "../"
        tp = "thema/" if root else ""
        k = t.get("category", "praxis")
        items = theme_articles(t)
        url = f"{SITE_URL}{root}" if root else f"{SITE_URL}thema/{t['slug']}.html"
        def _items(x):
            if not x.get("items"):
                return ""
            li = "".join(
                f'<li{school_attrs(x, i)}><b>{(f"<a href=\"{e(i[chr(117)])}\"" + (" target=\"_blank\" rel=\"noopener\"" if i[chr(117)].startswith("http") else "") + f">{e(i[chr(116)])}</a>") if i.get("u") else e(i["t"])}</b>{(" – " + e(i["d"])) if i.get("d") else ""}{school_tags(i)}</li>'
                for i in x["items"])
            return f'<ul class="edu-list">{li}</ul>'
        secs = "".join((f'<section class="tsec" data-sec="{x["filter"]}">' if x.get("filter") else '<section class="tsec">') + f"<h2>{e(x['h'])}</h2>" + (f"<p>{e(x['p'])}</p>" if x.get("p") else "") + _items(x) + (f"<p>{e(x['p2'])}</p>" if x.get("p2") else "") + "</section>" for x in t.get("sections", []))
        if any(x.get("filter") for x in t.get("sections", [])):
            secs = SCHOOL_FILTER + secs + SCHOOL_FILTER_JS
        if t.get("compare"):
            c = t["compare"]
            head = "".join(f"<th scope=\"col\">{e(h)}</th>" for h in c["cols"])
            rows = "".join("<tr>" + f"<th scope=\"row\">{e(r[0])}</th>" + "".join(f"<td data-l=\"{e(c['cols'][i])}\">{e(v)}</td>" for i, v in enumerate(r[1:])) + "</tr>" for r in c["rows"])
            secs = f'<h2>{e(c.get("h", "Der Vergleich auf einen Blick"))}</h2><div class="cmp-wrap"><table class="cmp"><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table></div>' + secs
        art_ids = {a["id"] for a in articles()}
        theme_slugs = {x["slug"] for x in THEMEN}
        for grp in t.get("checklist", []):
            lis = ""
            for it in grp["items"]:
                links = []
                if it.get("a") in art_ids:
                    links.append(f'<a href="{up}artikel/{it["a"]}.html">Zum Beitrag</a>')
                if it.get("th") in theme_slugs:
                    links.append(f'<a href="{tp}{it["th"]}.html">Zum Thema</a>')
                more = f' <span class="cl-links">{" · ".join(links)}</span>' if links else ""
                lis += f'<li><label><input type="checkbox"><span><b>{e(it["t"])}</b>{(" – " + e(it["d"])) if it.get("d") else ""}{more}</span></label></li>'
            secs += f'<h2>{e(grp["h"])}</h2><ul class="checklist">{lis}</ul>'
        if t.get("pdf") and t["slug"] not in gift_slugs():
            secs = f"""<div class="pdf-cta"><div><b>Die Checkliste als PDF</b><p>Zum Ausdrucken und Abhaken im Team.</p></div><a class="btn red" href="{up}{pdf_href(t["pdf"])}" download>PDF herunterladen</a></div>""" + secs
        elif t.get("pdf"):
            secs = f"""<div class="pdf-cta"><div><b>{"Der Fristenkalender als PDF" if t["slug"] == "hr-fristenkalender-2027" else "Die Checkliste als PDF"}</b><p>Zum Ausdrucken und Abhaken im Team. Du erhältst das PDF als Dankeschön, wenn du den HR Radar Newsletter abonnierst – jeden Dienstag die wichtigsten News für HR und Legal.</p></div><a class="btn red" href="{up}newsletter.html#anmelden">Newsletter abonnieren und PDF erhalten</a></div>""" + secs
        if t.get("vorlage"):
            vs = t["vorlage"]
            dls = ("-" + i18n.LANG) if (i18n.TR and VORLAGEN_ON) else ""
            secs = f"""<div class="dl-box"><div><b>Leitfaden als Word und PDF</b><p>Checkliste, Ablauf mit Formulierungen, Merkblatt für die betroffene Person und Gesprächsprotokoll. Ohne Gewähr.</p></div><div class="dl-btns"><a class="btn red" href="{up}assets/downloads/vorlagen/{vs}{dls}.docx" download>Word</a><a class="btn ghost" href="{up}assets/downloads/vorlagen/{vs}{dls}.pdf" download>PDF</a></div></div><p class="theme-note" style="margin-top:-14px">Mehr dazu: <a href="{up}vorlagen/{vs}.html">Vorschau und Hinweise zum Leitfaden</a> · <a href="{up}vorlagen/kuendigung-arbeitgeber.html">Vorlage Kündigungsschreiben</a></p>""" + secs
        faq = "".join(f'<details class="faq-item"><summary>{e(f["q"])}</summary><p>{e(f["a"])}</p></details>' for f in t.get("faq", []))
        tools_html = "".join(f'<a class="tool-card" href="{up}rechner/{c}.html" style="{cat_style(calc[c][3])}"><span class="mini-ico" aria-hidden="true">{ICONS[calc[c][3]]}</span><h3>{e(calc[c][1])}</h3><p>{e(calc[c][2])}</p><span class="more">Rechner öffnen</span></a>' for c in t.get("tools", []) if c in calc)
        refs = "".join(f'<span class="ref">{e(r)}</span>' for r in t.get("refs", []))
        others = "".join(f'<a class="topic" href="{(up + THEME_ROOT_PAGES[x["slug"]]) if x["slug"] in THEME_ROOT_PAGES else tp + x["slug"] + ".html"}">{e(x.get("short") or x["title"].split(":")[0])}</a>' for x in THEMEN if x is not t and not x["slug"].startswith("unterschied-"))
        if root:
            secs = secs.replace('href="../', 'href="')
        grid = "".join(card(a, up) for a in items[:12]) or '<p class="empty">Zu diesem Thema erscheinen laufend neue Beiträge.</p>'
        body = f"""<section class="cat-hero" style="{cat_style(k)}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS[k]}</span>
  <div><div class="crumbs">{f'<a href="index.html">Home</a> › <a href="karriere.html">Karriere</a>' if root else f'<a href="{up}index.html">Home</a> › <a href="index.html">Themen</a>'}</div><span class="hand">{e(t.get("kicker") or ("Vergleich" if t.get("compare") else "Thema"))}</span><h1>{e(t['title'])}</h1><p class="lead">{e(t['intro'])}</p>{f'<p class="count">{len(items)} {"Beitrag" if len(items) == 1 else "Beiträge"} zum Thema</p>' if items else ""}</div>
</div></section>
<div class="narrow theme-body" style="{cat_style(k)}">
  {statistik.hinweis(up, statistik.HINT_THEMEN.get(t["slug"])) if not root else ''}
  <div class="body">{secs}</div>
  {f'<p class="refs-label">Rechtsgrundlagen</p><div class="refs">{refs}</div>' if refs else ''}
  {f'<h2>Häufige Fragen</h2><div class="faq">{faq}</div>' if faq else ''}
  {statistik.box(up, statistik.STAT_THEMEN[t["slug"]]) if (t["slug"] in statistik.STAT_THEMEN and not root) else ''}
  {f'<h2>Passender Rechner</h2><div class="tool-grid">{tools_html}</div>' if tools_html else ''}
  {theme_tool_links(t["slug"], "" if root else up)}
  {faelle.theme_block(sys.modules[__name__], t["slug"], "" if root else up)}
  {urteile.theme_block(sys.modules[__name__], t["slug"], "" if root else up)}
  {praxis_theme_block(t["slug"], "" if root else up)}
  <p class="theme-note">Ohne Gewähr. Allgemeine Information, keine Rechtsberatung. Massgebend sind Gesetz, Vertrag, GAV und die Umstände des Einzelfalls. Stand: {d_short(t.get('stand') or DATA['updated'])}.</p>
  {nl_inline(up, "Änderungen zu diesem Thema nicht verpassen", "Jeden Dienstag die neuen Urteile, Gesetzesänderungen und Fristen für HR, kompakt im Postfach. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>
<section class="block band-soft"><div class="wrap"><div class="block-head"><div><span class="hand">Aktuell</span><h2>Beiträge zum Thema</h2></div></div>
<div class="grid">{grid}</div>
<div class="topics more-themes"><b>Weitere Themen:</b> {others}</div></div></section>"""
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": t["title"], "description": t["description"], "url": url, "inLanguage": "de-CH",
               "dateModified": t.get("stand") or DATA["updated"], "publisher": PUBLISHER_LD, "about": t.get("refs", [])}, breadcrumb([("Aktuell", SITE_URL), ("Themen", SITE_URL + "thema/"), (t["title"], url)])]
        if t.get("faq"):
            ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in t["faq"]]})
        if root:
            ld[1] = breadcrumb([("Home", SITE_URL), ("Karriere", SITE_URL + "karriere.html"), (t["title"], url)])
            write(root, layout(t.get("seo_title", t["title"]), body, 0, desc=t["description"], active="karriere", ld=ld, cat=k))
            write(f"thema/{t['slug']}.html", f'<!DOCTYPE html><html lang="de-CH"><head><meta charset="utf-8"><title>{e(t["title"])}</title><link rel="canonical" href="{url}"><meta name="robots" content="noindex, follow"><meta http-equiv="refresh" content="0; url=../{root}"></head><body><p>Diese Seite ist umgezogen: <a href="../{root}">{e(t["title"])}</a></p></body></html>\n')
        else:
            if t.get("stand"):
                LASTMOD[f"thema/{t['slug']}.html"] = t["stand"]
            write(f"thema/{t['slug']}.html", layout(t.get("seo_title", t["title"]), body, 1, desc=t["description"], active="themen", ld=ld, cat=k))
        _card = f'<a class="tool-card" href="{("../" + root) if root else t["slug"] + ".html"}" style="{cat_style(k)}"><span class="mini-ico" aria-hidden="true">{ICONS[k]}</span><h3>{e(t["title"])}</h3><p>{e(t["description"])}</p><span class="more">{(str(len(items)) + (" Beitrag" if len(items) == 1 else " Beiträge") + " · ") if items else ""}Thema öffnen</span></a>'
        cards += _card
        theme_cards.append((k, _card))
    up = "../"
    for old, target in THEME_REDIRECTS.items():
        write(f"thema/{old}.html", f'<!DOCTYPE html><html lang="de-CH"><head><meta charset="utf-8"><title>Weitergeleitet</title><link rel="canonical" href="{SITE_URL}thema/{target}"><meta name="robots" content="noindex, follow"><meta http-equiv="refresh" content="0; url={target}"></head><body><p>Diese Seite ist umgezogen: <a href="{target}">zur neuen Seite</a></p></body></html>\n')
    # Neuerungen des kommenden Jahres
    y = str(neuerungen_year())
    entries = []
    for a in articles():
        if (a.get("effective") or "").startswith(y):
            entries.append((a["effective"], a["title"], f"{up}artikel/{a['id']}.html", a["category"], a["teaser"]))
    for tm in DATA.get("termine", []):
        if tm["date"].startswith(y):
            entries.append((tm["date"], tm["label"], "", "", ""))
    entries.sort(key=lambda x: (x[0], x[2] == ""))
    rows = ""
    for dt, label, href, c, txt in entries:
        st = cat_style(c) if c else ""
        kicker = f'{e(CATS[c][1])} · ' if c else ""
        inner = f'<a href="{href}"><b>{e(label)}</b></a><p>{e(txt)}</p>' if href else f'<b>{e(label)}</b>'
        rows += f'<li class="chg-item" style="{st}">{cal(dt)}<div><span class="mini-cat">{kicker}ab {d_short(dt)}</span>{inner}</div></li>'
    nurl = f"{SITE_URL}thema/{neuerungen_slug()}.html"
    body = f"""<section class="cat-hero chg-hero"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{ICONS['gesetze']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="index.html">Themen</a></div><span class="hand">Jahreswechsel</span><h1>Neuerungen {y}: Was sich für HR und Unternehmen ändert</h1><p class="lead">Alle Gesetzesänderungen, neuen Werte und Fristen {y} für Arbeitgeber, HR und Legal in der Schweiz auf einen Blick, chronologisch und mit Link zum ausführlichen Beitrag.</p><p class="count">{len(entries)} Einträge</p></div>
</div></section>
<section class="block"><div class="narrow"><ul class="chg-list">{rows or '<li>Noch keine Einträge.</li>'}</ul>
<p class="theme-note">Laufend ergänzt. Die vollständige Zeitleiste über alle Jahre findest du unter <a href="{up}aenderungen.html">Das ändert sich</a>.</p></div></section>"""
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": f"Neuerungen {y} für HR und Unternehmen in der Schweiz", "url": nurl, "inLanguage": "de-CH", "dateModified": DATA["updated"], "publisher": PUBLISHER_LD},
          breadcrumb([("Aktuell", SITE_URL), ("Themen", SITE_URL + "thema/"), (f"Neuerungen {y}", nurl)])]
    write(f"thema/{neuerungen_slug()}.html", layout(f"Neuerungen {y} für HR, Lohn und Unternehmen in der Schweiz", body, 1,
          desc=f"Was ändert sich {y} für Arbeitgeber in der Schweiz? AHV, BVG, Kurzarbeit, Transparenzregister, Patentrecht und weitere Neuerungen mit Datum und Quellen.", active="themen", ld=ld, cat="gesetze"))
    neu_card = f'<a class="tool-card" href="{neuerungen_slug()}.html" style="{cat_style("gesetze")}"><span class="mini-ico" aria-hidden="true">{ICONS["gesetze"]}</span><h3>Neuerungen {y}</h3><p>Alle Änderungen und Fristen {y} für HR und Unternehmen auf einen Blick.</p><span class="more">{len(entries)} Einträge · öffnen</span></a>'
    theme_cards.insert(0, ("gesetze", neu_card))
    groups = [(k, [c for kk, c in theme_cards if kk == k]) for k in ORDER]
    groups = [(k, cs) for k, cs in groups if cs]
    jump = "".join(f'<a class="topic" href="#gruppe-{k}" style="{cat_style(k)}">{e(CATS[k][1])} <span class="n">{len(cs)}</span></a>' for k, cs in groups)
    grid = "".join(f'<h2 class="theme-group-h" id="gruppe-{k}" style="{cat_style(k)}"><span class="mini-ico" aria-hidden="true">{ICONS[k]}</span>{e(CATS[k][0])}</h2><div class="tool-grid theme-grid">{"".join(cs)}</div>' for k, cs in groups)
    body = f"""<section class="cat-hero chg-hero"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{BOOK}</span>
  <div><span class="hand">Wissen kompakt</span><h1>Themen für HR und Legal</h1><p class="lead">Die Grundlagen zu den wichtigsten Fragen aus dem Alltag von HR- und Legal-Verantwortlichen, mit häufigen Fragen, Rechnern und allen aktuellen Beiträgen zum Thema.</p></div>
</div></section>
<section class="block"><div class="wrap"><nav class="theme-jump topics" aria-label="Themen nach Rubrik">{jump}</nav>{grid}
<p class="theme-note">Praktische Hilfen: <a href="{up}vorlagen/index.html">Mustervorlagen als Word und PDF</a> · <a href="{up}urteile/index.html">Wichtige Urteile zum Arbeitsrecht</a> · <a href="{up}feiertage.html">Feiertage nach Kanton</a> · <a href="{up}familienzulagen.html">Familienzulagen nach Kanton</a></p></div></section>"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Themen für HR und Legal", "url": SITE_URL + "thema/", "inLanguage": "de-CH"},
          breadcrumb([("Aktuell", SITE_URL), ("Themen", SITE_URL + "thema/")])]
    write("thema/index.html", layout("Themen: Arbeitsrecht, Lohn und Legal kompakt erklärt", body, 1,
          desc="Kündigung, Sperrfristen, Massenentlassung, Lohnfortzahlung, Ferien, Arbeitszeugnis, Datenschutz, Lohngleichheit, Transparenzregister: die Grundlagen mit FAQ und aktuellen Beiträgen.", active="themen", ld=ld))


# ---------- Praxisfragen («Frage der Woche») ----------
_PF_PATH = os.path.join(ROOT, "data", "praxisfragen.json")


def praxis_theme_block(slug, up):
    fs = [f for f in praxisfragen() if slug in f.get("themen", [])]
    if not fs:
        return ""
    lis = "".join(f'<li><a href="{up}praxis/{f["id"]}.html">{e(f["title"])}</a></li>' for f in fs[:6])
    return f'<h2>Praxisfragen zum Thema</h2><ul class="ur-theme">{lis}</ul>'


def praxisfragen():
    if not os.path.exists(_PF_PATH):
        return []
    fs = json.load(open(_PF_PATH, encoding="utf-8")).get("fragen", [])
    fs = i18n.overlay(fs, i18n._load("praxisfragen.json", {}).get("fragen", {}), "id")
    return [f for f in fs if f.get("date", "") <= date.today().isoformat()]


def iso_ch(d):
    """Datum als ISO 8601 mit Uhrzeit und Schweizer Zeitzone (für strukturierte Daten), z.B. 2026-12-05T08:00:00+01:00."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    if not d or "T" in d:
        return d
    return datetime.fromisoformat(d[:10] + "T08:00:00").replace(tzinfo=ZoneInfo("Europe/Zurich")).isoformat()


def build_praxis():
    import tools
    from urllib.parse import quote
    fs = praxisfragen()
    if not fs:
        return
    up = "../"
    calc = {r[0]: r for r in tools.RECHNER}
    th = {t["slug"]: t for t in THEMEN}
    mail = ""
    if CONTACT_EMAIL:
        mail = f'mailto:{CONTACT_EMAIL}?subject={quote("Frage für HR Radar")}&body={quote("Meine Frage (wird anonymisiert veröffentlicht):")}'
    ask = (f'<div class="pf-ask"><div><h3>Deine Frage an HR Radar</h3><p>Du hast eine Frage aus dem HR-Alltag? Schick sie uns. Ausgewählte Fragen beantworten wir hier, '
           f'anonymisiert und ohne Angaben zu Personen oder Firmen. Keine Beratung im Einzelfall.</p></div><a class="btn red" href="{mail}">Frage einreichen</a></div>') if mail else ""
    latest = fs[0]
    for i, f in enumerate(fs):
        k = f.get("category", "arbeitsrecht")
        url = f"{SITE_URL}praxis/{f['id']}.html"
        secs = "".join(f'<h2>{e(s["h"])}</h2><p>{e(s["p"])}</p>' for s in f.get("sections", []))
        chk = "".join(f"<li>{e(x)}</li>" for x in f.get("checklist", []))
        err = "".join(f"<li>{e(x)}</li>" for x in f.get("fehler", []))
        refs = "".join(f'<span class="ref">{e(r)}</span>' for r in f.get("refs", []))
        themes = "".join(f'<a class="tool-chip" href="{theme_href(th[s], up)}" style="{cat_style(th[s].get("category", "praxis"))}">{ICONS[th[s].get("category", "praxis")]}{e(th[s].get("short") or th[s]["title"].split(":")[0])}</a>' for s in f.get("themen", []) if s in th)
        tl = "".join(f'<a class="tool-chip" href="{up}rechner/{c}.html" style="{cat_style(calc[c][3])}">{ICONS[calc[c][3]]}{e(calc[c][1])}</a>' for c in f.get("tools", []) if c in calc)
        others = "".join(f'<li><a href="{o["id"]}.html">{e(o["title"])}</a></li>' for o in fs if o is not f)[:4000]
        badge = "Frage der Woche" if i == 0 else "Praxisfrage"
        origin = "Frage aus der Leserschaft" if f.get("herkunft") == "leser" else "Typische Frage aus der Praxis"
        body = f"""<div class="narrow page pf-page" style="{cat_style(k)}">
<div class="crumbs"><a href="{up}index.html">Home</a> › <a href="index.html">Praxisfragen</a></div>
<span class="eyebrow"><span class="pill">{badge}</span>{origin} · {d_short(f["date"])}</span>
<h1>{e(f["title"])}</h1>
<div class="pf-short"><span class="pf-label">Kurz gesagt</span><p>{e(f["kurz"])}</p></div>
{statistik.hinweis(up, statistik.HINT_THEMEN.get((f.get("themen") or [""])[0]) or ("kuendigung" if statistik._REL.search(f["title"]) else None))}
<div class="body">{secs}</div>
{f'<div class="pf-box pf-do"><h2>Was HR jetzt tun sollte</h2><ul>{chk}</ul></div>' if chk else ''}
{f'<div class="pf-box pf-dont"><h2>Typische Fehler</h2><ul>{err}</ul></div>' if err else ''}
{statistik.box(up, next((statistik.STAT_THEMEN[s] for s in f.get("themen", []) if s in statistik.STAT_THEMEN), "kuendigung")) if (any(s in statistik.STAT_THEMEN for s in f.get("themen", [])) or statistik._REL.search(f["title"])) else ""}
{f'<p class="refs-label">Rechtsgrundlagen</p><div class="refs">{refs}</div>' if refs else ''}
{f'<h2>Mehr zum Thema</h2><div class="tool-chips">{themes}{tl}</div>' if (themes or tl) else ''}
<p class="theme-note">Allgemeine Information, keine Rechtsberatung. Massgebend sind Gesetz, Vertrag, GAV und die Umstände des Einzelfalls.</p>
{ask}
{f'<h2>Weitere Praxisfragen</h2><ul class="pf-more">{others}</ul>' if others else ''}
{nl_inline(up, "Jede Woche eine neue Praxisfrage", "Die Frage der Woche und die wichtigsten HR-News jeden Dienstag im Postfach. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>"""
        # Redaktionelle Frage mit Antwort: Article (QAPage ist laut Google nur für Foren, in denen Nutzer antworten können)
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": f["title"] if len(f["title"]) <= 110 else f["title"][:110].rsplit(" ", 1)[0],
               "description": f["kurz"][:300], "datePublished": iso_ch(f["date"]), "dateModified": iso_ch(f.get("updated") or f["date"]),
               "inLanguage": "de-CH", "mainEntityOfPage": url, "image": [SITE_URL + "assets/og/logo.png"],
               "author": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL}, "publisher": PUBLISHER_LD, "isAccessibleForFree": True},
              breadcrumb([("Home", SITE_URL), ("Praxisfragen", SITE_URL + "praxis/"), (f["title"], url)])]
        write(f"praxis/{f['id']}.html", layout(f.get("seo_title", f["title"]), body, 1, desc=f["kurz"][:158], active="praxis", ld=ld, cat=k))
    rows = "".join(
        f'<a class="list-row pf-row" href="{f["id"]}.html" style="{cat_style(f.get("category", "arbeitsrecht"))}"><div class="meta">'
        f'<span class="pill-s">{"Frage der Woche" if i == 0 else e(CATS[f.get("category", "arbeitsrecht")][1])}</span><span>{d_short(f["date"])}</span></div>'
        f'<h3>{e(f["title"])}</h3><p>{e(f["kurz"][:200].rsplit(" ", 1)[0] + " …" if len(f["kurz"]) > 200 else f["kurz"])}</p></a>'
        for i, f in enumerate(fs))
    body = f"""<div class="narrow page">
<span class="eyebrow"><span class="pill">Praxisfragen</span></span>
<h1>HR-Praxisfragen: kurz und klar beantwortet</h1>
<p class="lead">Jede Woche eine Frage aus dem HR-Alltag in der Schweiz: zuerst die kurze Antwort, dann die Rechtslage, was HR jetzt tun sollte und welche Fehler häufig passieren.</p>
{ask}
<h2 class="sr-only">Alle Praxisfragen</h2>
{rows}
</div>"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "HR-Praxisfragen", "url": SITE_URL + "praxis/", "inLanguage": "de-CH"},
          breadcrumb([("Home", SITE_URL), ("Praxisfragen", SITE_URL + "praxis/")])]
    write("praxis/index.html", layout("HR-Praxisfragen Schweiz: Frage der Woche", body, 1,
          desc="Fragen aus dem HR-Alltag kurz und klar beantwortet: Kündigung, Überstunden, Arztzeugnis und mehr, mit Rechtslage, Checkliste und typischen Fehlern. Jede Woche neu.", active="praxis", ld=ld))


def build_404():
    body = f"""<div class="narrow page"><span class="eyebrow"><span class="pill">404</span></span>
<h1>Diese Seite gibt es nicht (mehr)</h1>
<p class="lead">Vielleicht hilft die Suche weiter, oder du startest bei den aktuellen Beiträgen.</p>
<div class="search-box">{SEARCH}<form action="{SITE_URL}suche.html" method="get"><input type="search" name="q" placeholder="z.B. Kündigung, BVG, Transparenzregister" aria-label="Suche"></form></div>
<p><a class="btn" href="{SITE_URL}index.html">Zur Startseite</a> <a class="btn ghost" href="{SITE_URL}thema/index.html">Themen</a></p></div>"""
    html_ = layout("Seite nicht gefunden", body, 0, noindex=True)
    html_ = re.sub(r'(href|src)="(?!https?:|#|mailto:|/|\{\{)([^"]+)"', lambda m: f'{m.group(1)}="{urllib.parse.urljoin(SITE_URL, m.group(2))}"', html_)
    write("404.html", html_)


def build_nicht_zaehlen():
    """Interne Seite (noindex, nur Deutsch): schliesst den aktuellen Browser von GoatCounter aus oder wieder ein."""
    body = """<div class="narrow page">
<span class="eyebrow"><span class="pill">Intern</span></span>
<h1>Besucherstatistik: diesen Browser nicht zählen</h1>
<div class="pf-short"><span class="pf-label">Status</span><p id="gc-status">Wird geprüft …</p></div>
<p>Die Einstellung gilt nur für diesen Browser auf diesem Gerät. Öffne die Seite einmal in jedem Browser, den du für HR Radar nutzt (zum Beispiel Safari und Chrome, auch auf dem Handy). Seitenaufrufe, Schritte im Kündigungscheck und PDF-Downloads aus diesem Browser werden danach nicht mehr gezählt.</p>
<p>Ein privates Fenster zählt wieder. Safari löscht gespeicherte Website-Daten, wenn du HR Radar länger als sieben Tage nicht besuchst; dann die Seite einfach nochmals öffnen.</p>
<p><button class="btn ghost" id="gc-toggle" type="button">Wieder zählen</button></p>
</div>
<script>(function(){var s=document.getElementById('gc-status'),b=document.getElementById('gc-toggle');
function aus(){try{return localStorage.getItem('skipgc')==='t'}catch(e){return false}}
function zeigen(){if(aus()){s.textContent='Erledigt: Dieser Browser wird von der Besucherstatistik nicht gezählt.';b.textContent='Wieder zählen';}else{s.textContent='Dieser Browser wird gezählt.';b.textContent='Nicht mehr zählen';}}
try{if(location.hash!=='#an')localStorage.setItem('skipgc','t');else localStorage.removeItem('skipgc');}catch(e){s.textContent='Der Browser erlaubt keine gespeicherten Einstellungen (privates Fenster?).';b.hidden=true;return;}
b.addEventListener('click',function(){try{if(aus())localStorage.removeItem('skipgc');else localStorage.setItem('skipgc','t');}catch(e){}zeigen();});zeigen();})();</script>"""
    write("nicht-zaehlen.html", layout("Besucherstatistik: diesen Browser nicht zählen", body, 0, noindex=True))


def build_sitemap():
    rows = "".join(f"<url><loc>{e(u)}</loc><lastmod>{m}</lastmod></url>" for u, m in sorted(SITEMAP.items()))
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>\n')
    # Google-News-Sitemap: Beiträge der letzten 2 Tage
    cutoff = (datetime.strptime(DATA.get("updated", date.today().isoformat()), "%Y-%m-%d") - timedelta(days=2)).strftime("%Y-%m-%d")
    news = "".join(
        f'<url><loc>{e(SITE_URL + i18n.PREFIX)}artikel/{e(a["id"])}.html</loc><news:news><news:publication><news:name>{e(SITE_NAME)}</news:name>'
        f'<news:language>{LANG}</news:language></news:publication><news:publication_date>{a["published"]}</news:publication_date>'
        f'<news:title>{e(a["title"])}</news:title></news:news></url>'
        for a in DATA["articles"] if a["published"] >= cutoff)
    write("news-sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          f'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">{news}</urlset>\n')
    from urllib.parse import urlparse
    base = urlparse(SITE_URL).path or "/"
    _llms = [f"# {SITE_NAME}", "",
             "> Unabhängige Plattform für HR-Verantwortliche in der Schweiz: tägliche HR- und Arbeitsrecht-News, Zusammenfassungen von Bundesgerichtsurteilen, Themenseiten mit FAQ, Rechner und Vorlagen. Sprachen: Deutsch (Schweiz) unter https://hr-radar.ch/, Französisch unter https://hr-radar.ch/fr/, Italienisch unter https://hr-radar.ch/it/ und Englisch unter https://hr-radar.ch/en/ (gleiche Inhalte, jede Seite mit hreflang-Verweisen). Inhalte aus Arbeitgebersicht, mit Quellen und Gesetzesartikeln; keine Rechtsberatung im Einzelfall.", "",
             "## Übersichten",
             f"- [Arbeitsrecht Schweiz: Überblick für Arbeitgeber und HR]({SITE_URL}thema/arbeitsrecht-schweiz.html): Rechtsquellen, Arbeitsvertrag, Lohn, Arbeitszeit, Krankheit, Kündigung",
             f"- [HR-News Schweiz]({SITE_URL}news.html): neueste Beiträge",
             f"- [Bundesgerichtsurteile Arbeitsrecht]({SITE_URL}urteile/index.html): Urteilssammlung, monatlich geordnet",
             f"- [Urteils-Statistik Arbeitsrecht]({SITE_URL}urteile/statistik.html): Erfolgsquoten am Bundesgericht, Entschädigungen in Monatslöhnen (Art. 336a, 337c OR), Dauer und Kosten, ausgewertet aus allen veröffentlichten Urteilen",
             f"- [Kündigungscheck: Risiko und Entschädigung – was kostet eine Kündigung?]({SITE_URL}rechner/entschaedigung.html): Kostenrisiko einer missbräuchlichen oder ungerechtfertigten fristlosen Kündigung in der Schweiz schätzen, anhand ähnlicher Urteile. Gerichte sprechen bei missbräuchlicher Kündigung typischerweise {statistik.fmt(statistik.kpis()['m336'])} Monatslöhne zu (Maximum 6, Art. 336a OR), bei ungerechtfertigter fristloser {statistik.fmt(statistik.kpis()['m337'])} plus Lohn bis Ende der Kündigungsfrist (Art. 337c OR). In rund {statistik.ausgang_stats().get('336a', {}).get('nichts', '–')} % der ausgewerteten Urteile zur missbräuchlichen Kündigung gab es gar keine Entschädigung. Berücksichtigt Dienstjahre, Alter, Umstände und Mitverschulden. Schätzt auch die Genugtuung bei Mobbing und Persönlichkeitsverletzung in Franken (Art. 328 und 49 OR) und weist auf die Abgangsentschädigung ab 50 Jahren und 20 Dienstjahren hin (Art. 339b–339d OR). Geführt in vier Schritten (Person, Sachverhalt, Ergebnis, PDF-Bericht), Hinweis auf die erhöhte Fürsorgepflicht bei älteren Mitarbeitenden, Risikoanalyse vor einer geplanten Kündigung, Vergleichsrechnung (Vergleich oder Prozess?) und PDF-Bericht mit den Gesetzestexten; die Falldaten bleiben im Browser. Auch auf Französisch, Italienisch und Englisch",
             f"- [Das ändert sich]({SITE_URL}aenderungen.html): Inkrafttreten und Fristen",
             f"- [Tools für HR]({SITE_URL}tools.html): Rechner, Vorlagen, HR-Software",
             f"- [Praxisfragen]({SITE_URL}praxis/index.html): kurze Antworten auf häufige HR-Fragen",
             f"- [Redaktion und Quellen]({SITE_URL}redaktion.html): Arbeitsweise, KI-Einsatz, Korrekturen", "",
             "## Themenseiten"]
    _llms += [f"- [{t['title']}]({SITE_URL}thema/{t['slug']}.html): {t.get('description', '')}" for t in THEMEN if t['slug'] != 'arbeitsrecht-schweiz']
    _llms += ["", "## Neueste Beiträge"]
    _llms += [f"- [{a['title']}]({SITE_URL}artikel/{a['id']}.html) ({a['published']}): {a.get('teaser', '')}" for a in articles()[:40]]
    write("llms.txt", "\n".join(_llms) + "\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: {base}vorschau/\nDisallow: {base}assets/downloads/\nDisallow: {base}newsletter/vorlagen/\n\nSitemap: {SITE_URL}sitemap.xml\nSitemap: {SITE_URL}news-sitemap.xml" + "".join(f"\nSitemap: {SITE_URL}{l}/sitemap.xml\nSitemap: {SITE_URL}{l}/news-sitemap.xml" for l in i18n.LANGS if l != "de") + "\n")


def check():
    ids = set()
    for a in DATA["articles"]:
        assert a["category"] in CATS, f"Unbekannte Rubrik: {a['category']} ({a['id']})"
        assert a["id"] not in ids, f"Doppelte id: {a['id']}"
        assert a.get("sources"), f"Keine Quellen: {a['id']}"
        for f in ("title", "teaser", "summary", "published"):
            assert a.get(f), f"Feld {f} fehlt: {a['id']}"
        ids.add(a["id"])


def main():
    check()
    check_contrast()
    for d in ("artikel", "rubrik", "thema", "feeds", "meldungen", "ausgaben", "woche", "rechner", "praxis", "urteile", "software", "vorschau", "vorlagen", "kuendigung", os.path.join("newsletter", "archiv")):
        shutil.rmtree(os.path.join(ROOT, i18n.PREFIX + d), ignore_errors=True)
    build_home()
    build_news()
    for a in DATA["articles"]:
        build_article(a)
    for k in ORDER:
        build_category(k)
    build_changes()
    build_calendar()
    save_og_manifest()
    build_weeks()
    build_calculators()
    build_archive()
    build_search()
    build_background_page()
    drafts = build_drafts()
    build_newsletter()
    if not TR:
        nl.write_outbox(ROOT, DATA, articles(), CATS, PALETTE, ORDER, SITE_NAME, SITE_URL, upcoming_list())
    elif NL_ACTION:
        # Ausgabe in der Sprache des Laufs: gleiche Aufträge, übersetzt, für die Liste dieser Sprache
        # (send_newsletter.py: BREVO_LIST_ID_<SPRACHE> bzw. site.brevo_list_id_<sprache>)
        nl.write_outbox(ROOT, DATA, articles(), CATS, PALETTE, ORDER, SITE_NAME, SITE_URL, upcoming_list(),
                        lang=LANG, transform=lambda h: i18n.fix_paths(i18n.translate_html(h), BASE_URL))
    build_about()
    build_redaktion()
    build_legal()
    build_support()
    build_jobs()
    build_career()
    build_feeds()
    build_themes()
    build_praxis()
    import wissen
    wissen.build_all(sys.modules[__name__])
    import urteile
    urteile.build(sys.modules[__name__])
    import statistik
    statistik.build(sys.modules[__name__])
    import faelle
    faelle.build(sys.modules[__name__])
    import software
    software.build(sys.modules[__name__])
    build_tools_hub()
    build_404()
    if not i18n.TR:
        build_nicht_zaehlen()
    build_sitemap()
    if TR:
        if os.environ.get("DUMP_MISSING"):
            json.dump(sorted(i18n.MISSING), open(os.environ["DUMP_MISSING"], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(f"{LANG.upper()}: {len(DATA['articles'])} Artikel, {len(THEMEN)} Themenseiten, {len(i18n.MISSING)} Oberflächentexte ohne Übersetzung")
        _ui = i18n._load("ui.json", {}).get("exact", {})
        _tags = sorted({t for a in DATA["articles"] for t in a.get("tags", []) if t not in _ui})
        if _tags:
            print(f"{LANG.upper()}: Schlagworte ohne Übersetzung in data/{LANG}/ui.json (exact): " + ", ".join(_tags))
        os.makedirs(os.path.join(ROOT, "data", LANG), exist_ok=True)
        with open(os.path.join(ROOT, "data", LANG, "_kontrolle_unuebersetzt.json"), "w", encoding="utf-8") as f2:
            json.dump(sorted(i18n.ALL_KEPT, key=lambda k: -i18n.ALL_KEPT[k]), f2, ensure_ascii=False, indent=0)
        with open(os.path.join(ROOT, LANG, "_missing_ui.json"), "w", encoding="utf-8") as f:
            json.dump(sorted(i18n.MISSING), f, ensure_ascii=False, indent=0)
        return
    import subprocess
    # übersetzte Fassungen parallel bauen (jede schreibt in ihren eigenen Ordner)
    procs = {l: subprocess.Popen([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, HR_LANG=l), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
             for l in i18n.LANGS if l != "de"}
    for l, pr in procs.items():
        out, err = pr.communicate()
        if pr.returncode != 0:
            print(out[-2000:], err[-4000:])
            raise SystemExit(f"FEHLER im Build {l.upper()}")
        print((out.strip().splitlines() or [""])[-1])
    n = i18n.link_languages(ROOT, BASE_URL)
    print(f"Sprachverknüpfung: {n} Seiten")
    print(f"OK: {len(DATA['articles'])} Artikel in {len(CATS)} Rubriken, {drafts} Entwürfe")


if __name__ == "__main__":
    main()
