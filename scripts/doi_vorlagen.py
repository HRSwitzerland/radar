"""Erzeugt die Bestätigungs-Mails (Double-Opt-in) für Brevo: newsletter/vorlagen/bestaetigung.html (DE) und -fr.html.

Aufruf: python3 scripts/doi_vorlagen.py   (startet sich für FR selbst mit HR_LANG=fr)
Danach das HTML in Brevo in die Vorlagen «HR Radar Bestätigung (Double-Opt-in)» (DE) und
«HR Radar Confirmation (Double-Opt-in) FR» einfügen. {{ doubleoptin }} ist der Bestätigungslink.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import i18n  # noqa: E402
import newsletter as nl  # noqa: E402

SITE_NAME, SITE_URL = "HR Radar", "https://hr-radar.ch/"
html = nl.build_doi_html(SITE_NAME, SITE_URL)
if i18n.FR:
    html = i18n.fix_paths(i18n.translate_html(html), SITE_URL)
    out = "bestaetigung-fr.html"
else:
    out = "bestaetigung.html"
with open(os.path.join(ROOT, "newsletter", "vorlagen", out), "w", encoding="utf-8") as f:
    f.write(html)
print("geschrieben:", out)
if not i18n.FR:
    subprocess.run([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, HR_LANG="fr"), check=True)
