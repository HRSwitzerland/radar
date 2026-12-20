#!/usr/bin/env python3
"""Gibt die nächsten noch nicht übersetzten Einträge als JSON-Vorlage aus (zum Übersetzen ins Französische).

Aufruf: python3 scripts/fr_todo.py <articles|themen|urteile|praxisfragen> [anzahl] > /tmp/todo.json
Danach alle Texte in der Datei übersetzen (Schlüssel, Links und Feldnamen unverändert lassen)
und mit  python3 scripts/fr_merge.py <art> /tmp/todo.json  übernehmen.
Ohne Anzahl: zeigt nur, wie viele noch fehlen.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = {
    # art: (quelldatei, liste, schlüssel, felder zum übersetzen, sortierung neueste zuerst)
    "articles": ("articles.json", "articles", "id", ["title", "seo_title", "teaser", "summary", "takeaways", "sections"], "published"),
    "themen": ("themen.json", "themen", "slug", ["title", "short", "seo_title", "kicker", "description", "intro", "sections", "checklist", "compare", "faq"], None),
    "urteile": ("urteile.json", "items", "az", None, None),
    "praxisfragen": ("praxisfragen.json", "fragen", "slug", None, None),
}
TARGET = {"articles": ("articles.json", "articles"), "themen": ("themen.json", "themen"),
          "urteile": ("urteile.json", "items"), "praxisfragen": ("praxisfragen.json", "fragen")}
SKIP = {"id", "slug", "az", "category", "date", "published", "effective", "stand", "match", "refs", "sources", "see_also", "tags", "pdf", "tools", "vorlage", "url", "u", "th", "img"}


def load(p, d=None):
    if not os.path.exists(p):
        return d
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    kind = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    fn, lst, key, fields, sort = SPEC[kind]
    src = load(os.path.join(ROOT, "data", fn))
    items = src[lst] if isinstance(src, dict) else src
    if isinstance(items, dict):
        items = [dict(v, **{key: k}) for k, v in items.items()]
    tf, tk = TARGET[kind]
    done = set((load(os.path.join(ROOT, "data", "fr", tf), {}) or {}).get(tk, {}))
    todo = [x for x in items if x.get(key) not in done]
    if sort:
        todo.sort(key=lambda x: x.get(sort, ""), reverse=True)
    if not n:
        print(f"{kind}: {len(todo)} von {len(items)} noch nicht übersetzt", file=sys.stderr)
        return
    out = {}
    for x in todo[:n]:
        flds = fields or [k for k, v in x.items() if k not in SKIP and isinstance(v, (str, list, dict))]
        out[x[key]] = {f: x[f] for f in flds if f in x and x[f] not in (None, "", [])}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print(f"\n{kind}: {len(out)} ausgegeben, danach noch {len(todo) - len(out)} offen", file=sys.stderr)


if __name__ == "__main__":
    main()
