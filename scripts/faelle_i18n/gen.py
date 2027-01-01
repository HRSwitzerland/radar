"""Erzeugt data/<lang>/kuendigungsfaelle.json aus scripts/faelle_i18n/<lang>_a/b/c.py und prüft die Struktur gegen die deutsche Fassung.

Aufruf: python3 scripts/faelle_i18n/gen.py
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DE = {f["slug"]: f for f in json.load(open(os.path.join(ROOT, "data", "kuendigungsfaelle.json"), encoding="utf-8"))["faelle"]}
GERMAN = re.compile(r"[äöüß]|\b(der|die|das|und|nicht|oder|Kündigung|Arbeitgeber)\b")
fehler = []
for lang in ("fr", "it", "en"):
    T = {}
    for part in "abc":
        p = os.path.join(HERE, f"{lang}_{part}.py")
        spec = importlib.util.spec_from_file_location(f"{lang}_{part}", p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        T.update(m.T)
    for slug, f in DE.items():
        t = T.get(slug)
        if not t:
            fehler.append(f"{lang}: {slug} fehlt")
            continue
        for k in ("kurzgesagt", "varianten", "beispiele", "checkliste", "faq"):
            a, b = len(f[k]), len(t.get(k, []))
            if a != b:
                fehler.append(f"{lang}/{slug}: {k} {a} vs {b}")
        if [len(s["p"]) for s in f["sections"]] != [len(s["p"]) for s in t.get("sections", [])]:
            fehler.append(f"{lang}/{slug}: sections weichen ab")
        if len(t.get("description", "")) > 158:
            fehler.append(f"{lang}/{slug}: description {len(t['description'])} Zeichen")
        for k in ("short", "title", "seo_title", "description", "kurz", "lead"):
            if not t.get(k):
                fehler.append(f"{lang}/{slug}: {k} fehlt")
        txt = json.dumps(t, ensure_ascii=False)
        for w in set(GERMAN.findall(txt)) - {""}:
            fehler.append(f"{lang}/{slug}: deutsch? {w}")
        if re.search(r"[äöü]", txt):
            fehler.append(f"{lang}/{slug}: Umlaut")
        # Zahlen und Artikel wie im Original
        zd = sorted(re.findall(r"\b\d{2,}\b", json.dumps({k: f[k] for k in ("sections", "faq", "kurzgesagt", "lead")}, ensure_ascii=False)))
        zt = sorted(re.findall(r"\b\d{2,}\b", json.dumps({k: t[k] for k in ("sections", "faq", "kurzgesagt", "lead")}, ensure_ascii=False)))
        if zd != zt:
            fehler.append(f"{lang}/{slug}: Zahlen weichen ab: {sorted(set(zd) ^ set(zt))}")
    with open(os.path.join(ROOT, "data", lang, "kuendigungsfaelle.json"), "w", encoding="utf-8") as fh:
        json.dump({"faelle": T}, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(lang, len(T), "Fälle")
print("\n".join(fehler) if fehler else "Struktur ok")
sys.exit(1 if fehler else 0)
