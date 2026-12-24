"""Vorschaubilder (Open Graph) pro Artikel: 1200 x 630 PNG in den Farben der Rubrik.

Wird von build.py aufgerufen (article_og). Benötigt Pillow; fehlt Pillow, verwendet build.py
weiterhin das Rubrikbild aus assets/og/<rubrik>.png. Schriften: assets/og/fonts (Inter, Inter Tight; SIL OFL).
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "assets", "og", "fonts")
LOGO = os.path.join(HERE, "assets", "og", "logo.png")
W, H, M = 1200, 630, 80
INK, MUTED = "#2b2540", "#4f4966"
TITLE_TOP, TITLE_MAX_H = 232, 268


def _font(name, size, axes):
    f = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    f.set_variation_by_axes(axes)
    return f


def _serif(size, weight=700):
    # Titel: Inter Tight wie auf der Website (seit 24.12.2026; Name _serif aus Kompatibilitätsgründen)
    return _font("InterTight.ttf", size, [weight])


def _sans(size, weight=800):
    return _font("Inter.ttf", size, [weight])


def _wrap(draw, text, font, width):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if not cur or draw.textlength(trial, font=font) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _fit_title(draw, title, width):
    """Grösste Schrift, bei der der Titel in die Titelfläche passt (keine Zeile breiter als die Fläche)."""
    for size in range(70, 42, -2):
        font = _serif(size)
        lines = _wrap(draw, title, font, width)
        fits_w = all(draw.textlength(l, font=font) <= width for l in lines)
        if fits_w and len(lines) * size * 1.16 <= TITLE_MAX_H:
            return font, size, lines
    font, size = _serif(44), 44
    lines = _wrap(draw, title, font, width)
    max_lines = int(TITLE_MAX_H // (size * 1.16))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and draw.textlength(lines[-1] + " …", font=font) > width:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += " …"
    return font, size, lines


def _spaced(draw, xy, text, font, fill, tracking):
    """Text mit Laufweite (für den Kicker in Grossbuchstaben)."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return x


def render(path, title, kicker, date_txt, accent, bg, pills=()):
    """Zeichnet das Vorschaubild und speichert es als PNG.
    accent: Rubrik-Akzentfarbe (lesbar auf bg), bg: helle Rubrikfarbe, pills: [(Text, Schriftfarbe, Hintergrund)]."""
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    # Ordnerrücken links in der Rubrikfarbe, mit Griffloch (Ordner-Motiv der Website)
    d.rectangle([0, 0, 26, H], fill=accent)
    d.ellipse([3, H - 62, 23, H - 42], fill="#cfced6")
    d.ellipse([8, H - 57, 18, H - 47], fill="#17141f")
    # Logo und Name
    if os.path.exists(LOGO):
        logo = Image.open(LOGO).convert("RGBA").resize((64, 64), Image.LANCZOS)
        img.paste(logo, (M, 64), logo)
    d.text((M + 82, 96), "HR Radar", font=_serif(40, 750), fill=INK, anchor="lm")
    # Kicker: Rubrik
    _spaced(d, (M, 178), kicker.upper(), _sans(25), accent, 2.2)
    # Titel
    font, size, lines = _fit_title(d, title, W - 2 * M)
    y = TITLE_TOP
    for line in lines:
        d.text((M, y), line, font=font, fill=INK)
        y += round(size * 1.16)
    # Fusszeile: Adresse und Datum links, Hinweise rechts
    foot = _sans(26, 700)
    d.text((M, H - 74), f"hr-radar.ch · {date_txt}", font=foot, fill=MUTED, anchor="lm")
    pill_font = _sans(23, 800)
    x = W - M
    for text, fg, pbg in reversed(list(pills)):
        tw = d.textlength(text, font=pill_font)
        x0 = x - tw - 36
        d.rounded_rectangle([x0, H - 96, x, H - 52], radius=22, fill=pbg)
        d.text((x0 + 18, H - 74), text, font=pill_font, fill=fg, anchor="lm")
        x = x0 - 12
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)
