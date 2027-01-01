"""Urteilssammlung: kuratierte Leitentscheide (data/urteile.json) plus automatisch alle
BGer-Urteile aus den News (Artikel-ID wie 4a-445-2025). Wird von build.py importiert."""
import json
import os
import re
from urllib.parse import quote

KUENDIGUNG_THEMEN = {"Kündigung und Kündigungsschutz", "Fristlose Kündigung", "Probezeit, Fristen und Zugang", "Sperrfristen, Krankheit und Schwangerschaft", "Massenentlassung"}
THEMEN_ORDER = [
    "Kündigung und Kündigungsschutz", "Fristlose Kündigung", "Probezeit, Fristen und Zugang", "Sperrfristen, Krankheit und Schwangerschaft",
    "Lohn, Bonus und Spesen", "Arbeitszeit, Ferien und Freistellung", "Persönlichkeitsschutz und Überwachung",
    "Arbeitszeugnis", "Konkurrenzverbot und Treuepflicht", "Massenentlassung", "Sozialversicherungen",
    "Sozialpartnerschaft und GAV", "Weitere Urteile",
]

# Schlagwort (Tag des Artikels) -> Thema; die erste Übereinstimmung gewinnt
TAG_THEMA = [
    ("Fristlose Kündigung", "Fristlose Kündigung"), ("Probezeit", "Probezeit, Fristen und Zugang"),
    ("Schwangerschaft", "Sperrfristen, Krankheit und Schwangerschaft"), ("Homeoffice", "Lohn, Bonus und Spesen"),
    ("Sperrfrist", "Sperrfristen, Krankheit und Schwangerschaft"), ("Krankentaggeld", "Sperrfristen, Krankheit und Schwangerschaft"),
    ("Arbeitszeugnis", "Arbeitszeugnis"),
    ("Kündigung", "Kündigung und Kündigungsschutz"), ("Änderungskündigung", "Kündigung und Kündigungsschutz"),
    ("Krankheit", "Sperrfristen, Krankheit und Schwangerschaft"),
    ("Pikettdienst", "Arbeitszeit, Ferien und Freistellung"), ("Arbeitszeit", "Arbeitszeit, Ferien und Freistellung"),
    ("Überzeit", "Arbeitszeit, Ferien und Freistellung"), ("Ferien", "Arbeitszeit, Ferien und Freistellung"),
    ("Mindestlohn", "Lohn, Bonus und Spesen"), ("Lohn", "Lohn, Bonus und Spesen"), ("Bonus", "Lohn, Bonus und Spesen"),
    ("Lohngleichheit", "Lohn, Bonus und Spesen"), ("Spesen", "Lohn, Bonus und Spesen"), ("Darlehen", "Lohn, Bonus und Spesen"),
    ("Datenschutz", "Persönlichkeitsschutz und Überwachung"), ("Mobbing", "Persönlichkeitsschutz und Überwachung"),
    ("Belästigung", "Persönlichkeitsschutz und Überwachung"), ("Überwachung", "Persönlichkeitsschutz und Überwachung"),
    ("Konkurrenzverbot", "Konkurrenzverbot und Treuepflicht"),
    ("Massenentlassung", "Massenentlassung"),
    ("Kurzarbeit", "Sozialversicherungen"), ("AVIG", "Sozialversicherungen"), ("AHV", "Sozialversicherungen"),
    ("BVG", "Sozialversicherungen"), ("UVG", "Sozialversicherungen"), ("IV", "Sozialversicherungen"),
    ("Gewerkschaft", "Sozialpartnerschaft und GAV"), ("GAV", "Sozialpartnerschaft und GAV"), ("Streikrecht", "Sozialpartnerschaft und GAV"),
]

# Schlagwort -> Themenseite (slug)
TAG_SLUG = {
    "Kündigung": "kuendigung", "Missbräuchliche Kündigung": "missbraeuchliche-kuendigung", "Rachekündigung": "missbraeuchliche-kuendigung",
    "Fristlose Kündigung": "fristlose-kuendigung", "Änderungskündigung": "aenderungskuendigung",
    "Krankheit": "lohnfortzahlung-krankheit", "Krankentaggeld": "lohnfortzahlung-krankheit", "Lohnfortzahlung": "lohnfortzahlung-krankheit",
    "Sperrfrist": "sperrfristen", "Arbeitszeugnis": "arbeitszeugnis", "Mindestlohn": "mindestloehne", "Kurzarbeit": "kurzarbeit",
    "Pikettdienst": "ueberstunden-ueberzeit", "Überzeit": "ueberstunden-ueberzeit", "Überstunden": "ueberstunden-ueberzeit",
    "Arbeitszeit": "arbeitszeiterfassung", "Spesen": "spesen", "Konkurrenzverbot": "konkurrenzverbot",
    "Massenentlassung": "massenentlassung", "Lohngleichheit": "lohngleichheit", "Datenschutz": "datenschutz-arbeitsverhaeltnis",
    "Scheinselbständigkeit": "scheinselbstaendigkeit", "Freistellung": "freistellung", "Ferien": "ferien",
}

AZ_RE = re.compile(r"^(\d)([a-z])-(\d+)-(\d{4})(?:-|$)")


def slugify(az):
    s = az.lower().replace("bger ", "").replace("bge ", "bge-")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def bger_url(az):
    m = re.match(r"BGE (\d+) ([IV]+) (\d+)", az)
    if m:
        return f"https://relevancy.bger.ch/cgi-bin/JumpCGI?id=BGE-{m.group(1)}-{m.group(2)}-{m.group(3)}"
    num = az.replace("BGer ", "")
    return ("https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&type=simple_query&query_words="
            + quote(num) + "&top_subcollection_aza=all&from_date=&to_date=&x=0&y=0")


def all_items(B):
    path = os.path.join(B.ROOT, "data", "urteile.json")
    cur = json.load(open(path, encoding="utf-8")).get("items", []) if os.path.exists(path) else []
    thema_de = {it["az"]: it.get("thema", "") for it in cur}
    cur = B.i18n.overlay(cur, B.i18n._load("urteile.json", {}).get("items", {}), "az") if B.TR else cur
    out = []
    for it in cur:
        d = dict(it)
        d["thema_de"] = thema_de.get(d["az"], d.get("thema", ""))
        d["slug"] = slugify(d["az"])
        d["href"] = f"urteile/{d['slug']}.html"
        d["url"] = d.get("url") or bger_url(d["az"])
        d.setdefault("gericht", "Bundesgericht")
        d["auto"] = False
        out.append(d)
    known = {d["az"].replace("BGer ", "") for d in out}
    for a in B.articles():
        m = AZ_RE.match(a["id"])
        if not m:
            continue
        az = f"{m.group(1)}{m.group(2).upper()}_{m.group(3)}/{m.group(4)}"
        if az in known:
            continue
        known.add(az)
        tags = a.get("tags", [])
        thema = next((t for k, t in TAG_THEMA for tag in tags if tag == k), None) or \
            next((t for k, t in TAG_THEMA for tag in tags if k.lower() in tag.lower()), "Weitere Urteile")
        title = re.sub(r"^(?:BGer|TF|FSC) [0-9A-Z_/]+\s?:\s*", "", a["title"])
        out.append({"az": f"BGer {az}", "date": a.get("date") or a["published"], "thema": thema, "titel": title,
                    "kern": a["teaser"], "praxis": "", "themen": sorted({TAG_SLUG[t] for t in tags if t in TAG_SLUG}),
                    "slug": a["id"], "href": f"artikel/{a['id']}.html", "url": bger_url(f"BGer {az}"), "auto": True,
                    "published": a["published"]})
    return out


def az_key(s):
    """Vergleichsschlüssel für Urteilsnummern (alle Sprachen): «BGE/ATF/DTF 132 III 115», «BGer/TF/FSC 4A_44/2021»."""
    s = re.sub(r"^(BGer|TF|FSC|Urteil|arrêt|sentenza)\s+", "", (s or "").strip())
    s = re.sub(r"^(ATF|DTF)\b", "BGE", s)
    return re.sub(r"\s+", " ", s).upper()


_AZ_IN_TEXT = re.compile(r"\b(?:BGE|ATF|DTF) \d{3} (?:I{1,3}|IV|V) \d+|\b\d[A-Z]_\d+/\d{4}\b")


def article_mentions(a):
    """Alle Urteilsnummern, die ein Beitrag nennt (Titel, Text, Rechtsgrundlagen)."""
    blob = " ".join([a.get("title", ""), a.get("teaser", ""), a.get("summary", "")] + [x.get("p", "") for x in a.get("sections", [])] +
                    a.get("refs", []) + a.get("takeaways", []))
    return {az_key(m) for m in _AZ_IN_TEXT.findall(blob)}


def page_index(B):
    """Urteilsnummer -> Seite (kuratierte Urteilsseite oder Beitrag), für klickbare Rechtsgrundlagen."""
    return {az_key(d["az"]): d for d in all_items(B)}


def for_theme(B, slug):
    return [d for d in all_items(B) if slug in d.get("themen", [])]


def theme_block(B, slug, up):
    items = for_theme(B, slug)
    if not items:
        return ""
    items.sort(key=lambda d: d.get("date", ""), reverse=True)
    lis = "".join(f'<li><a href="{up}{d["href"]}"><b>{B.e(d["az"])}</b> {B.e(d["titel"])}</a></li>' for d in items[:8])
    return f'<h2>Urteile zum Thema</h2><ul class="ur-theme">{lis}</ul><p class="theme-note"><a href="{up}urteile/index.html">Alle Urteile zum Arbeitsrecht</a> · <a href="{up}urteile/statistik.html">Urteils-Statistik: Erfolgsquoten und Entschädigungen</a></p>'


MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]


def month_label(ym):
    y, m = ym.split("-")
    return f"{MONATE[int(m) - 1]} {y}"


def build_months(B, items):
    """Monatsübersichten «BGer-Urteile Arbeitsrecht <Monat>»: Urteile, die im jeweiligen Monat auf HR Radar besprochen wurden."""
    auto = [d for d in items if d["auto"]]
    months = sorted({d["published"][:7] for d in auto}, reverse=True)
    up = "../"
    nav = lambda cur: " · ".join(f'<a href="bger-arbeitsrecht-{m}.html"{" aria-current=\"page\"" if m == cur else ""}>{month_label(m)}</a>' for m in months)
    for m in months:
        ds = sorted([d for d in auto if d["published"][:7] == m], key=lambda d: d["published"], reverse=True)
        lab = month_label(m)
        rows = "".join(
            f'<article class="list-row ur-row"><div class="meta"><span class="pill-s">{B.e(d["az"])}</span>'
            f'{f"<span>Urteil vom {B.d_short(d[chr(100)+chr(97)+chr(116)+chr(101)])}</span>" if d.get("date") else ""}<span class="ur-kt">{B.e(d["thema"])}</span></div>'
            f'<h3><a href="{up}{d["href"]}">{B.e(d["titel"])}</a></h3><p>{B.e(d["kern"])}</p>'
            f'<p class="ur-links"><a href="{up}{d["href"]}">Beitrag lesen</a> · <a href="{B.e(d["url"])}" target="_blank" rel="noopener">Entscheid auf bger.ch</a></p></article>'
            for d in ds)
        body = f"""<section class="cat-hero" style="{B.cat_style('arbeitsrecht')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B.ICONS['arbeitsrecht']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="index.html">Urteile</a> › {lab}</div><span class="hand">Monatsübersicht</span>
  <h1>Bundesgerichtsurteile zum Arbeitsrecht: {lab}</h1>
  <p class="lead">{len(ds)} {"Urteil" if len(ds) == 1 else "Urteile"} des Bundesgerichts, die HR Radar im {lab} für HR eingeordnet hat: worum es ging, wie entschieden wurde und was das für die Praxis heisst.</p></div>
</div></section>
<div class="narrow page ur-list">
  {__import__("statistik").strip(up)}
  {rows}
  <p class="theme-note">Weitere Monate: {nav(m)}</p>
  <p class="theme-note"><a href="index.html">Alle wichtigen Urteile nach Thema</a>. Vereinfachte Zusammenfassungen, keine Rechtsberatung; massgebend sind die Originalentscheide.</p>
  {B.nl_inline(up, "Neue Urteile jeden Dienstag", "Die neuen Bundesgerichtsurteile und Gesetzesänderungen für HR, kurz eingeordnet. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>"""
        url = f"{B.SITE_URL}urteile/bger-arbeitsrecht-{m}.html"
        ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": f"Bundesgerichtsurteile Arbeitsrecht {lab}", "url": url,
               "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f'{d["az"]}: {d["titel"]}', "url": B.SITE_URL + d["href"]} for i, d in enumerate(ds)]},
              B.breadcrumb([("Home", B.SITE_URL), ("Urteile", B.SITE_URL + "urteile/"), (lab, url)])]
        B.write(f"urteile/bger-arbeitsrecht-{m}.html", B.layout(f"BGer-Urteile Arbeitsrecht {lab}", body, 1,
                desc=f"Bundesgericht und Arbeitsrecht im {lab}: {len(ds)} neue Urteile für HR kurz erklärt, " + ", ".join(d["az"] for d in ds[:3]) + ("…" if len(ds) > 3 else "."),
                active="urteile", ld=ld, cat="arbeitsrecht"))
    return months


def build(B):
    e = B.e
    up = "../"
    items = all_items(B)
    th = {t["slug"]: t for t in B.THEMEN}
    groups = [g for g in THEMEN_ORDER if any(d["thema"] == g for d in items)] + \
        sorted({d["thema"] for d in items if d["thema"] not in THEMEN_ORDER})
    # Einzelseiten der kuratierten Urteile
    for d in items:
        if d["auto"]:
            continue
        url = f"{B.SITE_URL}urteile/{d['slug']}.html"
        themes = "".join(f'<a class="tool-chip" href="{B.theme_href(th[s], up)}" style="{B.cat_style(th[s].get("category", "praxis"))}">{B.ICONS[th[s].get("category", "praxis")]}{e(th[s].get("short") or th[s]["title"].split(":")[0])}</a>' for s in d.get("themen", []) if s in th)
        same = [x for x in items if x["thema"] == d["thema"] and x is not d][:6]
        rel = "".join(f'<li><a href="{up}{x["href"]}"><b>{e(x["az"])}</b> {e(x["titel"])}</a></li>' for x in same)
        date_txt = f' · {B.d_short(d["date"])}' if d.get("date") else ""
        k = az_key(d["az"])
        arts = sorted((a for a in B.articles() if k in article_mentions(a)), key=lambda a: a["published"], reverse=True)[:6]
        arts_html = "".join(f'<li><a href="{up}artikel/{a["id"]}.html">{e(a["title"])}</a></li>' for a in arts)
        body = f"""<div class="narrow page ur-page" style="{B.cat_style('arbeitsrecht')}">
<div class="crumbs"><a href="{up}index.html">Home</a> › <a href="index.html">Urteile</a></div>
<span class="eyebrow"><span class="pill">{e(d["thema"])}</span>{e(d["gericht"])}{date_txt}</span>
<h1>{e(d["az"])}: {e(d["titel"])}</h1>
<div class="pf-short"><span class="pf-label">{"Das hat das Bundesgericht entschieden" if d["gericht"] == "Bundesgericht" else "Das hat das Gericht entschieden"}</span><p>{e(d["kern"])}</p></div>
{f'<div class="pf-box pf-do"><h2>Das heisst für HR</h2><p>{e(d["praxis"])}</p></div>' if d.get("praxis") else ''}
{__import__("statistik").hinweis(up, "fristlos" if d["thema_de"] == "Fristlose Kündigung" else "kuendigung") if d["thema_de"] in KUENDIGUNG_THEMEN else ''}
<p><a class="btn ghost" href="{d['url']}" target="_blank" rel="noopener">{"Originalentscheid auf bger.ch" if d["gericht"] == "Bundesgericht" else "Zum Entscheid"}</a></p>
{f'<h2>Beiträge zu diesem Urteil</h2><ul class="ur-theme">{arts_html}</ul>' if arts_html else ''}
{f'<h2>Mehr zum Thema</h2><div class="tool-chips">{themes}</div>' if themes else ''}
{f'<h2>Weitere Urteile: {e(d["thema"])}</h2><ul class="ur-theme">{rel}</ul>' if rel else ''}
{__import__("statistik").box(up, "fristlos" if d["thema_de"] == "Fristlose Kündigung" else "kuendigung") if d["thema_de"] in KUENDIGUNG_THEMEN else ''}
<p class="theme-note">Vereinfachte Zusammenfassung, keine Rechtsberatung. Massgebend ist der Originalentscheid; spätere Rechtsprechung kann die Praxis präzisiert haben.</p>
{B.nl_inline(up, "Neue Urteile nicht verpassen", "Jeden Dienstag die neuen Urteile und Gesetzesänderungen für HR, kurz eingeordnet. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>"""
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": f'{d["az"]}: {d["titel"]}', "description": d["kern"][:300], "url": url,
               "inLanguage": "de-CH", "dateModified": B.DATA["updated"], "publisher": B.PUBLISHER_LD, "author": B.PUBLISHER_LD,
               "about": {"@type": "Legislation", "name": d["az"], "legislationJurisdiction": d["gericht"]}, "isBasedOn": d["url"]},
              B.breadcrumb([("Home", B.SITE_URL), ("Urteile", B.SITE_URL + "urteile/"), (d["az"], url)])]
        desc = (d["kern"][:150].rsplit(" ", 1)[0] + " …") if len(d["kern"]) > 155 else d["kern"]
        B.write(f"urteile/{d['slug']}.html", B.layout(f'{d["az"]}: {d.get("seo") or d["titel"]}', body, 1, desc=desc, active="urteile", ld=ld, cat="arbeitsrecht"))
    # Übersicht
    chips = '<button type="button" class="chip" data-g="alle" aria-pressed="true">Alle</button>' + "".join(
        f'<button type="button" class="chip" data-g="g{i}" aria-pressed="false">{e(g)}</button>' for i, g in enumerate(groups))
    secs = ""
    for i, g in enumerate(groups):
        gi = sorted([d for d in items if d["thema"] == g and d["auto"]], key=lambda d: d.get("date", ""), reverse=True) + \
            [d for d in items if d["thema"] == g and not d["auto"]]
        rows = ""
        for d in gi:
            new = '<span class="ur-new">Neu</span>' if d["auto"] else (f'<span class="ur-kt">{e(d["gericht"])}</span>' if d.get("gericht", "Bundesgericht") != "Bundesgericht" else "")
            date_txt = f'<span>{B.d_short(d["date"])}</span>' if d.get("date") else ""
            rows += (f'<a class="list-row ur-row" href="{up}{d["href"]}" data-q="{e((d["az"] + " " + d["titel"] + " " + d["kern"]).lower())}">'
                     f'<div class="meta"><span class="pill-s">{e(d["az"])}</span>{date_txt}{new}</div>'
                     f'<h3>{e(d["titel"])}</h3><p>{e(d["kern"][:220].rsplit(" ", 1)[0] + " …" if len(d["kern"]) > 220 else d["kern"])}</p></a>')
        secs += f'<section class="ur-group" id="g{i}" data-g="g{i}"><h2>{e(g)}</h2>{rows}</section>'
    n_auto = sum(1 for d in items if d["auto"])
    months = build_months(B, items)
    months_box = (f'<p class="ur-months"><b>Monatsübersichten:</b> ' + " · ".join(f'<a href="bger-arbeitsrecht-{m}.html">{month_label(m)}</a>' for m in months) + "</p>") if months else ""
    body = f"""<section class="cat-hero" style="{B.cat_style('arbeitsrecht')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B.ICONS['arbeitsrecht']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › Urteile</div><span class="hand">Rechtsprechung</span>
  <h1>Wichtige Urteile zum Arbeitsrecht</h1>
  <p class="lead">Die wichtigsten Entscheide des Bundesgerichts und ausgewählte Urteile kantonaler Gerichte für HR, nach Thema geordnet: was entschieden wurde, was das für die Praxis heisst und der Link zum Entscheid.</p>
</div>
</div></section>
<div class="narrow page ur-list">
  <label class="sr-only" for="ur-q">Urteile durchsuchen</label>
  <a class="ur-stat" href="statistik.html"><b>Urteils-Statistik:</b> Wer gewinnt vor Gericht, wie hoch sind Entschädigungen? Alle arbeitsrechtlichen Urteile ausgewertet →</a>
  <input type="search" id="ur-q" class="ur-search" placeholder="Suchen, z.B. Sperrfrist, Bonus, 4A_445/2025">
  {months_box}
  <div class="chips" role="group" aria-label="Nach Thema filtern">{chips}</div>
  {secs}
  <p class="ur-empty" hidden>Keine Urteile gefunden.</p>
  <p class="theme-note">Vereinfachte Zusammenfassungen, keine Rechtsberatung. Massgebend sind die Originalentscheide. Stand: {B.d_short(B.DATA['updated'])}.</p>
  {B.nl_inline(up, "Neue Urteile jeden Dienstag", "Die neuen Urteile und Gesetzesänderungen für HR, kurz eingeordnet. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>
<script>(function(){{var q=document.getElementById('ur-q'),cur='alle';
function run(){{var t=(q.value||'').toLowerCase().trim(),any=false;
document.querySelectorAll('.ur-group').forEach(function(g){{var vis=0;g.querySelectorAll('.ur-row').forEach(function(r){{var ok=(!t||r.dataset.q.indexOf(t)>=0)&&(cur==='alle'||g.dataset.g===cur);r.hidden=!ok;if(ok)vis++;}});g.hidden=!vis;if(vis)any=true;}});
document.querySelector('.ur-empty').hidden=any;}}
q.addEventListener('input',run);
document.querySelectorAll('.ur-list .chip').forEach(function(c){{c.addEventListener('click',function(){{cur=c.dataset.g;document.querySelectorAll('.ur-list .chip').forEach(function(x){{x.setAttribute('aria-pressed',x===c?'true':'false');}});run();}});}});
}})();</script>"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Wichtige Urteile zum Arbeitsrecht", "url": B.SITE_URL + "urteile/", "inLanguage": "de-CH",
           "dateModified": B.DATA["updated"], "publisher": B.PUBLISHER_LD},
          B.breadcrumb([("Home", B.SITE_URL), ("Urteile", B.SITE_URL + "urteile/")])]
    B.write("urteile/index.html", B.layout("Urteile Arbeitsrecht Schweiz: Bundesgericht und Kantone", body, 1,
            desc="Die wichtigsten Urteile des Bundesgerichts und kantonaler Obergerichte zum Arbeitsrecht nach Thema: Kündigung, Sperrfristen, Bonus, Überstunden, Überwachung, Arbeitszeugnis. Mit Praxistipp und Link zum Entscheid.",
            active="urteile", ld=ld, cat="arbeitsrecht"))
    # alte Seite umleiten
    B.write("leitentscheide.html", f'<!DOCTYPE html><html lang="de-CH"><head><meta charset="utf-8"><title>Urteile</title><link rel="canonical" href="{B.SITE_URL}urteile/"><meta name="robots" content="noindex, follow"><meta http-equiv="refresh" content="0; url=urteile/index.html"></head><body><p>Diese Seite ist umgezogen: <a href="urteile/index.html">Urteile zum Arbeitsrecht</a></p></body></html>\n')
