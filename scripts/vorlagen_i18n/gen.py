"""Erzeugt data/<lang>/vorlagen.json aus data/vorlagen.json (Struktur) und scripts/vorlagen_i18n/<lang>.py (Texte).

Aufruf: python3 scripts/vorlagen_i18n/gen.py
Prüft, dass jede Vorlage übersetzt ist, die Zeilenstruktur (Typ jeder Textzeile) zur deutschen passt
und die Zahl der Platzhalter pro Zeile übereinstimmt.
"""
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DE = json.load(open(os.path.join(ROOT, "data", "vorlagen.json"), encoding="utf-8"))
FIELDS = ("title", "short", "seo_title", "description", "intro", "wann", "hinweise", "text", "refs")


def kind(line):
    for p in ("=SIG:", "## ", "# ", "- "):
        if line.startswith(p):
            return p
    return "|" if line == "|" else "p"


def load(lang):
    spec = importlib.util.spec_from_file_location(lang, os.path.join(os.path.dirname(__file__), lang + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


fehler = []
for lang in ("fr", "it", "en"):
    m = load(lang)
    out = []
    for v in DE["vorlagen"]:
        t = m.V.get(v["slug"])
        if not t:
            fehler.append(f"{lang}: {v['slug']} fehlt")
            continue
        n = dict(v)
        for f in FIELDS:
            if f in v and f not in t:
                fehler.append(f"{lang}/{v['slug']}: Feld {f} fehlt")
            if f in t:
                n[f] = t[f]
        a, b = v["text"], t.get("text", [])
        if [kind(x) for x in a] != [kind(x) for x in b]:
            fehler.append(f"{lang}/{v['slug']}: Zeilenstruktur weicht ab ({len(a)} vs {len(b)} Zeilen)")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                if len(re.findall(r"\[", y)) < len(re.findall(r"\[", x)):
                    fehler.append(f"{lang}/{v['slug']} Zeile {i + 1}: Platzhalter {len(re.findall(r'\[', x))} vs {len(re.findall(r'\[', y))}: {y[:70]}")
        if len(v.get("hinweise", [])) != len(t.get("hinweise", [])):
            fehler.append(f"{lang}/{v['slug']}: {len(v.get('hinweise', []))} vs {len(t.get('hinweise', []))} Hinweise")
        if len(t.get("description", "")) > 158:
            fehler.append(f"{lang}/{v['slug']}: description {len(t['description'])} Zeichen")
        out.append(n)
    os.makedirs(os.path.join(ROOT, "data", lang), exist_ok=True)
    with open(os.path.join(ROOT, "data", lang, "vorlagen.json"), "w", encoding="utf-8") as fh:
        json.dump({"vorlagen": out, "ui": m.UI}, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(lang, len(out), "Vorlagen")
if fehler:
    print("\n".join(fehler))
    sys.exit(1)
