#!/usr/bin/env python3
"""Gibt die nächsten noch nicht übersetzten Einträge als JSON-Vorlage aus (zum Übersetzen ins Französische).

Aufruf: python3 scripts/fr_todo.py <articles|themen|urteile|praxisfragen|weeks|newsletters> [anzahl] [--lang fr|it|en] > /tmp/todo.json
(ohne --lang: fr; für Italienisch --lang it, für Englisch --lang en)
Danach alle Texte in der Datei übersetzen (Schlüssel, Links und Feldnamen unverändert lassen)
und mit  python3 scripts/fr_merge.py <art> /tmp/todo.json  übernehmen.
Ohne Anzahl: zeigt nur, wie viele noch fehlen.
Nur bestimmte Einträge (auch bereits übersetzte, z.B. nach einer Korrektur):
  python3 scripts/fr_todo.py articles --ids id1,id2 > /tmp/todo.json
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

SPEC = {
    # art: (quelldatei, liste, schlüssel, felder zum übersetzen, sortierung neueste zuerst)
    "articles": ("articles.json", "articles", "id", ["title", "seo_title", "teaser", "summary", "takeaways", "sections"], "published"),
    "themen": ("themen.json", "themen", "slug", ["title", "short", "seo_title", "kicker", "description", "intro", "sections", "checklist", "compare", "faq"], None),
    "urteile": ("urteile.json", "items", "az", None, None),
    "praxisfragen": ("praxisfragen.json", "fragen", "id", None, "date"),
    "weeks": ("articles.json", "weeks", "id", None, "id"),
    "newsletters": ("articles.json", "newsletters", "id", ["label", "title", "intro", "aufhaenger"], "date"),
}
TARGET = {"articles": ("articles.json", "articles"), "themen": ("themen.json", "themen"),
          "urteile": ("urteile.json", "items"), "praxisfragen": ("praxisfragen.json", "fragen"),
          "weeks": ("articles.json", "weeks"), "newsletters": ("articles.json", "newsletters")}
SKIP = {"id", "slug", "az", "category", "date", "published", "effective", "stand", "match", "refs", "sources", "see_also", "tags", "pdf", "tools", "vorlage", "url", "u", "th", "img", "lead", "top", "articles", "label_short", "herkunft", "themen"}


OPTIONAL = {"aufhaenger"}


def src_hash(kind, x):
    """Fingerabdruck der deutschen Texte eines Eintrags: ändert sich das Original, wird neu übersetzt."""
    import hashlib
    fields = SPEC[kind][3] or sorted(k for k, v in x.items() if k not in SKIP and isinstance(v, (str, list, dict)))
    # später ergänzte, optionale Felder nur mitzählen, wenn vorhanden (sonst gälten alle alten Einträge als geändert)
    blob = json.dumps({f: x.get(f) for f in fields if f not in OPTIONAL or f in x}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def load(p, d=None):
    if not os.path.exists(p):
        return d
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    kind = sys.argv[1]
    ids = None
    if "--ids" in sys.argv:  # nur bestimmte Einträge, z.B. --ids neuer-artikel,zweiter-artikel
        ids = set(sys.argv[sys.argv.index("--ids") + 1].split(","))
        n = 10 ** 6
    else:
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    fn, lst, key, fields, sort = SPEC[kind]
    src = load(os.path.join(ROOT, "data", fn))
    items = src[lst] if isinstance(src, dict) else src
    if isinstance(items, dict):
        items = [dict(v, **{key: k}) for k, v in items.items()]
    tf, tk = TARGET[kind]
    done = (load(os.path.join(ROOT, "data", LANG, tf), {}) or {}).get(tk, {})
    # offen: noch nie übersetzt, oder das deutsche Original hat sich seither geändert (neu: zuerst)
    todo = [x for x in items if x.get(key) not in done or done[x[key]].get("_src") not in (None, src_hash(kind, x))]
    if ids is not None:
        todo = [x for x in items if x.get(key) in ids]
    if sort:
        todo.sort(key=lambda x: x.get(sort, ""), reverse=True)
    if not n:
        print(f"{kind} [{LANG}]: {len(todo)} von {len(items)} noch nicht übersetzt", file=sys.stderr)
        return
    out = {}
    for x in todo[:n]:
        flds = fields or [k for k, v in x.items() if k not in SKIP and isinstance(v, (str, list, dict))]
        out[x[key]] = {f: x[f] for f in flds if f in x and x[f] not in (None, "", [])}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print(f"\n{kind}: {len(out)} ausgegeben, danach noch {len(todo) - len(out)} offen", file=sys.stderr)


if __name__ == "__main__":
    main()
