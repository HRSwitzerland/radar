"""Erzeugt assets/schaetzer-bericht-i18n.js aus texte.py (Texte des Schätzers, DE → FR/IT/EN)
und gesetze.py (Gesetzestexte FR/IT nach Fedlex). Aufruf: python3 scripts/schaetzer_i18n/erzeugen.py
Neue Texte in schaetzer-bericht.js mit T('…') markieren und hier ergänzen; fehlende werden gemeldet."""
import json, os, re, sys
HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)
from texte import TR
from gesetze import G

js_src = open(os.path.join(ROOT, "assets", "schaetzer-bericht.js"), encoding="utf-8").read()
keys = {m.group(1).replace("\\'", "'") for m in re.finditer(r"T\('((?:[^'\\]|\\.)*)'", js_src)}
fehlt = sorted(keys - {t[0] for t in TR})
if fehlt:
    print("Ohne Übersetzung:", *fehlt, sep="\n  ")
I = {"fr": {}, "it": {}, "en": {}}
for de, fr, it, en in TR:
    I["fr"][de], I["it"][de], I["en"][de] = fr, it, en
out = ("/* Übersetzungen für den Kündigungskosten-Schätzer (schaetzer-bericht.js). "
       "Erzeugt mit scripts/schaetzer_i18n/erzeugen.py, nicht von Hand ändern. */\n"
       "window.ES_I18N=" + json.dumps(I, ensure_ascii=False, separators=(",", ":")) + ";\n"
       "window.ES_GESETZ=" + json.dumps(G, ensure_ascii=False, separators=(",", ":")) + ";\n")
open(os.path.join(ROOT, "assets", "schaetzer-bericht-i18n.js"), "w", encoding="utf-8").write(out)
print("OK", len(I["fr"]), "Texte")
