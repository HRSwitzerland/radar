"""Ampel der Szenario-Seiten (data/kuendigungsfaelle.json) mit dem Kündigungscheck abgleichen.

Öffnet jede Variante im Kündigungscheck (lokaler Server mit der gebauten Seite, Standard http://localhost:8765/)
und liest das Kostenrisiko aus. Ohne Option wird «a» in der JSON-Datei nachgeführt, mit --pruefen nur verglichen
(Rückgabewert 1 bei Abweichungen). Prüft zudem, dass der Einstieg «Deinen Fall prüfen» (#...&s=1) bei Schritt 1 beginnt.
Braucht Playwright und Chrome.
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PFAD = os.path.join(ROOT, "data", "kuendigungsfaelle.json")
BASE = (os.environ.get("BASE_URL") or "http://localhost:8765/") + "rechner/entschaedigung.html#"
NAME = {0: "gering", 1: "mittel", 2: "hoch"}
JS = """()=>{var S=window.ES_LAST||{},vor=(document.querySelector('input[name=es-modus]:checked')||{}).value==='vor';
 return {st:S.art?window.esBericht.stufe(S,vor):null,step:[...document.querySelectorAll('.es-st')].filter(s=>!s.hidden).map(s=>s.id)[0]}}"""


def main():
    pruefen = "--pruefen" in sys.argv
    D = json.load(open(PFAD, encoding="utf-8"))
    abw = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
        ctx = b.new_context(viewport={"width": 1100, "height": 900})
        ctx.route("**/*sibforms.com/**", lambda r: r.fulfill(status=200, body=""))
        ctx.route("**/gc.zgo.at/**", lambda r: r.fulfill(status=200, body=""))
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for f in D["faelle"]:
            for v in f["varianten"]:
                pg.goto("about:blank")
                pg.goto(BASE + v["h"])
                pg.wait_for_timeout(350)
                r = pg.evaluate(JS)
                a = NAME.get(r["st"]) if r["step"] == "es-s3" else None
                if a != v.get("a") or errs:
                    abw.append(f'{f["slug"]}: «{v["s"]}» Seite {v.get("a")}, Check {a} {errs or ""}')
                if not pruefen and a:
                    v["a"] = a
                errs.clear()
            pg.goto("about:blank")
            pg.goto(BASE + f["check"] + "&s=1")
            pg.wait_for_timeout(300)
            if pg.evaluate(JS)["step"] != "es-s1":
                abw.append(f'{f["slug"]}: Einstieg beginnt nicht bei Schritt 1')
        b.close()
    for x in abw:
        print("ABWEICHUNG", x)
    n = sum(len(f["varianten"]) for f in D["faelle"])
    print(f"{len(D['faelle'])} Fälle, {n} Varianten, {len(abw)} Abweichungen")
    if pruefen:
        sys.exit(1 if abw else 0)
    json.dump(D, open(PFAD, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
