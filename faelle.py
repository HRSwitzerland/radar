"""Szenario-Seiten «Kündigung: typische Fälle» (kuendigung/<slug>.html und kuendigung/index.html).

Inhalte: data/kuendigungsfaelle.json (Deutsch), Übersetzungen später in data/<sprache>/kuendigungsfaelle.json
({"faelle": {slug: {title, seo_title, description, kurz, lead, kurzgesagt, sections, varianten: [s], beispiele: [t], checkliste, faq}}}).
Ohne Übersetzung entstehen die Seiten nur auf Deutsch.
Die Zahlen (Urteile, Quoten, Entschädigungen) kommen aus denselben Daten wie der Kündigungscheck (statistik.py),
die Ampel je Variante aus dem Kündigungscheck selbst (Prüfung: scripts/faelle_ampel.py bzw. Tests).
"""
import json
import os

import i18n
import statistik

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = "kuendigung"
AMP = {"gering": ("g", "Geringes Kostenrisiko"), "mittel": ("m", "Mittleres Kostenrisiko"), "hoch": ("h", "Hohes Kostenrisiko")}
TYP = {"fristlos": "Fristlose Kündigung", "ordentlich": "Ordentliche Kündigung"}
FK_LABEL = {"dieb": "Diebstahl, Betrug oder Spesenbetrug", "konk": "Konkurrenz, Abwerben oder Treuebruch", "sex": "Sexuelle Belästigung",
            "gew": "Tätlichkeit oder Drohung", "abw": "Fernbleiben, eigenmächtige Ferien oder Arbeitsverweigerung",
            "krank": "Krankheit vorgetäuscht oder Arbeit trotz Krankschreibung", "leist": "Ungenügende Leistung", "verdacht": "blosser Verdacht, nicht bewiesen"}
FAKTOR_LABEL = {"rache": "eine Rachekündigung", "krankheit": "eine Krankheit", "schwanger": "eine Schwangerschaft"}
_CACHE = {}


def daten():
    """Deutsche Fälle, in übersetzten Läufen mit der Übersetzung überlagert; ohne Übersetzung leer."""
    if "f" in _CACHE:
        return _CACHE["f"]
    try:
        F = json.load(open(os.path.join(ROOT, "data", "kuendigungsfaelle.json"), encoding="utf-8"))["faelle"]
    except Exception:
        F = []
    if i18n.TR:
        try:
            T = json.load(open(os.path.join(i18n.LANG_DIR, "kuendigungsfaelle.json"), encoding="utf-8"))["faelle"]
        except Exception:
            T = {}
        out = []
        for f in F:
            t = T.get(f["slug"])
            if not t:
                continue
            g = dict(f)
            for k in ("short", "title", "seo_title", "description", "kurz", "lead", "kurzgesagt", "sections", "checkliste", "faq"):
                if t.get(k):
                    g[k] = t[k]
            if t.get("varianten"):
                g["varianten"] = [dict(v, s=s) for v, s in zip(f["varianten"], t["varianten"])]
            if t.get("beispiele"):
                g["beispiele"] = [dict(b, t=s) for b, s in zip(f["beispiele"], t["beispiele"])]
            out.append(g)
        F = out
    _CACHE["f"] = F
    return F


def zahlen():
    """Kennzahlen pro Fristlos-Gruppe und pro Umstand, aus denselben Daten wie der Kündigungscheck."""
    if "z" in _CACHE:
        return _CACHE["z"]
    Z = {"fk": {}, "fak": {}, "all336": None, "all337": None, "aus": {}}
    try:
        R, B, K = statistik.auswerten()
        d = statistik.rechner_daten(R, K)
        gw = {x["ref"]: statistik.gw(x["date"]) for x in R["entsch"]}
        T = json.load(open(os.path.join(ROOT, "data", "urteilsstatistik", "fristlos_tags.json"), encoding="utf-8"))["urteile"]
    except Exception:
        _CACHE["z"] = Z
        return Z
    G = [u for u in T if u["gruppe"] not in ("x", "unk") and not u.get("dup")]
    grp = {u["ref"]: u for u in G}
    FQ = statistik.fristlos_quoten()

    def spanne(rows):
        rows = [(x["m"], gw.get(x["r"], 1)) for x in rows if x["m"] and x["m"] > 0]
        if len(rows) < 5:
            return None
        v = sorted(m for m, _ in rows)
        return {"n": len(rows), "med": statistik.median(rows), "lo": v[int(len(v) * 0.25)], "hi": v[min(len(v) - 1, int(len(v) * 0.75))]}
    for g in ("dieb", "konk", "sex", "gew", "abw", "krank", "leist", "verdacht"):
        a = [u for u in G if (u["beweis"] == "v" if g == "verdacht" else u["gruppe"] == g)]
        rows = [x for x in d if x["a"] == "337c" and x["r"] in grp and (grp[x["r"]]["beweis"] == "v" if g == "verdacht" else grp[x["r"]]["gruppe"] == g)]
        qg = FQ.get("gruppen", {}).get(g) or {}
        Z["fk"][g] = {"n": len(a), "p": qg["p"] if qg.get("p") is not None else 0, "e": spanne(rows)}  # Quote nach Aktualität gewichtet wie in der Urteils-Statistik
    Z["p_alle"] = (FQ.get("alle") or {}).get("p") or 0
    for f in ("rache", "krankheit", "schwanger"):
        Z["fak"][f] = spanne([x for x in d if x["a"] == "336a" and f in (x.get("f") or [])])
    Z["all336"] = spanne([x for x in d if x["a"] == "336a"])
    Z["all337"] = spanne([x for x in d if x["a"] == "337c"])
    Z["aus"] = statistik.ausgang_stats()
    _CACHE["z"] = Z
    return Z


def _m(x):
    s = f"{x:.1f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def _mlw(x):
    return "Monatslohn" if x == 1 else "Monatslöhne"


def stat_box(B, f, up):
    e = B.e
    Z = zahlen()
    if f["typ"] == "fristlos":
        z = Z["fk"].get(f["gruppe"])
        if not z or not z["n"]:
            return ""
        lab = FK_LABEL.get(f["gruppe"], "")
        satz = (f"<b>{z['n']} veröffentlichte Urteile</b> betrafen eine fristlose Kündigung wegen «{e(lab)}». In <b>{z['p']} Prozent</b> hielt das Gericht sie für gerechtfertigt."
                if f["gruppe"] != "verdacht" else
                f"<b>{z['n']} veröffentlichte Urteile</b> betrafen eine fristlose Kündigung auf einen Verdacht, der im Prozess nicht bewiesen war. In <b>{z['p']} Prozent</b> hielt das Gericht sie trotzdem für gerechtfertigt.")
        bar = f'<span class="kf-bar" aria-hidden="true"><span style="width:{z["p"]}%"></span></span><span class="kf-bar-k"><span><i class="k0"></i>gerechtfertigt {z["p"]} %</span><span><i class="k1"></i>ungerechtfertigt {100 - z["p"]} %</span></span>'
        ee = z["e"] or Z["all337"]
        ent = (f" War die Kündigung ungerechtfertigt, sprachen die Gerichte neben dem Lohn bis zum Ende der Kündigungsfrist meist <b>{_m(ee['lo'])} bis {_m(ee['hi'])} {_mlw(ee['hi'])}</b> Entschädigung zu"
               + (f" (Median {_m(ee['med'])}, {ee['n']} Urteile mit Betrag)." if z["e"] else f" (alle Fälle fristloser Kündigung, Median {_m(ee['med'])}).")) if ee else ""
        klein = " Die Zahl der Urteile ist klein, die Quote deshalb nur ein grober Hinweis." if z["n"] < 15 else ""
        hin = (f" Zum Vergleich: über alle Gründe hinweg waren es {Z.get('p_alle', 0)} Prozent. Vor Gericht landen vor allem Grenzfälle; die Quote ist keine Wahrscheinlichkeit für deinen Fall."
               + klein)
        return f'<div class="kf-stat"><p class="kf-stat-h">Was die Urteile zeigen</p><p>{satz}</p>{bar}<p>{ent}{hin}</p><p class="kf-stat-l"><a href="{up}urteile/statistik.html">Zur Urteilsstatistik</a></p></div>'
    z = Z["fak"].get(f.get("faktor")) if f.get("faktor") in FAKTOR_LABEL else None
    a6 = (Z["aus"] or {}).get("336a", {})
    if z:
        satz = (f"In <b>{z['n']} Urteilen</b>, in denen {FAKTOR_LABEL[f['faktor']]} eine Rolle spielte und eine Entschädigung wegen missbräuchlicher Kündigung zugesprochen wurde, "
                f"lag sie meist bei <b>{_m(z['lo'])} bis {_m(z['hi'])} {_mlw(z['hi'])}</b> (Median {_m(z['med'])}).")
    elif Z["all336"]:
        z = Z["all336"]
        satz = (f"Beurteilt ein Gericht eine Kündigung als missbräuchlich, spricht es meist <b>{_m(z['lo'])} bis {_m(z['hi'])} {_mlw(z['hi'])}</b> Entschädigung zu "
                f"(Median {_m(z['med'])}, {z['n']} Urteile mit Betrag).")
    else:
        return ""
    nichts = f" In rund <b>{a6['nichts']} Prozent</b> der ausgewerteten Urteile zur missbräuchlichen Kündigung gab es aber gar nichts, weil das Gericht die Kündigung nicht als missbräuchlich beurteilte." if a6.get("nichts") else ""
    return f'<div class="kf-stat"><p class="kf-stat-h">Was die Urteile zeigen</p><p>{satz}{nichts} Vor Gericht landen vor allem strittige Fälle; das ist ein Richtwert, keine Wahrscheinlichkeit für deinen Fall.</p><p class="kf-stat-l"><a href="{up}urteile/statistik.html">Zur Urteilsstatistik</a></p></div>'


def _bger(az):
    return ("https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&type=simple_query&query_words="
            + az.replace(" ", "+") + "&top_subcollection_aza=all&from_date=&to_date=&x=0&y=0")


def chip(a):
    k, t = AMP[a]
    return f'<span class="kf-a {k}">{t}</span>'


def seite(B, f, alle, up="../"):
    e = B.e
    url = f"{B.SITE_URL}{DIR}/{f['slug']}.html"
    check = f"{up}rechner/entschaedigung.html#{f['check']}&s=1"
    kurz = "".join(f"<li>{e(x)}</li>" for x in f["kurzgesagt"])
    secs = "".join(f"<h2>{e(s['h'])}</h2>" + "".join(f"<p>{e(p)}</p>" for p in s["p"]) for s in f["sections"])
    rows = "".join(f'<tr><th scope="row">{e(v["s"])}</th><td>{chip(v["a"])}</td><td><a href="{up}rechner/entschaedigung.html#{e(v["h"])}" aria-label="Beispiel im Kündigungscheck öffnen: {e(v["s"])}">Ansehen</a></td></tr>'
                   for v in f["varianten"] if v.get("a") in AMP)
    bsp_person = "35 Jahre, 3 Dienstjahre, Monatslohn CHF 6'000, Kündigung geplant; abweichende Angaben stehen in der Zeile"
    amp = (f'<h2>So schätzt der Kündigungscheck typische Varianten ein</h2><p class="kf-note">Beispielperson: {bsp_person}. Öffne eine Zeile, um das Beispiel im Check anzusehen und anzupassen.</p>'
           f'<div class="cmp-wrap"><table class="cmp kf-amp"><thead><tr><th scope="col">Situation</th><th scope="col">Kostenrisiko</th><th scope="col"><span class="sr-only">Beispiel</span></th></tr></thead><tbody>{rows}</tbody></table></div>') if rows else ""
    bsp = ""
    for b in f["beispiele"]:
        href = (up + b["u"]) if b.get("u") else _bger(b.get("ref") or b["az"])
        ext = "" if b.get("u") else ' target="_blank" rel="noopener"'
        aus = ""
        if b.get("h") is True:
            aus = '<span class="kf-o h1">gerechtfertigt</span>'
        elif b.get("h") is False:
            aus = '<span class="kf-o h0">ungerechtfertigt</span>'
        az = b["az"] if b["az"].startswith(("BGE", "BGer", "OGer", "KGer", "AGer", "AppGer")) else "BGer " + b["az"]
        bsp += f'<li><div class="kf-b1"><a href="{href}"{ext}><b>{e(az)}</b></a>{aus}</div><p>{e(b["t"])}</p></li>'
    bsp = f'<h2>Aus der Rechtsprechung</h2><ul class="kf-bsp">{bsp}</ul>' if bsp else ""
    cl = "".join(f'<li><label><input type="checkbox"><span><b>{e(c["t"])}</b>{(" – " + e(c["d"])) if c.get("d") else ""}</span></label></li>' for c in f["checkliste"])
    faq = "".join(f'<details class="faq-item"><summary>{e(q["q"])}</summary><p>{e(q["a"])}</p></details>' for q in f["faq"])
    refs = "".join(f'<span class="ref">{e(r)}</span>' for r in f["refs"])
    by = {x["slug"]: x for x in alle}
    verw = "".join(f'<a class="kf-card" href="{x["slug"]}.html"><span class="kf-k">{e(TYP[x["typ"]])}</span><b>{e(x["short"])}</b><span>{e(x["kurz"])}</span></a>'
                   for x in (by.get(s) for s in f.get("verwandt", [])) if x)
    th = next((t for t in B.THEMEN if t["slug"] == f.get("thema")), None)
    th_link = f' Die Grundlagen findest du auf der Themenseite <a href="{up}thema/{th["slug"]}.html">{e(th.get("short") or th["title"].split(":")[0])}</a>.' if th else ""
    cta = (f'<div class="kf-cta"><div><b>Deinen Fall prüfen</b><p>Der Kündigungscheck zeigt in wenigen Schritten das Kostenrisiko, die mögliche Entschädigung und was du vorher beachten solltest. Kostenlos und anonym.</p></div>'
           f'<a class="btn red" href="{check}">Kündigungscheck starten</a></div>')
    body = f"""<section class="cat-hero" style="{B.cat_style('arbeitsrecht')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B.ICONS['arbeitsrecht']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="index.html">Kündigung: typische Fälle</a></div><span class="hand">{e(TYP[f['typ']])}</span><h1>{e(f['title'])}</h1><p class="lead">{e(f['lead'])}</p></div>
</div></section>
<div class="narrow theme-body kf" style="{B.cat_style('arbeitsrecht')}">
  <div class="kf-kurz"><p class="kf-kurz-h">Kurz gesagt</p><ul>{kurz}</ul></div>
  {cta}
  <div class="body">{secs}</div>
  {amp}
  {stat_box(B, f, up)}
  {bsp}
  <h2>Checkliste</h2><ul class="checklist">{cl}</ul>
  <h2>Häufige Fragen</h2><div class="faq">{faq}</div>
  <p class="refs-label">Rechtsgrundlagen</p><div class="refs">{refs}</div>
  {cta.replace('<b>Deinen Fall prüfen</b>', '<b>Wie steht es um deinen Fall?</b>')}
  {f'<h2>Ähnliche Fälle</h2><div class="kf-cards">{verw}</div>' if verw else ''}
  <p class="theme-note">Ohne Gewähr. Allgemeine Information, keine Rechtsberatung. Massgebend sind Gesetz, Vertrag, GAV und die Umstände des Einzelfalls.{th_link} <a href="index.html">Alle typischen Fälle</a>. Stand: {B.d_short(f.get('stand') or B.DATA['updated'])}.</p>
  {B.nl_inline(up, "Neue Urteile zur Kündigung nicht verpassen", "Jeden Dienstag die neuen Urteile, Gesetzesänderungen und Fristen für HR, kompakt im Postfach. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>"""
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": f["title"], "description": f["description"], "url": url, "inLanguage": i18n.HREFLANG.get(i18n.LANG, "de-CH"),
           "dateModified": f.get("stand") or B.DATA["updated"], "publisher": B.PUBLISHER_LD, "about": f["refs"]},
          B.breadcrumb([("Home", B.SITE_URL), ("Kündigung: typische Fälle", B.SITE_URL + DIR + "/"), (f["title"], url)]),
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in f["faq"]]}]
    B.write(f"{DIR}/{f['slug']}.html", B.layout(f["seo_title"], body, 1, desc=f["description"], active="kcheck", ld=ld, cat="arbeitsrecht"))


def hub(B, F, up="../"):
    e = B.e

    def cards(typ):
        return "".join(f'<a class="kf-card" href="{f["slug"]}.html"><b>{e(f["short"])}</b><span>{e(f["kurz"])}</span></a>' for f in F if f["typ"] == typ)
    url = f"{B.SITE_URL}{DIR}/"
    body = f"""<section class="cat-hero" style="{B.cat_style('arbeitsrecht')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B.ICONS['arbeitsrecht']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="{up}rechner/entschaedigung.html">Kündigungscheck</a></div><span class="hand">Aus der Praxis</span><h1>Kündigung: typische Fälle und ihr Risiko</h1><p class="lead">Diebstahl, Konkurrenz, Krankheit, Schwangerschaft oder Stellenabbau: Für die häufigsten Situationen zeigen wir, was gilt, wie Gerichte entschieden haben und wie hoch das Kostenrisiko für Arbeitgeber ist.</p></div>
</div></section>
<div class="narrow theme-body kf" style="{B.cat_style('arbeitsrecht')}">
  <div class="kf-cta"><div><b>Eigenen Fall prüfen</b><p>Der Kündigungscheck schätzt Kostenrisiko und Entschädigung für deinen konkreten Fall, gestützt auf veröffentlichte Urteile.</p></div><a class="btn red" href="{up}rechner/entschaedigung.html">Kündigungscheck starten</a></div>
  <h2>Fristlose Kündigung</h2><p>Eine fristlose Kündigung braucht einen wichtigen Grund und muss rasch erfolgen. Hält sie nicht, schuldest du den Lohn bis zum Ende der Kündigungsfrist und eine Entschädigung von bis zu sechs Monatslöhnen.</p>
  <div class="kf-cards">{cards('fristlos')}</div>
  <h2>Ordentliche Kündigung</h2><p>Eine ordentliche Kündigung braucht keinen besonderen Grund. Riskant wird sie bei Sperrfristen und wenn der wahre Grund verpönt ist; dann drohen Nichtigkeit oder eine Entschädigung.</p>
  <div class="kf-cards">{cards('ordentlich')}</div>
  <p class="theme-note">Grundlagen: <a href="{up}thema/kuendigung.html">Kündigung</a> · <a href="{up}thema/fristlose-kuendigung.html">Fristlose Kündigung</a> · <a href="{up}thema/missbraeuchliche-kuendigung.html">Missbräuchliche Kündigung</a> · <a href="{up}thema/sperrfristen.html">Sperrfristen</a> · <a href="{up}urteile/statistik.html">Urteilsstatistik</a>. Ohne Gewähr, keine Rechtsberatung.</p>
</div>"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Kündigung: typische Fälle und ihr Risiko", "url": url, "inLanguage": i18n.HREFLANG.get(i18n.LANG, "de-CH"),
           "hasPart": [{"@type": "WebPage", "name": f["title"], "url": f"{url}{f['slug']}.html"} for f in F]},
          B.breadcrumb([("Home", B.SITE_URL), ("Kündigung: typische Fälle", url)])]
    B.write(f"{DIR}/index.html", B.layout("Kündigung: Typische Fälle und das Risiko für Arbeitgeber", body, 1,
            desc="Fristlose und ordentliche Kündigung in typischen Fällen: Diebstahl, Konkurrenz, Belästigung, Krankheit, Schwangerschaft, Stellenabbau. Was gilt, was Gerichte entschieden haben, wie hoch das Risiko ist.",
            active="kcheck", ld=ld, cat="arbeitsrecht"))


def links_block(B, slugs, up, titel="Typische Fälle"):
    """Kleiner Block mit Links auf Szenario-Seiten (für Themenseiten und den Kündigungscheck)."""
    e = B.e
    F = {f["slug"]: f for f in daten()}
    xs = [F[s] for s in slugs if s in F]
    if not xs:
        return ""
    li = "".join(f'<a class="topic" href="{up}{DIR}/{f["slug"]}.html">{e(f["short"])}</a>' for f in xs)
    return f'<div class="kf-links"><b>{e(titel)}:</b> {li} <a class="topic" href="{up}{DIR}/index.html">Alle Fälle</a></div>'


THEMA_FAELLE = {
    "fristlose-kuendigung": ["fristlose-kuendigung-diebstahl", "fristlose-kuendigung-konkurrenz", "fristlose-kuendigung-fernbleiben", "fristlose-kuendigung-taetlichkeit", "fristlose-kuendigung-verdacht", "fristlose-kuendigung-krankheit-vorgetaeuscht", "fristlose-kuendigung-belaestigung"],
    "missbraeuchliche-kuendigung": ["rachekuendigung", "kuendigung-ungenuegende-leistung", "kuendigung-wirtschaftliche-gruende", "kuendigung-nach-krankheit", "kuendigung-schwangerschaft"],
    "kuendigung": ["kuendigung-ungenuegende-leistung", "kuendigung-wirtschaftliche-gruende", "kuendigung-nach-krankheit", "rachekuendigung", "fristlose-kuendigung-diebstahl"],
    "sperrfristen": ["kuendigung-nach-krankheit", "kuendigung-schwangerschaft", "fristlose-kuendigung-krankheit-vorgetaeuscht"],
    "mutterschaft-vaterschaft": ["kuendigung-schwangerschaft"],
    "konkurrenzverbot": ["fristlose-kuendigung-konkurrenz"],
    "arztzeugnis": ["fristlose-kuendigung-krankheit-vorgetaeuscht", "kuendigung-nach-krankheit"],
    "mobbing-sexuelle-belaestigung": ["fristlose-kuendigung-belaestigung", "rachekuendigung"],
    "massenentlassung": ["kuendigung-wirtschaftliche-gruende"],
    "kuendigung-aeltere-mitarbeitende": ["kuendigung-wirtschaftliche-gruende", "kuendigung-ungenuegende-leistung", "kuendigung-nach-krankheit"],
    "lohnfortzahlung-krankheit": ["kuendigung-nach-krankheit", "fristlose-kuendigung-krankheit-vorgetaeuscht"],
    "probezeit": ["kuendigung-schwangerschaft"],
    "kuendigungsgespraech": ["kuendigung-ungenuegende-leistung", "kuendigung-wirtschaftliche-gruende"],
}


def theme_block(B, slug, up):
    return links_block(B, THEMA_FAELLE.get(slug, []), up)


def build(B):
    F = daten()
    if not F:
        return
    for f in F:
        seite(B, f, F)
    hub(B, F)
