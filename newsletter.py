"""Newsletter-Bausteine für HR Radar: Ausgaben jeden Dienstag, Eilmeldungen, Versand-Ausgang.

Die E-Mails werden über Brevo verschickt (siehe send_newsletter.py und .github/workflows/newsletter.yml).
Die Themenwahl wird über Kontakt-Attribute in Brevo umgesetzt (THEMA_<RUBRIK> = true/false, EILMELDUNG = true/false):
Jede Rubrik ist in der E-Mail in einen Brevo-Bedingungsblock {% if contact.THEMA_... %} gepackt.
"""
import html
import json
import os
import re
from datetime import date, datetime, timedelta

e = html.escape
ATTR = {
    "arbeitsrecht": "THEMA_ARBEITSRECHT",
    "gesetze": "THEMA_GESETZE",
    "lohn": "THEMA_LOHN",
    "arbeitsmarkt": "THEMA_ARBEITSMARKT",
    "gesundheit": "THEMA_GESUNDHEIT",
    "digital": "THEMA_DIGITAL",
    "praxis": "THEMA_PRAXIS",
    "legal": "THEMA_LEGAL",
}
ALERT_ATTR = "EILMELDUNG"
SUPPORT_URL = ""  # wird von write_outbox aus data/articles.json (site.support_url) gesetzt
MAX_AGE_DAYS = 3  # ältere, nicht versendete Ausgaben werden nicht mehr verschickt


INK, MUTED, LINE, CORAL, SUN, SUN_SOFT, LILAC, BG = "#2b2540", "#6b6580", "#ece8f2", "#d9452f", "#ffd76e", "#fff4d1", "#ddd3ff", "#f4f2f7"
DARK = "#1f1a2e"  # Kopf wie das Titelbild der Website (seit 24.12.2026)
SERIF = "'Inter Tight','Inter','Helvetica Neue',Helvetica,Arial,sans-serif"  # Titelschrift (Name historisch)
SANS = "'Inter','Helvetica Neue',Helvetica,'Segoe UI',Arial,sans-serif"


def _btn(url, label, color=INK):
    return f'<a href="{url}" style="display:inline-block;background:{color};color:#ffffff;text-decoration:none;font-weight:800;padding:13px 24px;border-radius:999px;font-family:{SANS};font-size:15px;">{label}</a>'


def _rubric_head(title, color, soft):
    return f'<span style="display:inline-block;background:{soft};color:{color};font-family:{SANS};font-weight:800;font-size:12px;letter-spacing:.06em;text-transform:uppercase;padding:6px 14px;border-radius:999px;">{e(title)}</span>'


def kurz(t, n=120):
    """Vorschautext für das Postfach: höchstens n Zeichen, an einer Wortgrenze gekürzt."""
    t = (t or "").strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:–-") + " …"


def _shell(site_name, site_url, preheader, inner, footer_extra="", unsubscribe=True, footer_text="Die Beiträge fassen öffentlich zugängliche Quellen zusammen und ersetzen keine Rechtsberatung."):
    logo = f"{site_url}assets/og/logo.png"
    links = " &nbsp;·&nbsp; ".join(
        f'<a href="{site_url}{href}" style="color:{INK};text-decoration:none;font-weight:700;">{label}</a>'
        for href, label in (("news.html", "News"), ("aenderungen.html", "Das ändert sich"), ("tools.html", "Tools"), ("karriere.html", "Karriere")))
    unsub = f' &nbsp;·&nbsp; <a href="{{{{ unsubscribe }}}}" style="color:{MUTED};">Newsletter abbestellen</a>' if unsubscribe else ""
    return f"""<!DOCTYPE html><html lang="de-CH"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><title>{e(site_name)}</title>
<link href="{site_url}assets/email-fonts.css" rel="stylesheet">
<style>@media (max-width:640px){{.pad{{padding-left:20px!important;padding-right:20px!important}}.h1{{font-size:26px!important}}.h2{{font-size:22px!important}}.cardpad{{padding:18px 16px 20px!important}}.hide-sm{{display:none!important}}}}</style></head>
<body style="margin:0;padding:0;background:{BG};">
<span style="display:none;max-height:0;overflow:hidden;opacity:0;">{e(preheader)}</span>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{BG};"><tr><td align="center" style="padding:28px 12px;">
<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="max-width:640px;width:100%;">
<tr><td style="background:{DARK};border-radius:22px 22px 0 0;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td class="pad" style="padding:22px 0 22px 30px;vertical-align:middle;">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td style="vertical-align:middle;padding-right:12px;"><a href="{site_url}"><img src="{logo}" width="42" height="42" alt="" style="display:block;border:0;"></a></td>
<td style="vertical-align:middle;"><a href="{site_url}" style="text-decoration:none;"><div style="font-family:{SERIF};font-size:23px;font-weight:800;letter-spacing:-.01em;color:#ffffff;line-height:1.1;">{e(site_name)}</div>
<div style="font-family:{SANS};font-size:13px;font-weight:600;color:#b9b2cc;line-height:1.4;margin-top:2px;">Was HR heute wissen muss</div></a></td></tr></table></td>
<td class="hide-sm" align="right" style="vertical-align:bottom;padding:0;font-size:0;line-height:0;"><img src="{site_url}assets/og/newsletter-ordner.png" width="230" height="96" alt="" style="display:block;border:0;border-radius:0 22px 0 0;"></td>
</tr></table></td></tr>
<tr><td style="background:#ffffff;border-radius:0 0 22px 22px;overflow:hidden;border:1px solid {LINE};border-top:0;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td class="pad" style="padding:30px 36px 34px;font-family:{SANS};font-size:16px;line-height:1.65;color:{INK};">
{inner}</td></tr></table>
</td></tr>
<tr><td class="pad" style="padding:22px 12px 0;font-family:{SANS};font-size:14px;line-height:1.6;color:{INK};text-align:center;">{links}</td></tr>
<tr><td class="pad" style="padding:12px 24px 8px;font-family:{SANS};font-size:12px;line-height:1.65;color:{MUTED};text-align:center;">
{footer_text}{footer_extra}<br>
<a href="{site_url}" style="color:{MUTED};">hr-radar.ch</a>{unsub}
</td></tr></table></td></tr></table></body></html>"""


def _item(a, site_url, cats, color, first=False):
    url = f"{site_url}artikel/{a['id']}.html"
    eff = f' · gilt ab {a["effective"][8:10]}.{a["effective"][5:7]}.{a["effective"][:4]}' if a.get("effective") else ""
    border = "" if first else f"border-top:1px solid {LINE};"
    return f"""<tr><td style="padding:16px 0;{border}">
<div style="font-family:{SANS};font-size:12px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:{color};">{e(cats[a['category']][1])}{eff}</div>
<a href="{url}" style="display:block;font-family:{SERIF};font-size:20px;font-weight:700;color:{INK};text-decoration:none;line-height:1.3;margin:4px 0 6px;">{e(a['title'])}</a>
<div style="color:#4a4560;font-size:15px;">{e(a['teaser'])}</div>
<a href="{url}" style="display:inline-block;margin-top:6px;color:{CORAL};font-weight:800;text-decoration:none;font-size:14px;">Weiterlesen →</a></td></tr>"""


def issue_items(articles, issue_date, days=7):
    start = (datetime.strptime(issue_date, "%Y-%m-%d") - timedelta(days=days)).date().isoformat()
    return [a for a in articles if start <= a["published"] <= issue_date and a.get("type") != "entwurf"]


WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]


def _long_date(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{WEEKDAYS[d.weekday()]}, {d.day}. {MONTHS[d.month - 1]} {d.year}"


def _short_date(iso):
    return f"{iso[8:10]}.{iso[5:7]}.{iso[:4]}"


def _reading_time(a):
    words = len(" ".join([a.get("summary", "")] + [s.get("p", "") for s in a.get("sections", [])] + a.get("takeaways", [])).split())
    return max(2, round(words / 200))


def _first_tip(a):
    if not a.get("takeaways"):
        return "", ""
    label = "Das heisst für Legal" if a["category"] == "legal" else "Das heisst für HR"
    tip = re.sub(r"^\s*Das heisst für (HR|Legal):\s*", "", a["takeaways"][0]).strip()
    return label, (tip[:1].upper() + tip[1:]) if tip else ""


def _pick_lead(items):
    """Top-Thema der Ausgabe: wie auf der Startseite ein «featured»-Beitrag, sonst ein Hintergrundartikel,
    sonst der neueste Beitrag. Legal-Beiträge sind nie Top-Thema (ausser es gibt nur Legal)."""
    cand = [a for a in items if a["category"] != "legal"] or items
    if not cand:
        return None
    return (next((a for a in cand if a.get("featured")), None)
            or next((a for a in cand if a.get("type") == "hintergrund"), None)
            or cand[0])


_SENT_END = re.compile(r"(?<!\d)(?<!\bz\.B)(?<!\bbzw)(?<!\bca)(?<!\bArt)[.!?»]?[.!?](?=\s+[A-ZÄÖÜ«]|\s*$)")


def _sentences(text):
    text = (text or "").strip()
    out, start = [], 0
    for m in _SENT_END.finditer(text):
        out.append(text[start:m.end()].strip())
        start = m.end()
    if start < len(text):
        out.append(text[start:].strip())
    return [x for x in out if x]


def _short(text, max_chars=170):
    """Kurze Übersicht: erster Satz des Teasers (mind. ca. 60 Zeichen), notfalls gekürzt."""
    sents = _sentences(text)
    first = ""
    for x in sents:
        first = (first + " " + x).strip()
        if len(first) >= 60:
            break
    if len(first) > max_chars:
        first = first[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + " …"
    return first


def _intro(text, max_sentences=2):
    return " ".join(_sentences(text)[:max_sentences])


def _top_card(a, site_url, cats, palette):
    color, soft = palette[a["category"]]
    url = f"{site_url}artikel/{a['id']}.html"
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:22px 0 0;background:{soft};border-radius:16px;border-collapse:separate;">
<tr><td width="12" style="width:12px;background:{color};border-radius:16px 0 0 16px;font-size:0;line-height:0;">&nbsp;</td>
<td class="cardpad" style="padding:16px 22px 20px;">
<div style="font-family:{SANS};font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:{color};margin:0 0 8px;"><span style="display:inline-block;background:{SUN};color:{INK};padding:3px 10px;border-radius:999px;margin-right:8px;">Top-Thema</span>{e(cats[a['category']][1])}</div>
<a href="{url}" class="h2" style="display:block;font-family:{SERIF};font-size:22px;font-weight:700;color:{INK};text-decoration:none;line-height:1.25;margin:0 0 6px;">{e(a['title'])}</a>
<div style="font-family:{SANS};font-size:15px;line-height:1.5;color:{MUTED};">{e(_short(a['teaser']))} <a href="{url}" style="color:{color};font-weight:800;text-decoration:none;white-space:nowrap;">Weiterlesen →</a></div></td></tr></table>"""


def _entry(a, site_url, first=False, top=False):
    url = f"{site_url}artikel/{a['id']}.html"
    border = "" if first else f"border-top:1px solid {LINE};"
    pill = f'<div style="margin:0 0 6px;"><span style="display:inline-block;background:{SUN};color:{INK};font-family:{SANS};font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;padding:3px 10px;border-radius:999px;">Top-Thema</span></div>' if top else ""
    size = 21 if top else 18
    return f"""<tr><td style="padding:14px 0;{border}">{pill}
<a href="{url}" style="display:block;font-family:{SERIF};font-size:{size}px;font-weight:700;color:{INK};text-decoration:none;line-height:1.3;margin:0 0 4px;">{e(a['title'])}</a>
<div style="font-family:{SANS};font-size:15px;line-height:1.5;color:{MUTED};">{e(_short(a['teaser']))} <a href="{url}" style="color:{CORAL};font-weight:800;text-decoration:none;white-space:nowrap;">Weiterlesen →</a></div></td></tr>"""


def _rubric_block(k, group, site_url, cats, palette):
    color, soft = palette[k]
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:24px 0 0;">
<tr><td style="padding:0 0 8px;border-bottom:2px solid {LINE};font-family:{SANS};font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:{color};"><span style="display:inline-block;width:6px;height:16px;border-radius:2px;background:{color};margin-right:9px;vertical-align:-3px;"></span>{e(cats[k][1])}</td></tr>
{"".join(_entry(a, site_url, i == 0) for i, a in enumerate(group))}</table>"""


def _hook(issue):
    """Aufhänger: kurzer, gern augenzwinkernder Wochenrückblick (issue["aufhaenger"]), ersetzt die nüchterne Einleitung."""
    text = (issue.get("aufhaenger") or "").strip()
    if not text:
        return ""
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{SUN_SOFT};border-radius:18px;border-collapse:separate;"><tr><td class="cardpad" style="padding:16px 22px 18px;">
<div style="font-family:{SANS};font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:{CORAL};margin:0 0 6px;">Die Woche mit einem Augenzwinkern</div>
<div style="font-family:{SANS};font-size:15px;line-height:1.65;color:{INK};">{e(text)}</div></td></tr></table>"""


def build_issue_html(issue, articles, cats, palette, order, site_name, site_url, upcoming, personalized=True):
    """Kompakte Ausgabe: Titel, kurzes Editorial, Top-Thema, pro gewählter Rubrik höchstens 3 Beiträge
    (je Titel, ein Satz Übersicht, Weiterlesen)."""
    items = issue_items(articles, issue["date"])
    lead = next((a for a in items if a["id"] == issue.get("lead")), None) or _pick_lead(items)
    rest = [a for a in items if a is not lead]
    top = _top_card(lead, site_url, cats, palette) if lead else ""
    sections = ""
    for k in order:
        group = [a for a in rest if a["category"] == k][:3]
        if not group:
            continue
        block = _rubric_block(k, group, site_url, cats, palette)
        sections += f"{{% if contact.{ATTR[k]} %}}{block}{{% endif %}}" if personalized else block
    intro = _intro(issue.get("intro", ""))
    d = issue["date"]
    inner = f"""<div style="font-family:{SANS};font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:{CORAL};">Der HR-Newsletter &nbsp;·&nbsp; {e(issue['label'])}</div>
<h1 class="h1" style="font-family:{SERIF};font-size:28px;line-height:1.2;font-weight:700;margin:8px 0 10px;color:{INK};">{e(issue.get('title') or 'Die wichtigsten HR-News der Woche')}</h1>
{_hook(issue) or f'<p style="margin:0;color:{MUTED};font-size:15px;line-height:1.55;">{e(intro)}</p>'}
{top}
{sections}
<p style="margin:30px 0 0;text-align:center;">{_btn(site_url, 'Alle Beiträge auf HR Radar')}</p>
{_support_box()}"""
    return _shell(site_name, site_url, kurz(intro), inner,
                  footer_extra=" Du erhältst nur die Rubriken, die du gewählt hast.")


def _support_box():
    if not SUPPORT_URL:
        return ""
    return f'<p style="margin:18px 0 0;text-align:center;font-size:13px;color:{MUTED};">HR Radar ist kostenlos und werbefrei. <a href="{SUPPORT_URL}" style="color:{CORAL};font-weight:800;text-decoration:none;"><span>Einen Kaffee spendieren</span> &#9749;</a></p>'


def build_alert_html(a, cats, palette, site_name, site_url):
    color, soft = palette[a["category"]]
    url = f"{site_url}artikel/{a['id']}.html"
    practice = "Das heisst für Legal" if a["category"] == "legal" else "Das heisst für HR"
    takeaways = "".join(f'<li style="margin:0 0 6px;">{e(t)}</li>' for t in a.get("takeaways", []))
    inner = f"""<p style="margin:0 0 14px;"><span style="display:inline-block;background:{CORAL};color:#fff;font-weight:800;font-size:12px;letter-spacing:.06em;text-transform:uppercase;padding:6px 14px;border-radius:999px;">Eilmeldung</span>
&nbsp;{_rubric_head(cats[a['category']][0], color, soft)}</p>
<h1 class="h1" style="font-family:{SERIF};font-size:30px;line-height:1.2;font-weight:700;margin:0 0 14px;color:{INK};">{e(a['title'])}</h1>
<p style="margin:0 0 20px;">{e(a['summary'])}</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{SUN_SOFT};border-radius:20px;margin:0 0 24px;"><tr><td style="padding:18px 22px;">
<div style="font-family:{SERIF};font-size:19px;font-weight:700;color:{CORAL};margin-bottom:8px;">{practice}</div><ul style="margin:0;padding-left:18px;">{takeaways}</ul></td></tr></table>
<p style="margin:0;text-align:center;">{_btn(url, 'Ganzen Beitrag lesen', CORAL)}</p>"""
    return _shell(site_name, site_url, kurz(a["teaser"]), inner, " Du erhältst Eilmeldungen, weil du diese Option gewählt hast.")


def build_doi_html(site_name, site_url):
    """Bestaetigungsmail (Double-Opt-in) fuer Brevo. {{ doubleoptin }} ist der Bestaetigungslink."""
    inner = f"""<div style="font-family:{SERIF};font-size:18px;font-weight:600;color:{CORAL};margin:0 0 4px;">Fast geschafft</div>
<h1 class="h1" style="font-family:{SERIF};font-size:30px;line-height:1.2;font-weight:700;margin:0 0 16px;color:{INK};">Bitte bestätige deine Anmeldung</h1>
<p style="margin:0 0 4px;">Hallo</p>
<p style="margin:0 0 24px;">Vielen Dank für dein Interesse am {e(site_name)} Newsletter. Bitte bestätige mit einem Klick, dass du ihn erhalten möchtest. Erst dann ist deine Anmeldung aktiv.</p>
<p style="margin:0 0 28px;text-align:center;">{_btn('{{ doubleoptin }}', 'Anmeldung bestätigen', CORAL)}</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{SUN_SOFT};border-radius:20px;"><tr><td style="padding:18px 22px;font-size:15px;">
<div style="font-family:{SERIF};font-size:19px;font-weight:700;color:{INK};margin-bottom:6px;">Das erwartet dich</div>
<ul style="margin:0;padding-left:18px;"><li style="margin:0 0 4px;">Jeden Dienstagmorgen die wichtigsten News der Woche zu Arbeitsrecht, HR und Legal</li><li style="margin:0 0 4px;">Nur aus den Rubriken, die du gewählt hast</li><li style="margin:0;">Auf Wunsch Eilmeldungen bei sehr wichtigen Entscheiden</li></ul></td></tr></table>
<p style="margin:24px 0 0;font-size:13px;color:{MUTED};">Du hast dich nicht angemeldet? Dann ignoriere diese E-Mail einfach. Ohne Bestätigung erhältst du keine weiteren E-Mails von uns.</p>"""
    return _shell(site_name, site_url, "Ein Klick, dann bist du dabei.", inner, unsubscribe=False, footer_text="Du erhältst diese E-Mail, weil diese Adresse auf hr-radar.ch für den Newsletter angemeldet wurde.")


def write_outbox(root, data, articles, cats, palette, order, site_name, site_url, upcoming, lang="de", transform=None):
    """Legt Versandaufträge in newsletter/outbox/ ab, wenn sie noch nicht verschickt wurden."""
    global SUPPORT_URL
    SUPPORT_URL = data.get("site", {}).get("support_url", "")
    today = date.today()
    outbox = os.path.join(root, "newsletter", "outbox")
    sent = os.path.join(root, "newsletter", "sent")
    os.makedirs(outbox, exist_ok=True)
    os.makedirs(sent, exist_ok=True)
    jobs = []
    for issue in data.get("newsletters", []):
        jobs.append(("ausgabe-" + issue["id"], issue["date"], lambda i=issue: {
            "type": "issue", "subject": f"HR Radar {i['label']}: {i.get('title') or {'de': 'Die wichtigsten HR-News', 'fr': 'L’essentiel de l’actualité RH', 'it': 'L’essenziale delle notizie HR', 'en': 'The key HR news'}.get(lang, 'Die wichtigsten HR-News')}",
            "preheader": kurz(i.get("intro", "")), "date": i["date"],
            "html": build_issue_html(i, articles, cats, palette, order, site_name, site_url, upcoming)}))
    for a in articles:
        if a.get("alert"):
            jobs.append(("eilmeldung-" + a["id"], a["published"], lambda x=a: {
                "type": "alert", "subject": f"{ {'de': 'Eilmeldung HR Radar', 'fr': 'Flash HR Radar', 'it': 'Notizia flash HR Radar', 'en': 'HR Radar breaking news'}.get(lang, 'Eilmeldung HR Radar') }: {x['title']}", "preheader": kurz(x["teaser"]),
                "date": x["published"], "html": build_alert_html(x, cats, palette, site_name, site_url)}))
    sfx = "" if lang == "de" else "-" + lang
    for job_id, d, make in jobs:
        job_id += sfx
        if os.path.exists(os.path.join(sent, job_id + ".json")):
            continue
        age = (today - datetime.strptime(d, "%Y-%m-%d").date()).days
        path = os.path.join(outbox, job_id + ".json")
        if age < 0 or age > MAX_AGE_DAYS:
            if os.path.exists(path):
                os.remove(path)
            continue
        payload = make()
        payload["id"] = job_id
        if transform:
            payload["html"] = transform(payload["html"])
            payload["subject"] = transform(payload["subject"])
            payload["preheader"] = transform(payload.get("preheader", ""))
        if lang != "de":
            payload["lang"] = lang
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
