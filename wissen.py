"""Vorlagen, Feiertage, Familienzulagen und Leitentscheide (von build.py aufgerufen)."""
import datetime as dt
import json
import os
import re

B = None  # build-Modul, wird von build.py gesetzt

DISCLAIMER = ("Alle Angaben wurden sorgfältig zusammengestellt, können aber unvollständig oder überholt sein "
              "und ersetzen keine Rechtsberatung. Massgebend sind Gesetz, Vertrag, GAV, die offiziellen Quellen und die Umstände des Einzelfalls.")


def _load(name):
    return json.load(open(B.i18n.data_path(name), encoding="utf-8"))


def gewaehr(extra=""):
    return f'<div class="gewaehr" role="note"><b>Ohne Gewähr</b><p>{B.e(DISCLAIMER)}{(" " + B.e(extra)) if extra else ""}</p></div>'


DOCICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/></svg>'


def hero(k, hand, title, lead, crumbs, icon=None):
    up = "../" * crumbs[0]
    cr = " › ".join(f'<a href="{up}{h}">{B.e(l)}</a>' for l, h in crumbs[1])
    return f"""<section class="cat-hero" style="{B.cat_style(k)}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{icon or B.ICONS[k]}</span>
  <div><div class="crumbs">{cr}</div><span class="hand">{B.e(hand)}</span><h1>{B.e(title)}</h1><p class="lead">{B.e(lead)}</p></div>
</div></section>"""


def _ph(s):
    return re.sub(r"\[([^\]]+)\]", r'<mark class="ph">[\1]</mark>', B.e(s))


def preview(lines):
    out = []
    for l in lines:
        if l == "|":
            out.append('<div class="vp-gap"></div>')
        elif l.startswith("# "):
            out.append(f"<p class=\"vp-subj\">{_ph(l[2:])}</p>")
        elif l.startswith("## "):
            out.append(f"<p class=\"vp-h\">{_ph(l[3:])}</p>")
        elif l.startswith("- "):
            out.append(f"<p class=\"vp-li\">• {_ph(l[2:])}</p>")
        elif l.startswith("=SIG:"):
            parts = l[5:].split(";")
            out.append('<div class="vp-sig">' + "".join(f'<span>{_ph(p)}</span>' for p in parts if p) + "</div>")
        else:
            out.append(f"<p>{_ph(l)}</p>")
    return "".join(out)


def dl_suffix():
    """Dateiendung der Vorlagen-Downloads je Sprache: <slug>.docx (de), <slug>-fr.docx usw."""
    return ("-" + B.i18n.LANG) if B.TR else ""


def build_vorlagen():
    import statistik as S
    up = "../"
    V = _load("vorlagen.json")["vorlagen"]
    themes = {t["slug"]: t for t in B.THEMEN}
    cards = ""
    for v in V:
        rel = []
        for s in v.get("related", []):
            if s == "karriere":
                rel.append(f'<a class="topic" href="{up}karriere.html">Karriere im HR</a>')
            elif s in themes:
                rel.append(f'<a class="topic" href="{up}thema/{s}.html">{B.e(themes[s].get("short") or themes[s]["title"].split(":")[0])}</a>')
        refs = "".join(f'<span class="ref">{B.e(r)}</span>' for r in v.get("refs", []))
        wann = f'<ul class="edu-list">{"".join(f"<li>{B.e(x)}</li>" for x in v["wann"])}</ul>' if isinstance(v["wann"], list) else f"<p>{B.e(v['wann'])}</p>"
        hinw = "".join(f"<li>{B.e(x)}</li>" for x in v.get("hinweise", []))
        dl = f"{up}assets/downloads/vorlagen/{v['slug']}{dl_suffix()}"
        tool = ""
        if v.get("tool"):
            import tools
            calc = {r[0]: r for r in tools.RECHNER}
            if v["tool"] in calc:
                c = calc[v["tool"]]
                tool = f'<p>Passend dazu: <a href="{up}rechner/{c[0]}.html">{B.e(c[1])}</a></p>'
        others = "".join(f'<a class="topic" href="{x["slug"]}.html">{B.e(x["short"])}</a>' for x in V if x is not v)
        body = hero("praxis", "Muster", v["title"], v["intro"], (1, [("Home", "index.html"), ("Tools", "tools.html"), ("Vorlagen", "vorlagen/index.html")]), icon=DOCICON) + f"""
<div class="narrow page vorlage">
{gewaehr("Die Vorlage muss vor der Verwendung an den Einzelfall angepasst werden.")}
<div class="dl-box"><div><b>Vorlage herunterladen</b><p>Gelb markierte Stellen ergänzen, Optionen streichen, Unpassendes löschen.</p></div>
<div class="dl-btns"><a class="btn red" href="{dl}.docx" download>Word (.docx)</a><a class="btn ghost" href="{dl}.pdf" download>PDF</a></div></div>
{S.hinweis(up, S.VORLAGE_KC.get(v["slug"]))}
<h2>Wann du diese Vorlage brauchst</h2>{wann}
<h2>Das musst du beachten</h2><ul class="edu-list">{hinw}</ul>
{tool}
<h2>Vorschau</h2>
<div class="vp" aria-label="Vorschau der Vorlage">{preview(v["text"])}</div>
{S.box(up, S.VORLAGE_KC[v["slug"]]) if v["slug"] in S.VORLAGE_KC else ""}
{f'<p class="refs-label">Rechtsgrundlagen</p><div class="refs">{refs}</div>' if refs else ""}
{f'<h2>Mehr zum Thema</h2><div class="topics">{"".join(rel)}</div>' if rel else ""}
<div class="topics more-themes"><b>Weitere Vorlagen:</b> {others}</div>
</div>"""
        url = f"{B.SITE_URL}vorlagen/{v['slug']}.html"
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": v["title"], "description": v["description"], "url": url, "inLanguage": "de-CH",
               "dateModified": B.DATA["updated"], "publisher": B.PUBLISHER_LD},
              B.breadcrumb([("Aktuell", B.SITE_URL), ("Vorlagen", B.SITE_URL + "vorlagen/"), (v["title"], url)])]
        B.write(f"vorlagen/{v['slug']}.html", B.layout(v.get("seo_title", v["title"]), body, 1, desc=v["description"], active="vorlagen", ld=ld, cat="praxis"))
        cards += f'<a class="tool-card" href="{v["slug"]}.html" style="{B.cat_style("praxis")}"><span class="mini-ico" aria-hidden="true">{B.ICONS["praxis"]}</span><h3>{B.e(v["title"])}</h3><p>{B.e(v["description"])}</p><span class="more">Word und PDF</span></a>'
    def tc(href, k, h, p, more):
        return f'<a class="tool-card" href="{href}" style="{B.cat_style(k)}"><span class="mini-ico" aria-hidden="true">{B.ICONS[k]}</span><h3>{B.e(h)}</h3><p>{B.e(p)}</p><span class="more">{more}</span></a>'
    extra = (tc(f"{up}urteile/index.html", "arbeitsrecht", "Urteile zum Arbeitsrecht", "Wichtige Urteile des Bundesgerichts und kantonaler Gerichte nach Thema, mit Praxistipp.", "Öffnen")
             + tc(f"{up}feiertage.html", "praxis", "Feiertage 2027 nach Kanton", "Alle Feiertage und die Arbeitstage 2027 in den 26 Kantonen.", "Öffnen")
             + tc(f"{up}familienzulagen.html", "lohn", "Familienzulagen nach Kanton", "Kinder-, Ausbildungs- und Geburtszulagen und FAK-Beiträge.", "Öffnen")
             + tc(f"{up}rechner/index.html", "lohn", "Rechner", "Kündigungsfrist, Ferien, Lohnfortzahlung und mehr.", "Öffnen"))
    body = hero("praxis", "Muster", "HR-Vorlagen und Muster", "Kostenlose Mustervorlagen für den HR-Alltag in der Schweiz, als Word-Datei zum Anpassen und als PDF, mit Hinweisen, worauf du achten musst. Dazu wichtige Urteile, Feiertage und Familienzulagen nach Kanton.",
                (1, [("Home", "index.html"), ("Tools", "tools.html")]), icon=DOCICON) + f"""
<section class="block"><div class="wrap">{gewaehr("Mustervorlagen decken nicht jeden Fall ab; prüfe Arbeitsvertrag, Reglemente und GAV.")}<h2>Mustervorlagen als Word und PDF</h2><div class="tool-grid">{cards}</div>
<h2>Weitere Hilfen</h2><div class="tool-grid">{extra}</div></div></section>"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Vorlagen für HR", "url": B.SITE_URL + "vorlagen/", "inLanguage": "de-CH"},
          B.breadcrumb([("Aktuell", B.SITE_URL), ("Vorlagen", B.SITE_URL + "vorlagen/")])]
    B.write("vorlagen/index.html", B.layout("Vorlagen und Hilfen für HR: Muster als Word und PDF", body, 1, active="vorlagen", ld=ld, cat="praxis",
            desc="Kostenlose HR-Vorlagen für die Schweiz als Word und PDF: Kündigung, Verwarnung, Freistellung, Arbeitsbestätigung, Aufhebungsvereinbarung, Rückzahlung Weiterbildung."))


WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def build_feiertage():
    F = _load("feiertage_2027.json")
    K = F["kantone"]
    jahr = F["jahr"]
    days = [dt.date(jahr, 1, 1) + dt.timedelta(n) for n in range(366 if jahr % 4 == 0 else 365)]
    weekdays = sum(1 for d in days if d.weekday() < 5)
    rows = ""
    for h in F["feiertage"]:
        d = dt.date.fromisoformat(h["d"])
        alle = len(h["k"]) == len(K)
        ks = "alle Kantone" if alle else (("alle ausser " + ", ".join(k for k in K if k not in h["k"])) if len(h["k"]) >= 20 else ", ".join(sorted(h["k"])))
        we = ' <span class="we">Wochenende</span>' if d.weekday() >= 5 else ""
        rows += f'<tr><td data-l="Datum">{WT[d.weekday()]} {d.day}.{d.month}.{d.year}{we}</td><th scope="row">{B.e(h["n"])}</th><td data-l="Kantone">{B.e(ks)}{("<small>" + B.e(h["note"]) + "</small>") if h["note"] else ""}</td></tr>'
    krows = ""
    for k in K:
        hs = [h for h in F["feiertage"] if k in h["k"]]
        on_wd = [h for h in hs if dt.date.fromisoformat(h["d"]).weekday() < 5]
        krows += f'<tr><th scope="row">{k}</th><td data-l="Feiertage">{len(hs)}</td><td data-l="davon Mo–Fr">{len(on_wd)}</td><td data-l="Arbeitstage">{weekdays - len(on_wd)}</td></tr>'
    body = hero("praxis", "Kalender", f"Feiertage {jahr} in der Schweiz nach Kanton", f"Alle gesetzlichen und den Sonntagen gleichgestellten Feiertage {jahr} in den 26 Kantonen, mit Wochentag und der Zahl der Arbeitstage pro Kanton für Planung und Lohn.",
                (0, [("Home", "index.html"), ("Tools", "tools.html")])) + f"""
<div class="narrow page">
{gewaehr("Regionale und kommunale Abweichungen sind möglich; massgebend sind die kantonalen Erlasse und das Verzeichnis des Bundesamts für Justiz.")}
<h2>Die Feiertage {jahr}</h2>
<div class="cmp-wrap"><table class="cmp ft"><thead><tr><th>Datum</th><th>Feiertag</th><th>Kantone</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>Arbeitstage {jahr} pro Kanton</h2>
<p>{jahr} hat {weekdays} Wochentage (Montag bis Freitag). Davon abgezogen sind die kantonalen Feiertage, die auf einen Wochentag fallen. Halbe Feiertage und rein kommunale Feiertage sind nicht berücksichtigt.</p>
<div class="cmp-wrap"><table class="cmp kt"><thead><tr><th>Kanton</th><th>Feiertage</th><th>davon Mo–Fr</th><th>Arbeitstage</th></tr></thead><tbody>{krows}</tbody></table></div>
<h2>Gut zu wissen</h2>
<ul class="edu-list">
<li><b>Nur der 1. August ist bundesrechtlich geregelt.</b> – Der Bundesfeiertag ist den Sonntagen gleichgestellt und wird bezahlt (Art. 110 Abs. 3 BV). Alle anderen Feiertage legen die Kantone fest.</li>
<li><b>Bis zu acht Feiertage wie Sonntage.</b> – Die Kantone dürfen höchstens acht Feiertage im Jahr den Sonntagen gleichstellen (Art. 20a ArG). Weitere kantonale Feiertage sind meist Ruhetage ohne Arbeitsverbot.</li>
<li><b>Lohn an Feiertagen.</b> – Bei Monatslohn ist der Feiertag bezahlt. Bei Stundenlohn besteht ausser am 1. August ein Anspruch nur, wenn Vertrag oder GAV das vorsehen.</li>
<li><b>Feiertag in den Ferien.</b> – Fällt ein bezahlter Feiertag in die Ferien, wird er nicht als Ferientag angerechnet.</li>
<li><b>Feiertag am Wochenende.</b> – Fällt ein Feiertag auf einen Samstag oder Sonntag, besteht grundsätzlich kein Anspruch auf Ersatz.</li>
</ul>
<p class="refs-label">Quellen</p><div class="refs"><span class="ref">{B.e(F["quelle"])}</span><span class="ref">Art. 110 BV</span><span class="ref">Art. 20a ArG</span></div>
<p class="theme-note">Stand: {B.e(F["stand"])}. Weitere Hilfen: <a href="familienzulagen.html">Familienzulagen nach Kanton</a> · <a href="vorlagen/index.html">Vorlagen</a> · <a href="thema/ferien.html">Ferien</a></p>
</div>"""
    url = B.SITE_URL + "feiertage.html"
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": f"Feiertage {jahr} Schweiz nach Kanton", "url": url, "inLanguage": "de-CH", "dateModified": B.DATA["updated"], "publisher": B.PUBLISHER_LD},
          B.breadcrumb([("Aktuell", B.SITE_URL), (f"Feiertage {jahr}", url)])]
    B.write("feiertage.html", B.layout(f"Feiertage {jahr} Schweiz nach Kanton, mit Arbeitstagen", body, 0, active="feiertage", ld=ld, cat="praxis",
            desc=f"Feiertage {jahr} in allen 26 Kantonen: Datum, Wochentag, welche Kantone frei haben und wie viele Arbeitstage {jahr} pro Kanton. Für HR, Lohn und Planung."))


def build_zulagen():
    Z = _load("familienzulagen.json")
    rows = ""
    for r in Z["rows"]:
        neu = f'<small class="neu">{B.e(r["neu2027"])}</small>' if r["neu2027"] else ""
        rows += (f'<tr><th scope="row">{r["k"]}<small>{B.e(r["name"])}</small>{neu}</th><td data-l="Kinderzulage">{B.e(r["kz"])}</td><td data-l="Ausbildungszulage">{B.e(r["az"])}</td>'
                 f'<td data-l="Geburtszulage">{B.e(r["gz"])}</td><td data-l="Beitrag FAK in %">{B.e(r["fak"])}</td></tr>')
    body = hero("lohn", "Lohn", "Familienzulagen nach Kanton: Kinder- und Ausbildungszulagen", "Die Ansätze der Kinder-, Ausbildungs- und Geburtszulagen in allen 26 Kantonen und die Beitragssätze der kantonalen Familienausgleichskassen, mit den bereits bekannten Änderungen 2027.",
                (0, [("Home", "index.html"), ("Tools", "tools.html")])) + f"""
<div class="narrow page">
{gewaehr("Die Beitragssätze gelten für die kantonalen Familienausgleichskassen; Verbandskassen haben eigene Sätze. Die Übersicht 2027 des BSV erscheint im Dezember.")}
<h2>Die Ansätze pro Monat in CHF</h2>
<div class="cmp-wrap"><table class="cmp fz"><thead><tr><th>Kanton</th><th>Kinderzulage</th><th>Ausbildungszulage</th><th>Geburtszulage</th><th>Beitrag FAK in %</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="fn">¹ Höherer Ansatz ab 12 Jahren. ² Höherer Ansatz ab 18 Jahren. ³ Höherer Ansatz ab dem dritten Kind. Geburtszulage einmalig; in VD, VS und GE gilt für Mehrlingsgeburten ein höherer Betrag. Die Adoptionszulage entspricht in diesen Kantonen der Geburtszulage.</p>
<h2>Was ändert sich 2027?</h2>
<ul class="edu-list">
<li><b>Bundesrechtliches Minimum unverändert.</b> – Die Mindestansätze bleiben bei CHF 215 Kinderzulage und CHF 268 Ausbildungszulage pro Monat.</li>
<li><b>Solothurn.</b> – Ab 1. Januar 2027 Kinderzulage CHF 230 und Ausbildungszulage CHF 280.</li>
<li><b>Jura.</b> – Ab 1. Januar 2027 Kinderzulage CHF 295, Ausbildungszulage CHF 350 und Geburts- und Adoptionszulage CHF 1'605.</li>
<li><b>Weitere Kantone.</b> – Die vollständige Übersicht 2027 veröffentlicht das BSV im Dezember. Wir ergänzen die Tabelle dann.</li>
</ul>
<h2>Gut zu wissen</h2>
<ul class="edu-list">
<li><b>Massgebend ist der Arbeitsort.</b> – Es gelten die Ansätze des Kantons, in dem der Betrieb seinen Sitz bzw. die Zweigniederlassung liegt, nicht der Wohnkanton.</li>
<li><b>Mindesteinkommen.</b> – Anspruch haben Arbeitnehmende mit einem AHV-pflichtigen Einkommen von mindestens CHF 7'560 im Jahr (630 im Monat).</li>
<li><b>Ausbildungszulage bis 25.</b> – Sie wird ab dem 16. Geburtstag bis zum Abschluss der Ausbildung, höchstens bis zum 25. Geburtstag ausgerichtet.</li>
<li><b>Pro Kind nur eine Zulage.</b> – Bei mehreren Anspruchsberechtigten regelt eine gesetzliche Rangfolge, wer die Zulage bezieht (Art. 7 FamZG).</li>
</ul>
<p class="refs-label">Quellen</p><div class="refs"><span class="ref">{B.e(Z["stand"])}</span><span class="ref">FamZG</span><span class="ref">FamZV</span></div>
<p class="theme-note">Weitere Hilfen: <a href="feiertage.html">Feiertage nach Kanton</a> · <a href="rechner/index.html">Rechner</a> · <a href="vorlagen/index.html">Vorlagen</a></p>
</div>"""
    url = B.SITE_URL + "familienzulagen.html"
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": "Familienzulagen nach Kanton", "url": url, "inLanguage": "de-CH", "dateModified": B.DATA["updated"], "publisher": B.PUBLISHER_LD},
          B.breadcrumb([("Aktuell", B.SITE_URL), ("Familienzulagen", url)])]
    B.write("familienzulagen.html", B.layout("Familienzulagen 2026/2027 nach Kanton: Kinder- und Ausbildung", body, 0, active="familienzulagen", ld=ld, cat="lohn",
            desc="Kinderzulage, Ausbildungszulage, Geburtszulage und FAK-Beitragssatz in allen 26 Kantonen, mit den bekannten Änderungen 2027 (SO, JU)."))


def build_urteile():
    L = _load("leitentscheide.json")
    groups = []
    for it in L["items"]:
        if it["t"] not in groups:
            groups.append(it["t"])
    toc = "".join(f'<a class="topic" href="#g{i}">{B.e(g)}</a>' for i, g in enumerate(groups))
    secs = ""
    for i, g in enumerate(groups):
        cards = ""
        for it in (x for x in L["items"] if x["t"] == g):
            link = "https://relevancy.bger.ch/cgi-bin/JumpCGI?id=BGE-" + it["bge"].replace(" ", "-")
            cards += (f'<article class="bge"><h3><a href="{link}" target="_blank" rel="noopener">BGE {B.e(it["bge"])}</a> <span>{B.e(it["titel"])}</span></h3>'
                      f'<p>{B.e(it["kern"])}</p><p class="bge-p"><b>Für die Praxis:</b> {B.e(it["praxis"])}</p></article>')
        secs += f'<h2 id="g{i}">{B.e(g)}</h2>{cards}'
    body = hero("arbeitsrecht", "Rechtsprechung", "Leitentscheide des Bundesgerichts zum Arbeitsrecht", "Die wichtigsten Bundesgerichtsentscheide für HR nach Thema: Kündigungsschutz, fristlose Kündigung, Bonus und Gratifikation, Konkurrenzverbot, Ferien und Überstunden. Kurz erklärt, mit Praxistipp und Link zum Urteil.",
                (0, [("Home", "index.html"), ("Tools", "tools.html")])) + f"""
<div class="narrow page">
{gewaehr("Die Zusammenfassungen sind vereinfacht; massgebend ist der Originalentscheid. Spätere Rechtsprechung kann die Praxis präzisiert haben.")}
<div class="topics">{toc}</div>
{secs}
<p class="theme-note">Stand: {B.e(L["stand"])}. Neue Urteile findest du laufend in der <a href="rubrik/arbeitsrecht.html">Rubrik Arbeitsrecht</a>. Weitere Hilfen: <a href="vorlagen/index.html">Vorlagen</a> · <a href="thema/index.html">Themen</a></p>
</div>"""
    url = B.SITE_URL + "leitentscheide.html"
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": "Leitentscheide des Bundesgerichts zum Arbeitsrecht", "url": url, "inLanguage": "de-CH", "dateModified": B.DATA["updated"], "publisher": B.PUBLISHER_LD},
          B.breadcrumb([("Aktuell", B.SITE_URL), ("Leitentscheide", url)])]
    B.write("leitentscheide.html", B.layout("Leitentscheide Bundesgericht Arbeitsrecht: die wichtigsten BGE", body, 0, active="leitentscheide", ld=ld, cat="arbeitsrecht",
            desc="Die wichtigsten Bundesgerichtsentscheide zum Arbeitsrecht nach Thema: missbräuchliche und fristlose Kündigung, Bonus, Konkurrenzverbot, Ferien. Mit Praxistipps."))


def build_all(b):
    global B
    B = b
    if B.VORLAGEN_ON:
        build_vorlagen()  # Vorlagen (Word/PDF) je Sprache aus data/(<lang>/)vorlagen.json
    build_feiertage()
    build_zulagen()
