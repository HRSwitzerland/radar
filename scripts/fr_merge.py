#!/usr/bin/env python3
"""Übernimmt Übersetzungen aus einer Stapeldatei in die passende Datei in data/<sprache>/ (fr, it, en).

Aufruf: python3 scripts/fr_merge.py <art> <stapeldatei.json> [--lang fr|it|en]   (ohne --lang: fr)
  art = articles | weeks | termine | themen | praxisfragen | urteile | software | ui
Die Stapeldatei enthält ein Objekt {schlüssel: {feld: übersetzung}} (bei ui: {"exact": {...}, "sub": {...}}).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Zielsprache: --lang fr|it|en (Standard fr)
LANG = "fr"
if "--lang" in sys.argv:
    _i = sys.argv.index("--lang")
    LANG = sys.argv[_i + 1]
    del sys.argv[_i:_i + 2]
assert LANG in ("fr", "it", "en"), "--lang muss fr, it oder en sein"
FR = os.path.join(ROOT, "data", LANG)
os.makedirs(FR, exist_ok=True)
TARGET = {
    "articles": ("articles.json", "articles"),
    "weeks": ("articles.json", "weeks"),
    "termine": ("articles.json", "termine"),
    "themen": ("themen.json", "themen"),
    "praxisfragen": ("praxisfragen.json", "fragen"),
    "urteile": ("urteile.json", "items"),
    "software": ("software.json", "tools"),
    "newsletters": ("articles.json", "newsletters"),
}


def load(p, default):
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default


def save(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")


LINKS = {"a", "th", "u", "url", "id", "slug", "az", "href"}
SRC = {"articles": ("articles.json", "articles", "id"), "themen": ("themen.json", "themen", "slug"),
       "urteile": ("urteile.json", "items", "az"), "praxisfragen": ("praxisfragen.json", "fragen", "id"),
       "weeks": ("articles.json", "weeks", "id"), "newsletters": ("articles.json", "newsletters", "id")}


def same_shape(o, t, path, errs):
    """Prüft, ob die Übersetzung die Struktur des Originals behält (Listen, Schlüssel, Links)."""
    if isinstance(o, dict):
        if not isinstance(t, dict):
            errs.append(f"{path}: Objekt erwartet"); return
        for k in o:
            if k not in t:
                errs.append(f"{path}.{k} fehlt")
            elif k in LINKS and isinstance(o[k], str) and " " not in o[k]:
                if o[k] != t[k]:
                    errs.append(f"{path}.{k}: Link verändert")
            else:
                same_shape(o[k], t[k], f"{path}.{k}", errs)
    elif isinstance(o, list):
        if not isinstance(t, list) or len(o) != len(t):
            errs.append(f"{path}: Liste mit {len(o)} Einträgen erwartet"); return
        for i, (a, b) in enumerate(zip(o, t)):
            same_shape(a, b, f"{path}[{i}]", errs)
    elif isinstance(o, str) and not isinstance(t, str):
        errs.append(f"{path}: Text erwartet")


def check(kind, new):
    if kind not in SRC:
        return
    fn, lst, key = SRC[kind]
    src = load(os.path.join(ROOT, "data", fn), {})
    items = src.get(lst, src) if isinstance(src, dict) else src
    if isinstance(items, dict):
        orig = items
    else:
        orig = {x.get(key): x for x in items}
    errs = []
    for k, v in new.items():
        if k not in orig:
            errs.append(f"{k}: unbekannter Eintrag"); continue
        for f, t in v.items():
            if f in orig[k]:
                same_shape(orig[k][f], t, f"{k}.{f}", errs)
    if errs:
        print("Nicht übernommen, Struktur weicht ab:\n  " + "\n  ".join(errs[:30]))
        sys.exit(1)


def main():
    kind, batch = sys.argv[1], sys.argv[2]
    new = load(batch, {})
    if kind == "ui":
        p = os.path.join(FR, "ui.json")
        d = load(p, {"exact": {}, "sub": {}})
        for k in ("exact", "sub"):
            d.setdefault(k, {}).update(new.get(k, {}))
        save(p, d)
        print(f"ui: {len(d['exact'])} exakt, {len(d['sub'])} Teiltexte")
        return
    check(kind, new)
    fn, key = TARGET[kind]
    p = os.path.join(FR, fn)
    d = load(p, {})
    d.setdefault(key, {})
    if kind == "termine":
        d[key].update(new)
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from fr_todo import src_hash
        orig = {}
        if kind in SRC:
            sfn, lst, skey = SRC[kind]
            src = load(os.path.join(ROOT, "data", sfn), {})
            items = src.get(lst, src) if isinstance(src, dict) else src
            orig = items if isinstance(items, dict) else {x.get(skey): x for x in items}
        for k, v in new.items():
            d[key].setdefault(k, {}).update(v)
            if k in orig:
                d[key][k]["_src"] = src_hash(kind, dict(orig[k], **({skey: k} if isinstance(items, dict) else {})))
    save(p, d)
    print(f"{kind}: {len(new)} übernommen, total {len(d[key])}")


if __name__ == "__main__":
    main()
