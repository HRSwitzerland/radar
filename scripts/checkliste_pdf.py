"""Erzeugt das PDF einer Checklisten-Themenseite aus data/themen.json (lokal ausführen, braucht Playwright).

Aufruf: python3 scripts/checkliste_pdf.py [slug] [de|fr|it|en]
Für fr/it/en wird die Übersetzung aus data/<lang>/themen.json verwendet; Datei: hr-radar-<slug>-<lang>.pdf."""
import json, html, base64, pathlib, sys
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
slug = sys.argv[1] if len(sys.argv) > 1 else "jahreswechsel-checkliste-2027"
lang = sys.argv[2] if len(sys.argv) > 2 else "de"
t = next(x for x in json.load(open(root / "data/themen.json", encoding="utf-8"))["themen"] if x["slug"] == slug)
if lang != "de":
    ov = json.load(open(root / f"data/{lang}/themen.json", encoding="utf-8"))["themen"][slug]
    t = {**t, **{k: ov[k] for k in ("title", "intro", "checklist") if k in ov}}
MONTHS = {"de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
          "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
          "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
          "en": "January February March April May June July August September October November December"}[lang].split()
y, m, _ = t.get("stand", "2026-12-28").split("-")
STAND = f"{MONTHS[int(m) - 1]} {y}"
T = {"de": ("Was HR heute wissen muss", "de-CH", f"Stand: {STAND}. Allgemeine Information, keine Rechtsberatung; massgebend sind Gesetz, Vertrag, GAV und die Vorgaben deiner Ausgleichskasse, Versicherer und deines Kantons. Details und Quellen zu jedem Punkt: hr-radar.ch/thema/{slug}.html · Newsletter jeden Dienstag: hr-radar.ch/newsletter.html"),
     "fr": ("L'essentiel RH du jour", "fr-CH", f"État : {STAND}. Information générale, pas de conseil juridique ; font foi la loi, le contrat, la CCT et les directives de ta caisse de compensation, de tes assureurs et de ton canton. Détails et sources pour chaque point : hr-radar.ch/fr/thema/{slug}.html · Newsletter chaque mardi : hr-radar.ch/fr/newsletter.html"),
     "it": ("Ciò che l'HR deve sapere oggi", "it-CH", f"Stato: {STAND}. Informazione generale, nessuna consulenza legale; fanno stato la legge, il contratto, il CCL e le direttive della tua cassa di compensazione, dei tuoi assicuratori e del tuo Cantone. Dettagli e fonti per ogni punto: hr-radar.ch/it/thema/{slug}.html · Newsletter ogni martedì: hr-radar.ch/it/newsletter.html"),
     "en": ("What HR needs to know today", "en", f"As at: {STAND}. General information, not legal advice; the law, the contract, the CLA and the requirements of your compensation fund, insurers and canton are authoritative. Details and sources for each point: hr-radar.ch/en/thema/{slug}.html · Newsletter every Tuesday: hr-radar.ch/en/newsletter.html")}[lang]
e = html.escape
logo = base64.b64encode((root / "assets/og/logo.png").read_bytes()).decode()
font = lambda n: base64.b64encode((root / "assets/fonts" / n).read_bytes()).decode()
FONTS = (f'@font-face {{ font-family:"Inter"; font-weight:100 900; src:url(data:font/woff2;base64,{font("inter-latin-wght-normal.woff2")}) format("woff2"); }}'
         f'@font-face {{ font-family:"Inter Tight"; font-weight:100 900; src:url(data:font/woff2;base64,{font("inter-tight-latin-wght-normal.woff2")}) format("woff2"); }}')
groups = ""
for g in t["checklist"]:
    items = "".join(f'<li><span class="box"></span><div><b>{e(i["t"])}</b>{("<br><span>" + e(i["d"]) + "</span>") if i.get("d") else ""}</div></li>' for i in g["items"])
    groups += f'<section><h2>{e(g["h"])}</h2><ul>{items}</ul></section>'
doc = f"""<!DOCTYPE html><html lang="{T[1]}"><head><meta charset="utf-8"><style>
{FONTS}
@page {{ size: A4; margin: 16mm 15mm 18mm; }}
body {{ font-family: 'Inter','Helvetica Neue',Arial,sans-serif; color:#2b2540; font-size:10.5pt; line-height:1.45; margin:0; }}
header {{ display:flex; align-items:center; gap:12px; border-bottom:3px solid #ffd76e; padding-bottom:10px; margin-bottom:14px; }}
header img {{ width:42px; height:42px; }}
.brand b {{ font-family: 'Inter Tight','Inter',Arial,sans-serif; font-size:17pt; display:block; }}
.brand span {{ color:#6b6580; font-family:'Inter',Arial,sans-serif; font-size:9.5pt; font-weight:600; }}
h1 {{ font-family: 'Inter Tight','Inter',Arial,sans-serif; font-size:21pt; margin:6px 0 6px; }}
.lead {{ color:#4a4560; margin:0 0 14px; }}
h2 {{ font-family: 'Inter Tight','Inter',Arial,sans-serif; font-size:13pt; margin:16px 0 6px; color:#2b2540; padding:5px 10px; background:#fff4d1; border-radius:8px; }}
ul {{ list-style:none; padding:0; margin:0; }}
li {{ display:flex; gap:10px; padding:6px 4px; border-bottom:1px solid #ece8f2; break-inside:avoid; }}
li span:not(.box) {{ color:#4a4560; }}
.box {{ flex:none; width:12px; height:12px; border:1.6px solid #2b2540; border-radius:3px; margin-top:3px; }}
section {{ break-inside:auto; }}
footer {{ margin-top:18px; font-size:8.5pt; color:#6b6580; border-top:1px solid #ece8f2; padding-top:8px; }}
</style></head><body>
<header><img src="data:image/png;base64,{logo}"><div class="brand"><b>HR Radar</b><span>{e(T[0])}</span></div></header>
<h1>{e(t["title"])}</h1>
<p class="lead">{e(t["intro"])}</p>
{groups}
<footer>{e(T[2])}</footer>
</body></html>"""
out = root / "assets/downloads" / (f"hr-radar-{slug}.pdf" if lang == "de" else f"hr-radar-{slug}-{lang}.pdf")
with sync_playwright() as p:
    import os; exe = os.environ.get("CHROME", "/usr/bin/google-chrome")
    b = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch(); pg = b.new_page(); pg.set_content(doc); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
    pg.pdf(path=str(out), format="A4", print_background=True, margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
    b.close()
print("PDF:", out, out.stat().st_size // 1024, "KB")
