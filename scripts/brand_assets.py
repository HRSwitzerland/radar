"""Erzeugt Logo, Favicons und die festen Vorschaubilder (Startseite, Rubriken) im Design seit 24.12.2026.

Logo: Ordnerstapel (drei liegende Bundesordner in Violett, Grün, Koralle). Schriften: Inter Tight / Inter.
Aufruf (einmalig bei Designänderungen, nicht Teil von build.py):  python3 scripts/brand_assets.py
Benötigt Playwright mit Chrome/Chromium und Pillow.
"""
import io
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("HR_LANG", "de")
import build as B  # noqa: E402

import base64


def _font_url(name):
    with open(os.path.join(ROOT, "assets", "fonts", name), "rb") as f:
        return "data:font/woff2;base64," + base64.b64encode(f.read()).decode()


STACK = ('<rect x="5" y="6" width="31" height="8.5" rx="2" fill="#5a46d6"/><rect x="8.5" y="8.3" width="12" height="3.9" rx="1" fill="#fbf8f1"/><circle cx="31" cy="10.25" r="1.7" fill="#fbf8f1"/>'
         '<rect x="3" y="15.8" width="31" height="8.5" rx="2" fill="#217b5d"/><rect x="6.5" y="18.1" width="12" height="3.9" rx="1" fill="#fbf8f1"/><circle cx="29" cy="20.05" r="1.7" fill="#fbf8f1"/>'
         '<rect x="6" y="25.6" width="31" height="8.5" rx="2" fill="#ff6f59"/><rect x="9.5" y="27.9" width="12" height="3.9" rx="1" fill="#fbf8f1"/><circle cx="32" cy="29.85" r="1.7" fill="#fbf8f1"/>')
# Für sehr kleine Grössen (Favicon 16–48 px): ohne Schild und Griffloch, dickere Ordner
STACK_SMALL = ('<rect x="5" y="4" width="31" height="10" rx="2.5" fill="#5a46d6"/>'
               '<rect x="2" y="15" width="31" height="10" rx="2.5" fill="#217b5d"/>'
               '<rect x="7" y="26" width="31" height="10" rx="2.5" fill="#ff6f59"/>')
CSS = (f'@font-face{{font-family:"Inter Tight";src:url({_font_url("inter-tight-latin-wght-normal.woff2")}) format("woff2");font-weight:100 900}}'
       f'@font-face{{font-family:"Inter";src:url({_font_url("inter-latin-wght-normal.woff2")}) format("woff2");font-weight:100 900}}'
       '*{margin:0;padding:0;box-sizing:border-box}html,body{background:transparent}')


def svg(inner, size, bg=None, pad=0, radius=9):
    rect = f'<rect x="{-pad}" y="{-pad}" width="{40 + 2 * pad}" height="{40 + 2 * pad}" rx="{radius}" fill="{bg}"/>' if bg else ""
    vb = f"{-pad} {-pad} {40 + 2 * pad} {40 + 2 * pad}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{size}" height="{size}">{rect}<g>{inner}</g></svg>'


def shot(page, html, w, h, transparent=True):
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(f"<!DOCTYPE html><html><head><style>{CSS}</style></head><body>{html}</body></html>")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    return Image.open(io.BytesIO(page.screenshot(omit_background=transparent, clip={"x": 0, "y": 0, "width": w, "height": h})))


def og_html(kicker, title, accent):
    stack = B.binder_stack_svg().replace('class="hh-binders"', 'class="st"')
    return f'''<div style="position:relative;width:1200px;height:630px;overflow:hidden;background:#1f1a2e;font-family:Inter;--font-body:Inter">
<div style="position:absolute;inset:0;background:radial-gradient(60% 80% at 80% 30%,rgba(255,215,110,.16),transparent 60%)"></div>
<div style="position:absolute;top:0;bottom:0;right:-150px;width:720px">{stack.replace('<svg ', '<svg style="width:100%;height:100%;display:block" ')}</div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,#1f1a2e 0%,#1f1a2e 42%,rgba(31,26,46,.5) 60%,rgba(31,26,46,0) 75%),linear-gradient(180deg,rgba(31,26,46,.6),transparent 25%,transparent 75%,rgba(31,26,46,.7))"></div>
<div style="position:absolute;left:0;top:0;bottom:0;width:22px;background:{accent}"></div>
<div style="position:absolute;left:80px;top:64px;display:flex;align-items:center;gap:18px">{svg(STACK, 64)}<span style="font:750 42px 'Inter Tight';letter-spacing:-.015em;color:#fff">HR Radar</span></div>
<div style="position:absolute;left:80px;top:220px;width:640px">
<div style="font:800 25px Inter;letter-spacing:.09em;text-transform:uppercase;color:#ffd76e">{B.e(kicker)}</div>
<div style="font:700 68px/1.08 'Inter Tight';color:#fff;margin-top:16px">{B.e(title)}</div></div>
<div style="position:absolute;left:80px;bottom:56px;font:600 26px Inter;color:#b9b2cc">hr-radar.ch · Arbeitsrecht · HR · Legal · Schweiz</div></div>'''


def main():
    from playwright.sync_api import sync_playwright
    og = os.path.join(ROOT, "assets", "og")
    with sync_playwright() as p:
        exe = os.environ.get("CHROME", "/usr/bin/google-chrome")
        br = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
        pg = br.new_page()
        shot(pg, svg(STACK, 512), 512, 512).save(os.path.join(og, "logo.png"))
        shot(pg, svg(STACK, 192, "#1f1a2e", 4, 10), 192, 192).save(os.path.join(og, "favicon-192.png"))
        shot(pg, svg(STACK_SMALL, 64), 64, 64).save(os.path.join(og, "favicon.png"))
        shot(pg, svg(STACK, 180, "#1f1a2e", 5, 0), 180, 180, False).convert("RGB").save(os.path.join(ROOT, "apple-touch-icon.png"))
        ico = shot(pg, svg(STACK_SMALL, 256), 256, 256)
        ico.save(os.path.join(ROOT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
        img = shot(pg, og_html("News für HR und Legal", "Was HR heute wissen muss", "#ffd76e"), 1200, 630, False).convert("RGB")
        img.save(os.path.join(og, "default.png"))
        for k, (fg, _bg) in B.PALETTE.items():
            if k in B.CATS:
                im = shot(pg, og_html(B.CATS[k][1], B.CATS[k][0], fg), 1200, 630, False).convert("RGB")
                im.save(os.path.join(og, f"{k}.png"))
        # Kopfbild Newsletter (sprachneutral: Ordner ohne Beschriftung), 2x für Retina
        import re
        blank = re.sub(r"<text[^>]*>.*?</text>", "", B.binder_stack_svg())
        blank = blank.replace('<svg ', '<svg style="position:absolute;right:-170px;top:-70px;width:480px;height:384px" ', 1)
        head = (f'<div style="position:relative;width:460px;height:192px;overflow:hidden;background:#1f1a2e">{blank}'
                '<div style="position:absolute;inset:0;background:linear-gradient(90deg,#1f1a2e 0%,rgba(31,26,46,.6) 30%,rgba(31,26,46,0) 60%),linear-gradient(0deg,rgba(31,26,46,.5),transparent 40%)"></div></div>')
        shot(pg, head, 460, 192, False).convert("RGB").save(os.path.join(og, "newsletter-ordner.png"))
        br.close()
    print("Logo, Favicons und Vorschaubilder erzeugt.")


if __name__ == "__main__":
    main()
