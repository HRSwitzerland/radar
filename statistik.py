"""Urteils-Statistik Arbeitsrecht (urteile/statistik.html) und Kündigungscheck (rechner/entschaedigung.html).

Daten: data/urteilsstatistik/urteile.json (Bundesgericht) und kantone.json (kantonale Rechtsmittelinstanzen),
erzeugt von scripts/urteilsstatistik_auswerten.py und scripts/urteilsstatistik_kantone_auswerten.py.
Wird von build.py importiert: statistik.build(B).
"""
import csv, io, json, os, re, statistics as st
_EN = os.environ.get("HR_LANG") == "en"  # englische Fassung: Dezimalpunkt
from collections import Counter, defaultdict

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik")

THEMEN_DE = {"fristlos": "Fristlose Kündigung", "missbraeuchlich": "Missbräuchliche Kündigung", "sperrfrist": "Kündigung zur Unzeit (Sperrfrist)",
             "ueberstunden": "Überstunden und Überzeit", "konkurrenzverbot": "Konkurrenzverbot", "zeugnis": "Arbeitszeugnis",
             "bonus": "Bonus, Gratifikation, Provision", "lohn": "Lohnforderungen", "lohnfortzahlung": "Lohnfortzahlung bei Krankheit",
             "ferien": "Ferien und Ferienlohn", "persoenlichkeit": "Persönlichkeitsschutz, Mobbing", "gleichstellung": "Gleichstellung, Diskriminierung",
             "massenentlassung": "Massenentlassung", "gav": "Gesamtarbeitsvertrag"}
ART_DE = {"336a": "Missbräuchliche Kündigung (Art. 336a OR)", "337c": "Ungerechtfertigte fristlose Kündigung (Art. 337c Abs. 3 OR)",
          "glg": "Diskriminierende Kündigung (Art. 5 GlG)"}
KANTON_NAME = {"ZH": "Zürich", "BE": "Bern", "LU": "Luzern", "UR": "Uri", "SZ": "Schwyz", "OW": "Obwalden", "NW": "Nidwalden", "GL": "Glarus",
               "ZG": "Zug", "FR": "Freiburg", "SO": "Solothurn", "BS": "Basel-Stadt", "BL": "Basel-Landschaft", "SH": "Schaffhausen",
               "AR": "Appenzell Ausserrhoden", "AI": "Appenzell Innerrhoden", "SG": "St. Gallen", "GR": "Graubünden", "AG": "Aargau",
               "TG": "Thurgau", "TI": "Tessin", "VD": "Waadt", "VS": "Wallis", "NE": "Neuenburg", "GE": "Genf", "JU": "Jura"}
FAKTOR_DE = {"rache": "Rachekündigung (nach Geltendmachung von Ansprüchen)", "krankheit": "Krankheit oder Arbeitsunfähigkeit im Spiel",
             "schwanger": "Schwangerschaft oder Mutterschaft", "gewerkschaft": "Gewerkschaft oder Personalvertretung",
             "eigenschaft": "Persönliche Eigenschaft oder Grundrecht (z.B. Herkunft, Religion, Alter, politische Tätigkeit)",
             "dienst": "Militär-, Zivil- oder Schutzdienst oder andere gesetzliche Pflicht",
             "vereitelung": "Kurz vor einem Anspruch (z.B. Bonus, Dienstjubiläum, Vorsorgeleistung)",
             "persoenlichkeit": "Persönlichkeitsverletzung, Mobbing, demütigende Art", "verdacht": "Unbewiesener Verdacht oder Vorwurf",
             "anhoerung": "Ohne Anhörung oder Verwarnung, brüsk", "mitverschulden": "Mitverschulden der gekündigten Person"}


def load():
    def j(n):
        p = os.path.join(DIR, n)
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"urteile": []}
    return j("urteile.json"), j("kantone.json")


def pct(a, b):
    return round(100 * a / b) if b else 0


HALBWERT = 10  # Jahre: ein zehn Jahre altes Urteil zählt halb so viel wie ein aktuelles
_STAND = [None]


def gw(datum):
    """Aktualitätsgewicht eines Urteils (Halbwertszeit HALBWERT Jahre ab Datenstand)."""
    from datetime import date
    ref = _STAND[0] or date.today()
    try:
        d = date.fromisoformat(str(datum)[:10])
    except ValueError:
        return 1.0
    return 0.5 ** (max(0, (ref - d).days) / 365.25 / HALBWERT)


def erfolg(L, key="ergebnis"):
    """(Anzahl, Anzahl erfolgreich, gewichtete Erfolgsquote in %)."""
    n = len(L)
    w = sum(1 for u in L if u[key] in ("gutgeheissen", "teilweise"))
    sw = sum(gw(u["date"]) for u in L)
    sp = sum(gw(u["date"]) for u in L if u[key] in ("gutgeheissen", "teilweise"))
    return n, w, (100 * sp / sw if sw else 0)


def _vw(v):
    return [(x, 1.0) if not isinstance(x, tuple) else x for x in v]


def q(v, p):
    """Gewichtetes Quantil; v: Zahlen oder (Wert, Gewicht)."""
    if not v:
        return None
    s = sorted(_vw(v))
    tot = sum(w for _, w in s)
    acc = 0
    for x, w in s:
        acc += w
        if acc >= tot * p - 1e-9:
            return x
    return s[-1][0]


def median(v):
    return q(v, 0.5)


def vals(v):
    return [x[0] if isinstance(x, tuple) else x for x in v]


def fmt(x, d=1):
    if x is None:
        return "–"
    s = f"{x:.{d}f}".rstrip("0").rstrip(".") if d else f"{round(x)}"
    return s if _EN else s.replace(".", ",")


def chf(x):
    return f"{int(round(x)):,}".replace(",", "’")


# ---------- Diagramm-Bausteine (HTML/CSS, direkt beschriftet, mit Tabelle als Alternative) ----------
def bars(rows, unit=" %", maxv=None, cls="", note=""):
    """rows: (label, value, detail) – einfache waagrechte Balken in einer Farbe."""
    maxv = maxv or max([r[1] for r in rows] + [1])
    h = "".join(f'<div class="us-row" title="{lab}: {fmt(v)}{unit}{(" · " + det) if det else ""}"><span class="us-lab">{lab}</span>'
                f'<span class="us-track"><span class="us-bar" style="width:{max(0.6, 100 * v / maxv):.1f}%"></span></span>'
                f'<span class="us-val">{fmt(v)}{unit}{f"<small>{det}</small>" if det else ""}</span></div>' for lab, v, det in rows)
    return f'<div class="us-bars {cls}">{h}</div>' + (f'<p class="us-note">{note}</p>' if note else "")


def pair_bars(rows, maxv=100):
    """rows: (label, an_value, an_n, ag_value, ag_n) – Arbeitnehmende vs. Arbeitgebende."""
    h = ""
    for lab, a, an, g, gn in rows:
        def one(cls, v, n, who):
            if v is None:
                return f'<span class="us-pr {cls}"><span class="us-who">{who}</span><span class="us-track"></span><span class="us-val">–</span></span>'
            return (f'<span class="us-pr {cls}"><span class="us-who">{who}</span>'
                    f'<span class="us-track"><span class="us-bar" style="width:{max(0.8, 100 * v / maxv):.1f}%"></span></span>'
                    f'<span class="us-val">{fmt(v, 0)} %<small> · n = {n}</small></span></span>')
        h += f'<div class="us-pair"><span class="us-plab">{lab}</span>{one("an", a, an, "Arbeitnehmende")}{one("ag", g, gn, "Arbeitgebende")}</div>'
    return f'<div class="us-pairs">{h}</div>'


def histo(values, bins, labels):
    cnt = [0] * len(labels)
    for v in values:
        for i, (lo, hi) in enumerate(bins):
            if lo < v <= hi or (i == 0 and v == lo):
                cnt[i] += 1
                break
    mx = max(cnt + [1])
    cols = "".join(f'<div class="us-col" title="{lab} Monatslöhne: {c} Urteile"><span class="us-cval">{c}</span>'
                   f'<span class="us-cbar" style="height:{max(2, 100 * c / mx):.0f}%"></span><span class="us-clab">{lab}</span></div>'
                   for lab, c in zip(labels, cnt))
    return f'<div class="us-histo">{cols}</div>', cnt


def table(head, rows, cls="us-table"):
    th = "".join(f"<th scope=\"col\">{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join((f'<th scope="row">{c}</th>' if i == 0 else f"<td>{c}</td>") for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<div class="us-tablewrap"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def kosten_table(head, rows):
    """Tabelle, die auf schmalen Bildschirmen zu Karten wird (Spaltentitel als data-label)."""
    th = "".join(f'<th scope="col">{h}</th>' for h in head)
    tr = "".join("<tr>" + f'<th scope="row">{r[0]}</th>' + "".join(f'<td data-label="{head[k + 1]}">{c}</td>' for k, c in enumerate(r[1:])) + "</tr>" for r in rows)
    return f'<div class="us-tablewrap"><table class="us-table es-cost"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def details_table(summary, head, rows):
    return f'<details class="us-details"><summary>{summary}</summary>{table(head, rows)}</details>'


# ---------- Auswertung ----------
def auswerten():
    bj, kj = load()
    B = [u for u in bj["urteile"] if u["ergebnis"] != "unklar"]
    K = kj["urteile"]
    sub = [u for u in B if not u.get("verfahren") and u["ergebnis"] in ("abgewiesen", "gutgeheissen", "teilweise", "nicht_eingetreten")]
    from datetime import date
    try:
        _STAND[0] = date.fromisoformat(bj.get("stand"))
    except (TypeError, ValueError):
        _STAND[0] = date.today()
    R = {"stand": bj.get("stand"), "n_bger": len(B), "n_kant": len(K), "n_sub": len(sub)}
    R["jahre"] = (min(u["date"][:4] for u in B), max(u["date"][:4] for u in B)) if B else ("", "")
    R["erfolg"] = erfolg(sub)
    R["rolle"] = {k: erfolg([u for u in sub if u.get("beschwerde_von") == k]) for k in ("AN", "AG")}
    oc = Counter(u["ergebnis"] for u in B)
    R["ausgang"] = oc
    th = defaultdict(list)
    for u in sub:
        for t in u["themen"]:
            th[t].append(u)
    R["themen"] = []
    for t, L in sorted(th.items(), key=lambda x: -len(x[1])):
        an = [u for u in L if u.get("beschwerde_von") == "AN"]
        ag = [u for u in L if u.get("beschwerde_von") == "AG"]
        R["themen"].append((t, erfolg(L), erfolg(an), erfolg(ag)))
    yr = defaultdict(list)
    for u in B:
        yr[u["date"][:4]].append(u)
    R["jahr"] = [(y, len(L), erfolg([u for u in L if u in sub])) for y, L in sorted(yr.items())]
    dauer = [(u["dauer_monate"], gw(u["date"])) for u in B if u.get("dauer_monate")]
    kosten = [(u["kosten"], gw(u["date"])) for u in B if u.get("kosten")]
    R["dauer"] = dauer
    R["kosten"] = kosten
    R["kosten_sub"] = [(u["kosten"], gw(u["date"])) for u in sub if u.get("kosten")]
    kt = defaultdict(list)
    for u in sub:
        if u.get("kanton"):
            kt[u["kanton"]].append(u)
    R["bger_kanton"] = sorted(((k, erfolg(L)) for k, L in kt.items()), key=lambda x: -x[1][0])
    # Entschädigungen: von Hand am Urteilstext geprüfte Korrekturen zuerst anwenden
    # (data/urteilsstatistik/entsch_pruefung.json: null = keine rechtskräftige Entschädigung, sonst mt/art korrigiert)
    _d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik")
    try:
        EP = json.load(open(os.path.join(_d, "entsch_pruefung.json"), encoding="utf-8"))["urteile"]
    except Exception:
        EP = {}
    # fristlose Kündigung, die nach dem von Hand geprüften Ausgang gerechtfertigt war (Betrag stammt aus der Vorinstanz): keine Entschädigung
    try:
        FT = json.load(open(os.path.join(_d, "fristlos_tags.json"), encoding="utf-8"))["urteile"]
        gehalten = {x["ref"] for x in FT if x["gehalten"] and x["gruppe"] not in ("x", "unk")}
    except Exception:
        gehalten = set()
    for u in list(B) + list(K):
        e = u.get("entsch")
        if not e:
            continue
        if u["ref"] in EP:
            k = EP[u["ref"]]
            if k is None:
                u["entsch"] = None
                continue
            e = dict(e)
            for f in ("mt", "art"):
                if f in k:
                    e[f] = k[f]
            u["entsch"] = e
        if e.get("art") == "337c" and u["ref"] in gehalten:
            u["entsch"] = None
    # BGer (bestätigt/festgesetzt) + kantonal rechtskräftig bzw. vom BGer bestätigt
    E = []
    for u in B:
        e = u.get("entsch")
        if e and e.get("mt") is not None and u["ergebnis"] in ("abgewiesen", "nicht_eingetreten", "kreuz", "teilweise", "gutgeheissen"):
            E.append({"q": "BGer", "ref": u["ref"], "date": u["date"], "art": e["art"], "mt": e["mt"], "kt": u.get("kanton"),
                      "m": u.get("merkmale") or {}, "lang": u["lang"]})
    bger_refs = {x["ref"] for x in E}
    for u in K:
        e = u.get("entsch")
        if not e or e.get("mt") is None:
            continue
        if u.get("bger") and u["bger"] in bger_refs:
            continue  # derselbe Fall ist schon über das Bundesgericht drin
        E.append({"q": u["gericht"], "ref": u["ref"], "id": u["id"], "url": u.get("url"), "date": u["date"], "art": e["art"], "mt": e["mt"], "kt": u["kanton"],
                  "m": u.get("merkmale") or {}, "lang": u["lang"], "bger": u.get("bger_status")})
    R["entsch"] = E
    # kantonale Rechtsmittel
    kg = defaultdict(list)
    for u in K:
        kg[u["gericht"]].append(u)
    R["kant_gericht"] = sorted(kg.items(), key=lambda x: -len(x[1]))
    R["kant_erfolg"] = erfolg([u for u in K if u["ergebnis"] in ("abgewiesen", "gutgeheissen", "teilweise")])
    R["kant_rolle"] = {k: erfolg([u for u in K if u.get("berufung_von") == k and u["ergebnis"] in ("abgewiesen", "gutgeheissen", "teilweise")]) for k in ("AN", "AG")}
    R["kant_bestaetigt"] = sum(1 for u in K if u.get("bger_status") == "bestaetigt")
    R["kant_ausgeschlossen"] = kj.get("ausgeschlossen", {})
    R["kant_themen"] = Counter(t for u in K for t in u["themen"])
    R["kant_j0"] = min((u["date"][:4] for u in K), default="")
    return R, B, K


def bger_link(ref):
    import urteile
    return urteile.bger_url(ref)


def kant_link(u):
    return u.get("url") or "https://entscheidsuche.ch/"


# ---------- Seite: Urteils-Statistik ----------
def build_page(B_, R, BG, K):
    e, up = B_.e, "../"
    n_s, w_s, p_s = R["erfolg"]
    an, ag = R["rolle"]["AN"], R["rolle"]["AG"]
    E = R["entsch"]
    e336 = [(x["mt"], gw(x["date"])) for x in E if x["art"] == "336a" and x["mt"] > 0]
    e337 = [(x["mt"], gw(x["date"])) for x in E if x["art"] == "337c" and x["mt"] > 0]
    eglg = [(x["mt"], gw(x["date"])) for x in E if x["art"] == "glg" and x["mt"] > 0]
    dauer, kosten = R["dauer"], R["kosten_sub"]
    j0, j1 = R["jahre"]
    ntot = f"{R['n_bger'] + R['n_kant']:,}".replace(",", "’")
    kpis = f"""<div class="us-kpis">
  <div class="us-kpi"><b>{ntot}</b><span>Urteile ausgewertet</span><small>{chf(R['n_bger'])} vom Bundesgericht, {chf(R['n_kant'])} von kantonalen Gerichten</small></div>
  <div class="us-kpi"><b>{fmt(p_s, 0)} %</b><span>der Beschwerden ans Bundesgericht erfolgreich</span><small>ganz oder teilweise, bei {chf(n_s)} Entscheiden in der Sache</small></div>
  <div class="us-kpi"><b>{fmt(median(e336))}</b><span>Monatslöhne bei missbräuchlicher Kündigung</span><small>Median der Entschädigung aus {len(e336)} Urteilen</small></div>
  <div class="us-kpi"><b>{fmt(median(e337))}</b><span>Monatslöhne bei ungerechtfertigter fristloser Kündigung</span><small>Median der Entschädigung aus {len(e337)} Urteilen</small></div>
  <div class="us-kpi"><b>{fmt(median(dauer), 0)}</b><span>Monate dauert das Verfahren vor Bundesgericht</span><small>Median; die Hälfte der Fälle zwischen {fmt(q(dauer, .25), 0)} und {fmt(q(dauer, .75), 0)} Monaten</small></div>
  <div class="us-kpi"><b>{chf(median(kosten))}</b><span>Franken Gerichtskosten am Bundesgericht</span><small>Median bei Entscheiden in der Sache, ohne Anwaltskosten</small></div>
</div>"""
    # Ausgang
    oc = R["ausgang"]
    tot = sum(oc.values())
    AUS = [("abgewiesen", "Abgewiesen"), ("nicht_eingetreten", "Nicht eingetreten"), ("gutgeheissen", "Gutgeheissen"), ("teilweise", "Teilweise gutgeheissen"),
           ("abgeschrieben", "Abgeschrieben (Rückzug, Vergleich)"), ("kreuz", "Beide Parteien mit Beschwerde")]
    aus_rows = [(lab, 100 * oc.get(k, 0) / tot, f"{oc.get(k, 0)} Urteile") for k, lab in AUS if oc.get(k)]
    # Themen
    trows = [(THEMEN_DE[t], (a[2] if a[0] >= 5 else None), a[0], (g[2] if g[0] >= 5 else None), g[0]) for t, all_, a, g in R["themen"] if all_[0] >= 10 and t in THEMEN_DE]
    tmax = max([x for r in trows for x in (r[1], r[3]) if x is not None] + [10])
    tmax = min(100, (int(tmax / 10) + 1) * 10)
    t_table = details_table("Tabelle: Erfolgsquote nach Thema", ["Thema", "Entscheide", "erfolgreich", "Beschwerde Arbeitnehmende", "Beschwerde Arbeitgebende"],
                            [(THEMEN_DE[t], al[0], f"{fmt(al[2], 0)} %", f"{fmt(a[2], 0)} % (n = {a[0]})" if a[0] else "–", f"{fmt(g[2], 0)} % (n = {g[0]})" if g[0] else "–")
                             for t, al, a, g in R["themen"] if t in THEMEN_DE])
    # Entschädigungen
    BINS = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6)]
    LABS = ["bis 1", "1–2", "2–3", "3–4", "4–5", "5–6"]
    h336, c336 = histo(vals(e336), BINS, LABS)
    h337, c337 = histo(vals(e337), BINS, LABS)
    null337 = sum(1 for x in E if x["art"] == "337c" and x["mt"] == 0)
    def ent_box(title, wl, h):
        vals, vals_ = wl, globals()["vals"](wl)
        return f"""<div class="us-ent"><h3>{title}</h3>{h}
<p class="us-ent-sum"><b>Median {fmt(median(vals))} Monatslöhne</b> · die mittlere Hälfte der Urteile liegt zwischen {fmt(q(vals, .25))} und {fmt(q(vals, .75))} Monatslöhnen · {len(vals)} Urteile · {sum(1 for v in vals_ if v >= 6)}× das Maximum von 6 Monatslöhnen</p></div>"""
    ent_html = ent_box("Missbräuchliche Kündigung (Art. 336a OR)", e336, h336) + ent_box("Ungerechtfertigte fristlose Kündigung (Art. 337c Abs. 3 OR)", e337, h337)
    ent_tab = details_table("Tabelle: Verteilung der Entschädigungen", ["Monatslöhne", "Missbräuchliche Kündigung", "Fristlose Kündigung"],
                            [(l, a, b) for l, a, b in zip(LABS, c336, c337)])
    # Dienstjahre und Alter
    ko = koeffizienten(R)
    import math
    def bucket(key, lo, hi, art):
        v = [(x["mt"], gw(x["date"])) for x in E if x["art"] == art and x["mt"] > 0 and (x.get("m") or {}).get(key) is not None and lo <= x["m"][key] < hi]
        return f"{fmt(median(v))} ({len(v)})" if len(v) >= 4 else "–"
    dj_rows = [(lab, bucket("dienstjahre", lo, hi, "336a"), bucket("dienstjahre", lo, hi, "337c"))
               for lab, lo, hi in (("unter 2 Jahre", 0, 2), ("2 bis 4 Jahre", 2, 5), ("5 bis 9 Jahre", 5, 10), ("10 bis 19 Jahre", 10, 20), ("20 Jahre und mehr", 20, 99))]
    al_rows = [(lab, bucket("alter", lo, hi, "336a"), bucket("alter", lo, hi, "337c"))
               for lab, lo, hi in (("unter 35 Jahre", 0, 35), ("35 bis 49 Jahre", 35, 50), ("50 bis 57 Jahre", 50, 58), ("58 Jahre und älter", 58, 99))]
    plus20 = ko["dj"] * (math.log(21) - math.log(3))
    dj_bsp = (f"20 statt 2 Jahre im Betrieb war, erhielt bei sonst gleichen Umständen rund <span>{fmt(plus20)}</span> Monatslöhne mehr. "
              f"Das Alter wirkt zusätzlich, aber schwächer, weil ältere Personen meist auch mehr Dienstjahre haben: rund <span>{fmt(ko['al'], 2)}</span> Monatslöhne pro zehn Jahre über 45. "
              f"Diese Werte rechnet der Kündigungscheck in jede Schätzung ein.")
    # Kantone (BGer nach Vorinstanz)
    bk = [(f"{KANTON_NAME.get(k, k)}", fmt(v[2], 0) + " %", v[0]) for k, v in R["bger_kanton"] if v[0] >= 10]
    kant_rows = []
    for g, L in R["kant_gericht"]:
        if len(L) < 15:
            continue
        sub = [u for u in L if u["ergebnis"] in ("abgewiesen", "gutgeheissen", "teilweise")]
        n, w, p = erfolg(sub)
        ent = [(u["entsch"]["mt"], gw(u["date"])) for u in L if u.get("entsch") and u["entsch"]["mt"] and u["entsch"]["art"] in ("336a", "337c")]
        kant_rows.append((GERICHTE_DE.get(g, g), len(L), f"{fmt(p, 0)} %" if n >= 10 else "–", fmt(median(ent)) if len(ent) >= 5 else "–"))
    kn, kw, kp = R["kant_erfolg"]
    kan, kag = R["kant_rolle"]["AN"], R["kant_rolle"]["AG"]
    # Jahre
    jrows = [(y, n, f"{fmt(s[2], 0)} %" if s[0] else "–") for y, n, s in R["jahr"]]
    jbars = bars([(y, n, "") for y, n, s in R["jahr"]], unit="", cls="us-years")
    # Kosten
    kost_tab = [("Gerichtskosten am Bundesgericht", f"im Median CHF {chf(median(kosten))}, die mittlere Hälfte zwischen CHF {chf(q(kosten, .25))} und {chf(q(kosten, .75))} (Entscheide in der Sache)"),
                ("Streitwert bis CHF 30’000", "vor den kantonalen Gerichten keine Gerichtskosten (Art. 114 ZPO), am Bundesgericht eine reduzierte Gebühr (Art. 65 BGG)"),
                ("Wer verliert", "trägt die Gerichtskosten und zahlt der Gegenseite in der Regel eine Parteientschädigung; die eigenen Anwaltskosten kommen dazu")]
    csv_name = "urteilsstatistik-arbeitsrecht.csv"
    csv_url = re.sub(r"(?:fr|it|en)/$", "", B_.SITE_URL) + "urteile/" + csv_name  # die CSV liegt nur einmal im Stammverzeichnis
    upd = B_.d_short(R["stand"]) if R.get("stand") else ""
    faq = [("Wie gross sind die Chancen einer Beschwerde ans Bundesgericht im Arbeitsrecht?",
            f"Gering: Von {chf(n_s)} Beschwerden, über die das Bundesgericht seit {j0} in der Sache entschieden hat, waren nach Aktualität gewichtet {fmt(p_s, 0)} % ganz oder teilweise erfolgreich. Arbeitgebende hatten mit {fmt(ag[2], 0)} % etwas bessere Chancen als Arbeitnehmende mit {fmt(an[2], 0)} %. Das Bundesgericht prüft den Sachverhalt nur auf Willkür und greift beim Ermessen der kantonalen Gerichte (etwa bei der Höhe einer Entschädigung) nur zurückhaltend ein."),
           ("Wie hoch ist die Entschädigung bei missbräuchlicher Kündigung?",
            f"Das Gesetz erlaubt bis zu sechs Monatslöhne (Art. 336a OR). In den ausgewerteten Urteilen lag die Entschädigung im Median bei {fmt(median(e336))} Monatslöhnen, die mittlere Hälfte zwischen {fmt(q(e336, .25))} und {fmt(q(e336, .75))} Monatslöhnen. Massgebend sind vor allem die Schwere des Fehlverhaltens, die Dienstjahre, das Alter, die wirtschaftlichen Folgen für die gekündigte Person und ein allfälliges Mitverschulden."),
           ("Und bei einer ungerechtfertigten fristlosen Kündigung?",
            f"Zusätzlich zum Lohn bis zum Ende der ordentlichen Kündigungsfrist kann das Gericht eine Entschädigung von bis zu sechs Monatslöhnen zusprechen (Art. 337c Abs. 3 OR). Im Median waren es {fmt(median(e337))} Monatslöhne. Nur ausnahmsweise, etwa bei schwerem Mitverschulden, sprechen Gerichte gar nichts zu."),
           ("Wie lange dauert ein arbeitsrechtliches Verfahren?",
            f"Allein das Verfahren vor Bundesgericht dauert im Median {fmt(median(dauer), 0)} Monate ab dem kantonalen Urteil. Dazu kommen Schlichtung, erste Instanz und Berufung, sodass ein Fall durch alle Instanzen oft zwei bis vier Jahre beansprucht."),
           ("Was kostet ein Verfahren vor Bundesgericht?",
            f"Die Gerichtskosten betrugen im Median CHF {chf(median(kosten))}. Wer verliert, trägt sie und muss der Gegenpartei in der Regel eine Parteientschädigung zahlen. Dazu kommen die eigenen Anwaltskosten."),
           ("Woher stammen die Daten?",
            "Aus den veröffentlichten Entscheiden des Bundesgerichts und der kantonalen Gerichte, wie sie entscheidsuche.ch und opencaselaw.ch frei zugänglich sammeln. Die Auswertung erfolgt automatisch und wird monatlich aktualisiert; die Entschädigungen samt Dienstjahren und Alter wurden zusätzlich von Hand geprüft.")]
    # Erkenntnisse aus dem Kündigungscheck (von Hand geprüfte Ausgänge und Umstände); vorerst nur Deutsch
    X = neu_abschnitte(B_, R, K, up)
    faq = faq[:3] + X.get("faq", []) + faq[3:]
    faq_html = "".join(f'<details class="faq-item"><summary>{e(qq)}</summary><p>{e(a)}</p></details>' for qq, a in faq)
    if X.get("kpis"):
        kpis = kpis.replace("\n</div>", "\n" + X["kpis"] + "\n</div>", 1) if kpis.endswith("\n</div>") else kpis
    body = f"""<section class="cat-hero" style="{B_.cat_style('arbeitsrecht')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B_.ICONS['arbeitsrecht']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="index.html">Urteile</a> › Statistik</div><span class="hand">Datenanalyse</span>
  <h1>Urteils-Statistik Arbeitsrecht</h1>
  <p class="lead">Wer gewinnt vor Gericht, wie hoch sind Entschädigungen und wie lange dauert es? Ausgewertet aus allen veröffentlichten arbeitsrechtlichen Urteilen des Bundesgerichts seit {j0} und der kantonalen Rechtsmittelinstanzen.</p></div>
</div></section>
<div class="narrow page us-page">
{kpis}
<p class="us-note us-gew"><b>Gewichtung:</b> Quoten, Mediane und Spannen sind nach Aktualität gewichtet. Ein zehn Jahre altes Urteil zählt halb so viel wie ein aktuelles, ein zwanzig Jahre altes einen Viertel. So prägen neuere Urteile das Bild stärker, ältere fallen aber nicht weg. Anzahlen sind ungewichtet.</p>
<p class="us-cta"><a class="btn" href="{up}rechner/entschaedigung.html">Zum Kündigungscheck →</a></p>

<h2 id="ausgang">Wie Beschwerden am Bundesgericht ausgehen</h2>
<p>Das Bundesgericht ist die letzte Instanz. Es prüft nur Rechtsfragen und greift in die Beweiswürdigung und das Ermessen der Kantone nur ein, wenn diese offensichtlich falsch sind. Entsprechend selten hat eine Beschwerde Erfolg. {fmt(100 * oc.get("nicht_eingetreten", 0) / tot, 0)} % scheitern schon an formellen Hürden, etwa am Mindeststreitwert von CHF 15’000 oder an einer ungenügenden Begründung.</p>
{bars(aus_rows, note=f"Anteil an {chf(tot)} arbeitsrechtlichen Urteilen des Bundesgerichts {j0} bis {j1}.")}

<h2 id="wer">Arbeitnehmende oder Arbeitgebende: Wer hat die besseren Chancen?</h2>
<p>Insgesamt hatten Beschwerden von <b>Arbeitgebenden</b> in {fmt(ag[2], 0)} % der Fälle Erfolg (n = {ag[0]}), solche von <b>Arbeitnehmenden</b> in {fmt(an[2], 0)} % (n = {an[0]}). Die Unterschiede nach Thema:</p>
<div class="us-legend"><span class="us-li"><span class="us-key an"></span>Beschwerde von Arbeitnehmenden</span><span class="us-li"><span class="us-key ag"></span>Beschwerde von Arbeitgebenden</span></div>
{pair_bars(trows, tmax)}
<p class="us-note">Anteil ganz oder teilweise gutgeheissener Beschwerden, nur Entscheide in der Sache. Themen mit mindestens 10 Entscheiden; ein Urteil kann mehrere Themen betreffen. Bei weniger als 5 Beschwerden einer Seite wird kein Wert gezeigt.</p>
{t_table}

{X.get("fristlos", "")}
{X.get("missbrauch", "")}
<h2 id="entschaedigung">Wie hoch Entschädigungen ausfallen</h2>
<p>Bei einer missbräuchlichen Kündigung und bei einer ungerechtfertigten fristlosen Kündigung kann das Gericht eine Entschädigung von bis zu <b>sechs Monatslöhnen</b> zusprechen. Sie ist Strafe und Genugtuung zugleich. Ausgewertet sind {len(e336) + len(e337) + len(eglg)} Urteile mit bezifferter Entschädigung: vom Bundesgericht bestätigte oder festgesetzte Beträge und rechtskräftige kantonale Urteile.</p>
<div class="us-ents">{ent_html}</div>
<p class="us-note">Anzahl Urteile nach zugesprochener Entschädigung in Monatslöhnen; «1–2» heisst mehr als 1 bis und mit 2 Monatslöhne.</p>
{ent_tab}
<p>Was die Höhe bestimmt, hat das Bundesgericht immer wieder festgehalten: die Schwere des Fehlverhaltens der kündigenden Partei, die Art, wie gekündigt wurde, die Dauer des Arbeitsverhältnisses, das Alter und die Chancen auf dem Arbeitsmarkt, die wirtschaftlichen Folgen und ein allfälliges Mitverschulden. Genau diese Merkmale kannst du im <a href="{up}rechner/entschaedigung.html">Kündigungscheck</a> eingeben.</p>
{X.get("umstaende", "")}

<h2 id="dienstjahre">Was Dienstjahre und Alter ausmachen</h2>
<p>Je länger jemand im Betrieb war und je älter die Person ist, desto höher fällt die Entschädigung aus. Das Bundesgericht nennt beides ausdrücklich als Kriterien, und die Urteile zeigen es deutlich: Wer {dj_bsp}</p>
{table(["Dienstjahre", "Missbräuchliche Kündigung", "Fristlose Kündigung"], dj_rows)}
{table(["Alter bei der Kündigung", "Missbräuchliche Kündigung", "Fristlose Kündigung"], al_rows)}
<p class="us-note">Median der Entschädigung in Monatslöhnen (nach Aktualität gewichtet), in Klammern die Anzahl Urteile; «–» bei weniger als 4 Urteilen. Dienstjahre und Alter sind nicht in allen Urteilen erwähnt.</p>

{X.get("genugtuung", "")}
<h2 id="kantone">Kantonale Gerichte</h2>
<p>Die meisten Arbeitsstreitigkeiten enden vor den kantonalen Gerichten. Ausgewertet sind {chf(R['n_kant'])} veröffentlichte Urteile der kantonalen Rechtsmittelinstanzen seit {R['kant_j0']} (Berufung und Beschwerde) zum privaten Arbeitsrecht. <b>Urteile, die das Bundesgericht später aufgehoben, geändert oder zurückgewiesen hat, sind nicht enthalten</b>; {R['kant_bestaetigt']} vom Bundesgericht bestätigte Urteile sind markiert. Ein Rechtsmittel hatte in {fmt(kp, 0)} % der Fälle ganz oder teilweise Erfolg{f" (Arbeitnehmende {fmt(kan[2], 0)} %, Arbeitgebende {fmt(kag[2], 0)} %)" if kan[0] >= 20 and kag[0] >= 20 else ""}.</p>
{table(["Gericht", "Urteile", "Rechtsmittel erfolgreich", "Entschädigung"], kant_rows)}
<p class="us-note">Rechtsmittel erfolgreich: ganz oder teilweise gutgeheissene Berufungen und Beschwerden (ab 10 Entscheiden). Entschädigung: Median in Monatslöhnen bei missbräuchlicher oder fristloser Kündigung (ab 5 Urteilen).</p>
<p class="us-note">Die Kantone veröffentlichen sehr unterschiedlich viele Entscheide: Genf und Waadt fast alle, andere nur ausgewählte. Die Zahlen zeigen deshalb nicht, wie oft in einem Kanton gestritten wird, und sind für kleine Kantone wenig aussagekräftig.</p>
<h3>Bundesgericht: Erfolgsquote nach Herkunftskanton</h3>
{table(["Kanton der Vorinstanz", "Beschwerde erfolgreich", "Entscheide"], bk)}

<h2 id="dauer">Dauer und Kosten</h2>
<p>Vom kantonalen Urteil bis zum Entscheid des Bundesgerichts vergehen im Median <b>{fmt(median(dauer), 0)} Monate</b>; ein Viertel der Fälle ist nach {fmt(q(dauer, .25), 0)} Monaten erledigt, ein Viertel braucht länger als {fmt(q(dauer, .75), 0)} Monate. Nichteintretensentscheide kommen oft innert weniger Wochen.</p>
<ul class="us-facts">{"".join(f"<li><b>{a}:</b> {b}</li>" for a, b in kost_tab)}</ul>
<h3>Arbeitsrechtliche Urteile des Bundesgerichts pro Jahr</h3>
{jbars}
{details_table("Tabelle: Urteile und Erfolgsquote pro Jahr", ["Jahr", "Urteile", "Beschwerde erfolgreich"], jrows)}

<h2 id="methodik">So ist die Statistik entstanden</h2>
<div class="us-method">
<p><b>Datengrundlage:</b> alle auf entscheidsuche.ch veröffentlichten Urteile der I. zivilrechtlichen Abteilung des Bundesgerichts zum Arbeitsvertrag seit {j0} sowie die veröffentlichten arbeitsrechtlichen Urteile der kantonalen Zivil-Rechtsmittelinstanzen, ergänzt um Urteile aus dem offenen Datensatz von opencaselaw.ch, die auf entscheidsuche.ch fehlen. Öffentliches Personalrecht (Staatsangestellte) und Sozialversicherungen sind nicht enthalten.</p>
<p><b>Verfahrensrecht im Wandel:</b> Bis Ende 2006 galt das alte Bundesrechtspflegegesetz mit Berufung und staatsrechtlicher Beschwerde (Dossiers 4C und 4P), seit 2007 das Bundesgerichtsgesetz mit Beschwerde in Zivilsachen und subsidiärer Verfassungsbeschwerde (4A und 4D). Seit 2011 gilt zudem die eidgenössische Zivilprozessordnung statt der kantonalen Prozessordnungen. Die Regeln zur Entschädigung (Art. 336a und 337c OR) sind im ganzen Zeitraum gleich geblieben.</p>
<p><b>Auswertung:</b> Ausgang, Thema, Rolle der Parteien, Dauer, Kosten und Entschädigung werden automatisch aus dem Urteilstext gelesen. Eine Stichprobe wurde von Hand geprüft; die Entschädigungen wurden in allen Urteilen (Bund und Kantone) einzeln kontrolliert, ebenso Dienstjahre und Alter. Unklare Beträge (etwa blosse Forderungen oder Gesetzeszitate) wurden weggelassen. Einzelne Fehlzuordnungen sind trotzdem möglich.</p>
<p><b>Gewichtung nach Aktualität:</b> Jedes Urteil erhält ein Gewicht, das sich alle zehn Jahre halbiert (Halbwertszeit 10 Jahre ab Datenstand). Erfolgsquoten, Mediane und Spannen sind gewichtet; Anzahlen und Verteilungsgrafiken zeigen die tatsächliche Zahl der Urteile. Rechtsprechung, Lohnniveau und Verfahrensrecht entwickeln sich weiter, und aktuelle Urteile sagen mehr über heutige Fälle.</p>
<p><b>Dienstjahre und Alter:</b> Aus den Urteilen mit bekannten Dienstjahren beziehungsweise bekanntem Alter wird per gewichteter Regression geschätzt, wie stark beides die Entschädigung erhöht (Dienstjahre logarithmisch, Alter ab 45 Jahren). Weil Alter und Dienstjahre eng zusammenhängen, wird der Alterseffekt nur zur Hälfte angerechnet.</p>
{X.get("methodik", "")}
<p><b>Abgleich:</b> Kantonale Urteile werden über Kanton, Datum und Inhalt mit den Bundesgerichtsurteilen verknüpft. Hat das Bundesgericht eine Beschwerde gutgeheissen oder die Sache zurückgewiesen, fällt das kantonale Urteil aus der Statistik.</p>
<p><b>Grenzen:</b> Ans Bundesgericht gelangen nur strittige Fälle mit genügendem Streitwert; die meisten Streitigkeiten enden mit einem Vergleich und erscheinen in keiner Statistik. Die Erfolgsquote am Bundesgericht sagt deshalb nichts über die Chancen vor der ersten Instanz. Die Statistik ersetzt keine Beratung im Einzelfall.</p>
<p><b>Download:</b> <a href="{csv_url}" download>alle ausgewerteten Urteile als CSV</a> (Aktenzeichen, Datum, Gericht, Ausgang, Thema, Entschädigung). Stand: {upd}. Die Daten werden monatlich aktualisiert.</p>
</div>

<h2>Häufige Fragen</h2>
<div class="faq">{faq_html}</div>
{X.get("faelle", "")}
<p class="theme-note">Statistische Auswertung, keine Rechtsberatung. Massgebend sind die einzelnen Urteile. Mehr: <a href="index.html">Wichtige Urteile zum Arbeitsrecht</a> · <a href="{up}thema/kuendigung.html">Kündigung</a> · <a href="{up}rechner/kuendigung.html">Kündigungsfrist-Rechner</a></p>
{B_.nl_inline(up, "Neue Urteile jeden Dienstag", "Die neuen Urteile und Gesetzesänderungen für HR, kurz eingeordnet. Kostenlos und jederzeit abbestellbar.", narrow=True)}
</div>"""
    ld = [{"@context": "https://schema.org", "@type": "Dataset", "name": "Urteils-Statistik Arbeitsrecht Schweiz",
           "description": f"Statistische Auswertung von {R['n_bger']} arbeitsrechtlichen Urteilen des Bundesgerichts ({j0}–{j1}) und {R['n_kant']} Urteilen kantonaler Rechtsmittelinstanzen: Erfolgsquoten, Entschädigungen nach Art. 336a und 337c OR, Verfahrensdauer und Kosten.",
           "url": B_.SITE_URL + "urteile/statistik.html", "inLanguage": "de-CH", "dateModified": R.get("stand"), "creator": B_.PUBLISHER_LD,
           "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
           "temporalCoverage": f"{j0}/{j1}", "spatialCoverage": "Schweiz",
           "keywords": ["Arbeitsrecht", "Bundesgericht", "missbräuchliche Kündigung", "fristlose Kündigung", "Entschädigung", "Statistik"],
           "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": csv_url}]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": a}} for qq, a in faq]},
          B_.breadcrumb([("Home", B_.SITE_URL), ("Urteile", B_.SITE_URL + "urteile/"), ("Statistik", B_.SITE_URL + "urteile/statistik.html")])]
    B_.write("urteile/statistik.html", B_.layout("Urteils-Statistik Arbeitsrecht: Wer gewinnt vor Gericht?", body, 1, active="urteile", ld=ld, cat="arbeitsrecht",
             desc=f"Statistik zu {R['n_bger'] + R['n_kant']} Urteilen im Arbeitsrecht: Erfolgsquoten am Bundesgericht, Entschädigung bei missbräuchlicher und fristloser Kündigung in Monatslöhnen, Dauer und Kosten."))
    # CSV (nur Deutsch, einmal)
    if not B_.TR:
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["gericht", "aktenzeichen", "datum", "sprache", "kanton", "ausgang", "rechtsmittel_von", "themen", "entschaedigung_art", "entschaedigung_monatsloehne", "bger_abgleich"])
        for u in BG:
            en = u.get("entsch") or {}
            w.writerow(["Bundesgericht", u["ref"], u["date"], u["lang"], u.get("kanton") or "", u["ergebnis"], u.get("beschwerde_von") or "", "|".join(u["themen"]), en.get("art") or "", en.get("mt") if en else "", ""])
        for u in K:
            en = u.get("entsch") or {}
            w.writerow([GERICHTE_DE.get(u["gericht"], u["gericht"]), u["ref"], u["date"], u["lang"], u["kanton"], u["ergebnis"], u.get("berufung_von") or "", "|".join(u["themen"]), en.get("art") or "", en.get("mt") if en else "", u.get("bger_status") or ""])
        os.makedirs(os.path.join(B_.ROOT, "urteile"), exist_ok=True)
        open(os.path.join(B_.ROOT, "urteile", csv_name), "w", encoding="utf-8").write(buf.getvalue())


def neu_abschnitte(B_, R, K, up):
    """Abschnitte der Urteils-Statistik aus den Erkenntnissen des Kündigungschecks: Ausgang der fristlosen Kündigung nach Grund
    und Umständen (von Hand geprüft), Erfolgsquote bei missbräuchlicher Kündigung, Entschädigung nach Umstand, Genugtuung, Treffsicherheit.
    Texte je Sprache in statistik_tx.py."""
    import i18n
    from statistik_tx import NX
    T = NX.get(i18n.LANG, NX["de"])
    en = i18n.LANG == "en"
    e = B_.e
    X = {}
    fq = fristlos_quoten()
    aus = ausgang_stats()
    data = rechner_daten(R, K)
    gwr = {x["ref"]: gw(x["date"]) for x in R["entsch"]}
    import faelle
    fs = {f.get("gruppe"): f for f in faelle.daten() if f.get("typ") == "fristlos"}
    proz = lambda p: f"{p}%" if en else f"{p} %"
    pc = lambda d: proz(d["p"]) if d and d.get("p") is not None else "–"
    kpi = lambda wert, txt, klein: f'  <div class="us-kpi"><b>{wert}</b><span>{txt}</span><small>{klein}</small></div>'
    kpis = []
    if fq and fq.get("n"):
        G = fq["gruppen"]
        rows = sorted(((T["fk"][g], G[g]["p"], T["urteile"].format(n=G[g]["n"])) for g in FK_GRUPPEN if G[g]["n"] >= 8), key=lambda r: -r[1])
        keys = ("bewiesen", "verdacht", "kader", "kader0", "verwarnt", "verwarnt0", "zuwarten", "alle")
        um = [(lab, pc(fq[k]), fq[k]["n"]) for lab, k in zip(T["um"], keys)]
        links = " · ".join(f'<a href="{up}kuendigung/{fs[g]["slug"]}.html">{e(fs[g]["short"])}</a>' for g in ("dieb", "konk", "sex", "gew", "abw", "krank", "verdacht") if g in fs)
        lis = "".join(f"<li>{x}</li>" for x in (
            T["li_b"].format(b=pc(fq["bewiesen"]), v=pc(fq["verdacht"])),
            T["li_k"].format(k=pc(fq["kader"]), k0=pc(fq["kader0"])),
            T["li_v"].format(v=pc(fq["verwarnt"]), v0=pc(fq["verwarnt0"]), a=pc(fq["abw_verwarnt"]), a0=pc(fq["abw_verwarnt0"])),
            T["li_z"].format(z=pc(fq["zuwarten"]))))
        X["fristlos"] = f"""<h2 id="fristlos">{T["fl_h"]}</h2>
<p>{T["fl_p"].format(n=fq["n"], p=fq["alle"]["p"])}</p>
{bars(rows, unit="%" if en else " %", maxv=100, note=T["fl_note"])}
<h3>{T["ch_h"]}</h3>
<p>{T["ch_p"].format(a=f'<a href="{up}rechner/entschaedigung.html">{T["kcheck"]}</a>')}</p>
{table(T["th_um"], um)}
<ul class="us-facts">{lis}</ul>
<p class="us-note">{T["fl_grenz"]}</p>
{f'<p>{T["fl_faelle"]} {links}</p>' if links else ""}"""
        kpis.append(kpi(proz(fq["alle"]["p"]), T["kpi_fl"][0], T["kpi_fl"][1].format(n=fq["n"], v=pc(fq["verdacht"]))))
    if aus.get("336a"):
        a6 = aus["336a"]
        X["missbrauch"] = f"""<h2 id="missbrauch">{T["mb_h"]}</h2>
<p>{T["mb_p"].format(n=chf(a6["n"]), ja=100 - a6["nichts"], nein=a6["nichts"])}</p>
{bars([(T["mb_ja"], 100 - a6["nichts"], ""), (T["mb_nein"], a6["nichts"], "")], unit="%" if en else " %", maxv=100, note=T["mb_note"])}"""
        kpis.append(kpi(proz(a6["nichts"]), T["kpi_mb"][0], T["kpi_mb"][1].format(n=chf(a6["n"]))))
    # Entschädigung nach Umstand
    def zelle(art, f):
        r = [(x["m"], gwr.get(x["r"], 1)) for x in data if x["a"] == art and x["m"] > 0 and (f is None or f in x["f"])]
        return f"{fmt(median(r))} ({len(r)})" if len(r) >= 5 else "–"
    urows = [(T["fak"]["alle"], zelle("336a", None), zelle("337c", None))] + [(T["fak"][f], zelle("336a", f), zelle("337c", f)) for f in ("persoenlichkeit", "anhoerung", "schwanger", "verdacht", "krankheit", "rache", "gewerkschaft")]
    X["umstaende"] = f"""<h3>{T["us_h"]}</h3>
<p>{T["us_p"]}</p>
{table(T["th_us"], urows)}
<p class="us-note">{T["us_note"]}</p>"""
    gtd, gts = genugtuung()
    if gts.get("n"):
        grows = [(T["gt_kat"][k], gts["kat"][k][0], f"CHF {chf(gts['kat'][k][1])}" if gts["kat"][k][0] >= 4 else "–") for k in GT_KAT if gts["kat"][k][0]]
        X["genugtuung"] = f"""<h2 id="genugtuung">{T["gt_h"]}</h2>
<p>{T["gt_p"].format(n=gts["n"], n_pos=gts["n_pos"], med=chf(gts["med"]), lo=chf(gts["lo"]), hi=chf(gts["hi"]), max=chf(gts["max"]), n_null=gts["n_null"])}</p>
{table(T["th_gt"], grows)}
<p class="us-note">{T["gt_note"]}</p>"""
        kpis.append(kpi(chf(gts["med"]), T["kpi_gt"][0], T["kpi_gt"][1].format(n=gts["n_pos"], n0=gts["n_null"])))
    X["kpis"] = "\n".join(kpis)
    tref = treffsicherheit(data, koeffizienten(R), int((R.get("stand") or "2026")[:4]))
    meth = ""
    if fq and fq.get("n"):
        meth += f"<p>{T['me_fl'].format(n1=fq['n_gelesen'], n=fq['n'])}</p>"
    if tref.get("336a") and tref.get("337c"):
        t6, t7 = tref["336a"], tref["337c"]
        meth += f"<p>{T['me_tr'].format(n=t6['n'] + t7['n'], s6=t6['spanne'], s7=t7['spanne'], a6=fmt(t6['abw']), a7=fmt(t7['abw']))}</p>"
    X["methodik"] = meth
    if fq and fq.get("n") and aus.get("336a"):
        G = fq["gruppen"]
        X["faq"] = [(T["faq_fl"][0], T["faq_fl"][1].format(p=fq["alle"]["p"], konk=pc(G["konk"]), gew=pc(G["gew"]), leist=pc(G["leist"]), v=pc(fq["verdacht"]))),
                    (T["faq_mb"][0], T["faq_mb"][1].format(ja=100 - aus["336a"]["nichts"], nein=aus["336a"]["nichts"]))]
    X["faelle"] = (f'<p class="us-cta"><a class="btn ghost" href="{up}kuendigung/index.html">{T["faelle_btn"]}</a></p>' if fs else "")
    return X


GERICHTE_DE = {
    "GE_CJ": "Cour de justice Genf", "VD_TC": "Kantonsgericht Waadt", "ZH_OG": "Obergericht Zürich", "ZH_HG": "Handelsgericht Zürich",
    "BS_APG": "Appellationsgericht Basel-Stadt", "BE_OG": "Obergericht Bern", "TI_TRAC": "Appellationsgericht Tessin", "FR_TC": "Kantonsgericht Freiburg",
    "BL_KG": "Kantonsgericht Basel-Landschaft", "AG_OG": "Obergericht Aargau", "SO_OG": "Obergericht Solothurn", "GR_KG": "Kantonsgericht Graubünden",
    "NE_TC": "Kantonsgericht Neuenburg", "SZ_KG": "Kantonsgericht Schwyz", "ZG_OG": "Obergericht Zug", "AR_OG": "Obergericht Appenzell Ausserrhoden",
    "SG_KG": "Kantonsgericht St. Gallen", "LU_KG": "Kantonsgericht Luzern", "TG_OG": "Obergericht Thurgau", "SH_OG": "Obergericht Schaffhausen",
    "NW_OG": "Obergericht Nidwalden", "UR_OG": "Obergericht Uri", "GL_OG": "Obergericht Glarus", "JU_TC": "Kantonsgericht Jura",
    "VS_BZG": "Kantonsgericht Wallis", "VS_TC": "Kantonsgericht Wallis", "OW_OG": "Obergericht Obwalden", "AI_KG": "Kantonsgericht Appenzell Innerrhoden"}


# ---------- Kündigungscheck ----------
def _alter_g(a):
    return max(0, a - 45) / 10


def _wls(rows):
    """Gewichtete kleinste Quadrate ohne numpy: rows = (x-Liste, y, w). Gibt Koeffizienten und Standardfehler."""
    k = len(rows[0][0])
    A = [[0.0] * k for _ in range(k)]
    bvec = [0.0] * k
    for x, y, w in rows:
        for i in range(k):
            bvec[i] += w * x[i] * y
            for j in range(k):
                A[i][j] += w * x[i] * x[j]
    # Inverse per Gauss-Jordan
    M = [A[i][:] + [1.0 if i == j else 0.0 for j in range(k)] for i in range(k)]
    for c in range(k):
        piv = max(range(c, k), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        pv = M[c][c] or 1e-12
        M[c] = [v / pv for v in M[c]]
        for r in range(k):
            if r != c:
                f = M[r][c]
                M[r] = [M[r][j] - f * M[c][j] for j in range(2 * k)]
    inv = [row[k:] for row in M]
    beta = [sum(inv[i][j] * bvec[j] for j in range(k)) for i in range(k)]
    sw = sum(w for _, _, w in rows)
    rss = sum(w * (y - sum(beta[i] * x[i] for i in range(k))) ** 2 for x, y, w in rows)
    s2 = rss / max(1e-9, sw - k)
    se = [(s2 * inv[i][i]) ** 0.5 for i in range(k)]
    return beta, se


def koeffizienten(R):
    """Wie stark erhöhen Dienstjahre und Alter die Entschädigung? Aus den Urteilen geschätzt (336a und 337c gemeinsam)."""
    import math
    E = [x for x in R["entsch"] if x["art"] in ("336a", "337c") and x["mt"] > 0]
    rd = [([1.0, 1.0 if x["art"] == "336a" else 0.0, math.log1p(x["m"]["dienstjahre"])], x["mt"], gw(x["date"]))
          for x in E if (x.get("m") or {}).get("dienstjahre") is not None]
    ra = [([1.0, 1.0 if x["art"] == "336a" else 0.0, _alter_g(x["m"]["alter"])], x["mt"], gw(x["date"]))
          for x in E if (x.get("m") or {}).get("alter")]
    out = {"dj": 0.45, "al": 0.15, "n_dj": len(rd), "n_al": len(ra), "se_dj": None, "se_al": None}
    if len(rd) >= 30:
        b, se = _wls(rd)
        out["dj"], out["se_dj"] = max(0.0, min(0.8, b[2])), se[2]
    if len(ra) >= 30:
        b, se = _wls(ra)
        # Alter und Dienstjahre hängen eng zusammen: nur die Hälfte des Alterseffekts zusätzlich anrechnen
        out["al"], out["se_al"] = max(0.0, min(0.4, 0.5 * b[2])), se[2]
    return out


def rechner_daten(R, K):
    kid = {u["ref"]: u for u in K}
    out = []
    for x in R["entsch"]:
        m = x.get("m") or {}
        if x["art"] not in ("336a", "337c", "glg"):
            continue
        if x["q"] == "BGer":
            link, gname = bger_link(x["ref"]), "Bundesgericht"
        else:
            link, gname = kant_link(x), GERICHTE_DE.get(x["q"], x["q"])
        out.append({"a": x["art"], "m": x["mt"], "d": m.get("dienstjahre"), "al": m.get("alter"),
                    "f": [f for f in m.get("faktoren", []) if f in FAKTOR_DE and f != "mitverschulden"], "r": x["ref"], "g": gname, "y": x["date"][:4], "u": link,
                    "b": 1 if x.get("bger") == "bestaetigt" else 0, "z": 1 if x["q"] == "BGer" else 0})
    return out


GT_KAT = {"mobbing": "Mobbing oder sexuelle Belästigung", "ruf": "Rufschädigung oder ungerechtfertigter Verdacht",
          "diskrim": "Diskriminierung, z.B. wegen Schwangerschaft", "andere": "Verletzende Kündigung oder andere Verletzung der Fürsorgepflicht"}


def genugtuung():
    """Von Hand geprüfte Urteile zur Genugtuung (data/urteilsstatistik/genugtuung.json)."""
    try:
        G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik", "genugtuung.json"), encoding="utf-8"))["urteile"]
    except Exception:
        return [], {}
    out = []
    for x in G:
        if x["q"] == "BGer":
            link, gname = bger_link(x["ref"]), "Bundesgericht"
        else:
            link, gname = x.get("url") or "https://entscheidsuche.ch/", GERICHTE_DE.get(x["q"], x["q"])
        out.append({"b": x["betrag"], "k": x.get("kat"), "r": x["ref"], "g": gname, "y": x["date"][:4], "u": link, "z": 1 if x["q"] == "BGer" else 0, "date": x["date"]})
    pos = [(x["b"], gw(x["date"])) for x in out if x["b"] > 0]
    st = {"n": len(out), "n_pos": len(pos), "n_null": sum(1 for x in out if x["b"] == 0),
          "bger": sum(1 for x in out if x["z"]), "kant": sum(1 for x in out if not x["z"]),
          "med": median(pos) if pos else 0, "lo": q(pos, 0.25) if pos else 0, "hi": q(pos, 0.75) if pos else 0,
          "max": max((x["b"] for x in out), default=0),
          "kat": {k: (sum(1 for x in out if x["k"] == k), median([(x["b"], gw(x["date"])) for x in out if x["k"] == k]) if any(x["k"] == k for x in out) else 0) for k in GT_KAT}}
    return out, st


def ausgang_stats():
    """Wie oft ging die Klage leer aus? Aus data/urteilsstatistik/ausgang.json (scripts/urteilsstatistik_ausgang.py)."""
    try:
        A = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik", "ausgang.json"), encoding="utf-8"))["urteile"]
    except Exception:
        return {}
    # Art. 336a: unsichere Fälle von Hand am Urteilstext geprüft (ausgang_pruefung.json), Parallelfälle einfach gezählt
    try:
        P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik", "ausgang_pruefung.json"), encoding="utf-8"))
        kor, weg = P["korrekturen"], {r for c in P["parallel"] for r in c[1:]}
        A = [dict(x, ausgang=kor.get(x["ref"], x["ausgang"])) if x["art"] == "336a" else x for x in A]
        A = [x for x in A if not (x["art"] == "336a" and (x["ausgang"] == "x" or x["ref"] in weg))]
    except Exception:
        pass
    out = {}
    for art in ("336a", "337c"):
        ja = sum(gw(x["date"]) for x in A if x["art"] == art and x["ausgang"] == "ja")
        ni = sum(gw(x["date"]) for x in A if x["art"] == art and x["ausgang"] == "nichts")
        n = sum(1 for x in A if x["art"] == art)
        if n >= 50:
            out[art] = {"n": n, "nichts": int(round(100 * ni / (ja + ni) / 5) * 5)}
    # fristlose Kündigung: Ausgang bei jedem Urteil von Hand am Urteilstext geprüft (fristlos_tags.json), Parallelfälle einfach gezählt
    try:
        F = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik", "fristlos_tags.json"), encoding="utf-8"))["urteile"]
        dat = {x["ref"]: x["date"] for x in A if x["art"] == "337c"}
        F = [x for x in F if x["gruppe"] not in ("x", "unk") and not x.get("dup")]
        if len(F) >= 50:
            w = [(gw(dat.get(x["ref"], f"{x['jahr']}-07-01")), x["gehalten"]) for x in F]
            out["337c"] = {"n": len(F), "nichts": int(round(100 * sum(g for g, h in w if h) / sum(g for g, h in w) / 5) * 5)}
    except Exception:
        pass
    return out


FK_GRUPPEN = ("konk", "gew", "bel", "sex", "dieb", "and", "abw", "krank", "leist")
FK_NAME = {"dieb": "Diebstahl, Betrug oder Spesenbetrug", "konk": "Konkurrenz, Abwerben oder Treuebruch", "sex": "Sexuelle Belästigung",
           "gew": "Tätlichkeit oder Drohung", "bel": "Beleidigung oder Respektlosigkeit", "abw": "Fernbleiben, eigenmächtige Ferien oder Arbeitsverweigerung",
           "krank": "Krankheit vorgetäuscht oder Arbeit trotz Krankschreibung", "leist": "Ungenügende Leistung oder Fehler",
           "and": "Andere Gründe (z.B. Straftat ausserhalb der Arbeit)"}


def fristlos_quoten():
    """Wie oft hielt eine fristlose Kündigung vor Gericht? Nach Grund und Umständen, nach Aktualität gewichtet.
    Grundlage: jedes Urteil zu Art. 337c OR von Hand gelesen (data/urteilsstatistik/fristlos_tags.json), Parallelfälle einmal gezählt."""
    _d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik")
    try:
        T = json.load(open(os.path.join(_d, "fristlos_tags.json"), encoding="utf-8"))["urteile"]
        dat = {x["ref"]: x["date"] for x in json.load(open(os.path.join(_d, "ausgang.json"), encoding="utf-8"))["urteile"]}
    except Exception:
        return {}
    alle = [x for x in T if not x.get("dup") and x["gruppe"] != "x"]
    G = [x for x in alle if x["gruppe"] != "unk"]

    def pw(L):
        if not L:
            return {"n": 0, "p": None}
        w = [(gw(dat.get(x["ref"], f"{x['jahr']}-07-01")), x["gehalten"]) for x in L]
        return {"n": len(L), "p": round(100 * sum(g for g, h in w if h) / sum(g for g, h in w))}
    out = {"n": len(G), "n_gelesen": len(alle), "alle": pw(G),
           "gruppen": {g: pw([x for x in G if x["gruppe"] == g]) for g in FK_GRUPPEN},
           "verdacht": pw([x for x in G if x["beweis"] == "v"]), "bewiesen": pw([x for x in G if x["beweis"] == "b"]),
           "kader": pw([x for x in G if x["kader"] == 1]), "kader0": pw([x for x in G if x["kader"] == 0]),
           "verwarnt": pw([x for x in G if x["verwarnt"] == 1]), "verwarnt0": pw([x for x in G if x["verwarnt"] == 0]),
           "zuwarten": pw([x for x in G if x.get("zuwarten") == 1]), "zuwarten0": pw([x for x in G if x.get("zuwarten") != 1]),
           "abw_verwarnt": pw([x for x in G if x["gruppe"] == "abw" and x["verwarnt"] == 1]),
           "abw_verwarnt0": pw([x for x in G if x["gruppe"] == "abw" and x["verwarnt"] == 0]),
           "dieb_v": pw([x for x in G if x["gruppe"] == "dieb" and x["beweis"] == "v"]),
           "dieb_b": pw([x for x in G if x["gruppe"] == "dieb" and x["beweis"] == "b"])}
    out["gruppen"]["verdacht"] = out["verdacht"]
    return out


def treffsicherheit(data, ko, jahr):
    """Rechnet den Kündigungscheck für jedes Urteil ohne dieses Urteil nach (wie im Browser) und prüft, ob der
    tatsächliche Betrag in der angezeigten Spanne liegt."""
    import math
    KEY = ["rache", "schwanger", "gewerkschaft", "verdacht"]
    def wq(arr, p):
        srt = sorted(arr); tot = sum(w for _, w in srt); acc = 0
        for v, w in srt:
            acc += w
            if acc >= tot * p:
                return v
        return srt[-1][0]
    ga = lambda a: max(0, a - 45) / 10
    r2 = lambda x: round(x * 2) / 2
    out = {}
    for art in ("336a", "337c"):
        cases = [c for c in data if c["a"] == art]
        if len(cases) < 30:
            continue
        inr = err = 0
        for i, c0 in enumerate(cases):
            dj, al, fac = c0["d"], c0["al"], list(c0["f"])
            P = []
            for j, c in enumerate(cases):
                if j == i:
                    continue
                d = 0  # wie im Browser: Gewicht nur nach Umständen, Dienstjahre und Alter über die Umrechnung
                d += sum(0.8 for k in fac if k not in c["f"]) + sum(0.45 for k in c["f"] if k not in fac and k in KEY)
                P.append((c, d, 0.5 ** (max(0, jahr - int(c["y"])) / 10)))
            def gew(sig):
                ws = [math.exp(-(d / sig) ** 2) * r for _, d, r in P]
                sw, sw2 = sum(ws), sum(w * w for w in ws)
                return ws, (sw * sw / sw2 if sw2 else 0)
            sig = 0.9
            ws, eff = gew(sig)
            while eff < 8 and sig < 4:
                sig *= 1.35
                ws, eff = gew(sig)
            arr = []
            for (c, d, r), w in zip(P, ws):
                if w <= 1e-4:
                    continue
                v = c["m"]
                if dj is not None and c["d"] is not None:
                    v += ko["dj"] * (math.log(1 + dj) - math.log(1 + c["d"]))
                if al is not None and c["al"]:
                    v += ko["al"] * (ga(al) - ga(c["al"]))
                arr.append((max(0.5, min(6, round(v * 4) / 4)), w))
            lo, med, hi = r2(wq(arr, .25)), r2(wq(arr, .5)), r2(wq(arr, .75))
            inr += lo <= c0["m"] <= hi
            err += abs(c0["m"] - med)
        out[art] = {"n": len(cases), "spanne": round(100 * inr / len(cases)), "abw": round(err / len(cases), 1)}
    return out


def alt_stats(R):
    """Entschädigung bei missbräuchlicher Kündigung: Personen ab 55 im Vergleich zu allen."""
    E = [x for x in R["entsch"] if x["art"] == "336a" and x["mt"] > 0]
    alle = [(x["mt"], gw(x["date"])) for x in E]
    alt = [(x["mt"], gw(x["date"])) for x in E if (x.get("m") or {}).get("alter") and x["m"]["alter"] >= 55]
    return {"n": len(alt), "med": median(alt) if alt else 0, "lo": q(alt, 0.25) if alt else 0, "hi": q(alt, 0.75) if alt else 0,
            "med_alle": median(alle) if alle else 0, "lo_alle": q(alle, 0.25) if alle else 0, "hi_alle": q(alle, 0.75) if alle else 0}


RECHNER_JS = r"""
(function(){var D=window.US_DATA||[];var f=document.getElementById('es-form');if(!f)return;
var L={warum:'Warum diese Einstufung?',sumE:'Entschädigung:',sumL:'Ergebnis ansehen',kzt:'Insgesamt mit dem Lohn bis Ende der Kündigungsfrist',kzd:'So setzt sich das zusammen',bis:'bis',ml:'Monatslöhne',ml1:'Monatslohn',oft:'Am häufigsten: rund',etwa:'etwa',spanne:'Spanne',max:'6 Monatslöhne (Maximum)',
g1:'Grundlage:',g2:'Urteile mit bezifferter Entschädigung. Am stärksten zählen die rund',g3:'passendsten: Je besser die Umstände übereinstimmen und je neuer ein Urteil ist, desto mehr Gewicht hat es.',
angepasst:'Dienstjahre und Alter sind eingerechnet: Urteile mit weniger Dienstjahren oder jüngeren Personen als in deinem Fall werden hochgerechnet, solche mit mehr heruntergerechnet.',fuerdich:'auf deinen Fall umgerechnet:',mv1:'Mitverschulden berücksichtigt: Abzug von',mv3:'die Spanne oben deckt diesen ganzen Bereich ab.',mv2:'Das ist ein Erfahrungswert, nicht aus den Urteilen berechnet.',
s1:'sehr ähnlich',s2:'recht ähnlich',s3:'entfernt ähnlich',
gt1:'Grundlage:',gt2:'Urteile mit zugesprochener Genugtuung, vom Bundesgericht und von kantonalen Gerichten, von Hand geprüft.',gt3:'Am stärksten zählen die',gt4:'Urteile zur gleichen Art der Verletzung.',gt5:'In weiteren',gt6:'Urteilen wiesen die Gerichte die Genugtuung ganz ab, meist weil die Verletzung nicht schwer genug war oder die Entschädigung für die Kündigung sie schon abgalt.',
gtmax:'Höchster Betrag in den Urteilen:',
n0:'Wie oft gab es gar nichts?',n1:'In rund',n336:'% der ausgewerteten Urteile zur missbräuchlichen Kündigung gab es keine Entschädigung, weil das Gericht die Kündigung nicht als missbräuchlich beurteilte. Die Spanne oben gilt für den Fall, dass es sie als missbräuchlich beurteilt.',n337:'% der ausgewerteten Urteile zur fristlosen Kündigung beurteilte das Gericht sie als gerechtfertigt; dann gibt es weder Entschädigung noch Lohn bis zum Ende der Kündigungsfrist. Die Spanne oben gilt für den Fall, dass sie ungerechtfertigt war.',nsel:'Vor Gericht kommen aber vor allem Grenzfälle: Klare Fälle enden meist mit einem Vergleich oder werden gar nicht eingeklagt. Die Ampel stützt sich deshalb nicht auf diese Quote, sondern auf eine rechtliche Einstufung deines Sachverhalts.',ev1:'Rechnet man dieses Risiko ein, entspricht die Entschädigung im Mittel rund',ev2:'eine Orientierung, etwa für einen Vergleich.',
t1:'Treffsicherheit:',t2:'Rechnet man den Kündigungscheck für jedes Urteil ohne dieses Urteil nach, lag der tatsächliche Betrag in',t3:'% der Fälle in der Spanne; der wahrscheinlichste Wert lag im Mittel',t4:'Monatslöhne daneben.',
gk:{mobbing:'Mobbing oder sexuelle Belästigung',ruf:'Rufschädigung oder ungerechtfertigter Verdacht',diskrim:'Diskriminierung, z.B. wegen Schwangerschaft',andere:'Verletzende Kündigung oder andere Verletzung der Fürsorgepflicht'},
ph1:'Zusätzliche Genugtuung:',ph2:'Nur bei einer schweren Verletzung der Persönlichkeit, die über die Kündigung hinausgeht. In den ausgewerteten Urteilen meist',ph3:'Wähle oben «Persönlichkeitsverletzung oder Mobbing», um sie für deinen Fall zu schätzen.',
fv:'Kündigung geplant',fn:'Kündigung ausgesprochen',fa:{keine:'Ordentliche Kündigung ohne besondere Umstände','336a':'Ordentliche Kündigung, Vorwurf: missbräuchlich',glg:'Ordentliche Kündigung, Vorwurf: Diskriminierung',gt:'Persönlichkeitsverletzung oder Mobbing','337c':'Fristlose Kündigung'},fw0:'wirtschaftlich, Stelle fällt weg',fw1:'wirtschaftlich, Stelle wird neu besetzt',fp0:'persönlich, Eskalation dokumentiert',fp1:'persönlich, Eskalation nicht dokumentiert',lb336:'Entschädigung, falls ein Gericht die Kündigung als missbräuchlich beurteilt:',lb337:'Entschädigung, falls die fristlose Kündigung ungerechtfertigt war, zusätzlich zum Lohn bis Ende der Kündigungsfrist:',sp1:'Achtung: Diese Kündigung wäre nichtig',sp2:'Nach der Probezeit darf während der Schwangerschaft und bis 16 Wochen nach der Geburt nicht gekündigt werden (Art. 336c Abs. 1 lit. c OR). Eine Kündigung in dieser Zeit hat keine Wirkung: Das Arbeitsverhältnis läuft weiter, samt Lohn. Kündige erst nach Ablauf der Sperrfrist, und nur aus einem Grund ohne Bezug zur Schwangerschaft.',sp3:'Falls nach der Sperrfrist gekündigt wird und die Person einen Zusammenhang mit der Schwangerschaft geltend macht, Entschädigung:',kzh:'So setzen sich die Kosten zusammen, falls die fristlose Kündigung nicht hält',kz1:'Lohn bis zum Ende der ordentlichen Kündigungsfrist',kz1b:'(Art. 337c Abs. 1 OR):',kz1d:'Bei {0} Dienstjahren beträgt die gesetzliche Kündigungsfrist {1} Monate (Art. 335c OR).',kz1p:'Im ersten Dienstjahr beträgt die gesetzliche Kündigungsfrist 1 Monat (Art. 335c OR), in der Probezeit 7 Tage (Art. 335b OR).',kz1m:'Vom 2. bis zum 9. Dienstjahr beträgt die gesetzliche Kündigungsfrist 2 Monate (Art. 335c OR).',kz1x:'Ab dem 10. Dienstjahr beträgt die gesetzliche Kündigungsfrist 3 Monate (Art. 335c OR).',kz1z:'In der Probezeit beträgt die Kündigungsfrist 7 Tage (Art. 335b OR).',kz7:'7 Tage',pzf:'in der Probezeit',zz1:'Probezeit:',zz2:'In der Probezeit können beide Seiten jederzeit mit einer Frist von 7 Tagen kündigen (Art. 335b OR), ohne besonderen Grund und ohne Sperrfristen. Missbräuchlich ist die Kündigung nur bei einem verpönten Grund, etwa wegen einer Schwangerschaft oder einer Gewerkschaftstätigkeit.',kz1n:'Die gesetzliche Kündigungsfrist beträgt je nach Dienstjahren 1 bis 3 Monate (Art. 335c OR), gerechnet ist mit 2.',kz1e:'Gerechnet ist mit der angegebenen Kündigungsfrist von {0} Monaten.',kz1c:'Abgezogen wird, was die Person in dieser Zeit anderswo verdient.',kz2:'Zusätzlich eine Entschädigung',kz2b:'(Art. 337c Abs. 3 OR): die Spanne oben, höchstens 6 Monatslöhne.',kz3:'Zusammen',kz3b:'ohne Anwalts- und Gerichtskosten.',lbglg:'Entschädigung, falls ein Gericht eine Diskriminierung bejaht:',lbgt:'Genugtuung, falls ein Gericht eine schwere Verletzung bejaht:',ff:{schwer:'schwere Verfehlung',mittel:'Grenzfall ohne Verwarnung',lverw:'Grenzfall trotz Verwarnung',verw:'Fehlverhalten trotz Verwarnung',ohne:'ohne vorherige Verwarnung',verdacht:'Verdacht'},fzn:'zu spät gekündigt',fn1:'Zu spät gekündigt:',fn2:'Wer nach Kenntnis des Grundes länger als zwei bis drei Arbeitstage zuwartet, verliert in der Regel das Recht zur fristlosen Kündigung. Das Gericht beurteilt sie dann meist als ungerechtfertigt.',fs1:'Gute Ausgangslage:',fd1:'Lange Dienstzeit:',fd2:'Je mehr Dienstjahre, desto höher die Hürde für eine fristlose Kündigung wegen eines einmaligen Vorfalls. Nach über neun Dienstjahren reichte etwa ein Handywurf in Richtung des Vorgesetzten nicht (<a href="../artikel/4a-444-2026-fristlose-kuendigung-handywurf-vorgesetzter.html">BGer 4A_444/2026</a>). Prüfe, ob eine ordentliche Kündigung mit Freistellung genügt.',fs2:'Bei einer schweren Verfehlung oder wiederholtem Fehlverhalten trotz Verwarnung und raschem Handeln halten Gerichte eine fristlose Kündigung häufig für gerechtfertigt, wenn der Grund bewiesen ist. Die Spanne zeigt, was sonst droht.',fo1:'Ohne Verwarnung:',fo2:'Ohne vorherige Verwarnung reicht ein Fehlverhalten nur, wenn es schwer wiegt. Sonst beurteilen Gerichte die fristlose Kündigung meist als ungerechtfertigt.',fq1:'Nur ein Verdacht:',fq2:'Ein Verdacht muss sofort und sorgfältig abgeklärt werden, mit Anhörung der Person. Bleibt er unbewiesen oder erweist er sich als falsch, ist die fristlose Kündigung meist ungerechtfertigt.',fl1:'Grenzfall trotz Verwarnung:',fl2:'Bei ungenügender Leistung oder bei Tätigkeiten während einer nicht widerlegten Krankschreibung rechtfertigt auch eine Verwarnung die fristlose Kündigung nur ausnahmsweise, etwa bei bewusster Schlechtleistung oder wiederholter Unpünktlichkeit trotz klarer Androhung. Gerichte beurteilen solche Fälle oft als ungerechtfertigt. Sicherer ist meist eine ordentliche Kündigung.',fm1:'Grenzfall:',fm2:'Ein einmaliger, eher leichter Vorfall dieser Art reicht nicht immer für eine fristlose Kündigung. Gerichte wägen ab, etwa den Schaden, die Stellung der Person und ob das Vertrauen wirklich zerstört ist. Sicherer ist oft eine schriftliche Verwarnung oder eine ordentliche Kündigung mit Freistellung.',fe1:'Ausgang in',fe2:'veröffentlichten Urteilen zum Grund',fe3:'Kündigung hielt',fe4:'hielt nicht',fe6:'Zum Vergleich:',fe7:'Über alle Gründe hielt die fristlose Kündigung in',fe7b:'der Urteile.',fe8:'Urteile).',fe9:'Die Quoten vergleichen die Gründe untereinander. Vor Gericht kommen vor allem Grenzfälle, klare Fälle werden selten eingeklagt. Die Ampel stützt sich deshalb auf die rechtliche Einstufung deines Sachverhalts.',fe10:'Zu diesem Grund gibt es nur wenige Urteile, die Quote ist entsprechend unsicher.',fe11:'Ähnlichste Urteile zu diesem Grund',fev:'Bei nur einem Verdacht',few:'Nach einer Verwarnung wegen gleichartigen Verhaltens',fek:'Bei Kader- oder Vertrauensstellung',fiw:'vorher verwarnt',fiv:'nur Verdacht',fik:'Kader oder Vertrauensstellung',gz1:'Zusätzlich möglich: Genugtuung',gz2:'Nur bei einer schweren Verletzung der Persönlichkeit; in rund der Hälfte der Urteile wiesen die Gerichte sie ganz ab.',z1:'Keine Entschädigung zu erwarten: Nach deinen Angaben ist die Kündigung nicht missbräuchlich.',zw1:'Wirtschaftliche Gründe, die Stelle fällt weg:',zw2:'Eine Kündigung aus wirtschaftlichen Gründen ist zulässig, wenn die Stelle tatsächlich wegfällt. Halte die Gründe fest, etwa Reorganisation, Umsatzrückgang oder neue Aufgabenverteilung, und schreibe die Stelle mindestens sechs Monate lang nicht neu aus.',zp1:'Persönliche Gründe, Eskalation dokumentiert:',zp2:'Wurden die Mängel besprochen, schriftlich verwarnt und eine Frist zur Verbesserung gesetzt, ist die Kündigung in aller Regel nicht missbräuchlich.',zr:'Restrisiko: Missbräuchlich kann eine Kündigung trotzdem sein, wenn der wahre Grund ein anderer ist oder die Art der Kündigung verletzend war. Das muss die gekündigte Person beweisen.',zu:'Ist die Kündigung nicht missbräuchlich, spricht das Gericht keine Entschädigung zu. Vergleichbare Urteile mit Entschädigung zeigt der Kündigungscheck, wenn die Stelle neu besetzt wird, die Eskalation nicht dokumentiert ist oder heikle Umstände vorliegen.',kw1:'Stelle wird neu besetzt:',kw2:'Wird die Stelle nach einer Kündigung aus wirtschaftlichen Gründen neu besetzt, wirkt der Grund vorgeschoben. Dann prüft das Gericht, ob der wahre Grund missbräuchlich war. Die Spanne zeigt, was Gerichte in solchen Fällen zusprachen.',kp1:'Eskalation nicht dokumentiert:',kp2:'Ohne Gespräche, schriftliche Verwarnung und Frist zur Verbesserung lässt sich der Grund schlecht belegen. Dann steigt das Risiko, dass ein Gericht einen anderen, missbräuchlichen Grund annimmt. Die Spanne zeigt, was Gerichte in solchen Fällen zusprachen.',kf1:'Der Grund ist sauber, aber:',kf2:'Die angekreuzten Risikopunkte, etwa eine fehlende Anhörung, bergen ein Risiko. Die Spanne zeigt, was Gerichte in vergleichbaren Fällen zusprachen.',k1:'Keine besonderen Umstände:',k2:'Eine ordentliche Kündigung braucht in der Schweiz keinen besonderen Grund. Die Spanne oben zeigt, was Gerichte zusprachen, wenn sie eine Kündigung doch als missbräuchlich beurteilten, etwa wegen des wahren Grundes oder der Art der Kündigung.',al1:'Ältere Mitarbeitende:',al2:'Bei Personen ab 55 sprachen die Gerichte im Mittel',al3:'Monatslöhne zu (mittlere Hälfte',al4:'über alle Altersgruppen',al6:'Fehlt die Anhörung oder die Suche nach milderen Lösungen, ist das Risiko einer missbräuchlichen Kündigung deutlich erhöht.',al5:'Für ältere Mitarbeitende mit langer Dienstzeit gilt eine erhöhte Fürsorgepflicht: vor der Kündigung anhören und mildere Lösungen prüfen. Das Alter allein macht eine Kündigung aber nicht missbräuchlich, massgebend sind alle Umstände.',
ab1:'Abgangsentschädigung prüfen:',ab2:'Endet das Arbeitsverhältnis ab 50 Jahren und nach 20 oder mehr Dienstjahren, schuldet der Arbeitgeber eine Abgangsentschädigung, auch wenn die Kündigung nicht missbräuchlich ist (Art. 339b OR). Vertraglich kann sie festgelegt werden, aber nicht unter 2 Monatslöhnen; sonst setzt sie das Gericht fest, höchstens auf 8 Monatslöhne (Art. 339c OR). Leistungen der Pensionskasse, die der Arbeitgeber finanziert hat, dürfen abgezogen werden (Art. 339d OR). Deshalb fällt sie in der Praxis oft ganz oder teilweise weg.',ab3:'Bei deinem Lohn entsprechen 2 bis 8 Monatslöhne',

fk:{rache:'Rachekündigung',krankheit:'Krankheit',schwanger:'Schwangerschaft',gewerkschaft:'Gewerkschaft',eigenschaft:'persönliche Eigenschaft',dienst:'Dienstpflicht',vereitelung:'Vereitelung von Ansprüchen',persoenlichkeit:'Persönlichkeitsverletzung',verdacht:'Verdacht',anhoerung:'ohne Anhörung',mitverschulden:'Mitverschulden'},
aehnlich:'Die ähnlichsten Urteile',how:'Wie wird geschätzt?',nb0:'Gericht spricht nichts zu',nb1:'Entschädigung zugesprochen',nbx:'Ausgang in veröffentlichten Urteilen',neu:'Neu schätzen',teilen:'Link teilen',kopiert:'Link kopiert',lnk:'Link zu dieser Schätzung:',dj:'Jahre im Betrieb',dj1:'Jahr im Betrieb',alt:'Jahre alt',wenig:'Zu wenig vergleichbare Urteile.',bger:'vom Bundesgericht bestätigt'};
var out=document.getElementById('es-out'),PE=document.getElementById('es-p-erg')||out,PU=document.getElementById('es-p-urt')||out,TB=document.getElementById('es-tabs');
function num(id){var v=parseFloat((document.getElementById(id).value||'').replace(/[’' ]/g,'').replace(',','.'));return isNaN(v)?null:v;}
/* Fristlos: woher die Kosten kommen (Lohn bis Ende der Kündigungsfrist + Entschädigung) */
function kz337(lo,med,hi,dj,lohn,fak13,fr,eig,pz){var m=lohn?lohn*fak13:0;
 function cf(x){return m?' <span class="es-kz-chf">≈ '+chf(x*m)+'</span>':'';}
 function rg(a,b){return a===b?fm(a):fm(a)+'–'+fm(b);}
 var tot=(pz?L.kz7+' + '+rg(lo,hi)+' '+mlw(hi):rg(fr+lo,fr+hi)+' '+mlw(fr+hi))+(m?' <span class="es-kz-chf">≈ '+chf((fr+lo)*m)+' – '+chf((fr+hi)*m)+'</span>':'');
 return '<div class="es-kz"><p class="es-kz-tot"><span>'+L.kzt+'</span><b>'+tot+'</b></p><details class="es-kz-d"><summary>'+L.kzd+'</summary><ol>'+
  '<li><span><b>'+L.kz1+'</b> '+L.kz1b+' '+(pz?L.kz1z:(eig?L.kz1e.replace('{0}',fm(fr)):(dj===null?L.kz1n:(dj<1?L.kz1p:(dj<9?L.kz1m:L.kz1x)))))+' '+L.kz1c+'</span><b class="es-kz-v">'+(pz?L.kz7:fm(fr)+' '+mlw(fr))+cf(fr)+'</b></li>'+
  '<li><span><b>'+L.kz2+'</b> '+L.kz2b+'</span><b class="es-kz-v">'+rg(lo,hi)+' '+mlw(hi)+(m?' <span class="es-kz-chf">≈ '+chf(lo*m)+(lo!==hi?' – '+chf(hi*m):'')+'</span>':'')+'</b></li>'+
  '<li class="es-kz-sum"><span><b>'+L.kz3+'</b> '+L.kz3b+'</span><b class="es-kz-v">'+tot+'</b></li>'+
  '</ol></details></div>';}
function wq(arr,p){var s=arr.slice().sort(function(a,b){return a.v-b.v;});var tot=0;s.forEach(function(x){tot+=x.w;});var acc=0;for(var i=0;i<s.length;i++){acc+=s[i].w;if(acc>=tot*p)return s[i].v;}return s.length?s[s.length-1].v:null;}
var EN=(document.documentElement.lang||'').slice(0,2)==='en';function fm(x){var t=(Math.round(x*2)/2).toString();return EN?t:t.replace('.',',');}
function mlw(x){return Math.round(x*2)/2===1?L.ml1:L.ml;}
function chf(x){return 'CHF '+(Math.round(x/100)*100).toString().replace(/\B(?=(\d{3})+(?!\d))/g,'’');}
var G=window.US_GT||[],GS=window.US_GTS||{},AS=window.US_ALT||{};
function chf0(x){return 'CHF '+(Math.round(x/500)*500).toString().replace(/\B(?=(\d{3})+(?!\d))/g,'’');}
function artVal(){var t=f.querySelector('input[name=es-typ]:checked');if(t&&t.value==='frist')return '337c';if(!t)return '';var a=f.querySelector('input[name=art]:checked');return a?a.value:'';}
function pvJa(){var x=f.querySelector('input[name=es-pv]:checked');return !!(x&&x.value==='ja');}
function toggle(){}
[].forEach.call(f.querySelectorAll('input[name=art],input[name=es-typ]'),function(r){r.addEventListener('change',toggle);});toggle();
function mvb(){var x=f.querySelector('input[name=mv]:checked'),p=(x?x.value:'0').split('-');return {a:parseFloat(p[0])||0,b:parseFloat(p[1]||p[0])||0};}
function mvtxt(m){return m.b>0?'<p class="es-mv">'+L.mv1+' '+Math.round(m.a*100)+'–'+Math.round(m.b*100)+' %, '+L.mv3+' '+L.mv2+'</p>':'';}
function runGt(mv){
 var kEl=f.querySelector('input[name=gtk]:checked'),k=kEl?kEl.value:'',Y=window.US_JAHR||new Date().getFullYear();
 var pos=G.filter(function(c){return c.b>0;});
 pos.forEach(function(c){c._w=(k&&c.k!==k?0.25:1)*Math.pow(0.5,Math.max(0,Y-(+c.y))/10);});
 var arr=pos.map(function(c){return {v:c.b,w:c._w};});
 if(!arr.length){out.innerHTML='<p>'+L.wenig+'</p>';out.hidden=false;return;}
 var med=wq(arr,0.5)*(1-(mv.a+mv.b)/2),lo=wq(arr,0.25)*(1-mv.b),hi=wq(arr,0.75)*(1-mv.a),nk=pos.filter(function(c){return c.k===k;}).length;
 var mx=Math.max(GS.max||hi,hi)||1;
 var h='<div class="es-result">'+kopf(L.lbgt)+'<p class="es-big">'+(lo===hi?chf0(lo):chf0(lo)+' – '+chf0(hi))+'</p>';
 h+='<p class="es-med">'+L.oft+' <b>'+chf0(med)+'</b></p>';
 h+=skala(lo/mx*100,hi/mx*100,med/mx*100,'CHF 0',chf0(mx),chf0(med));
 h+=aktionen()+'</div>';
 var he='<p class="es-basis">'+L.gtmax+' '+chf0(GS.max||0)+'.</p><details class="es-how"><summary>'+L.how+'</summary><p class="es-basis">'+L.gt1+' '+pos.length+' '+L.gt2+(k?' '+L.gt3+' '+nk+' '+L.gt4:'')+' '+L.gt5+' '+(G.length-pos.length)+' '+L.gt6+'</p></details>'+mvtxt(mv);
 pos.sort(function(a,b){return b._w-a._w||(+b.y)-(+a.y);});
 var hu='<h3>'+L.aehnlich+'</h3><ol class="es-cases">';
 pos.slice(0,8).forEach(function(c){var same=c.k===k;
  hu+='<li><div class="es-c1"><a href="'+c.u+'" target="_blank" rel="noopener"><b>'+c.r+'</b></a><span class="es-m">'+chf0(c.b)+'</span><span class="es-sim '+(same?'s1':'s3')+'">'+(L.gk[c.k]||'')+'</span></div><small>'+c.g+', '+c.y+'</small></li>';});
 hu+='</ol>';
 window.ES_LAST={art:'gt',k:k,mv:mv,med:med,lo:lo,hi:hi,n:pos.length,top:pos.slice(0,6).map(function(c){return {r:c.r,g:c.g,y:c.y,b:c.b,k:c.k,u:c.u};})};
 zeigen(h,he,hu);}
function gtCalc(mv){var kEl=f.querySelector('input[name=gtk]:checked'),k=kEl?kEl.value:'',Y=window.US_JAHR||new Date().getFullYear();
 var pos=G.filter(function(c){return c.b>0;});if(!pos.length)return null;
 pos.forEach(function(c){c._w=(k&&c.k!==k?0.25:1)*Math.pow(0.5,Math.max(0,Y-(+c.y))/10);});
 var arr=pos.map(function(c){return {v:c.b,w:c._w};});
 var r={k:k,n:pos.length,med:wq(arr,0.5)*(1-(mv.a+mv.b)/2),lo:wq(arr,0.25)*(1-mv.b),hi:wq(arr,0.75)*(1-mv.a)};
 pos.sort(function(a,b){return b._w-a._w||(+b.y)-(+a.y);});r.top=pos.slice(0,4).map(function(c){return {r:c.r,g:c.g,y:c.y,b:c.b,k:c.k,u:c.u};});return r;}
function gtBox(G0){return G0?'<div class="es-gtz"><b>'+L.gz1+'</b> '+chf0(G0.lo)+' – '+chf0(G0.hi)+' ('+L.oft+' '+chf0(G0.med)+'). '+L.gz2+'</div>':'';}
function run(ev){if(ev&&ev.preventDefault)ev.preventDefault();
var art=artVal()||'keine',keine=art==='keine';if(keine)art='336a';
if(art==='gt'){runGt(mvb());nachLauf(ev);return;}
var dj=num('es-dj'),al=num('es-alter'),lohn=num('es-lohn');if(al!==null)al=Math.max(16,Math.min(75,al));if(dj!==null)dj=Math.max(0,Math.min(50,dj));if(al!==null&&dj!==null&&dj>al-14)dj=Math.max(0,al-14);if(lohn!==null&&lohn<=0)lohn=null;var fak13=document.getElementById('es-13').checked?13/12:1;
var fac=[].slice.call(f.querySelectorAll('input[name=fak]:checked')).map(function(x){return x.value;}),facU=fac.slice();if(pvJa()&&fac.indexOf('persoenlichkeit')<0)fac.push('persoenlichkeit');
var FG=art==='337c'?chk('es-fg'):null,FZ=art==='337c'?chk('es-fz'):null,fg=FG?FG.value:'',fz=FZ?FZ.value:'';if(fg==='ohne'&&fac.indexOf('anhoerung')<0)fac.push('anhoerung');if(fg==='verdacht'&&fac.indexOf('verdacht')<0)fac.push('verdacht');
var mv=mvb();
var gEl=chk('es-grund'),g=keine&&gEl?gEl.value:'',nbEl=chk('es-neu'),dkEl=chk('es-doku'),nb=nbEl?nbEl.value:'',dk=dkEl?dkEl.value:'';
var pz=pzJa();if(pz)facU=facU.filter(function(k){return k!=='krankheit';});
var sauber=keine&&(pz||(g==='wirt'&&nb==='nein')||(g==='pers'&&dk==='ja')),risk=facU.length>0;
if(sauber&&!risk){
 var GZ0=pvJa()?gtCalc(mv):null;
 var h0='<div class="es-result">'+kopf('')+'<p class="es-big">0 <span>'+L.ml+'</span></p><p class="es-med">'+L.z1+'</p><p class="es-why"><b>'+(pz?L.zz1:(g==='wirt'?L.zw1:L.zp1))+'</b> '+(pz?L.zz2:(g==='wirt'?L.zw2:L.zp2))+'</p><p class="es-why es-why2">'+L.zr+'</p>'+gtBox(GZ0)+aktionen()+'</div>';
 var he0='';
 var ex0='';if(al!==null&&dj!==null&&al>=50&&dj>=20)ex0='<p><b>'+L.ab1+'</b> '+L.ab2+(lohn?' '+L.ab3+' '+chf(2*lohn*fak13)+' – '+chf(8*lohn*fak13)+'.':'')+'</p>';
 if(ex0)he0+='<div class="es-extra">'+ex0+'</div>';
 window.ES_LAST={gt:GZ0,art:'336a',keine:true,grund:g,nb:nb,dk:dk,null0:true,pz:pz,dj:dj,al:al,lohn:lohn,fak13:fak13,fac:fac,mv:mv,med:0,lo:0,hi:0,au:null,tr:null,n:0,eff:0,ex:ex0,top:[]};
 zeigen(h0,he0,'<p class="es-basis">'+L.zu+'</p>');nachLauf(ev);return;}
var pool=D.filter(function(c){return c.a===art||(art==='glg'&&c.a==='336a');});
var Y=window.US_JAHR||new Date().getFullYear();
var KEY=['rache','schwanger','gewerkschaft','verdacht'];
var KO=window.US_KOEF||{dj:0.45,al:0.15};
function ga(a){return Math.max(0,a-45)/10;}
var sig,eff;
/* Gewicht für die Schätzung: nur Umstände und Aktualität. Dienstjahre und Alter fliessen über die Umrechnung ein,
   so ergeben mehr Dienstjahre oder ein höheres Alter nie eine tiefere Schätzung. Die Anzeige der ähnlichsten Urteile
   berücksichtigt zusätzlich Dienstjahre und Alter. */
pool.forEach(function(c){var d=0,ds=0,treffer=[];
 if(art==='glg'&&c.a!=='glg')d+=0.8;
 fac.forEach(function(k){if(c.f.indexOf(k)<0)d+=0.8;else treffer.push(k);});
 c.f.forEach(function(k){if(fac.indexOf(k)<0&&KEY.indexOf(k)>=0)d+=0.45;});
 if(dj!==null){ds+=(c.d!==null&&c.d!==undefined)?Math.min(2,Math.abs(Math.log((dj+1)/(c.d+1)))*1.3):0.5;}
 if(al!==null){ds+=(c.al!==null&&c.al!==undefined)?Math.min(1.6,Math.abs(al-c.al)/9):0.45;}
 c._d=d;c._ds=d+ds;c._t=treffer;c._r=Math.pow(0.5,Math.max(0,Y-(+c.y))/10);});
function gewichte(sg){pool.forEach(function(c){c._w=Math.exp(-Math.pow(c._d/sg,2))*c._r;});
 var sw=0,sw2=0;pool.forEach(function(c){sw+=c._w;sw2+=c._w*c._w;});return sw2?sw*sw/sw2:0;}
sig=0.9;eff=gewichte(sig);
while(eff<8&&sig<4){sig*=1.35;eff=gewichte(sig);}
pool.forEach(function(c){c._ws=Math.exp(-Math.pow(c._ds/Math.max(sig,1.2),2))*c._r;var v=c.m;
 if(dj!==null&&c.d!==null&&c.d!==undefined)v+=KO.dj*(Math.log(1+dj)-Math.log(1+c.d));
 if(al!==null&&c.al)v+=KO.al*(ga(al)-ga(c.al));
 c._v=Math.max(0.5,Math.min(6,Math.round(v*4)/4));});
var arr=pool.filter(function(c){return c._w>1e-4;}).map(function(c){return {v:c._v,w:c._w};});
pool.sort(function(a,b){return b._ws-a._ws;});
if(!arr.length){out.innerHTML='<p>'+L.wenig+'</p>';out.hidden=false;return;}
var Q={q50:wq(arr,0.5),q25:wq(arr,0.25),q75:wq(arr,0.75)};
var r2=function(x){return Math.round(x*2)/2;};var med=r2(Q.q50*(1-(mv.a+mv.b)/2)),lo=r2(Q.q25*(1-mv.b)),hi=r2(Q.q75*(1-mv.a));
var mdE=chk('es-modus'),sperrV=(!mdE||mdE.value==='vor')&&art!=='337c'&&!pz&&fac.indexOf('schwanger')>=0;
var h='<div class="es-result">'+kopf(sperrV?'':(art==='337c'?L.lb337:(art==='glg'?L.lbglg:L.lb336)));
if(sperrV){h+='<div class="es-sperr" role="alert"><p class="es-sperr-h">'+L.sp1+'</p><p>'+L.sp2+'</p></div>';
 h+='<p class="es-lbl es-lbl2">'+L.sp3+'</p><p class="es-big es-big-s">'+(lo===hi?fm(lo):fm(lo)+'–'+fm(hi))+' <span>'+mlw(hi)+'</span></p>';
 h+='<p class="es-med">'+L.oft+' <b>'+fm(med)+' '+mlw(med)+'</b>'+(lohn?' (≈ <b>'+chf(med*lohn*fak13)+'</b>)':'')+'</p>';}
else{h+='<p class="es-big">'+(lo===hi?fm(lo):fm(lo)+'–'+fm(hi))+' <span>'+mlw(hi)+'</span></p>';
h+='<p class="es-med">'+L.oft+' <b>'+fm(med)+' '+mlw(med)+'</b>'+(lohn?' (≈ <b>'+chf(med*lohn*fak13)+'</b>, '+L.spanne+' '+chf(lo*lohn*fak13)+' – '+chf(hi*lohn*fak13)+')':'')+'</p>';
h+=skala(lo/6*100,hi/6*100,med/6*100,'0',L.max,fm(med),6);}
var kfr=null;if(art==='337c'){var kv=num('es-kfr'),Ke=document.getElementById('es-kfr');kfr=pz?7/30:((Ke&&Ke.dataset.dirty&&kv!==null&&kv>=0&&kv<=12)?kv:(dj===null?2:(dj<1?1:(dj<9?2:3))));h+=kz337(lo,med,hi,dj,lohn,fak13,kfr,!pz&&!!(Ke&&Ke.dataset.dirty),pz);}
var AU=(window.US_AUS||{})[art],TR=(window.US_TREF||{})[art==='glg'?'336a':art];
var GZ=pvJa()?gtCalc(mv):null;
var why='';
if(art==='337c'&&fg){var fw=fz==='nein'?['fn1','fn2']:(fg==='ohne'?['fo1','fo2']:(fg==='verdacht'?['fq1','fq2']:(fg==='mittel'?['fm1','fm2']:fg==='lverw'?['fl1','fl2']:(fg==='schwer'&&dj!==null&&dj>=(fkAntw().c==='gew'?999:(['dieb','konk','sex'].indexOf(fkAntw().c)>=0?15:5))?['fd1','fd2']:['fs1','fs2']))));why+='<p class="es-why"><b>'+L[fw[0]]+'</b> '+L[fw[1]]+'</p>';}
if(keine){var kk=sauber?['kf1','kf2']:(g==='wirt'&&nb==='ja'?['kw1','kw2']:(g==='pers'&&dk==='nein'?['kp1','kp2']:['k1','k2']));why+='<p class="es-why"><b>'+L[kk[0]]+'</b> '+L[kk[1]]+'</p>';}
h+=gtBox(GZ);
if(why)h+='<details class="es-warum"><summary>'+L.warum+'</summary>'+why+'</details>';
h+=aktionen()+'</div>';
var he='';var FKA=art==='337c'?fkAntw():null,FE=FKA&&FKA.c?fkVergl(FKA,dj):null;if(FE)he+=fkBox(FE);
else if(AU&&(art==='336a'||art==='337c')){he+='<div class="es-nb"><span class="es-nb-l">'+L.nbx+'</span><span class="es-nb-bar" aria-hidden="true"><span style="width:'+AU.nichts+'%"></span></span><span class="es-nb-k"><span><i class="k0"></i>'+L.nb0+': '+AU.nichts+' %</span><span><i class="k1"></i>'+L.nb1+': '+(100-AU.nichts)+' %</span></span></div>';he+='<p class="es-risk"><b>'+L.n0+'</b> '+L.n1+' '+AU.nichts+' '+(art==='336a'?L.n336:L.n337)+' '+L.nsel+'</p>';}
var he2='<details class="es-how"><summary>'+L.how+'</summary><p class="es-basis">'+L.g1+' '+pool.length+' '+L.g2+' '+Math.max(1,Math.round(eff))+' '+L.g3+((dj!==null||al!==null)?' '+L.angepasst:'')+(TR?' '+L.t1+' '+L.t2+' '+TR.spanne+' '+L.t3+' '+(EN?String(TR.abw):String(TR.abw).replace('.',','))+' '+L.t4:'')+'</p></details>'+mvtxt(mv);
var hu='<h3>'+L.aehnlich+'</h3><ol class="es-cases">';
var wmax=pool.length?pool[0]._ws:1;
pool.slice(0,8).forEach(function(c){var info=[];if(c.d!==null&&c.d!==undefined)info.push(fm(c.d)+' '+(c.d===1?L.dj1:L.dj));if(c.al)info.push(c.al+' '+L.alt);
 c._t.forEach(function(k){info.push('✓ '+(L.fk[k]||k));});if(c.b)info.push(L.bger);
 var q=c._ws/wmax,lab=q>0.66?L.s1:(q>0.33?L.s2:L.s3),cls=q>0.66?'s1':(q>0.33?'s2':'s3');
 hu+='<li><div class="es-c1"><a href="'+c.u+'" target="_blank" rel="noopener"><b>'+c.r+'</b></a><span class="es-m">'+fm(c.m)+' '+mlw(c.m)+(Math.abs(c._v-c.m)>=0.25?' <span class="es-adj">('+L.fuerdich+' '+fm(c._v)+')</span>':'')+'</span><span class="es-sim '+cls+'">'+lab+'</span></div><small>'+[c.g+', '+c.y].concat(info).join(' · ')+'</small></li>';});
hu+='</ol>';
var ex='';
if(fac.indexOf('persoenlichkeit')>=0&&GS.n_pos)ex+='<p><b>'+L.ph1+'</b> '+L.ph2+' '+chf0(GS.lo)+' – '+chf0(GS.hi)+'. '+L.ph3+'</p>';
if(al!==null&&al>=55&&AS.n&&art!=='337c')ex+='<p><b>'+L.al1+'</b> '+L.al2+' '+fm(AS.med)+' '+L.al3+' '+fm(AS.lo)+'–'+fm(AS.hi)+', '+L.al4+' '+fm(AS.med_alle)+'). '+L.al5+(fac.indexOf('anhoerung')>=0&&dj!==null&&(dj>=10||(al>=60&&dj>=5))?' <b>'+L.al6+'</b>':'')+'</p>';
if(al!==null&&dj!==null&&al>=50&&dj>=20)ex+='<p><b>'+L.ab1+'</b> '+L.ab2+(lohn?' '+L.ab3+' '+chf(2*lohn*fak13)+' – '+chf(8*lohn*fak13)+'.':'')+'</p>';
if(ex)he+='<div class="es-extra">'+ex+'</div>';
window.ES_LAST={pz:pz,fk:fg?{g:fg,z:fz,c:FKA&&FKA.c||'',cl:FKA&&FKA.c?FK_LAB[FKA.c]:'',sl:FKA&&FK_SEV[FKA.c]&&FKA.s?FK_SEV[FKA.c][FKA.s==='schwer'?0:1]:'',b:FKA?FKA.b:'',v:FKA?FKA.v:'',kd:FKA?FKA.kd:''}:null,fe:FE,kfr:kfr,facU:facU,gt:GZ,art:art,keine:keine,grund:g,nb:nb,dk:dk,dj:dj,al:al,lohn:lohn,fak13:fak13,fac:fac,mv:mv,med:med,lo:lo,hi:hi,au:AU||null,tr:TR||null,n:pool.length,eff:Math.max(1,Math.round(eff)),ex:ex,
 top:pool.slice(0,6).map(function(c){return {a:c.a,m:c.m,v:c._v,d:c.d,al:c.al,f:c.f,r:c.r,g:c.g,y:c.y,u:c.u,b:c.b,z:c.z};})};
zeigen(h,he+he2,hu);nachLauf(ev);}
function skala(pl,ph,pd,t0,t1,mlab,tk){pl=Math.max(0,Math.min(100,pl));ph=Math.max(pl,Math.min(100,ph));pd=Math.max(0,Math.min(100,pd));
 var s='<div class="es-scale" aria-hidden="true">';if(tk)for(var i=1;i<tk;i++)s+='<i class="es-tk" style="left:'+(i/tk*100)+'%"></i>';
 return s+'<span class="es-range" style="left:'+pl+'%;width:'+Math.max(2,ph-pl)+'%"></span><span class="es-dot" style="left:'+pd+'%"><b>'+mlab+'</b></span><span class="es-t0">'+t0+'</span><span class="es-t6">'+t1+'</span></div>';}
var ICO_NEU='<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
 ICO_LINK='<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>';
function fall(){var p=[],m=chk('es-modus'),av=artVal();if(m)p.push(m.value==='nach'?L.fn:L.fv);p.push(L.fa[av]||'');if(av!=='gt'&&pzJa())p.push(L.pzf);
 if(av==='337c'){var g1=chk('es-fg'),z1=chk('es-fz'),w1=chk('es-fw');if(w1&&FK_LAB[w1.value])p.push(FK_LAB[w1.value]);if(g1)p.push(L.ff[g1.value]);if(z1&&z1.value==='nein')p.push(L.fzn);}
 if(av==='keine'){var g=chk('es-grund'),nb=chk('es-neu'),dk=chk('es-doku');if(g&&g.value==='wirt'&&nb)p.push(nb.value==='nein'?L.fw0:L.fw1);if(g&&g.value==='pers'&&dk)p.push(dk.value==='ja'?L.fp0:L.fp1);}
 return p.filter(Boolean).join(' · ');}
function kopf(lbl){return '<div class="es-top"><span class="es-chip" id="es-chip" hidden></span><span class="es-fall">'+fall()+'</span></div>'+(lbl?'<p class="es-lbl">'+lbl+'</p>':'');}
function aktionen(){return '<div class="es-akt"><span class="es-akt-b"><button type="button" class="es-a" data-a="neu">'+ICO_NEU+' '+L.neu+'</button><button type="button" class="es-a" data-a="teilen">'+ICO_LINK+' <span>'+L.teilen+'</span></button></span></div>';}
function zeigen(h,he,hu){
 if(window.esMerken)window.esMerken();
 if(PE===out){out.innerHTML=h+he+hu;}else{out.innerHTML=h;PE.innerHTML=he;PU.innerHTML=hu;}
 out.hidden=false;if(TB)TB.hidden=false;
 var nlb=document.getElementById('es-nl');if(nlb)nlb.hidden=false;
 if(window.esNach)window.esNach();}
var touched=false;
function nachLauf(ev){hashSchreiben();}
function tab(id,fokus){if(!TB)return;[].forEach.call(TB.querySelectorAll('[role=tab]'),function(b){var on=b.id===id;b.setAttribute('aria-selected',on?'true':'false');b.tabIndex=on?0:-1;
 var p=document.getElementById(b.getAttribute('aria-controls'));if(p)p.hidden=!on;if(on&&fokus)b.focus();});}
if(TB){TB.addEventListener('click',function(e){var b=e.target.closest('[role=tab]');if(b)tab(b.id);});
 TB.addEventListener('keydown',function(e){var bs=[].slice.call(TB.querySelectorAll('[role=tab]')),i=bs.indexOf(document.activeElement);if(i<0)return;
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();var n=bs[(i+(e.key==='ArrowRight'?1:bs.length-1))%bs.length];tab(n.id,true);}});}
window.esTab=tab;
function chk(n){return f.querySelector('input[name="'+n+'"]:checked');}
function setR(n,v){if(v===null||v===undefined)return;var x=f.querySelector('input[name="'+n+'"][value="'+v+'"]');if(x)x.checked=true;}
function zustand(){var p=new URLSearchParams(),av=artVal(),a=av?{value:av}:null;if(av)p.set('art',av);
 var m=chk('es-modus');if(m&&m.value!=='vor')p.set('m',m.value);
 [['es-dj','dj'],['es-alter','al'],['es-lohn','l']].forEach(function(x){var el=document.getElementById(x[0]);if(el&&el.value!=='')p.set(x[1],el.value);});
 var x13=document.getElementById('es-13');if(x13&&x13.checked)p.set('x13','1');if(pzJa())p.set('pz','1');
 var fa=[].slice.call(f.querySelectorAll('input[name=fak]:checked')).map(function(x){return x.value;}).join('.');if(fa)p.set('f',fa);
 var mv=chk('mv');if(mv&&mv.value!=='0')p.set('mv',mv.value);
 var fq=chk('es-fg'),fy=chk('es-fz');if(av==='337c'){if(fq)p.set('fg',fq.value);if(fy)p.set('fz',fy.value);var FA=fkAntw();if(FA.c)p.set('fw',FA.c);if(FA.s)p.set('fs',FA.s);if(FA.b)p.set('fb',FA.b);if(FA.v)p.set('fv',FA.v);if(FA.kd)p.set('fkd',FA.kd);var Kz=document.getElementById('es-kfr');if(Kz&&Kz.dataset.dirty&&Kz.value!=='')p.set('kf',Kz.value);}
 var k=chk('gtk');if(pvJa()){p.set('pv','1');if(k)p.set('k',k.value);}
 if(a&&a.value==='keine'){var g=chk('es-grund'),n=chk('es-neu'),d=chk('es-doku');if(g)p.set('g',g.value);if(g&&g.value==='wirt'&&n)p.set('nb',n.value);if(g&&g.value==='pers'&&d)p.set('dk',d.value);}
 return p.toString();}
function hashSchreiben(){if(!touched)return;try{history.replaceState(history.state,'',location.pathname+location.search+'#'+zustand());}catch(e){}}
function hashLesen(){var h=location.hash.slice(1);if(h.indexOf('art=')<0)return false;var p=new URLSearchParams(h);
 var ha=p.get('art');if(ha==='337c')setR('es-typ','frist');else if(ha==='gt')setR('es-typ','ord');else if(ha){setR('es-typ','ord');setR('art',ha);}setR('es-modus',p.get('m')||'vor');setR('mv',p.get('mv')||'0');setR('gtk',p.get('k'));if(p.get('pv')==='1'||ha==='gt')setR('es-pv','ja');setR('es-grund',p.get('g'));setR('es-fg',p.get('fg'));setR('es-fz',p.get('fz'));setR('es-fw',p.get('fw'));setR('es-fs',p.get('fs'));setR('es-fb',p.get('fb'));setR('es-fv',p.get('fv'));setR('es-fkd',p.get('fkd'));setR('es-neu',p.get('nb'));setR('es-doku',p.get('dk'));
 [['es-dj','dj'],['es-alter','al'],['es-lohn','l']].forEach(function(x){var el=document.getElementById(x[0]);if(el&&p.get(x[1])!==null)el.value=p.get(x[1]);});
 var x13=document.getElementById('es-13');if(x13)x13.checked=p.get('x13')==='1';var pzE=document.getElementById('es-pz');if(pzE)pzE.checked=p.get('pz')==='1';
 var Kh=document.getElementById('es-kfr');if(Kh){if(p.get('kf')!==null){Kh.value=p.get('kf');Kh.dataset.dirty='1';}else{delete Kh.dataset.dirty;}}
 var fa=(p.get('f')||'').split('.');[].forEach.call(f.querySelectorAll('input[name=fak]'),function(x){x.checked=fa.indexOf(x.value)>=0;});
 var n=0;p.forEach(function(v,k){if(k!=='art'&&k!=='s')n++;});if(p.get('s')==='1')return 1;return n?3:1;}
function nachSetzen(){toggle();altHinweis();if(AHC&&FAN)AHC.checked=FAN.checked;var mr=chk('es-modus');if(mr)mr.dispatchEvent(new Event('change'));}
function neu(){f.reset();var Kn=document.getElementById('es-kfr');if(Kn)delete Kn.dataset.dirty;touched=false;try{history.replaceState({esS:1},'',location.pathname+location.search);}catch(e){}nachSetzen();run();
 var t=document.getElementById('es-t-erg');if(t)tab(t.id);maxs=1;geh(1);}
window.esHashJetzt=function(){touched=true;hashSchreiben();};
function teilen(btn){touched=true;hashSchreiben();var u=location.href,sp=btn.querySelector('span');
 function ok(){if(!sp)return;var a=sp.textContent;sp.textContent=L.kopiert+' ✓';setTimeout(function(){sp.textContent=a;},2200);}
 if(navigator.share&&window.matchMedia&&matchMedia('(pointer: coarse)').matches){navigator.share({title:document.title,url:u}).catch(function(){});return;}
 if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(ok,function(){window.prompt(L.lnk,u);});}else window.prompt(L.lnk,u);}
out.addEventListener('click',function(e){var b=e.target.closest('.es-a');if(!b)return;if(b.dataset.a==='neu')neu();else teilen(b);});
var tmr=null;function live(e){var t=e.target;if(!t||(t.id&&t.id.indexOf('es-b-')===0))return;touched=true;altHinweis();clearTimeout(tmr);tmr=setTimeout(function(){run();},220);}
f.addEventListener('input',live);f.addEventListener('change',live);
f.addEventListener('click',function(e){var b=e.target.closest('.es-stepb');if(!b)return;var i=document.getElementById(b.dataset.for);if(!i)return;
 var v=parseFloat((i.value||'').replace(',','.')),d=+b.dataset.d,mn=parseFloat(i.min),mx=parseFloat(i.max);
 v=isNaN(v)?(i.id==='es-alter'?40:(d>0?1:0)):v+d;if(!isNaN(mn))v=Math.max(mn,v);if(!isNaN(mx))v=Math.min(mx,v);
 i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}));});
document.addEventListener('click',function(e){var q=e.target.closest('.es-q');if(!q)return;e.preventDefault();var h=document.getElementById(q.getAttribute('aria-controls'));if(!h)return;
 var o=q.getAttribute('aria-expanded')==='true';q.setAttribute('aria-expanded',o?'false':'true');h.hidden=o;});
/* Assistent: Schritte 1 Person, 2 Sachverhalt, 3 Ergebnis, 4 Bericht */
var APP=document.getElementById('es-app'),ST=[].slice.call(document.querySelectorAll('.es-st')),PR=document.getElementById('es-prog'),cur=1,maxs=1;
function geh(n,still,pop){n=Math.max(1,Math.min(ST.length,n));var alt=cur;var kgf=null;if(n>=3&&!pathOk()){kgf=still?null:pathFehlt();n=2;}if(n>=3){run();maxs=Math.max(maxs,ST.length);}cur=n;maxs=Math.max(maxs,n);
 if(!still&&!pop&&n!==alt){try{history.pushState({esS:n},'',location.href);}catch(e){}}
 ST.forEach(function(s){s.hidden=+s.dataset.s!==n;});
 if(PR)[].forEach.call(PR.querySelectorAll('button'),function(b){var i=+b.dataset.go;b.disabled=i>maxs;b.classList.toggle('es-done',i<n);if(i===n)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');});
 if(APP)APP.dataset.s=n;
 infoZu(n);if(n>=4)sumFuellen();
 if(!still){var top=APP?APP.getBoundingClientRect().top:0;if(top<0||top>window.innerHeight*0.4)(APP||f).scrollIntoView({behavior:'smooth',block:'start'});
  var h=ST[n-1]&&ST[n-1].querySelector('h2');if(h)try{h.focus({preventScroll:true});}catch(e){}}
 if(kgf){var pe=document.getElementById('es-path-err');if(kgf===KG&&KGE)KGE.hidden=false;else if(pe)pe.hidden=false;setTimeout(function(){kgf.scrollIntoView({behavior:'smooth',block:'center'});},60);}
 if(window.goatcounter&&window.goatcounter.count&&!still){try{window.goatcounter.count({path:'schaetzer-schritt-'+n,title:'Kündigungscheck Schritt '+n,event:true});}catch(e){}}}
window.esGeh=geh;
function infoZu(n){var INF=document.getElementById('es-info'),INT=document.getElementById('es-info-tog');if(!INF)return;var zu=n>=2&&!INF.dataset.offen;INF.classList.toggle('es-hg-zu',zu);INF.classList.toggle('es-hg-auf',n>=2&&!zu);if(INT)INT.setAttribute('aria-expanded',zu?'false':'true');}
(function(){var INF=document.getElementById('es-info'),INT=document.getElementById('es-info-tog');if(INT&&INF)INT.addEventListener('click',function(){if(INF.classList.contains('es-hg-zu')){INF.dataset.offen='1';}else{delete INF.dataset.offen;}infoZu(cur);});})();
function sumFuellen(){var O=document.getElementById('es-out');[].forEach.call(document.querySelectorAll('.es-b-sum'),function(B){if(!O)return;var c=O.querySelector('.es-chip:not([hidden])'),g=O.querySelector('.es-big');
 if(!c&&!g){B.hidden=true;return;}B.innerHTML='';if(c){var k=c.cloneNode(true);k.removeAttribute('id');B.appendChild(k);}
 if(g){var s=document.createElement('span');s.className='es-b-sum-t';s.innerHTML=L.sumE+' <b>'+g.innerHTML+'</b>';B.appendChild(s);}
 var z=document.createElement('button');z.type='button';z.className='es-b-sum-l';z.dataset.go='3';z.textContent=L.sumL;B.appendChild(z);B.hidden=false;});}
document.addEventListener('click',function(e){var b=e.target.closest('[data-go]');if(!b||!APP||!APP.contains(b)||b.disabled)return;e.preventDefault();geh(+b.dataset.go);});
/* Vorwürfe der missbräuchlichen Kündigung gelten nicht weiter, wenn der Weg wechselt */
var artVor=null;f.addEventListener('change',function(e){var n=e.target&&e.target.name;if(n!=='art'&&n!=='es-typ')return;var neu_=artVal();
 if(artVor==='336a'&&neu_!=='336a')[].forEach.call(f.querySelectorAll('input[name=fak]:checked'),function(i){if(i.value!=='anhoerung')i.checked=false;});artVor=neu_;},true);
f.addEventListener('submit',function(ev){ev.preventDefault();touched=true;geh(cur<2?2:3);});
/* Hinweis bei älteren Personen mit langer Dienstzeit */
var AH=document.getElementById('es-alt'),AHF=document.getElementById('es-alt-f'),AHA=document.getElementById('es-alt-ab'),AHC=document.getElementById('es-alt-anh'),FAN=f.querySelector('input[name=fak][value=anhoerung]');
var KG=document.getElementById('es-kg'),KGW=document.getElementById('es-kg-w'),KGP=document.getElementById('es-kg-p'),KGE=document.getElementById('es-kg-err');
function kgOk(){if(artVal()!=='keine')return true;var g=chk('es-grund');if(!g)return false;return g.value==='wirt'?!!chk('es-neu'):!!chk('es-doku');}
function kgZeigen(){if(!KG)return;var av=artVal(),k=av==='keine',g=chk('es-grund');KG.hidden=!k;KGW.hidden=!(k&&g&&g.value==='wirt');KGP.hidden=!(k&&g&&g.value==='pers');if(KGE&&kgOk())KGE.hidden=true;
 var ty=chk('es-typ'),QA=document.getElementById('es-q-art'),RS=document.getElementById('es-rest'),PE2=document.getElementById('es-path-err');
 if(QA)QA.hidden=!(ty&&ty.value==='ord');f.dataset.art=av;if(RS)RS.hidden=!pathOk();var GTF=document.getElementById('es-gt');if(GTF)GTF.hidden=!pvJa();
 var fr=!!(ty&&ty.value==='frist');[].forEach.call(f.querySelectorAll('[data-nofrist]'),function(l){l.hidden=fr;var i=l.querySelector('input');if(fr&&i&&i.checked)i.checked=false;});if(fr&&AHC&&FAN)AHC.checked=FAN.checked;
 var IT=document.getElementById('es-inf-t');if(IT){var sel=fr?ty:chk('art'),lb=sel&&sel.closest('label'),bb=lb&&lb.querySelector('b');IT.textContent=bb?'«'+bb.textContent.trim()+'»':'das';}if(PE2)PE2.hidden=true;
 var KF=document.getElementById('es-kf'),KV=document.getElementById('es-kv'),KDF=document.getElementById('es-kd-f'),KDH=document.getElementById('es-kd-home'),KVS=document.getElementById('es-kv-slot'),mis=av==='336a';
 if(KF)KF.hidden=!fr;var FGD=document.getElementById('es-fg-dj'),fgv=chk('es-fg');if(FGD)FGD.hidden=!(fr&&fgv&&(fgv.value==='schwer'||fgv.value==='mittel'||fgv.value==='lverw'));if(KV)KV.hidden=!mis;
 if(KDF&&KVS&&KDH){if(mis&&KDF.parentNode!==KVS)KVS.appendChild(KDF);if(!mis&&KDF.parentNode!==KDH)KDH.appendChild(KDF);KDF.classList.toggle('es-kv-mode',mis);}var INF=f.querySelector('details.es-info'),QT=document.getElementById('es-q-typ');if(INF&&QA&&QT){var ziel=fr?QT:QA;if(INF.parentNode!==ziel)ziel.appendChild(INF);INF.hidden=!av;}var MO=document.getElementById('es-more');if(MO)MO.classList.toggle('es-kv-mode',mis);}
/* Ablauf vollständig? Liefert das erste offene Element oder null */
function pathFehlt(){var ty=chk('es-typ');if(!ty)return document.getElementById('es-q-typ');if(ty.value==='frist'){if(chk('es-fg')&&chk('es-fz'))return null;var KFb=document.getElementById('es-kf'),fsx=KFb?[].filter.call(KFb.querySelectorAll('fieldset'),function(x){return !x.hidden&&x.querySelector('input[type=radio]')&&!x.querySelector('input[type=radio]:checked');}):[];return fsx[0]||KFb;}
 var a=chk('art');if(!a)return document.getElementById('es-q-art');if(a.value==='keine'&&!kgOk())return KG;if(a.value==='336a'&&!f.querySelector('input[name=fak]:checked'))return document.getElementById('es-kv');return null;}
function pathOk(){return !pathFehlt();}
function p1Warn(){var w=document.getElementById('es-p1-warn');if(!w)return;var a=num('es-alter'),d=num('es-dj');w.hidden=!((a!==null&&(a<16||a>75))||(d!==null&&(d<0||d>50))||(a!==null&&d!==null&&d>a-14));}
function pzJa(){var P=document.getElementById('es-pz'),d=num('es-dj');return !!(P&&P.checked&&d!==null&&d<1);}
function kfrDef(){var d=num('es-dj');return d===null?2:(d<1?1:(d<9?2:3));}
function kfrSetzen(){var K=document.getElementById('es-kfr');if(K&&!K.dataset.dirty)K.value=kfrDef();}
/* Fristlos: Fragen zum Vorfall statt Selbsteinstufung; daraus folgt die rechtliche Einstufung es-fg */
var FK_SEV={dieb:['Erheblicher Betrag, wiederholt oder heimlich geplant','Einmalig und geringer Wert'],gew:['Tätlicher Angriff oder ernsthafte Drohung','Gerangel, Wutausbruch oder Gegenstand geworfen, ohne Verletzung'],sex:['Körperlicher Übergriff oder anhaltende Belästigung','Einzelne anzügliche Bemerkung'],bel:['Schwere Beleidigung, vor anderen oder gegenüber Kundschaft','Einmalige Entgleisung im Streit'],konk:['Aktiv konkurrenziert, Kundschaft oder Personal abgeworben oder Geheimnisse weitergegeben','Erst vorbereitet, oder Nebenerwerb ohne Konkurrenz'],abw:['Eigenmächtig Ferien genommen oder Arbeit verweigert, trotz ausdrücklichem Verbot','Unentschuldigt gefehlt, ohne vorherige Aufforderung zur Rückkehr'],krank:['Krankheit klar vorgetäuscht','Tätigkeit während der Krankschreibung, die Arbeitsunfähigkeit ist aber nicht widerlegt'],and:['Zerstört das Vertrauen sofort, etwa eine schwere Straftat','Weniger gravierend']};
var FK_LAB={dieb:'Diebstahl, Betrug oder Spesenbetrug',gew:'Tätlichkeit oder Drohung',sex:'Sexuelle Belästigung',bel:'Beleidigung oder grobe Respektlosigkeit',konk:'Konkurrenz, Abwerben oder Treuebruch',abw:'Fernbleiben, eigenmächtige Ferien oder Arbeitsverweigerung',krank:'Krankheit vorgetäuscht oder Arbeit trotz Krankschreibung',leist:'Ungenügende Leistung, Fehler oder Unpünktlichkeit',and:'Etwas anderes'};
function fkStufe(c,s,b,v,kd){if(b==='nein')return 'verdacht';if(v==='ja')return (c==='leist'||(c==='krank'&&s!=='schwer'))?'lverw':'verw';
 var m={dieb:['schwer','mittel'],gew:['schwer','mittel'],sex:['schwer','ohne'],bel:['schwer','ohne'],konk:['schwer','ohne'],abw:['schwer','ohne'],krank:['schwer','ohne'],leist:['ohne','ohne'],and:['schwer','ohne']}[c]||['ohne','ohne'];
 var g=m[s==='schwer'?0:1];if(kd==='ja'&&(c==='dieb'||c==='konk'))g=g==='ohne'?'mittel':'schwer';return g;}
function fkAntw(){var c=chk('es-fw'),s=chk('es-fs'),b=chk('es-fb'),v=chk('es-fv'),kd=chk('es-fkd');return {c:c?c.value:'',s:s?s.value:'',b:b?b.value:'',v:v?v.value:'',kd:kd?kd.value:''};}
function fkSync(){var A=fkAntw(),sv=FK_SEV[A.c],FSF=document.getElementById('es-fs-f');
 if(FSF){FSF.hidden=!sv;if(sv){var e1=document.getElementById('es-fs-s'),e2=document.getElementById('es-fs-l');if(e1)e1.textContent=sv[0];if(e2)e2.textContent=sv[1];}}
 if(!A.c&&!A.s&&!A.b&&!A.v&&!A.kd)return;
 var g=null;if(A.c&&A.b){if(A.b==='nein')g='verdacht';else if(A.v==='ja'){if(A.c!=='krank'||A.s)g=fkStufe(A.c,A.s,A.b,A.v,A.kd);}else if(A.v==='nein'&&A.kd&&(A.s||!sv))g=fkStufe(A.c,sv?A.s:'leicht',A.b,A.v,A.kd);}
 [].forEach.call(f.querySelectorAll('input[name="es-fg"]'),function(i){i.checked=i.value===g;});}
function fkUrl(x){return x[9]?'https://entscheidsuche.ch/docs/'+x[9]:'https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&type=simple_query&query_words='+encodeURIComponent(x[7])+'&top_subcollection_aza=all&from_date=&to_date=&x=0&y=0';}
function fkVergl(A,dj){var D=window.US_FK||[];if(!A||!A.c)return null;var G=D.filter(function(x){return x[0]===A.c;});if(!G.length)return null;
 function n1(a){return a.filter(function(x){return x[5]===1;}).length;}
 var sub=null;function sb(a,lab){if(a.length<8)return null;return {n:a.length,p:Math.round(100*n1(a)/a.length),lab:lab};}
 if(A.b==='nein')sub=sb(D.filter(function(x){return x[2]===0;}),L.fev);
 else if(A.v==='ja')sub=sb(G.filter(function(x){return x[1]===1;}),L.few)||sb(D.filter(function(x){return x[1]===1;}),L.few);
 else if(A.kd==='ja')sub=sb(G.filter(function(x){return x[3]===1;}),L.fek)||sb(D.filter(function(x){return x[3]===1;}),L.fek);
 var wv=A.v==='ja'?1:0,bv=A.b==='nein'?0:1,kv=A.kd==='ja'?1:0;
 var top=G.map(function(x){var sc=(x[1]===wv?1:0)+(x[2]===bv?1:(x[2]<0?0.3:0))+(x[3]===kv?1:0);sc+=(dj!==null&&x[4]>=0)?-Math.min(1,Math.abs(x[4]-dj)/10):-0.3;sc+=(x[6]-2000)/200;return {x:x,s:sc};})
  .sort(function(a,b){return b.s-a.s;}).slice(0,4).map(function(o){return o.x;});
 return {n:G.length,p:Math.round(100*n1(G)/G.length),tp:Math.round(100*n1(D)/Math.max(1,D.length)),sub:sub,top:top,lab:FK_LAB[A.c]||''};}
function fkBox(E){if(!E)return '';var h='<div class="es-fe"><div class="es-nb"><span class="es-nb-l">'+L.fe1+' '+E.n+' '+L.fe2+' «'+E.lab+'»</span><span class="es-nb-bar" aria-hidden="true"><span style="width:'+E.p+'%"></span></span><span class="es-nb-k"><span><i class="k0"></i>'+L.fe3+': '+E.p+' %</span><span><i class="k1"></i>'+L.fe4+': '+(100-E.p)+' %</span></span></div>';
 h+='<p class="es-risk"><b>'+L.fe6+'</b> '+L.fe7+' '+E.tp+' % '+L.fe7b+(E.sub?' '+E.sub.lab+': '+E.sub.p+' % ('+E.sub.n+' '+L.fe8:'')+(E.n<15?' '+L.fe10:'')+' '+L.fe9+'</p>';
 h+='<p class="es-fe-t">'+L.fe11+'</p><ol class="es-cases es-fe-l">';
 E.top.forEach(function(x){var inf=[x[8]+', '+x[6]];if(x[4]>=0)inf.push(fm(x[4])+' '+(x[4]===1?L.dj1:L.dj));if(x[1]===1)inf.push('✓ '+L.fiw);if(x[2]===0)inf.push(L.fiv);if(x[3]===1)inf.push(L.fik);
  h+='<li><div class="es-c1"><a href="'+fkUrl(x)+'" target="_blank" rel="noopener"><b>'+x[7]+'</b></a><span class="es-fe-a '+(x[5]?'h1':'h0')+'">'+(x[5]?L.fe3:L.fe4)+'</span></div><small>'+inf.join(' · ')+'</small></li>';});
 return h+'</ol></div>';}

(function(){var K=document.getElementById('es-kfr');if(K)K.addEventListener('input',function(){K.dataset.dirty='1';});})();
function pzZeigen(){var PL=document.getElementById('es-pz-l'),P=document.getElementById('es-pz'),d=num('es-dj'),z=d!==null&&d<1;if(PL)PL.hidden=!z;if(!z&&P)P.checked=false;var KF=f.querySelector('.es-kfr-f');if(KF)KF.classList.toggle('es-pz-aus',pzJa());}
function altHinweis(){fkSync();kgZeigen();p1Warn();kfrSetzen();pzZeigen();if(!AH)return;var art=artVal(),al=num('es-alter'),dj=num('es-dj');
 var x=art!==''&&art!=='gt'&&art!=='337c'&&al!==null&&dj!==null&&((al>=55&&dj>=10)||(al>=60&&dj>=5)),y=art!==''&&art!=='gt'&&al!==null&&dj!==null&&al>=50&&dj>=20;
 AHF.hidden=!x;AHA.hidden=!y;AH.hidden=!(x||y);}
if(AHC&&FAN){AHC.addEventListener('change',function(){FAN.checked=AHC.checked;});FAN.addEventListener('change',function(){AHC.checked=FAN.checked;});}
function init(){var g=hashLesen();if(g){touched=true;}nachSetzen();run();artVor=artVal();if(g===3)maxs=ST.length;geh(g===3?3:1,true);try{history.replaceState({esS:cur},'',location.href);}catch(e){}}
window.addEventListener('popstate',function(e){if(e.state&&e.state.esS)geh(e.state.esS,false,true);});
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){setTimeout(init,0);});else setTimeout(init,0);
})();
"""


ES_INFO = {
 "keine": [
  "In der Schweiz gilt die Kündigungsfreiheit: Eine ordentliche Kündigung braucht keinen besonderen Grund, etwa bei einer Reorganisation, ungenügender Leistung oder einfach, weil die Zusammenarbeit nicht passt.",
  "Ein Risiko besteht nur, wenn die Person geltend macht, der wahre Grund sei verpönt, oder die Art der Kündigung sei missbräuchlich gewesen, etwa ohne Anhörung nach vielen Dienstjahren.",
  "Die Schätzung zeigt, was Gerichte in solchen Fällen zusprachen, wenn sie die Kündigung doch als missbräuchlich beurteilten. Meist ist das nicht der Fall."
 ],
 "336a": [
  "Rachekündigung: Die Person hat berechtigte Ansprüche geltend gemacht, etwa Lohn, Überstunden oder eine Beschwerde wegen Mobbing, und wird deshalb entlassen.",
  "Wegen einer persönlichen Eigenschaft ohne Bezug zur Arbeit, etwa Alter, Herkunft, Religion, sexuelle Orientierung oder eine Krankheit, welche die Arbeit nicht beeinträchtigt.",
  "Weil die Person ein verfassungsmässiges Recht ausübt, Militär- oder Zivildienst leistet, einer Gewerkschaft angehört oder gewählte Personalvertretung ist.",
  "Um Ansprüche zu vereiteln, etwa kurz vor einer Treueprämie oder einer Abgangsentschädigung, oder bei einer Massenentlassung ohne Konsultation.",
  "Wegen der Art und Weise: zum Beispiel eine langjährige ältere Mitarbeiterin, die ohne Anhörung und ohne Suche nach milderen Lösungen entlassen wird.",
  "Die Kündigung bleibt gültig. Die Person muss bis Ende der Kündigungsfrist schriftlich Einsprache erheben und kann dann eine Entschädigung von bis zu 6 Monatslöhnen verlangen (Art. 336 bis 336b OR)."
 ],
 "337c": [
  "Fristlos darf nur kündigen, wem die Fortsetzung bis zum Ende der Kündigungsfrist nicht zuzumuten ist: bei einer schweren Verfehlung wie Diebstahl, Gewalt oder schwerer Beleidigung, sonst erst nach einer Verwarnung.",
  "Ungerechtfertigt ist sie typischerweise, wenn der Vorwurf nicht bewiesen ist, die Verfehlung zu leicht war, keine Verwarnung vorausging oder die Arbeitgeberin mehr als ein paar Arbeitstage zugewartet hat.",
  "Krankheit oder eine andere unverschuldete Verhinderung ist nie ein wichtiger Grund.",
  "Folge: Lohn bis zum Ende der ordentlichen Kündigungsfrist und zusätzlich eine Entschädigung von bis zu 6 Monatslöhnen (Art. 337 und 337c OR)."
 ],
 "glg": [
  "Kündigung wegen des Geschlechts, des Zivilstands, der familiären Situation oder einer Schwangerschaft, etwa nach Bekanntgabe der Schwangerschaft, nach dem Mutterschaftsurlaub oder wegen des Wunsches nach Teilzeit für die Kinderbetreuung.",
  "Kündigung als Reaktion auf eine Beschwerde wegen Diskriminierung oder sexueller Belästigung: Hier gilt zusätzlich ein besonderer Kündigungsschutz (Art. 10 GlG).",
  "Die Person muss die Diskriminierung nur glaubhaft machen; dann muss die Arbeitgeberin beweisen, dass die Kündigung andere Gründe hatte. Entschädigung bis 6 Monatslöhne (Art. 3, 5 und 6 GlG)."
 ],
 "gt": [
  "Mobbing: systematische Schikanen, Anfeindungen oder Ausgrenzung über längere Zeit, gegen welche die Arbeitgeberin nicht einschreitet.",
  "Sexuelle Belästigung am Arbeitsplatz oder eine Rufschädigung, etwa ein unbewiesener Diebstahlvorwurf vor dem Team oder eine öffentliche Blossstellung.",
  "Eine Genugtuung gibt es nur bei einer schweren Verletzung der Persönlichkeit, meist einige tausend Franken, auch zusätzlich zu einer Entschädigung für die Kündigung (Art. 328 und 49 OR)."
 ]
}


def qb(hid):
    """Kleiner Fragezeichen-Knopf, der eine Erklärung auf- und zuklappt."""
    return f'<button type="button" class="es-q" aria-expanded="false" aria-controls="{hid}" aria-label="Erklärung" title="Erklärung">?</button>'


ART_ICO = {
    "ord": '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4M8 14h3"/>',
    "keine": '<circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.7 2.7L16 9.8"/>',
    "336a": '<path d="M12 3v18M7 21h10M5 7h14M5 7l-3 7a3.5 3.5 0 0 0 6 0zM19 7l-3 7a3.5 3.5 0 0 0 6 0z"/>',
    "337c": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    "glg": '<circle cx="12" cy="12" r="9"/><path d="M8 10h8M8 14h8"/>',
    "gt": '<circle cx="9" cy="8" r="4"/><path d="M2 21c0-4 3-6 7-6s7 2 7 6M17 8l4 4M21 8l-4 4"/>',
}


def art_ico(k):
    return f'<span class="es-ico" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{ART_ICO[k]}</svg></span>'


ES_INFO_HTML = {
 "keine": "<ul><li>In der Schweiz gilt die Kündigungsfreiheit: Eine ordentliche Kündigung braucht keinen besonderen Grund, etwa bei einer Reorganisation, ungenügender Leistung oder einfach, weil die Zusammenarbeit nicht passt.</li><li>Ein Risiko besteht nur, wenn die Person geltend macht, der wahre Grund sei verpönt, oder die Art der Kündigung sei missbräuchlich gewesen, etwa ohne Anhörung nach vielen Dienstjahren.</li></ul><p>Die Schätzung zeigt, was Gerichte in solchen Fällen zusprachen, wenn sie die Kündigung doch als missbräuchlich beurteilten. Meist ist das nicht der Fall.</p>",
 "336a": "<ul><li>Rachekündigung: Die Person hat berechtigte Ansprüche geltend gemacht, etwa Lohn, Überstunden oder eine Beschwerde wegen Mobbing, und wird deshalb entlassen.</li><li>Wegen einer persönlichen Eigenschaft ohne Bezug zur Arbeit, etwa Alter, Herkunft, Religion, sexuelle Orientierung oder eine Krankheit, welche die Arbeit nicht beeinträchtigt.</li><li>Weil die Person ein verfassungsmässiges Recht ausübt, Militär- oder Zivildienst leistet, einer Gewerkschaft angehört oder gewählte Personalvertretung ist.</li><li>Um Ansprüche zu vereiteln, etwa kurz vor einer Treueprämie, einem Bonus oder einer Abgangsentschädigung.</li><li>Bei einer Massenentlassung ohne Konsultation der Arbeitnehmervertretung (hier höchstens 2 Monatslöhne).</li><li>Wegen der Art und Weise: zum Beispiel eine langjährige ältere Mitarbeiterin, die ohne Anhörung und ohne Suche nach milderen Lösungen entlassen wird, oder eine Kündigung, nachdem die Arbeitgeberin gegen Mobbing nichts unternommen hat.</li></ul><p>Die Person muss den Missbrauch beweisen; Gerichte lassen aber Indizien genügen, etwa einen vorgeschobenen oder schlecht belegten Grund.</p><p>Die Kündigung bleibt gültig. Die Person muss bis Ende der Kündigungsfrist schriftlich Einsprache erheben und kann dann eine Entschädigung von bis zu 6 Monatslöhnen verlangen (Art. 336 bis 336b OR).</p>",
 "337c": "<ul><li>Fristlos darf nur kündigen, wem die Fortsetzung bis zum Ende der Kündigungsfrist nicht zuzumuten ist: bei einer schweren Verfehlung sofort, sonst erst nach einer Verwarnung. Unten fragt der Check, was passiert ist, und stuft den Vorfall danach ein.</li><li>Ungerechtfertigt ist sie typischerweise, wenn der Vorwurf nicht bewiesen ist, die Verfehlung zu leicht war, keine Verwarnung vorausging oder die Arbeitgeberin mehr als ein paar Arbeitstage zugewartet hat.</li><li>Krankheit oder eine andere unverschuldete Verhinderung ist nie ein wichtiger Grund.</li></ul><p><b>Heikel, je nach Umständen:</b></p><ul><li>Kleine Beträge, etwa Waren von geringem Wert: Bei Kaderleuten oder in Vertrauensstellungen eher genügend, sonst oft erst nach Verwarnung.</li><li>Alkohol am Arbeitsplatz, Äusserungen in sozialen Medien oder Verhalten in der Freizeit: abhängig von Funktion, Schwere und Folgen für den Betrieb.</li><li>Lange Dienstzeit: Je mehr Dienstjahre, desto höher die Hürde bei einem einmaligen Vorfall.</li></ul><p>Folge: Lohn bis zum Ende der ordentlichen Kündigungsfrist und zusätzlich eine Entschädigung von bis zu 6 Monatslöhnen (Art. 337 und 337c OR).</p>",
 "glg": "<ul><li>Kündigung wegen des Geschlechts, des Zivilstands, der familiären Situation oder einer Schwangerschaft, etwa nach Bekanntgabe der Schwangerschaft, nach dem Mutterschaftsurlaub oder wegen des Wunsches nach Teilzeit für die Kinderbetreuung.</li><li>Indirekte Diskriminierung: Eine neutral wirkende Regel trifft vor allem ein Geschlecht, zum Beispiel wenn bei einem Abbau zuerst Teilzeitstellen wegfallen.</li><li>Kündigung als Reaktion auf eine Beschwerde wegen Diskriminierung oder sexueller Belästigung: Während des Verfahrens und sechs Monate danach gilt ein besonderer Kündigungsschutz (Art. 10 GlG).</li></ul><p>Die Person muss die Diskriminierung nur glaubhaft machen; dann muss die Arbeitgeberin beweisen, dass die Kündigung andere Gründe hatte. Entschädigung bis 6 Monatslöhne (Art. 3, 5 und 6 GlG). Andere Merkmale wie Alter oder Herkunft fallen nicht unter das Gleichstellungsgesetz, sondern unter die missbräuchliche Kündigung.</p>"
}


def es_infos():
    """Ein Aufklapper «Wann trifft … zu?»; gezeigt wird der Teil zur gewählten Kündigungsart (CSS über data-art)."""
    teile = "".join(f'<div class="es-inf" data-a="{k}">{v}</div>' for k, v in ES_INFO_HTML.items())
    return f'<details class="es-info"><summary>Wann trifft <span id="es-inf-t">das</span> zu?</summary>{teile}</details>'


def es_info(k):
    """Ausklappbare Kurzinfo, wann ein Tatbestand vorliegt (letzter Eintrag = Rechtsfolge)."""
    L = ES_INFO.get(k, [])
    if not L:
        return ""
    li = "".join(f"<li>{t}</li>" for t in L[:-1])
    return f'<details class="es-info"><summary>Wann trifft das zu?</summary><ul>{li}</ul><p>{L[-1]}</p></details>'


KAFFEE_ICO = ('<svg viewBox="0 0 32 32" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
              '<path d="M6 13h17v6a7 7 0 0 1-7 7h-3a7 7 0 0 1-7-7z" fill="currentColor" fill-opacity=".14"/><path d="M23 15h2a3 3 0 0 1 0 6h-2.4"/><path d="M4 29h22"/>'
              '<path d="M11 4c-1.5 1.5 1.5 3 0 4.5M15.5 4c-1.5 1.5 1.5 3 0 4.5M20 4c-1.5 1.5 1.5 3 0 4.5"/></svg>')


def bericht_teil(B_, up, R):
    """Wahl vor/nach der Kündigung (Schritt 2) und Schritt 4 mit dem PDF-Bericht. Das PDF entsteht im Browser;
    übermittelt wird nur die E-Mail-Adresse an das Newsletter-Formular von Brevo."""
    import hashlib
    e = B_.e
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    def ver(name):
        p = os.path.join(base, name)
        return hashlib.md5(open(p, "rb").read()).hexdigest()[:8] if os.path.exists(p) else "0"
    if not B_.NL_ACTION:
        return "", "", ""
    modus_vn = f"""<fieldset class="es-modus"><legend>Wo steht der Fall? {qb("es-modus-hint")}</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-modus" value="vor" checked> <span>Kündigung geplant: Risiko prüfen</span></label>
<label class="es-seg"><input type="radio" name="es-modus" value="nach"> <span>Kündigung bereits ausgesprochen</span></label>
</div><small class="es-hint" id="es-modus-hint" hidden>Vor der Kündigung zeigt der Kündigungscheck das Kostenrisiko und was du vorher prüfen solltest; danach, ob sich ein Vergleich lohnt.</small></fieldset>"""
    topics = "".join(f'<input type="hidden" name="{B_.nl.ATTR[k]}" value="1">' for k in B_.CATS)
    dse = f' <a href="{up}datenschutz.html">Datenschutz</a>' if B_.HAS_PUBLISHER else ""
    doc_ico = '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/></svg>'
    kafi = (f'<div class="es-kafi"><span class="es-kafi-i" aria-hidden="true">{KAFFEE_ICO}</span><div class="es-kafi-t"><b>Der Kündigungscheck ist kostenlos und ohne Werbung.</b>'
            f'<span>Wenn er dir hilft, freuen wir uns über einen Kaffee.</span></div>'
            f'<a class="btn es-kafi-b" href="{e(B_.SUPPORT_URL)}" target="_blank" rel="noopener" data-kafi="bericht">Kaffee spendieren</a></div>') if B_.SUPPORT_URL else ""
    html_ = f"""<section id="es-s4" class="es-st es-st4 es-st-empf" data-s="4" hidden aria-labelledby="es-e-h">
<button type="button" class="es-back-top" data-go="3" aria-label="Zurück zu Schritt 3">← Zurück</button>
<div><span class="es-st-nr">Schritt 4</span>
<h2 id="es-e-h" tabindex="-1">So milderst du die Folgen</h2></div>
<div class="es-b-sum" hidden></div>
<div id="es-p-empf"></div>
<div id="es-p-vg"></div>
<div class="es-nav"><button type="button" class="es-back" data-go="3">← Zurück zum Ergebnis</button><button type="button" class="btn" data-go="5">Weiter zum PDF-Bericht →</button></div>
</section>
<section id="es-s5" class="es-st es-st4" data-s="5" hidden aria-labelledby="es-b-h">
<button type="button" class="es-back-top" data-go="4" aria-label="Zurück zu Schritt 4">← Zurück</button>
<div><span class="es-st-nr">Letzter Schritt</span>
<h2 id="es-b-h" tabindex="-1">Dein Bericht als PDF</h2></div>
<div class="es-b-card">
<div class="es-b-card-kopf"><span class="es-b-ico">{doc_ico}</span><div><span class="es-b-kick">Kostenlos · für das Dossier</span>
<p>Alles ausführlich auf einigen Seiten, zum Ablegen oder Weiterleiten an Vorgesetzte oder die Geschäftsleitung:</p>
<ul class="es-b-inhalt"><li>Kostenrisiko und Entschädigung, nachvollziehbar begründet</li><li>Alle Empfehlungen für deinen Fall mit Erklärung</li><li>Die ähnlichsten Urteile und die Gesetzesartikel im Anhang</li></ul></div></div>
<form id="es-bf" class="calc es-bf" novalidate>
<p class="es-b-privat"><span id="es-b-pv-neu">Deine Falldaten bleiben bei dir: Das PDF entsteht direkt in deinem Browser. Name, Sachverhalt und alle anderen Angaben zum Fall werden nicht übermittelt und nicht gespeichert. An uns geht nur deine E-Mail-Adresse für den Newsletter.</span><span id="es-b-pv-schon" hidden>Deine Falldaten bleiben bei dir: Das PDF entsteht direkt in deinem Browser, es wird nichts übermittelt. Eine erneute Anmeldung und Bestätigung ist nicht nötig.</span></p>
<details class="es-bfeld"><summary>Angaben zum Fall ergänzen <small class="es-opt">optional</small></summary>
<div class="calc-grid">
<div class="field"><label for="es-b-name">Name der betroffenen Person</label><input id="es-b-name" type="text" maxlength="120" autocomplete="off" placeholder="z.B. Muster Anna"></div>
<div class="field"><label for="es-b-fkt">Funktion</label><input id="es-b-fkt" type="text" maxlength="120" autocomplete="off" placeholder="z.B. Sachbearbeiterin Buchhaltung"></div>
<div class="field"><label for="es-b-firma">Arbeitgeber</label><input id="es-b-firma" type="text" maxlength="120" autocomplete="organization" placeholder="z.B. Muster AG"></div>
<div class="field"><label for="es-b-datum"><span id="es-b-datum-l">Datum der Kündigung</span></label><input id="es-b-datum" type="date"></div>
<div class="field"><label for="es-b-von">Erstellt von</label><input id="es-b-von" type="text" maxlength="120" autocomplete="name" placeholder="z.B. Max Beispiel, HR"></div>
</div>
<div class="field"><label for="es-b-sv">Sachverhalt</label><textarea id="es-b-sv" rows="5" maxlength="3000" placeholder="Was ist passiert, warum wurde gekündigt, und wie lief die Kündigung ab (Gespräch, Verwarnungen, Fristen)?"></textarea><small><span id="es-b-svn">0</span> / 3000 Zeichen</small></div>
</details>
<div class="es-b-send"><fieldset class="es-nlw"><legend>Der Bericht ist für Newsletter-Abonnentinnen und -Abonnenten kostenlos</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-b-nlw" value="neu" checked> <span>Ich abonniere den Newsletter</span></label>
<label class="es-seg"><input type="radio" name="es-b-nlw" value="schon"> <span>Ich erhalte den Newsletter bereits</span></label>
</div></fieldset>
<div class="field" id="es-b-mailf"><label for="es-b-mail">Deine E-Mail-Adresse *</label><input id="es-b-mail" type="email" required autocomplete="email" placeholder="name@firma.ch"></div>
<label class="consent" id="es-b-nll"><input type="checkbox" id="es-b-nl" required><span>Ich melde mich damit für den kostenlosen HR-Radar-Newsletter an (jeden Dienstag, Abmelden jederzeit möglich). Meine E-Mail-Adresse wird vom Versanddienst Brevo verarbeitet.{dse}</span></label>
<label class="consent"><input type="checkbox" id="es-b-ok" required><span>Mir ist klar, dass der Bericht eine statistische Schätzung anhand veröffentlichter Urteile ist und keine Rechtsberatung.</span></label>
<button class="btn es-b-go" type="submit">{doc_ico.replace('width="30" height="30"', 'width="18" height="18"')} PDF erstellen</button>
<p id="es-b-status" class="es-b-status" role="status" aria-live="polite"></p>
</div>
</form>
</div>
{kafi}
<div class="es-nav"><button type="button" class="es-back" data-go="4">← Zurück zu den Empfehlungen</button></div>
<iframe name="es-b-frame" id="es-b-frame" title="Newsletter" hidden></iframe>
<form id="es-b-nlf" action="{e(B_.NL_ACTION)}" method="post" target="es-b-frame" hidden>
<input type="hidden" name="EMAIL" value=""><input type="hidden" name="OPT_IN" value="1">{topics}<input type="hidden" name="{B_.nl.ALERT_ATTR}" value="1">
<input type="hidden" name="email_address_check" value=""><input type="hidden" name="locale" value="{B_.LANG}"><input type="hidden" name="html_type" value="simple">
</form>
</section>"""
    logo = re.sub(r' class="[^"]*"| aria-hidden="true"', "", B_.LOGO)
    js = (f'<script>window.ES_UP={json.dumps(up)};window.ES_LANG={json.dumps(B_.LANG)};window.ES_STAND={json.dumps((R.get("stand") or "")[:10])};'
          f'window.ES_LOGO={json.dumps(logo)};</script>')
    if B_.LANG != "de":
        js += f'<script src="{up}assets/schaetzer-bericht-i18n.js?v={ver("schaetzer-bericht-i18n.js")}" defer></script>'
    js += f'<script src="{up}assets/schaetzer-bericht.js?v={ver("schaetzer-bericht.js")}" defer></script>'
    return html_, js, modus_vn


def build_danke(B_):
    """Dankesseite nach dem PDF-Bericht des Kündigungschecks (noindex), mit Weg zur Urteils-Statistik."""
    up = "../"
    kafi = (f"""<div class="es-kafi-box"><span class="es-kafi-ico" aria-hidden="true">{KAFFEE_ICO}</span><div><p class="es-cta-h">Hat dir der Kündigungscheck geholfen?</p>
<p>Er ist kostenlos, ohne Werbung und ohne Paywall. Wenn er dir Zeit oder Ärger erspart hat, freuen wir uns über einen Kaffee. Damit hilfst du, die Urteile und Berechnungen aktuell zu halten.</p>
<a class="btn" href="{B_.e(B_.SUPPORT_URL)}" target="_blank" rel="noopener" data-kafi="danke">Einen Kaffee spendieren</a></div></div>""") if B_.SUPPORT_URL else ""
    body = f"""<div class="narrow page calc-page es-danke" style="{B_.cat_style('arbeitsrecht')}">
<span class="eyebrow"><span class="pill">Kündigungscheck</span></span>
<h1>Danke! Dein PDF-Bericht ist heruntergeladen.</h1>
<p class="lead">Du findest ihn in deinem Download-Ordner.</p>
<div class="es-danke-nl" id="es-danke-nl" hidden><p><b>Noch ein Schritt:</b> Bitte bestätige deine Newsletter-Anmeldung. Wir haben dir eine E-Mail mit einem Bestätigungslink geschickt. Du findest sie nicht? Schau im Spam- oder Werbeordner nach; sie kommt von newsletter@hr-radar.ch.</p></div>
{kafi}
<div class="es-cta es-danke-cta es-danke-stat"><span class="es-b-ico" aria-hidden="true">{CHART_ICO}</span><div><p class="es-cta-h">Wie entscheiden Schweizer Gerichte?</p>
<p>Die Urteils-Statistik Arbeitsrecht zeigt, wie oft Kündigungen vor Gericht scheitern, welche Entschädigungen zugesprochen werden und wie sich die Rechtsprechung entwickelt.</p>
<a class="btn" href="{up}urteile/statistik.html">Zur Urteils-Statistik →</a></div></div>
<h2>Weiter geht's</h2>
<ul class="es-danke-l">
<li><a id="es-danke-zur" href="entschaedigung.html">Zurück zu deiner Schätzung</a>: mit deinen Angaben, etwa um ein zweites PDF zu erstellen</li>
<li><a href="{up}urteile/index.html">Neue Urteile zum Arbeitsrecht</a>: kurz eingeordnet aus Arbeitgebersicht</li>
<li><a href="{up}thema/kuendigung-aeltere-mitarbeitende.html">Kündigung älterer Mitarbeitender</a></li>
<li><a href="index.html">Weitere Rechner</a>: Kündigungsfrist, Sperrfristen, Lohnfortzahlung und mehr</li>
</ul>
</div>
<script>(function(){{var q=location.search,h=location.hash,a=document.getElementById('es-danke-zur');if(a&&h.indexOf('art=')>=0)a.href='entschaedigung.html'+h;
if(/[?&]nl=1/.test(q)){{var n=document.getElementById('es-danke-nl');if(n)n.hidden=false;}}}})();</script>"""
    html_ = B_.layout("Danke für deinen PDF-Bericht", body, 1, active="kcheck", noindex=True)
    if B_.GOATCOUNTER:  # Dankesseite trotz noindex zählen (= PDF erstellt), inkl. Klicks auf «Kaffee spendieren»
        html_ = html_.replace("</head>", B_.GC_LOADER + "\n</head>", 1)
    B_.write("rechner/danke.html", html_)


def fristlos_daten():
    """Von Hand kodierte Urteile zur fristlosen Kündigung (data/urteilsstatistik/fristlos_tags.json), kompakt für den Kündigungscheck."""
    try:
        D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik", "fristlos_tags.json"), encoding="utf-8"))["urteile"]
        K = {u["ref"]: u for u in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "urteilsstatistik", "kantone.json"), encoding="utf-8"))["urteile"]}
    except Exception:
        return []
    out = []
    for x in D:
        if x["gruppe"] in ("x", "unk") or x.get("dup"):
            continue
        if x["src"] == "bger":
            kt, u = "Bundesgericht", ""
        else:
            k = K.get(x["ref"], {})
            kt = GERICHTE_DE.get(k.get("gericht", ""), k.get("kanton", ""))
            u = (k.get("url") or "").replace("https://entscheidsuche.ch/docs/", "")
        dj = x["dj"]
        out.append([x["gruppe"], x["verwarnt"] if x["verwarnt"] is not None else -1, {"b": 1, "v": 0}.get(x["beweis"], -1),
                    x["kader"] if x["kader"] is not None else -1, round(dj, 1) if dj is not None else -1, 1 if x["gehalten"] else 0,
                    x["jahr"], x["ref"], kt, u])
    return out


def build_rechner(B_, R, K):
    e, up = B_.e, "../"
    data = rechner_daten(R, K)
    ko = koeffizienten(R)
    gtd, gts = genugtuung()
    alts = alt_stats(R)
    aus = ausgang_stats()
    tref = treffsicherheit(data, ko, int((R.get("stand") or "2026")[:4]))
    kurz_aus = f" In rund {aus['336a']['nichts']} Prozent der Urteile zur missbräuchlichen Kündigung gab es aber gar nichts." if aus.get("336a") else ""
    genau_html = ""
    if aus and tref:
        a6, a7, t6, t7 = aus.get("336a", {}), aus.get("337c", {}), tref.get("336a", {}), tref.get("337c", {})
        genau_html = f"""<h2 id="genauigkeit">Wie oft gibt es nichts, und wie genau ist der Kündigungscheck?</h2>
<p><b>Oft gibt es gar nichts:</b> In rund {a6.get("nichts", 0)} Prozent der ausgewerteten Urteile zur missbräuchlichen Kündigung erhielt die gekündigte Person keine Entschädigung, weil das Gericht die Kündigung nicht als missbräuchlich beurteilte. Bei der fristlosen Kündigung war es rund {a7.get("nichts", 0)} Prozent: Dort hielt das Gericht die fristlose Kündigung für gerechtfertigt. Grundlage sind {a6.get("n", 0)} beziehungsweise {a7.get("n", 0)} Urteile des Bundesgerichts und kantonaler Gerichte. Der Ausgang wurde bei der missbräuchlichen Kündigung automatisch aus dem Urteilstext und dem Verfahrensausgang bestimmt, alle unsicheren Fälle von Hand am Urteilstext geprüft und gleichlautende Parallelfälle nur einmal gezählt; bei der fristlosen Kündigung wurde jedes Urteil von Hand geprüft. Weil vor allem strittige Fälle vor Gericht landen und veröffentlicht werden, ist das ein Richtwert, keine Wahrscheinlichkeit für den Einzelfall.</p>
<p><b>Treffsicherheit:</b> Für jedes der {t6.get("n", 0) + t7.get("n", 0)} Urteile mit bezifferter Entschädigung hat der Kündigungscheck das Ergebnis berechnet, ohne dieses Urteil zu kennen. Bei der missbräuchlichen Kündigung lag der tatsächliche Betrag in {t6.get("spanne", 0)} Prozent der Fälle in der angezeigten Spanne, bei der fristlosen in {t7.get("spanne", 0)} Prozent. Der wahrscheinlichste Wert lag im Mittel {str(t6.get("abw", 0)).replace(".", ",")} beziehungsweise {str(t7.get("abw", 0)).replace(".", ",")} Monatslöhne daneben. Dienstjahre, Alter und Umstände verbessern die Schätzung nur wenig: Gerichte entscheiden stark nach den Umständen des Einzelfalls. Der Kündigungscheck zeigt deshalb den üblichen Rahmen, nicht den Betrag im konkreten Fall.</p>"""
    import faelle
    _F = faelle.daten()
    faelle_html = (f'<h2 id="faelle">{faelle.L["rf_h"]}</h2><p>{faelle.L["rf_t"]}</p>'
                   + '<div class="kf-cards">' + "".join(f'<a class="kf-card" href="{up}kuendigung/{x["slug"]}.html"><span class="kf-k">{e(faelle.TYP[x["typ"]])}</span><b>{e(x["short"])}</b><span>{e(x["kurz"])}</span></a>' for x in _F)
                   + f'</div><p><a href="{up}kuendigung/index.html">{faelle.L["rf_all"]}</a></p>') if _F else ""
    n = len(data)
    n336 = sum(1 for d in data if d["a"] == "336a")
    n337 = sum(1 for d in data if d["a"] == "337c")
    E = R["entsch"]
    w = {a: [(x["mt"], gw(x["date"])) for x in E if x["art"] == a and x["mt"] > 0] for a in ("336a", "337c")}
    st = {a: (fmt(median(v)), fmt(q(v, 0.25)), fmt(q(v, 0.75)), round(100 * sum(1 for x in v if x[0] >= 6) / max(1, len(v)))) for a, v in w.items()}
    (m6, l6, h6, x6), (m7, l7, h7, x7) = st["336a"], st["337c"]
    bsp_lo, bsp_hi = 24000 + 8000 * q(w["337c"], 0.25), 24000 + 8000 * q(w["337c"], 0.75)
    faq = [
        ("Gibt es einen kostenlosen Rechner für die Entschädigung bei einer Kündigung?",
         f"Ja. Der Kündigungscheck von HR Radar schätzt kostenlos und anonym, was eine missbräuchliche oder ungerechtfertigte fristlose Kündigung in der Schweiz kosten kann. Er vergleicht den Fall mit {n} Urteilen mit bezifferter Entschädigung und zeigt das Risiko als Ampel, die übliche Entschädigung in Monatslöhnen, eine Vergleichsrechnung und auf Wunsch einen PDF-Bericht. Die Falldaten bleiben im Browser."),
        ("Was kostet eine missbräuchliche Kündigung den Arbeitgeber?",
         f"Das Gericht kann eine Entschädigung von höchstens sechs Monatslöhnen zusprechen (Art. 336a OR). In den ausgewerteten Urteilen lag sie meist bei {l6} bis {h6} Monatslöhnen, im Mittel bei {m6}. Das Maximum gab es nur in rund {x6} Prozent der Fälle. Die Kündigung bleibt gültig; dazu kommen allenfalls Anwaltskosten."),
        ("Was kostet eine ungerechtfertigte fristlose Kündigung?",
         f"Die Arbeitgeberin schuldet den Lohn bis zum Ende der ordentlichen Kündigungsfrist, abzüglich dessen, was die Person anderweitig verdient (Art. 337c Abs. 1 und 2 OR). Dazu kommt eine Entschädigung von höchstens sechs Monatslöhnen. Gerichte sprachen meist {l7} bis {h7} Monatslöhne zu, im Mittel {m7}."),
        ("Wie hoch ist die Entschädigung bei missbräuchlicher Kündigung im Durchschnitt?",
         f"Im Mittel {m6} Monatslöhne, die mittlere Hälfte der Urteile liegt zwischen {l6} und {h6} Monatslöhnen. Grundlage sind {n336} Schweizer Urteile mit bezifferter Entschädigung, neuere Urteile zählen stärker."),
        ("Wie oft geht eine Klage wegen missbräuchlicher Kündigung leer aus?",
         f"Oft: In rund {aus.get('336a', {}).get('nichts', 0)} Prozent der ausgewerteten Urteile gab es keine Entschädigung, weil das Gericht die Kündigung nicht als missbräuchlich beurteilte. Bei der fristlosen Kündigung hielt das Gericht sie in rund {aus.get('337c', {}).get('nichts', 0)} Prozent der Fälle für gerechtfertigt. Für Arbeitgeber heisst das: Eine gut begründete und dokumentierte Kündigung hat vor Gericht gute Chancen."),
        ("Wovon hängt die Höhe der Entschädigung ab?",
         "Massgebend sind die Schwere des Fehlverhaltens der kündigenden Partei, die Dauer des Arbeitsverhältnisses, das Alter, die wirtschaftlichen Folgen für die gekündigte Person und ein allfälliges Mitverschulden. Langjährige und ältere Mitarbeitende erhalten in den Urteilen deutlich mehr, ein Mitverschulden senkt die Entschädigung."),
        ("Wie gross ist das Risiko bei der Kündigung älterer Mitarbeitender?",
         "Bei älteren Mitarbeitenden mit vielen Dienstjahren verlangt das Bundesgericht eine erhöhte Fürsorgepflicht: Sie müssen vor der Kündigung angehört werden, und es ist nach milderen Lösungen zu suchen. Fehlt das, kann die Kündigung missbräuchlich sein, und die Entschädigung fällt wegen Alter und Dienstjahren höher aus."),
        ("Wie hoch ist die Genugtuung bei Mobbing?",
         f"Bei schwerer Verletzung der Persönlichkeit, etwa durch Mobbing, sexuelle Belästigung oder Rufschädigung, sprachen Gerichte meist CHF {chf(gts.get('lo', 0))} bis {chf(gts.get('hi', 0))} zu (Art. 328 und 49 OR). Der höchste Betrag in den ausgewerteten Urteilen waren CHF {chf(gts.get('max', 0))}. In rund der Hälfte der Fälle wiesen die Gerichte die Genugtuung ganz ab, oft weil die Verletzung nicht schwer genug war."),
        ("Muss der Arbeitgeber ab 50 eine Abgangsentschädigung zahlen?",
         "Ja, wenn das Arbeitsverhältnis ab 50 Jahren und nach mindestens 20 Dienstjahren endet (Art. 339b OR). Das Gericht setzt sie auf höchstens 8 Monatslöhne fest; vertraglich vereinbarte Beträge dürfen nicht unter 2 Monatslöhnen liegen (Art. 339c OR). Vom Arbeitgeber finanzierte Pensionskassenleistungen dürfen abgezogen werden (Art. 339d OR), weshalb sie in der Praxis oft wegfällt."),
        ("Wie senkt der Arbeitgeber das Kostenrisiko einer Kündigung?",
         "Kündigungsgrund sauber dokumentieren, vorher anhören und bei Leistungsmängeln schriftlich verwarnen, Sperrfristen prüfen und nicht kurz nach einer berechtigten Forderung kündigen. Fristlos nur bei schwerer Verfehlung und innert weniger Arbeitstage. Im Streitfall ist ein Vergleich oft günstiger als ein Urteil; die geschätzte Spanne hilft als Verhandlungsbasis."),
    ]
    faq_html = "".join(f'<details class="faq-item"><summary>{e(qq)}</summary><p>{e(a)}</p></details>' for qq, a in faq)
    fak = "".join(f'<label class="es-chk"{" data-nofrist" if k in ("schwanger", "gewerkschaft", "anhoerung", "krankheit", "eigenschaft", "dienst", "vereitelung") else ""}><input type="checkbox" name="fak" value="{k}"> {e(v)}</label>' for k, v in FAKTOR_DE.items() if k not in ("mitverschulden", "persoenlichkeit"))
    gtw = "".join(f'<label class="es-seg"><input type="radio" name="gtk" value="{k}"{" checked" if k == "mobbing" else ""}> <span>{e(v)}</span></label>' for k, v in GT_KAT.items())
    mvw = "".join(f'<label class="es-seg"><input type="radio" name="mv" value="{v}"{" checked" if v == "0" else ""}> <span>{e(t)}</span></label>'
                  for v, t in (("0", "keines"), ("0-0.2", "leicht (0–20 %)"), ("0.2-0.5", "erheblich (20–50 %)"), ("0.5-1", "schwer (50–100 %)")))
    bericht_html, bericht_js, modus_html = bericht_teil(B_, up, R)
    warn_ico = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/></svg>'
    schritte = ["Person", "Sachverhalt", "Ergebnis"] + (["Empfehlungen", "Bericht"] if bericht_html else [])
    cur1 = ' aria-current="step"'
    prog = '<ol class="es-prog" id="es-prog" aria-label="Schritte">' + "".join(
        f'<li><button type="button" data-go="{i}"{cur1 if i == 1 else " disabled"}><i>{i}</i><span>{t}</span></button></li>'
        for i, t in enumerate(schritte, 1)) + '</ol>'
    form = f"""<form id="es-form" class="es-form" novalidate>
<section id="es-s1" class="calc es-st" data-s="1" aria-labelledby="es-s1-h">
<div><span class="es-st-nr">Schritt 1</span><h2 id="es-s1-h" tabindex="-1">Um wen geht es?</h2>
<p class="es-st-lead">Die Eckdaten der Person, der gekündigt werden soll oder gekündigt wurde. Alter und Dienstjahre beeinflussen die Entschädigung am stärksten.</p></div>
<div class="calc-grid">
<div class="field"><label for="es-alter">Alter bei der Kündigung</label><div class="es-step"><button type="button" class="es-stepb" data-for="es-alter" data-d="-1" aria-label="1 weniger">−</button><input id="es-alter" type="number" min="16" max="75" inputmode="numeric" placeholder="z.B. 48"><button type="button" class="es-stepb" data-for="es-alter" data-d="1" aria-label="1 mehr">+</button></div></div>
<div class="field"><label for="es-dj">Dienstjahre</label><div class="es-step"><button type="button" class="es-stepb" data-for="es-dj" data-d="-1" aria-label="1 weniger">−</button><input id="es-dj" type="number" min="0" max="50" step="0.5" inputmode="decimal" placeholder="z.B. 6"><button type="button" class="es-stepb" data-for="es-dj" data-d="1" aria-label="1 mehr">+</button></div><label class="es-chk es-pz" id="es-pz-l" hidden><input type="checkbox" id="es-pz"> Kündigung in der Probezeit</label></div>
<div class="field"><label for="es-lohn">Monatslohn brutto in CHF</label><input id="es-lohn" type="number" min="0" step="100" inputmode="decimal" placeholder="z.B. 7500"><small>Optional, für Beträge in Franken und die Vergleichsrechnung</small><label class="es-chk es-13"><input type="checkbox" id="es-13"> 13. Monatslohn vereinbart</label></div>
</div>
<p class="es-kg-err" id="es-p1-warn" role="status" hidden>Prüfe Alter und Dienstjahre: So viele Dienstjahre sind in diesem Alter kaum möglich. Gerechnet wird mit höchstens Alter minus 14 Jahren.</p>
<div class="es-nav"><span></span><button type="button" class="btn" data-go="2">Weiter zum Sachverhalt →</button></div>
</section>
<section id="es-s2" class="calc es-st" data-s="2" hidden aria-labelledby="es-s2-h">
<div><button type="button" class="es-back-top" data-go="1" aria-label="Zurück zu Schritt 1">← Zurück</button><span class="es-st-nr">Schritt 2</span><h2 id="es-s2-h" tabindex="-1">Was ist passiert?</h2>
<p class="es-st-lead">Beantworte die Fragen der Reihe nach. Es erscheinen nur die Fragen, die für deinen Fall wichtig sind.</p></div>
{modus_html}
<fieldset class="es-qb" id="es-q-typ"><legend>Welche Kündigung?</legend>
<div class="es-cards">
<label class="es-card"><input type="radio" name="es-typ" value="ord">{art_ico('ord')}<span><b>Ordentliche Kündigung</b><small>mit Kündigungsfrist</small></span></label>
<label class="es-card"><input type="radio" name="es-typ" value="frist">{art_ico('337c')}<span><b>Fristlose Kündigung</b><small>sofortige Auflösung aus wichtigem Grund (Art. 337 OR)</small></span></label>
</div>
{es_infos()}</fieldset>
<fieldset class="es-qb es-arts" id="es-q-art" hidden><legend>Liegen besondere Umstände vor?</legend><small class="es-hint es-hint-top" id="es-art-hint">Wähle, was die betroffene Person geltend machen könnte, also welches Risiko besteht. Steht nichts davon im Raum, wähle «Keine besonderen Umstände».</small>
<div class="es-cards">
<label class="es-card es-card-w"><input type="radio" name="art" value="keine">{art_ico('keine')}<span><b>Keine besonderen Umstände</b><small>wirtschaftliche oder persönliche Gründe, ohne besonderen Vorwurf</small></span></label>
<label class="es-card"><input type="radio" name="art" value="336a">{art_ico('336a')}<span><b>Missbräuchliche Kündigung</b><small>Vorwurf: Kündigung aus einem verpönten Grund (Art. 336 OR)</small></span></label>
<label class="es-card"><input type="radio" name="art" value="glg">{art_ico('glg')}<span><b>Diskriminierende Kündigung</b><small>wegen des Geschlechts, z.B. Schwangerschaft (Art. 5 GlG)</small></span></label>
</div></fieldset>
<div id="es-kg" class="es-kg es-qb" hidden>
<fieldset><legend>Welcher Grund liegt der Kündigung zugrunde?</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-grund" value="wirt"> <span>Wirtschaftliche Gründe</span></label>
<label class="es-seg"><input type="radio" name="es-grund" value="pers"> <span>Persönliche Gründe (Leistung, Verhalten)</span></label>
</div></fieldset>
<fieldset id="es-kg-w" hidden><legend>Wird die Stelle neu besetzt?</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-neu" value="nein"> <span>Nein, die Stelle fällt weg</span></label>
<label class="es-seg"><input type="radio" name="es-neu" value="ja"> <span>Ja, oder es ist geplant</span></label>
</div></fieldset>
<fieldset id="es-kg-p" hidden><legend>Wurde der Eskalationsprozess eingehalten und dokumentiert?</legend><small class="es-hint es-hint-top">Mängel besprochen, schriftlich verwarnt und eine Frist zur Verbesserung gesetzt</small><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-doku" value="ja"> <span>Ja, sauber dokumentiert</span></label>
<label class="es-seg"><input type="radio" name="es-doku" value="nein"> <span>Nein oder nur teilweise</span></label>
</div></fieldset>
<p class="es-kg-err" id="es-kg-err" role="alert" hidden>Bitte beantworte noch die Fragen zum Grund der Kündigung.</p>
</div>

<div id="es-kf" class="es-kg es-qb" hidden>
<fieldset><legend>Was ist passiert?</legend><div class="es-segs es-segs-col es-fwo">
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="dieb"> <span><b>Diebstahl, Betrug oder Spesenbetrug</b><small>auch Veruntreuung, Kassendifferenzen, manipulierte Arbeitszeit</small></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="gew"> <span><b>Tätlichkeit oder Drohung</b><small>gegenüber Vorgesetzten, Mitarbeitenden oder Kundschaft</small></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="sex"> <span><b>Sexuelle Belästigung</b></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="bel"> <span><b>Beleidigung oder grobe Respektlosigkeit</b></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="konk"> <span><b>Konkurrenz, Abwerben oder Treuebruch</b><small>auch Geheimnisverrat, verschwiegener Nebenerwerb, Täuschung</small></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="abw"> <span><b>Fernbleiben, eigenmächtige Ferien oder Arbeitsverweigerung</b><small>auch Missachtung klarer Weisungen</small></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="krank"> <span><b>Krankheit vorgetäuscht oder Arbeit trotz Krankschreibung</b></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="leist"> <span><b>Ungenügende Leistung, Fehler oder Unpünktlichkeit</b></span></label>
<label class="es-seg es-fgo"><input type="radio" name="es-fw" value="and"> <span><b>Etwas anderes</b><small>zum Beispiel eine Straftat ausserhalb der Arbeit</small></span></label>
</div></fieldset>
<fieldset id="es-fs-f" hidden><legend>Wie schwer wiegt der Vorfall?</legend><div class="es-segs es-segs-col">
<label class="es-seg"><input type="radio" name="es-fs" value="schwer"> <span id="es-fs-s">Schwer</span></label>
<label class="es-seg"><input type="radio" name="es-fs" value="leicht"> <span id="es-fs-l">Eher leicht</span></label>
</div></fieldset>
<fieldset><legend>Ist der Vorfall belegt?</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-fb" value="ja"> <span>Ja, belegt</span></label>
<label class="es-seg"><input type="radio" name="es-fb" value="nein"> <span>Nein, erst ein Verdacht</span></label>
</div><small class="es-hint">Belegt heisst etwa: zugegeben, auf Video, in Dokumenten oder durch Zeugen bestätigt.</small></fieldset>
<fieldset><legend>Wurde die Person wegen gleichartigen Verhaltens schon schriftlich verwarnt?</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-fv" value="ja"> <span>Ja, mit Androhung der fristlosen Kündigung</span></label>
<label class="es-seg"><input type="radio" name="es-fv" value="nein"> <span>Nein</span></label>
</div><small class="es-hint">Die Verwarnung muss das gleiche Verhalten betreffen und klarmachen, dass bei einer Wiederholung fristlos gekündigt wird.</small></fieldset>
<fieldset><legend>Hat die Person eine Kader- oder Vertrauensstellung?</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-fkd" value="ja"> <span>Ja</span></label>
<label class="es-seg"><input type="radio" name="es-fkd" value="nein"> <span>Nein</span></label>
</div><small class="es-hint">Zum Beispiel Führung, Finanzen, Kasse oder eigenständiger Kontakt mit Kundschaft. Von ihr erwarten Gerichte mehr Loyalität.</small><small class="es-hint es-hint-dj" id="es-fg-dj" hidden><b>Je mehr Dienstjahre, desto höher die Hürde.</b> Bei einem einmaligen Vorfall verlangen Gerichte nach langer Anstellung mehr. Nach über neun Dienstjahren reichte etwa ein Handywurf in Richtung des Vorgesetzten nicht für eine fristlose Kündigung (<a href="../artikel/4a-444-2026-fristlose-kuendigung-handywurf-vorgesetzter.html" target="_blank" rel="noopener">BGer 4A_444/2026</a>).</small></fieldset>
<fieldset class="es-fg-h" hidden><legend>Einstufung</legend>
<input type="radio" name="es-fg" value="schwer">
<input type="radio" name="es-fg" value="mittel">
<input type="radio" name="es-fg" value="verw">
<input type="radio" name="es-fg" value="lverw">
<input type="radio" name="es-fg" value="ohne">
<input type="radio" name="es-fg" value="verdacht">
</fieldset>
<fieldset><legend>Wird bzw. wurde innert zwei bis drei Arbeitstagen gekündigt, nachdem der Grund bekannt war?</legend><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-fz" value="ja"> <span>Ja</span></label>
<label class="es-seg"><input type="radio" name="es-fz" value="nein"> <span>Nein, später</span></label>
</div></fieldset>
<div class="field es-kfr-f"><label for="es-kfr">Ordentliche Kündigungsfrist in Monaten</label><div class="es-step"><button type="button" class="es-stepb" data-for="es-kfr" data-d="-1" aria-label="1 weniger">−</button><input id="es-kfr" type="number" min="0" max="12" step="1" inputmode="numeric" value="2"><button type="button" class="es-stepb" data-for="es-kfr" data-d="1" aria-label="1 mehr">+</button></div><small id="es-kfr-h">Vorgeschlagen nach Gesetz (Art. 335c OR): 1 Monat im 1. Dienstjahr, 2 Monate bis zum 9., danach 3. Passe sie an, wenn Vertrag oder GAV eine andere Frist vorsehen. Bis zum Ende dieser Frist ist der Lohn geschuldet, falls die fristlose Kündigung nicht hält.</small></div>
</div>
<div id="es-kv" class="es-kg es-qb" hidden><div id="es-kv-slot"></div></div>
<div id="es-alt" class="es-alt" role="note" hidden>
<div id="es-alt-f"><p class="es-alt-h">{warn_ico}<b>Erhöhtes Risiko: ältere Person</b></p>
<p>Bei älteren Mitarbeitenden mit vielen Dienstjahren verlangt das Bundesgericht eine erhöhte Fürsorgepflicht: die Person frühzeitig informieren und anhören und nach milderen Lösungen suchen, etwa einer anderen Stelle, einem tieferen Pensum oder einer Frühpensionierung. Fehlt das, kann die Kündigung missbräuchlich sein, und die Entschädigung fällt höher aus (BGE 132 III 115, BGer 4A_384/2014). Auch bei kürzerer Dienstzeit achten Gerichte bei älteren Mitarbeitenden besonders auf die Art der Kündigung (BGer 4A_117/2023).</p>
<label class="es-chk es-alt-chk"><input type="checkbox" id="es-alt-anh"> Anhörung oder Suche nach milderen Lösungen fehlt</label></div>
<p id="es-alt-ab" hidden><b>Abgangsentschädigung:</b> Ab 50 Jahren und 20 Dienstjahren sieht das Gesetz zudem eine Abgangsentschädigung von 2 bis 8 Monatslöhnen vor (Art. 339b bis 339d OR). In der Praxis kommt sie aber kaum vor: Die Pensionskassenleistungen, die der Arbeitgeber finanziert hat, dürfen angerechnet werden und decken sie fast immer ab. Zum Tragen kommen kann sie etwa, wenn die Person wegen eines tiefen Lohns oder eines kleinen Pensums lange nicht in der Pensionskasse versichert war, oder wenn Arbeitsvertrag, GAV oder Sozialplan ausdrücklich eine Abgangsentschädigung vorsehen.</p>
</div>
<div id="es-rest" hidden>
<fieldset class="es-qb" id="es-q-pv"><legend>Steht zusätzlich eine Persönlichkeitsverletzung im Raum? {qb("es-pv-hint")}</legend><small class="es-hint" id="es-pv-hint" hidden>Zum Beispiel Mobbing über längere Zeit, sexuelle Belästigung, eine Rufschädigung wie ein unbewiesener Diebstahlvorwurf vor dem Team, oder eine verletzende Art der Kündigung. Dafür kann das Gericht zusätzlich zur Entschädigung eine Genugtuung in Franken zusprechen (Art. 328 und 49 OR), aber nur bei einer schweren Verletzung. Das kommt bei jeder Kündigungsart vor, muss aber nicht.</small><div class="es-segs">
<label class="es-seg"><input type="radio" name="es-pv" value="nein" checked> <span>Nein</span></label>
<label class="es-seg"><input type="radio" name="es-pv" value="ja"> <span>Ja, möglicherweise</span></label>
</div></fieldset>
<fieldset id="es-gt" class="es-qb" hidden><legend>Welche Verletzung steht im Raum? {qb("es-gt-hint")}</legend><small class="es-hint" id="es-gt-hint" hidden>Eine Genugtuung gibt es nur bei einer schweren Verletzung der Persönlichkeit. Wenn auch die Kündigung missbräuchlich war, gilt die Entschädigung dafür einen Teil schon ab.</small><div class="es-segs es-segs-col">{gtw}</div></fieldset>
<details class="es-more" id="es-more"><summary><span class="es-kd-t1">Weitere Risikopunkte und Mitverschulden</span><span class="es-kd-t2">Mitverschulden</span> <small class="es-opt">optional</small></summary>
<div id="es-kd-home"><fieldset class="es-kd" id="es-kd-f"><legend><span class="es-kd-t1">Was könnte die Person realistischerweise geltend machen?</span><span class="es-kd-t2">Welcher Vorwurf steht im Raum? Mehrere sind möglich.</span></legend><small class="es-hint es-hint-top"><span class="es-kd-t1">Kreuze an, was im Streitfall vorgebracht werden könnte oder wo du ein Risiko siehst, auch wenn du es selbst anders beurteilst. Leer lassen, wenn nichts davon zutrifft.</span><span class="es-kd-t2">Wähle, was die Person als verpönten Grund oder als missbräuchliche Art der Kündigung geltend machen könnte.</span></small><div class="es-chks">{fak}</div></fieldset></div>
<fieldset><legend>Mitverschulden der gekündigten Person {qb("es-mv-hint")}</legend><div class="es-segs">{mvw}</div><small class="es-hint" id="es-mv-hint" hidden>Hat die gekündigte Person die Kündigung mitverursacht, etwa durch eigenes Fehlverhalten? Dann senken Gerichte die Entschädigung. Die Prozente geben den Abzug an.</small></fieldset>
</details>
</div>
<p class="es-kg-err" id="es-path-err" role="alert" hidden>Bitte beantworte noch die offenen Fragen.</p>
<div class="es-nav"><button type="button" class="es-back" data-go="1">← Zurück zur Person</button><button class="btn es-go" type="submit">Ergebnis anzeigen →</button></div>
</section>
</form>"""
    doc_svg = '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/></svg>'
    cta = (f"""<div class="es-cta"><span class="es-b-ico" aria-hidden="true">{doc_svg}</span>
<div><p class="es-cta-h">Was du jetzt tun solltest</p><p>Im nächsten Schritt siehst du die Empfehlungen für deinen Fall und ob sich ein Vergleich lohnt. Danach kannst du alles als PDF-Bericht herunterladen, kostenlos.</p>
<button type="button" class="btn" data-go="4">Weiter zu den Empfehlungen →</button></div></div>""" if bericht_html else
           f'<div id="es-nl" class="es-nl" hidden>{B_.nl_inline(up, "Neue Urteile zu Kündigung und Entschädigung", "Jeden Dienstag die neuen Entscheide zu Kündigungen, kurz eingeordnet aus Arbeitgebersicht, dazu die wichtigsten HR-News der Woche. Kostenlos und jederzeit abbestellbar.", narrow=True)}</div>')
    s3 = f"""<section id="es-s3" class="es-st es-st3" data-s="3" hidden aria-labelledby="es-s3-h">
<div><button type="button" class="es-back-top" data-go="2" aria-label="Zurück zu Schritt 2">← Zurück</button><span class="es-st-nr">Schritt 3</span><h2 id="es-s3-h" tabindex="-1">Das Ergebnis</h2></div>
<div id="es-out" class="calc-result es-out" aria-live="polite" hidden></div>
{cta}
<details class="es-mehr"><summary>Mehr Details: Einordnung, ähnlichste Urteile und Berechnung</summary>
<div id="es-p-erg" class="es-panel"></div>
<div id="es-p-urt" class="es-panel"></div>
</details>
<div class="es-nav"><button type="button" class="es-back" data-go="2">← Angaben ändern</button></div>
</section>"""
    body = f"""<section class="cat-hero es-hero" style="{B_.cat_style('arbeitsrecht')}"><div class="wrap">
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="{up}tools.html">Tools</a> › <a href="index.html">Rechner</a></div>
  <h1>Kündigungscheck: Risiko und Entschädigung</h1>
  <p class="lead">Was kostet eine Kündigung, und wie gross ist das Risiko? In wenigen Schritten zur Einschätzung, gestützt auf <span>{n}</span> Schweizer Urteile. Am Ende erhältst du die Risikoanalyse als PDF für HR oder die Geschäftsleitung, kostenlos.</p></div>
</div></section>
<div class="es-app es-wiz calc-page" id="es-app" style="{B_.cat_style('arbeitsrecht')}">
{prog}
{form}
{s3}
{bericht_html}
</div>
<div class="narrow page calc-page es-hg" id="es-info" style="{B_.cat_style('arbeitsrecht')}">
<button type="button" class="es-hg-tog" id="es-info-tog" aria-expanded="false" aria-controls="es-info-body"><span>Hintergrund, Methode und häufige Fragen</span><i aria-hidden="true"></i></button>
<div id="es-info-body">
<p class="es-kurz">Kurz gesagt: Gerichte sprechen bei missbräuchlicher Kündigung meist {l6} bis {h6} Monatslöhne zu, bei ungerechtfertigter fristloser Kündigung {l7} bis {h7}. Das Maximum von sechs Monatslöhnen ist selten.{kurz_aus}</p>
<div class="calc-note"><p><b>Wichtig:</b> Die Schätzung beruht auf veröffentlichten Urteilen ({n336} zu missbräuchlichen, {n337} zu fristlosen Kündigungen) und zeigt, was Gerichte in ähnlichen Fällen zugesprochen haben. Jeder Fall ist anders, und die meisten Streitigkeiten enden mit einem Vergleich. Keine Rechtsberatung: Für deinen Fall lohnt sich eine Beratung, etwa bei einer Fachperson für Arbeitsrecht, deinem Verband oder der Gewerkschaft.</p>
<p class="refs-label">Rechtsgrundlagen</p><div class="refs"><span class="ref">Art. 336 OR</span><span class="ref">Art. 336a OR</span><span class="ref">Art. 336b OR</span><span class="ref">Art. 337c OR</span><span class="ref">Art. 5 GlG</span></div></div>
<h2 id="kosten">Was kostet eine Kündigung den Arbeitgeber?</h2>
<p>Eine Kündigung bleibt in der Schweiz auch dann gültig, wenn sie missbräuchlich oder die fristlose Entlassung ungerechtfertigt war. Das Risiko ist finanziell: Diese Posten kommen auf die Arbeitgeberin zu, wenn sie vor Gericht verliert.</p>
{kosten_table(["Kostenposten", "Missbräuchliche Kündigung", "Ungerechtfertigte fristlose Kündigung"], [
        ("Entschädigung", f"höchstens 6 Monatslöhne, meist {l6} bis {h6} (Mittel {m6})", f"höchstens 6 Monatslöhne, meist {l7} bis {h7} (Mittel {m7})"),
        ("Lohn", "läuft bis zum Ende der Kündigungsfrist ohnehin weiter", "Lohn bis zum Ende der ordentlichen Kündigungsfrist, abzüglich anderweitigem Verdienst"),
        ("Gerichtskosten", "keine bis CHF 30’000 Streitwert", "keine bis CHF 30’000 Streitwert"),
        ("Anwalt", "eigene Kosten; wer verliert, zahlt unter Umständen der Gegenseite eine Parteientschädigung", "eigene Kosten; wer verliert, zahlt unter Umständen der Gegenseite eine Parteientschädigung")])}
<p><b>Beispiel:</b> Monatslohn CHF 8’000, fristlose Entlassung ohne genügenden Grund, Kündigungsfrist drei Monate. Lohn für die Kündigungsfrist CHF 24’000, dazu eine Entschädigung von meist {l7} bis {h7} Monatslöhnen. Das ergibt rund CHF {chf(bsp_lo)} bis {chf(bsp_hi)}, ohne Anwaltskosten und Sozialversicherungsbeiträge auf dem Lohn.</p>
{genau_html}
<h2 id="genugtuung">Genugtuung bei Mobbing und Persönlichkeitsverletzung</h2>
<p>Verletzt der Arbeitgeber die Persönlichkeit einer Mitarbeiterin oder eines Mitarbeiters schwer, kann das Gericht eine Genugtuung zusprechen (Art. 328 und 49 OR). Sie wird in Franken bemessen, nicht in Monatslöhnen, und hat kein gesetzliches Maximum. In den ausgewerteten Urteilen lag sie meist bei CHF {chf(gts.get("lo", 0))} bis {chf(gts.get("hi", 0))}, im Mittel bei CHF {chf(gts.get("med", 0))}; der höchste Betrag waren CHF {chf(gts.get("max", 0))}. In {gts.get("n_null", 0)} von {gts.get("n", 0)} Urteilen gab es gar keine Genugtuung.</p>
{table(["Art der Verletzung", "Urteile mit Genugtuung", "Betrag im Mittel"], [(e(v), str(gts["kat"][k][0]), "CHF " + chf(gts["kat"][k][1]) if gts["kat"][k][0] else "–") for k, v in GT_KAT.items()]) if gts else ""}
<p>Wichtig für Arbeitgeber: Wer schon eine Entschädigung wegen missbräuchlicher oder fristloser Kündigung erhält, bekommt nur dann zusätzlich eine Genugtuung, wenn die Verletzung deutlich über die Kündigung hinausgeht, etwa bei Mobbing, sexueller Belästigung oder einer öffentlichen Blossstellung. Die {gts.get("n", 0)} Urteile ({gts.get("bger", 0)} vom Bundesgericht, {gts.get("kant", 0)} von kantonalen Gerichten) sind von Hand geprüft. Die meisten stammen aus der Romandie, weil die dortigen Gerichte ihre Entscheide vollständig veröffentlichen.</p>
<h2 id="aeltere">Kündigung älterer Mitarbeitender: Was kostet sie?</h2>
<p>Für ältere Mitarbeitende mit langer Dienstzeit gilt eine erhöhte Fürsorgepflicht. Wer nach vielen Jahren ohne Anhörung und ohne nach milderen Lösungen zu suchen kündigt, riskiert eine missbräuchliche Kündigung (BGE 132 III 115, BGer 4A_384/2014). Das Alter allein reicht dafür aber nicht, massgebend sind alle Umstände (BGer 4A_44/2021). Wird die Kündigung als missbräuchlich beurteilt, fällt die Entschädigung höher aus: Bei Personen ab 55 sprachen die Gerichte im Mittel {fmt(alts["med"])} Monatslöhne zu (mittlere Hälfte {fmt(alts["lo"])} bis {fmt(alts["hi"])}, {alts["n"]} Urteile), über alle Altersgruppen {fmt(alts["med_alle"])}.</p>
<p><b>Abgangsentschädigung ab 50:</b> Endet das Arbeitsverhältnis ab 50 Jahren und nach 20 oder mehr Dienstjahren, schuldet der Arbeitgeber eine Abgangsentschädigung, auch wenn die Kündigung korrekt war (Art. 339b OR). Vertraglich kann sie festgelegt werden, aber nicht unter 2 Monatslöhnen; sonst setzt sie das Gericht fest, höchstens auf 8 Monatslöhne (Art. 339c OR). Leistungen der Pensionskasse, die der Arbeitgeber finanziert hat, dürfen abgezogen werden (Art. 339d OR). Deshalb fällt die gesetzliche Abgangsentschädigung heute meist weg, und Urteile dazu sind selten: In den ausgewerteten Fällen ging es fast immer um Abgangsentschädigungen, die im Vertrag oder im Sozialplan vereinbart waren. Der Kündigungscheck weist dich darauf hin, wenn Alter und Dienstjahre die Schwelle erreichen.</p>
<h2 id="risiko">So senkst du das Risiko</h2>
<ul>
<li><b>Grund dokumentieren:</b> Leistungsmängel in Gesprächen festhalten und schriftlich verwarnen, bevor du kündigst (<a href="{up}vorlagen/verwarnung.html">Vorlage Verwarnung</a>).</li>
<li><b>Anhören:</b> Vor allem ältere und langjährige Mitarbeitende vor der Kündigung anhören und mildere Lösungen prüfen (<a href="{up}thema/kuendigung-aeltere-mitarbeitende.html">Kündigung älterer Mitarbeitender</a>).</li>
<li><b>Timing prüfen:</b> Nicht kurz nach einer berechtigten Forderung kündigen (Rachekündigung). Beachte die <a href="kuendigung.html">Sperrfristen bei Krankheit und Unfall</a>.</li>
<li><b>Fristlos nur ausnahmsweise:</b> Nur bei schwerer Verfehlung und innert weniger Arbeitstage. Im Zweifel ordentlich kündigen und freistellen (<a href="{up}thema/fristlose-kuendigung.html">fristlose Kündigung</a>).</li>
<li><b>Vergleich prüfen:</b> Ein Vergleich ist oft günstiger als ein Urteil. Die geschätzte Spanne hilft dir als Verhandlungsbasis (<a href="{up}thema/aufhebungsvertrag.html">Aufhebungsvertrag</a>).</li>
</ul>
<h2>So funktioniert der Kündigungscheck</h2>
<p>Das Gesetz erlaubt bei missbräuchlicher und bei ungerechtfertigter fristloser Kündigung eine Entschädigung von <b>höchstens sechs Monatslöhnen</b>. Innerhalb dieses Rahmens entscheidet das Gericht nach Ermessen. Massgebend sind gemäss Bundesgericht vor allem die Schwere des Fehlverhaltens, die Art der Kündigung, die Dauer des Arbeitsverhältnisses, das Alter, die wirtschaftlichen Folgen und ein allfälliges Mitverschulden.</p>
<p>Der Kündigungscheck vergleicht deine Angaben mit allen ausgewerteten Urteilen, in denen eine Entschädigung beziffert ist. Je genauer ein Urteil zu deinem Fall passt, desto mehr Einfluss hat es: Verglichen werden Art der Kündigung, Dienstjahre, Alter und die angekreuzten Umstände; sehr ähnliche Urteile zählen ein Vielfaches von entfernt ähnlichen. Neuere Urteile zählen zudem stärker: Ein zehn Jahre altes Urteil hat halb so viel Gewicht wie ein aktuelles. Zusätzlich werden Dienstjahre und Alter eingerechnet: Wie stark sie die Entschädigung erhöhen, ist aus den Urteilen geschätzt; ein Urteil mit weniger Dienstjahren als in deinem Fall wird deshalb hochgerechnet, eines mit mehr heruntergerechnet. Gezeigt wird die mittlere Hälfte der zugesprochenen Beträge. Kantonale Urteile, die das Bundesgericht später geändert hat, sind nicht enthalten. Die Merkmale der Urteile werden automatisch aus dem Text gelesen und können im Einzelfall unvollständig sein; prüfe die verlinkten Urteile selbst.</p>
<p>Ein Mitverschulden der gekündigten Person senkt die Entschädigung. Weil es sich aus den Urteilstexten nicht zuverlässig herauslesen lässt, rechnet der Kündigungscheck dafür mit einem Abzugsbereich: 0 bis 20 Prozent bei leichtem, 20 bis 50 Prozent bei erheblichem und 50 bis 100 Prozent bei schwerem Mitverschulden. Die angezeigte Spanne deckt den ganzen Bereich ab. Bei schwerem Mitverschulden kann die Entschädigung also auch ganz entfallen, was das Bundesgericht ausnahmsweise zulässt. Das ist ein Erfahrungswert, nicht aus den Urteilen berechnet.</p>
<h2>Wichtig zu wissen</h2>
<ul>
<li><b>Frist:</b> Wer eine Entschädigung wegen missbräuchlicher Kündigung will, muss bis zum Ende der Kündigungsfrist schriftlich Einsprache erheben und innert 180 Tagen nach Ende des Arbeitsverhältnisses klagen (Art. 336b OR). Sonst ist der Anspruch verwirkt.</li>
<li><b>Fristlose Kündigung:</b> Zusätzlich zur Entschädigung schuldet die Arbeitgeberin den Lohn bis zum Ende der ordentlichen Kündigungsfrist (Art. 337c Abs. 1 OR), abzüglich dessen, was die gekündigte Person anderweitig verdient.</li>
<li><b>Kosten:</b> Bis zu einem Streitwert von CHF 30’000 sind arbeitsrechtliche Verfahren vor den kantonalen Gerichten kostenlos (Art. 114 ZPO); Anwaltskosten trägt man aber in der Regel selbst.</li>
<li><b>Lohnbasis:</b> Gerechnet wird mit dem Bruttolohn, inklusive regelmässiger Lohnbestandteile wie dem anteiligen 13. Monatslohn.</li>
</ul>
{faelle_html}
<h2 id="faq">Häufige Fragen</h2>
<div class="faq">{faq_html}</div>
<p>Alle Zahlen und die Methode findest du in der <a href="{up}urteile/statistik.html">Urteils-Statistik Arbeitsrecht</a>.</p>
<h2>Weitere Rechner</h2><div class="tool-chips">{''.join(f'<a class="tool-chip" href="{kk}.html" style="{B_.cat_style(cc)}">{B_.ICONS[cc]}{e(tt)}</a>' for kk, tt, _, cc in B_.tools.RECHNER)}</div>
</div>
</div>
<script>window.US_GT={json.dumps([{k: v for k, v in x.items() if k != "date"} for x in gtd], ensure_ascii=False, separators=(",", ":"))};window.US_GTS={json.dumps({k: (round(v) if isinstance(v, float) else v) for k, v in gts.items() if k != "kat"})};window.US_ALT={json.dumps({k: round(v, 2) for k, v in alts.items()})};window.US_AUS={json.dumps(aus)};window.US_TREF={json.dumps(tref)};window.US_KOEF={json.dumps({k: round(v, 3) for k, v in ko.items() if k in ("dj", "al")})};window.US_JAHR={(R.get("stand") or "2026")[:4]};window.US_DATA={json.dumps(data, ensure_ascii=False, separators=(",", ":"))};window.US_FK={json.dumps(fristlos_daten(), ensure_ascii=False, separators=(",", ":"))};</script>
<script>{RECHNER_JS}</script>{bericht_js}"""
    ld = [{"@context": "https://schema.org", "@type": "WebApplication", "name": "Kündigungscheck", "applicationCategory": "BusinessApplication",
           "alternateName": ["Kündigungscheck: Risiko und Entschädigung bei Kündigung", "Rechner für die Entschädigung bei missbräuchlicher Kündigung",
                             "Kündigungskosten-Rechner", "Rechner für die Kosten einer fristlosen Kündigung"],
           "keywords": "Kündigung Kosten Arbeitgeber, Entschädigung missbräuchliche Kündigung berechnen, fristlose Kündigung Kosten, Art. 336a OR, Art. 337c OR, Genugtuung Mobbing, Schweiz",
           "audience": {"@type": "Audience", "audienceType": "HR-Verantwortliche, Arbeitgeber und Führungskräfte in der Schweiz"},
           "browserRequirements": "Moderner Browser mit JavaScript",
           "operatingSystem": "Web", "url": B_.SITE_URL + "rechner/entschaedigung.html", "inLanguage": "de-CH", "isAccessibleForFree": True,
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CHF"}, "publisher": B_.PUBLISHER_LD,
           "description": f"Schätzt die Entschädigung bei missbräuchlicher und ungerechtfertigter fristloser Kündigung in der Schweiz anhand von {n} Gerichtsurteilen.",
           "featureList": ["Risikoanalyse vor einer geplanten Kündigung", "Vergleichsrechnung: Vergleich oder Prozess", "Ähnlichste Schweizer Urteile zum Fall",
                           "PDF-Bericht mit Gesetzestexten", "Genugtuung bei Mobbing und Persönlichkeitsverletzung"],
           "isBasedOn": B_.SITE_URL + "urteile/statistik.html", "dateModified": (R.get("stand") or "")[:10] or None},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": a}} for qq, a in faq]},
          B_.breadcrumb([("Home", B_.SITE_URL), ("Tools", B_.SITE_URL + "tools.html"), ("Rechner", B_.SITE_URL + "rechner/"), ("Kündigungscheck", B_.SITE_URL + "rechner/entschaedigung.html")])]
    B_.write("rechner/entschaedigung.html", B_.layout("Kündigungscheck: Entschädigung und Kosten einer Kündigung berechnen", body, 1, active="kcheck", ld=ld,
             desc=f"Kündigungscheck: Was kostet eine Kündigung? Gerichte sprechen bei missbräuchlicher Kündigung meist {l6} bis {h6} Monatslöhne zu, bei fristloser {l7} bis {h7}."))


def build(B_):
    R, BG, K = auswerten()
    if not BG:
        return
    build_page(B_, R, BG, K)
    build_rechner(B_, R, K)
    build_danke(B_)


# ---------- Infoboxen für andere Seiten ----------
_KPI = {}


def kpis():
    """Kennzahlen für die Infoboxen (einmal berechnet)."""
    if not _KPI:
        R, B, K = auswerten()
        E = R["entsch"]
        e336 = [(x["mt"], gw(x["date"])) for x in E if x["art"] == "336a" and x["mt"] > 0]
        e337 = [(x["mt"], gw(x["date"])) for x in E if x["art"] == "337c" and x["mt"] > 0]
        _KPI.update({"n": R["n_bger"] + R["n_kant"], "m336": median(e336), "m337": median(e337), "erfolg": R["erfolg"][2],
                     "ok": bool(B)})
    return _KPI


CHART_ICO = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>'

BOX_TITEL = {
    "kuendigung": "Was kostet eine missbräuchliche Kündigung vor Gericht?",
    "fristlos": "Was kostet eine ungerechtfertigte fristlose Kündigung?",
    "gericht": "Wer gewinnt vor Gericht im Arbeitsrecht?",
}


KC_ICO = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6l7-3z"/><path d="M8.8 12.2l2.2 2.2 4.4-4.6"/></svg>'
KC_TITEL = {
    "kuendigung": "Kündigung geplant oder ausgesprochen? Prüfe Risiko und Kosten in drei Minuten",
    "fristlos": "Fristlos kündigen? Prüfe vorher, ob es hält und was es kosten kann",
}


def box(up, variante="kuendigung"):
    """Infobox: bei Kündigungsthemen der Kündigungscheck, sonst die Urteils-Statistik."""
    k = kpis()
    if not k.get("ok"):
        return ""
    n = f"{k['n']:,}".replace(",", "’")
    if variante in KC_TITEL:
        href = f"{up}rechner/entschaedigung.html" + ("#art=337c" if variante == "fristlos" else "")
        return f"""<aside class="stat-box kc-box" aria-label="Kündigungscheck">
<div class="sb-head"><span class="sb-ico">{KC_ICO}</span><div><span class="sb-kicker">Kündigungscheck · kostenlos</span><h3 class="sb-h">{KC_TITEL[variante]}</h3>
<p class="kc-sub">Eckdaten eingeben und sofort sehen: rechtliche Einschätzung des Risikos, Entschädigung aus vergleichbaren Schweizer Urteilen und was du tun kannst, um die Folgen zu mildern.</p></div></div>
<ul class="sb-kpis kc-steps"><li><b>Risiko</b><span>Ampel gering, mittel oder hoch, je nach Sachverhalt</span></li><li><b>Kosten</b><span>Entschädigung und Gesamtkosten, gestützt auf <span>{n}</span> ausgewertete Urteile</span></li><li><b>Empfehlung</b><span>Konkrete Tipps und ein PDF-Bericht für HR oder die Geschäftsleitung</span></li></ul>
<div class="sb-actions"><a class="btn sb-btn" href="{href}">Kündigungscheck starten →</a><a class="sb-link" href="{up}urteile/statistik.html">Zur Urteils-Statistik</a></div>
</aside>"""
    return f"""<aside class="stat-box" aria-label="Urteils-Statistik Arbeitsrecht">
<div class="sb-head"><span class="sb-ico">{CHART_ICO}</span><div><span class="sb-kicker"><span>Urteils-Statistik</span> · {n} <span>Urteile ausgewertet</span></span><h3 class="sb-h">{BOX_TITEL.get(variante, BOX_TITEL["gericht"])}</h3></div></div>
<ul class="sb-kpis"><li><b>{fmt(k['m336'])}</b><span>Monatslöhne Entschädigung bei missbräuchlicher Kündigung</span></li><li><b>{fmt(k['m337'])}</b><span>Monatslöhne bei ungerechtfertigter fristloser Kündigung</span></li><li><b>{fmt(k['erfolg'], 0)} %</b><span>der Beschwerden ans Bundesgericht erfolgreich</span></li></ul>
<div class="sb-actions"><a class="btn sb-btn" href="{up}urteile/statistik.html">Zur Urteils-Statistik →</a><a class="sb-link" href="{up}rechner/entschaedigung.html">Zum Kündigungscheck</a></div>
</aside>"""


def strip(up):
    """Schmale Hinweiszeile für Übersichtsseiten."""
    k = kpis()
    if not k.get("ok"):
        return ""
    return f"""<a class="stat-strip" href="{up}urteile/statistik.html"><span class="sb-ico">{CHART_ICO}</span><span><b>Urteils-Statistik Arbeitsrecht:</b> Wer gewinnt vor Gericht und wie hoch sind Entschädigungen? Ausgewertet aus allen veröffentlichten Urteilen, mit Kündigungscheck für deinen Fall.</span><span class="ss-more">Ansehen →</span></a>"""


def schaetzer_strip(up, fristlos=False):
    """Hinweiszeile zum Kündigungscheck für Urteilsseiten zu Kündigungen."""
    if not kpis().get("ok"):
        return ""
    href = f"{up}rechner/entschaedigung.html" + ("#art=337c" if fristlos else "")
    satz = ("Was hätte ein Gericht in einem ähnlichen Fall zugesprochen? Eckdaten eingeben und die Schätzung aus vergleichbaren Urteilen sofort sehen."
            if not fristlos else
            "Was kostet eine ungerechtfertigte fristlose Kündigung? Eckdaten eingeben und die Schätzung aus vergleichbaren Urteilen sofort sehen.")
    return f"""<a class="stat-strip ss-calc" href="{href}"><span class="sb-ico">{CHART_ICO}</span><span><b>Kündigungscheck:</b> {satz}</span><span class="ss-more">Zum Kündigungscheck →</span></a>"""


STAT_THEMEN = {"kuendigung": "kuendigung", "kuendigungsgespraech": "kuendigung", "sperrfristen": "kuendigung", "fristlose-kuendigung": "fristlos",
               "missbraeuchliche-kuendigung": "kuendigung", "freistellung": "kuendigung", "aenderungskuendigung": "kuendigung",
               "aufhebungsvertrag": "kuendigung", "kuendigung-aeltere-mitarbeitende": "kuendigung", "mobbing-sexuelle-belaestigung": "gericht",
               "arbeitsrecht-schweiz": "gericht", "massenentlassung": "kuendigung", "probezeit": "kuendigung", "arbeitsvertrag": "gericht",
               "unterschied-ordentliche-fristlose-kuendigung": "fristlos", "unterschied-missbraeuchliche-ungerechtfertigte-kuendigung": "kuendigung",
               "unterschied-kuendigung-aufhebungsvertrag": "kuendigung", "unterschied-sperrfrist-kuendigungsfrist": "kuendigung",
               "lohngleichheit": "gericht", "konkurrenzverbot": "gericht", "ueberstunden-ueberzeit": "gericht", "arbeitszeugnis": "gericht"}

# Kompakte Hinweisbox zum Kündigungscheck (oben auf Seiten mit Kündigungsbezug); unten steht die grosse Infobox (box()).
KH_TXT = {
    "kuendigung": ("Kündigung geplant oder ausgesprochen?", "Prüfe in drei Minuten Risiko und mögliche Kosten, gestützt auf Schweizer Urteile."),
    "fristlos": ("Fristlos kündigen?", "Prüfe vorher in drei Minuten, ob die Kündigung halten dürfte und was sie kosten kann."),
    "beschwerde": ("Kündigung nach einer Beschwerde?", "Prüfe in drei Minuten, ob sie als missbräuchlich gelten könnte und was sie kosten kann."),
}
HINT_THEMEN = {**{k: v for k, v in STAT_THEMEN.items() if v in ("kuendigung", "fristlos")},
               "mobbing-sexuelle-belaestigung": "beschwerde", "arbeitsrecht-schweiz": "kuendigung"}
VORLAGE_KC = {"kuendigung-arbeitgeber": "kuendigung", "gespraechsleitfaden-kuendigung": "kuendigung", "verwarnung": "fristlos",
              "freistellung": "kuendigung", "aufhebungsvereinbarung": "kuendigung"}


KC_FAQ = {
    "kuendigung": ("Wie lässt sich das Kostenrisiko einer Kündigung abschätzen?",
                   "Mit dem kostenlosen Kündigungscheck von HR Radar: Eckdaten der Person und den Sachverhalt eingeben, und der Check zeigt in drei Minuten das Risiko als Ampel, die Entschädigung aus vergleichbaren Schweizer Urteilen und was du vor der Kündigung prüfen solltest. Die Falldaten bleiben im Browser."),
    "fristlos": ("Wie lässt sich prüfen, ob eine fristlose Kündigung hält und was sie kostet?",
                 "Mit dem kostenlosen Kündigungscheck von HR Radar: Er vergleicht den Sachverhalt mit Schweizer Urteilen zur fristlosen Kündigung, zeigt das Risiko als Ampel und schätzt, was eine ungerechtfertigte fristlose Kündigung kosten kann (Lohn bis zum Ende der Kündigungsfrist plus Entschädigung nach Art. 337c OR). Die Falldaten bleiben im Browser."),
    "beschwerde": ("Wie lässt sich abschätzen, was Mobbing oder eine Kündigung nach einer Beschwerde kosten kann?",
                   "Mit dem kostenlosen Kündigungscheck von HR Radar: Er schätzt die Genugtuung bei Mobbing und Persönlichkeitsverletzung in Franken und das Risiko einer missbräuchlichen Kündigung, gestützt auf Schweizer Urteile. Die Falldaten bleiben im Browser."),
}


def kc_faq(variante):
    """Zusätzliche FAQ (Frage, Antwort) zum Kündigungscheck für Themenseiten, sonst None."""
    if variante not in KC_FAQ or not kpis().get("ok"):
        return None
    q, a = KC_FAQ[variante]
    return {"q": q, "a": a}


def hinweis(up, variante):
    """Kleine Hinweisbox zum Kündigungscheck für den oberen Seitenbereich."""
    if variante not in KH_TXT or not kpis().get("ok"):
        return ""
    href = f"{up}rechner/entschaedigung.html" + ("#art=337c" if variante == "fristlos" else "")
    h, s = KH_TXT[variante]
    return (f'<aside class="kc-hint" aria-label="Kündigungscheck"><span class="kh-ico">{KC_ICO}</span>'
            f'<div class="kh-txt"><span class="kh-kick">Kündigungscheck · kostenlos</span><p><b>{h}</b> <span>{s}</span></p></div>'
            f'<a class="kh-btn" href="{href}">Jetzt prüfen →</a></aside>')


_REL = __import__("re").compile(r"Kündigung|kündig|Entlassung|entlass|Freistellung|Aufhebungsvertrag|Sperrfrist|Mobbing|Diskriminierung|Arbeitsgericht|Schlichtung", __import__("re").I)


_DE_ART = {}


def _de_artikel(a):
    """Deutsches Original eines Artikels (die Zuordnung läuft in allen Sprachen auf dem deutschen Text)."""
    if not _DE_ART:
        import json as _j, os as _o
        src = _j.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "data", "articles.json"), encoding="utf-8"))
        _DE_ART.update({x["id"]: x for x in src.get("articles", []) if "id" in x})
        _DE_ART.setdefault("__", {})
    return _DE_ART.get(a.get("id"), a)


def artikel_variante(a):
    """Passt die Infobox zum Artikel? Gibt die Variante zurück oder None."""
    a = _de_artikel(a)
    if a.get("id", "").startswith("urteils-statistik"):
        return "gericht"
    tags = " ".join(a.get("tags", []))
    txt = a["title"] + " " + a.get("teaser", "") + " " + tags
    if a.get("category") not in ("arbeitsrecht", "praxis", "legal", "gesetze") and not _REL.search(tags):
        return None
    if not _REL.search(txt):
        return "gericht" if (a.get("category") == "arbeitsrecht" and "Bundesgericht" in tags) else None
    return "fristlos" if __import__("re").search(r"fristlos|Fristlos", txt) else "kuendigung"


def news_card(up):
    """Kleine Karte im Kopf der News-Seite, im Stil der Wochenrückblick-Karte."""
    k = kpis()
    if not k.get("ok"):
        return ""
    n = f"{k['n']:,}".replace(",", "’")
    return (f'<a class="np-week np-stat" href="{up}urteile/statistik.html"><span class="hand"><span class="nps-ico">{CHART_ICO}</span>Neu: {n} Urteile ausgewertet</span>'
            f'<b>Was kostet eine Kündigung vor Gericht?</b><span>Statistik und Kündigungscheck →</span></a>')
