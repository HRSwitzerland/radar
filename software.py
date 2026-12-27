"""HR-Software Schweiz: Übersicht mit Filter (software/index.html) und eine Seite pro Kategorie."""
import json
import os
from html import escape as e

CATS = [
    ("ats", "bewerbermanagement", "Bewerbermanagement und Recruiting", "Bewerbermanagement-Software Schweiz",
     "Systeme, mit denen du Stellen ausschreibst, Bewerbungen sammelst, gemeinsam beurteilst und Absagen oder Zusagen verschickst.",
     ["Datenschutz: Wo liegen die Bewerberdaten (Schweiz, EU, USA)? Werden Löschfristen automatisch überwacht?",
      "Multiposting: Lassen sich Inserate direkt auf jobs.ch, LinkedIn, Indeed und die eigene Karriereseite stellen?",
      "Zusammenarbeit: Können Linienvorgesetzte Dossiers einfach ansehen und bewerten, ohne teure Lizenz?",
      "Preismodell: pro Monat, pro aktiver Stelle, pro Nutzer oder pro Mitarbeitende? Rechne mit deinem Rekrutierungsvolumen.",
      "Schnittstellen: Übergabe der Daten an Personaladministration und Lohn (z.B. Abacus, bexio, Personio)."]),
    ("suite", "hr-suite", "Personaladministration und HR-Suiten", "HR-Software und Personaladministration Schweiz",
     "Gesamtlösungen für Personaldossier, Abwesenheiten, Mitarbeiterportal, Beurteilungen und Workflows, oft mit Recruiting und Zeiterfassung.",
     ["Lohn: Ist eine Swissdec-zertifizierte Lohnbuchhaltung integriert oder gibt es eine saubere Schnittstelle?",
      "Mitarbeiterportal: Können Mitarbeitende Ferien, Spesen und Adressänderungen selbst erfassen, auch mobil?",
      "Sprachen: Deutsch, Französisch und Italienisch, wenn du in mehreren Landesteilen tätig bist.",
      "Daten: Hosting in der Schweiz oder der EU, Auftragsbearbeitungsvertrag nach Schweizer Datenschutzgesetz.",
      "Einführung: Aufwand, Datenübernahme, Schulung und laufender Support in der Schweiz."]),
    ("lohn", "lohnsoftware", "Lohnbuchhaltung", "Lohnsoftware Schweiz",
     "Programme für die Lohnabrechnung mit AHV, ALV, BVG, Quellensteuer, Lohnausweis und elektronischer Lohnmeldung (ELM).",
     ["Swissdec-Zertifizierung: Nur so übermittelst du Lohndaten mit einem Klick an AHV, Suva, Versicherer, Steuerämter und BFS.",
      "Quellensteuer: Abrechnung für alle Kantone, auch für Grenzgängerinnen und Grenzgänger.",
      "Familienzulagen und Kantone: automatische Berechnung je Kanton.",
      "Treuhand: Kann dein Treuhänder direkt mitarbeiten oder die Lohnbuchhaltung übernehmen?",
      "Kosten pro Abrechnung: Bei Kleinbetrieben sind Abopreise pro Mitarbeitende oft günstiger als eine Lizenz."]),
    ("zeit", "zeiterfassung", "Zeiterfassung", "Zeiterfassung Software Schweiz",
     "Arbeitszeit, Pausen, Überstunden, Überzeit und Abwesenheiten erfassen, per App, Web oder Terminal.",
     ["Schweizer Recht: Bildet das System Arbeitsgesetz, Überzeit, Ruhezeiten, Nacht- und Sonntagsarbeit und allenfalls deinen GAV ab?",
      "Vereinfachte Erfassung: Lässt sich die vereinfachte Arbeitszeiterfassung nach Art. 73b ArGV 1 abbilden, wo sie zulässig ist?",
      "Erfassungswege: App, Browser, Terminal mit Badge, Tablet im Kiosk-Modus.",
      "Übergabe an den Lohn: Zuschläge und Stunden automatisch in die Lohnbuchhaltung.",
      "Akzeptanz: Einfache Bedienung entscheidet, ob Mitarbeitende die Zeiten korrekt erfassen."]),
    ("zeugnis", "zeugnisgenerator", "Arbeitszeugnisse", "Zeugnisgenerator Schweiz",
     "Tools, die Arbeits- und Zwischenzeugnisse aus Textbausteinen erstellen und den Freigabeprozess digitalisieren.",
     ["Schweizer Praxis: Zeugnisse richten sich nach Art. 330a OR; Generatoren aus Deutschland nutzen teils andere Formulierungen und Codes.",
      "Textbausteine: wohlwollend, aber wahr; prüfe Leistungs- und Verhaltensbeurteilung auf Widersprüche.",
      "Workflow: Anforderung durch HR, Entwurf durch Vorgesetzte, Freigabe und Unterschrift in einem Ablauf.",
      "Sprachen: Zeugnisse auch auf Französisch, Italienisch oder Englisch?",
      "Datenschutz: Zeugnisse enthalten Beurteilungen, also besonders schützenswerte Personendaten."]),
    ("lernen", "lernplattform", "Schulung und E-Learning", "Lernplattform und E-Learning Schweiz",
     "Lernplattformen (LMS), Lern-Apps und fertige Online-Kurse, mit denen du Mitarbeitende schulst: Onboarding, Pflichtschulungen, Arbeitssicherheit und Weiterbildung. Anbieter aus der Schweiz und aus dem nahen Ausland mit eigenem Schweizer Angebot.",
     ["Ziel zuerst: Geht es um Pflichtschulungen mit Nachweis, um Onboarding oder um freiwillige Weiterbildung? Danach richtet sich, ob ein schlankes Tool reicht oder ein ganzes LMS nötig ist.",
      "Inhalte: Gibt es fertige Kurse für die Schweiz (z.B. Datenschutz nach DSG, Arbeitssicherheit), oder musst du alles selbst erstellen? Ist ein Autorentool dabei?",
      "Nachweis: Lassen sich Teilnahmen, Tests und Zertifikate dokumentieren, etwa für Audits, die Suva oder die Fürsorgepflicht nach Art. 328 OR und Art. 6 ArG?",
      "Zugang ohne Büro-PC: Können Mitarbeitende in Produktion, Verkauf oder Logistik mobil lernen, ohne eigenes Firmenkonto?",
      "Sprachen und Daten: Kurse auf Deutsch und Französisch, Hosting in der Schweiz oder der EU, Anbindung an HR-Software und Single Sign-on."]),
]
CAT = {c[0]: c for c in CATS}
SIZE = {"k": "Kleinbetriebe", "m": "KMU", "g": "Grossunternehmen"}


def load(B):
    d = json.load(open(os.path.join(B.ROOT, "data", "software.json"), encoding="utf-8"))
    if B.TR:
        tr = B.i18n._load("software.json", {}).get("tools", {})
        d["tools"] = [dict(t, **tr.get(t["n"], {})) for t in d["tools"]]
    return d


def card(t, up, primary=None):
    rel = "noopener" if t.get("follow") else "noopener nofollow"
    tags = [CAT[c][2] for c in t["c"] if c != primary][:2]
    meta = [SIZE[s] for s in t["s"]]
    flags = []
    if t.get("sd"):
        flags.append('<span class="sw-flag sd">Swissdec</span>')
    if "CH" in t.get("host", ""):
        flags.append(f'<span class="sw-flag ch">Daten in der Schweiz{" möglich" if "oder" in t["host"] else ""}</span>')
    elif t.get("host"):
        flags.append(f'<span class="sw-flag">Hosting: {e(t["host"])}</span>')
    if "fr" in t.get("l", []):
        flags.append('<span class="sw-flag">Französisch</span>')
    data = (f' data-c="{" ".join(t["c"])}" data-s="{" ".join(t["s"])}" data-ch="{1 if "CH" in t.get("host", "") else 0}"'
            f' data-sd="{1 if t.get("sd") else 0}" data-fr="{1 if "fr" in t.get("l", []) else 0}" data-n="{e((t["n"] + " " + t["v"]).lower())}"')
    return (f'<article class="sw-card"{data}><div class="sw-head"><h3><a href="{e(t["u"])}" target="_blank" rel="{rel}">{e(t["n"])}</a></h3>'
            f'<span class="sw-vendor">{e(t["v"])}</span></div>'
            f'<p>{e(t["d"])}</p>'
            f'<dl class="sw-facts"><div><dt>Geeignet für</dt><dd>{" · ".join(meta)}</dd></div><div><dt>Preis</dt><dd>{e(t["p"])}</dd></div></dl>'
            f'<div class="sw-flags">{"".join(flags)}{"".join(f"<span class=sw-flag>Auch: {e(x)}</span>" for x in tags)}</div>'
            f'<a class="sw-link" href="{e(t["u"])}" target="_blank" rel="{rel}">Zur Website des Anbieters →</a></article>')


NOTE = ("Auswahl der Redaktion in alphabetischer Reihenfolge, ohne Wertung und ohne bezahlte Einträge. "
        "Angaben zu Preisen, Hosting und Zertifizierung stammen von den Anbietern oder aus öffentlichen Marktübersichten, ohne Gewähr; "
        "Preise ändern sich, verbindlich ist das Angebot des Anbieters. Die vollständige Liste der Swissdec-zertifizierten Lohnprogramme führt Swissdec selbst.")


def chipgroup(name, label, opts):
    b = f'<button type="button" class="chip" data-k="{name}" data-v="" aria-pressed="true">Alle</button>'
    b += "".join(f'<button type="button" class="chip" data-k="{name}" data-v="{k}" aria-pressed="false">{e(v)}</button>' for k, v in opts)
    return f'<div class="sf-row"><span class="sf-label">{label}</span><div class="chips" role="group" aria-label="{label}">{b}</div></div>'


JS = """<script>(function(){var st={c:'',s:'',x:''},q=document.getElementById('sw-q'),cnt=document.getElementById('sw-count');
function has(el,k,v){return (' '+(el.getAttribute('data-'+k)||'')+' ').indexOf(' '+v+' ')>=0;}
function run(){var t=(q.value||'').trim().toLowerCase(),n=0;
document.querySelectorAll('.sw-sec').forEach(function(sec){var m=0;sec.querySelectorAll('.sw-card').forEach(function(c){
var ok=(!st.c||has(c,'c',st.c))&&(!st.s||has(c,'s',st.s))&&(!st.x||c.getAttribute('data-'+st.x)==='1')&&(!t||c.getAttribute('data-n').indexOf(t)>=0||c.textContent.toLowerCase().indexOf(t)>=0);
c.hidden=!ok;if(ok)m++;});sec.hidden=!m;n+=m;});
cnt.textContent=n===1?'1 Tool':n+' Tools';}
document.querySelectorAll('.school-filter .chip').forEach(function(c){c.addEventListener('click',function(){var k=c.dataset.k;st[k]=c.dataset.v;
document.querySelectorAll('.school-filter .chip[data-k="'+k+'"]').forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false');});run();});});
q.addEventListener('input',run);
var h=location.hash.replace('#','');if(h){var b=document.querySelector('.school-filter .chip[data-k=c][data-v="'+h+'"]');if(b)b.click();}
run();})();</script>"""


def build(B):
    data = load(B)
    tools = sorted(data["tools"], key=lambda t: t["n"].lower())
    stand = "Dezember 2026" if data.get("stand") == "2026-12" else data.get("stand", "")
    up = "../"
    hero = lambda h1, lead, crumb: f"""<section class="cat-hero" style="{B.cat_style('digital')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B.ICONS['digital']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="{up}tools.html">Tools</a> › {crumb}</div><span class="hand">HR-Software Schweiz</span>
  <h1>{e(h1)}</h1><p class="lead">{e(lead)}</p></div>
</div></section>"""
    # Übersicht
    secs = ""
    for key, slug, name, _, intro, _ in CATS:
        items = [t for t in tools if t["c"][0] == key]
        if not items:
            continue
        secs += (f'<section class="sw-sec" id="{key}"><div class="sw-sec-head"><h2>{e(name)}</h2>'
                 f'<a href="{slug}.html">Ratgeber und alle Tools →</a></div><p>{e(intro)}</p>'
                 f'<div class="sw-grid">{"".join(card(t, up, key) for t in items)}</div></section>')
    filt = ('<div class="school-filter" id="toolfinder"><h2>Tool finden</h2>'
            '<label class="sr-only" for="sw-q">Tools durchsuchen</label><input type="search" id="sw-q" class="ur-search" placeholder="Suchen, z.B. Abacus, Zeugnis, Swissdec">'
            + chipgroup("c", "Bereich", [(c[0], c[2].split(" und ")[0]) for c in CATS])
            + chipgroup("s", "Grösse", list(SIZE.items()))
            + chipgroup("x", "Merkmal", [("ch", "Daten in der Schweiz"), ("sd", "Swissdec-zertifiziert"), ("fr", "auf Französisch")])
            + '<p class="sf-count" id="sw-count" aria-live="polite"></p></div>')
    links = " · ".join(f'<a href="{c[1]}.html">{e(c[3])}</a>' for c in CATS)
    body = hero("HR-Software Schweiz: die wichtigsten Tools im Überblick",
                "Bewerbermanagement, Personaladministration, Lohn, Zeiterfassung, und Zeugnisse: Welche Tools es gibt, für welche Firmengrösse sie passen, was sie ungefähr kosten und worauf du in der Schweiz achten solltest.",
                "HR-Software") + f"""
<div class="wrap page sw-page">
  {filt}
  {secs}
  <p class="theme-note">{e(NOTE)} Stand: {stand}. Fehlt ein Tool oder ist eine Angabe veraltet? Schreib an <a href="mailto:{B.CONTACT_EMAIL}">{B.CONTACT_EMAIL}</a>.</p>
  <p class="theme-note">Ratgeber: {links}</p>
  {B.nl_inline(up, "Neues aus HR-Tech und Arbeitsrecht", "Jeden Dienstag die wichtigsten HR-News, kompakt im Postfach. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>{JS}"""
    url = B.SITE_URL + "software/"
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "HR-Software Schweiz", "url": url, "inLanguage": "de-CH", "publisher": B.PUBLISHER_LD,
           "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t["n"], "url": t["u"]} for i, t in enumerate(tools)]}},
          B.breadcrumb([("Home", B.SITE_URL), ("HR-Software", url)])]
    B.write("software/index.html", B.layout("HR-Software Schweiz: Recruiting, Lohn, Zeiterfassung im Vergleich", body, 1,
            desc="Die wichtigsten HR-Tools für die Schweiz: Bewerbermanagement, HR-Suiten, Swissdec-Lohnsoftware, Zeiterfassung, Zeugnisgeneratoren, Lernplattformen. Mit Firmengrösse, Preisrahmen, Hosting und Links.",
            ld=ld, cat="digital", active="software"))
    # Kategorieseiten
    for key, slug, name, h1, intro, tips in CATS:
        items = [t for t in tools if key in t["c"]]
        others = " · ".join(f'<a href="{c[1]}.html">{e(c[2])}</a>' for c in CATS if c[0] != key)
        body = hero(h1, intro, f'<a href="index.html">HR-Software</a> › {e(name)}') + f"""
<div class="wrap page sw-page" style="{B.cat_style('digital')}">
  <section class="sw-tips"><div class="sw-tip-grid"><div class="sw-tips-head"><span class="hand">Vor dem Entscheid</span><h2>Worauf du achten solltest</h2><p>Diese Fragen klärst du am besten vor der ersten Demo.</p></div>
  <ol>{"".join(f'<li><span class="sw-tip-n" aria-hidden="true">{i:02d}</span><h3>{e(x.split(": ", 1)[0])}</h3><p>{e(x.split(": ", 1)[1][:1].upper() + x.split(": ", 1)[1][1:])}</p></li>' for i, x in enumerate(tips, 1))}</ol></div></section>
  <section class="sw-sec"><h2>{len(items)} Tools für {e(name)}</h2><div class="sw-grid">{"".join(card(t, up, key) for t in items)}</div></section>
  <p class="theme-note">{e(NOTE)} Stand: {stand}.</p>
  <p class="theme-note"><a href="index.html">Alle HR-Tools mit Filter</a> · Weitere Bereiche: {others}</p>
  {B.nl_inline(up, "Willst du auf dem Laufenden bleiben?", "Jeden Dienstag die wichtigsten HR-News der Woche, kompakt im Postfach. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>"""
        u = f"{B.SITE_URL}software/{slug}.html"
        ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": h1, "url": u,
               "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t["n"], "url": t["u"]} for i, t in enumerate(items)]},
              B.breadcrumb([("Home", B.SITE_URL), ("HR-Software", B.SITE_URL + "software/"), (name, u)])]
        B.write(f"software/{slug}.html", B.layout(f"{h1}: Tools, Preise, Tipps" if len(h1) < 45 else h1, body, 1,
                desc=f"{intro[:120].rsplit(' ', 1)[0]} … Die wichtigsten Anbieter für die Schweiz mit Preisrahmen, Firmengrösse und Checkliste.", ld=ld, cat="digital", active="software"))
