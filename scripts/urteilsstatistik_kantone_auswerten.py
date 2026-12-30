"""Wertet die kantonalen Arbeitsrechtsurteile aus (data/urteilsstatistik/kantone_texte.jsonl.gz) und gleicht sie
mit den Bundesgerichtsurteilen ab: Kantonale Urteile, die das Bundesgericht (ganz oder teilweise) aufgehoben oder
zurückgewiesen hat, werden ausgeschlossen; vom Bundesgericht bestätigte Urteile werden markiert.

Aufruf: python3 scripts/urteilsstatistik_kantone_auswerten.py  (nach urteilsstatistik_auswerten.py)
Ergebnis: data/urteilsstatistik/kantone.json
"""
import json, os, re, sys
from collections import Counter, defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
import urteilsstatistik_auswerten as A
import urteilsstatistik_entsch as ENT

D = A.D

GERICHTE = {
    "GE_CJ": "Cour de justice GE", "VD_TC": "Tribunal cantonal VD", "ZH_OG": "Obergericht ZH", "ZH_HG": "Handelsgericht ZH",
    "BS_APG": "Appellationsgericht BS", "BE_OG": "Obergericht BE", "TI_TRAC": "Tribunale d'appello TI", "FR_TC": "Tribunal cantonal FR",
    "BL_KG": "Kantonsgericht BL", "AG_OG": "Obergericht AG", "SO_OG": "Obergericht SO", "GR_KG": "Kantonsgericht GR",
    "NE_TC": "Tribunal cantonal NE", "SZ_KG": "Kantonsgericht SZ", "ZG_OG": "Obergericht ZG", "AR_OG": "Obergericht AR",
    "SG_KG": "Kantonsgericht SG", "LU_KG": "Kantonsgericht LU", "TG_OG": "Obergericht TG", "SH_OG": "Obergericht SH",
    "NW_OG": "Obergericht NW", "UR_OG": "Obergericht UR", "GL_OG": "Obergericht GL", "JU_TC": "Tribunal cantonal JU",
    "VS_BZG": "Kantonsgericht VS", "VS_TC": "Tribunal cantonal VS", "OW_OG": "Obergericht OW", "AI_KG": "Kantonsgericht AI",
}
ART_RX = re.compile(r"(?i)art\.\s*(3[1-6]\d[a-z]?)(?:\s*(?:al\.|Abs\.|cpv\.)\s*\d+)?(?:\s*(?:let\.|lit\.|lett\.)\s*[a-z])?\s*(?:OR|CO)\b")
OEFFENTLICH = re.compile(r"Personalgesetz|Personalrecht des Kantons|personalrechtlich|öffentlich-rechtliche[ns]? (?:Arbeits|Anstellungs|Dienst)|"
                         r"\bLPAC\b|\bLPers\b|statut du personnel|rapports de service|droit public|Beamte|fonctionnaire|"
                         r"legge sull'ordinamento degli impiegati|LORD|dipendenti dello Stato|Verwaltungsgericht|recours de droit administratif|"
                         r"assurance[- ]chômage|Arbeitslosenversicherung|\bLACI\b|\bAVIG\b|assicurazione contro la disoccupazione", re.I)
PRIVAT = re.compile(r"Arbeitsvertrag|contrat de travail|contratto di lavoro|Arbeitgeber|employeu|datore di lavoro", re.I)
KOPF_POS = re.compile(r"prud.?hom|Arbeitsgericht|arbeitsrechtlich|Arbeitsvertrag|Arbeitsverhältnis|contrat de travail|droit du travail|contratto di lavoro|diritto del lavoro|"
                      r"Pretura.{0,40}lavoro|Forderung aus Arbeit|Lohnforderung|licenciement|Kündigung|licenziamento|salaire|Lohn\b|salario", re.I)
KOPF_NEG = re.compile(r"assurances? sociales|Sozialversicherung|IV-Stelle|Invalidenversicherung|Office cantonal de l.emploi|chômage|Arbeitslosenkasse|Arbeitslosenversicherung|"
                      r"droit administratif|Verwaltungsrecht|SPOP|Service de la population|Unfallversicherung|assurance-invalidité|Ausgleichskasse|caisse de compensation|"
                      r"Strafkammer|pénal|Steuer|fiscal|Personalrecht|LPAC|statut du personnel|Kindes- und Erwachsenen|Migrationsamt|\bbail\b|Miet|locazione|locataire|"
                      r"assicurazion|Krankenversicher|Schuldbetreibung|poursuite|Konkurs|faillite|\bEhe|divorce|divorzio|CHAMBRE ADMINISTRATIVE|Chambre administrative|"
                      r"Rechtsöffnung|mainlevée|rigetto dell.opposizione|SchKG|\bLP\b|\bLEF\b|LAFam|FamZG|allocations? familiales|bourses|police du commerce|"
                      r"Verwaltungsgericht|Tribunale cantonale amministrativo|droit public", re.I)
STARK = re.compile(r"prud.?hom|Arbeitsgericht|arbeitsrechtlich|Forderung aus Arbeits|Pretura.{0,60}lavoro|diritto del lavoro|contratto di lavoro|"
                   r"Geschäfts-Nr\.:\s*LA\d|droit du travail|contrat de travail|Arbeitsvertrag|Lohnforderung", re.I)
STARK_NEG = re.compile(r"Scheidung|divorce|divorzio|Eheschutz|assurances? sociales|Sozialversicherung|Invalidenversicherung|assurance-invalidité|"
                       r"chômage|Arbeitslosen|CHAMBRE ADMINISTRATIVE|Chambre administrative|Verwaltungsgericht|Rechtsöffnung|mainlevée", re.I)


def ist_arbeitsrecht(t):
    kopf = t[:2500]
    kns = re.sub(r"\s", "", kopf).lower()
    if re.search(r"assurancessociales|droitadministratif|verwaltungsgericht|sozialversicherung|assicurazionisociali|chambreadministrative", kns):
        return False
    if STARK.search(kopf) and not STARK_NEG.search(kopf):
        return True
    return bool(KOPF_POS.search(kopf)) and not KOPF_NEG.search(kopf) and len(PRIVAT.findall(t)) >= 2


ZAHL = re.compile(r"\b\d{1,3}(?:['’]\d{3})+(?:[.,]\d{2})?\b")


def gericht(hier):
    if "GE_CJ" in hier and "GE_CJ_003" not in hier:
        return None  # Genf: nur die Chambre des prud'hommes der Cour de justice
    for k in GERICHTE:
        if k in hier:
            return k
    return None


SIGNAL = re.compile(r"(?:Demnach (?:erkennt|beschliesst|verfügt|entscheidet)[^:]{0,80}:|Es wird (?:erkannt|beschlossen|entschieden|verfügt)[^:]{0,30}:|"
                    r"Par ces motifs|PAR CES MOTIFS|p\s?r\s?o\s?n\s?o\s?n\s?c\s?e\s*:|Per questi motivi|decide\s*:|pronuncia\s*:|://:|erkannt\s*:|beschlossen\s*:|"
                    r"Au fond\s*:|A la forme\s*:|À la forme\s*:|Dispositiv\s*:|Entscheid\s*:)", re.I)
VERDIKT = re.compile(r"abgewiesen|gutgeheissen|gutgeheißen|eingetreten|bestätigt|aufgehoben|rejet|admis|confirm|annul|réform|respint|accolt|irricevib|irrecevab|"
                     r"verpflichtet|condamn|abgeschrieben|rayée|stralciat|Klage", re.I)


def dispositiv(t):
    """Kantonale Dispositive sind uneinheitlich: letztes Dispositiv-Signal, auf das ein Entscheid folgt."""
    tail = t[-9000:]
    best = None
    for m in SIGNAL.finditer(tail):
        if VERDIKT.search(tail[m.end():m.end() + 700]):
            best = m
    if best is None:
        ms = list(SIGNAL.finditer(tail))
        best = ms[-1] if ms else None
    return re.sub(r"\s+", " ", tail[best.end():] if best else tail[-1500:])


def ergebnis(d):
    x = re.sub(r"\b([A-Za-z]{1,3})\.?_{2,}", r"\1", d[:1500]).lower()
    if re.search(r"abgeschrieben|rayée? du rôle|stralciat|gegenstandslos|sans objet|privo d'oggetto|retrait de l'appel|rückzug", x[:400]):
        return "abgeschrieben"
    teil = re.search(r"teilweise gutgeheissen|teilweise gutgeheißen|partiellement admis|parzialmente accolt|admet partiellement|l'admet partiellement|réforme partiellement|in parte", x)
    gut = re.search(r"(?:berufung|beschwerde|appel|recours|appello|ricorso|reclamo)[^.]{0,100}(?:gutgeheissen|gutgeheißen|admis|accolt)|(?:admet|accoglie) l[ae'] ?(?:appel|recours|appello|ricorso|reclamo)|\bannule\b|\bréforme\b|l'admet|les admet|renvoie la cause|zurückgewiesen|aufgehoben|annullat|riformat", x)
    ab = re.search(r"(?:berufung|beschwerde|appel|recours|appello|ricorso|reclamo)[^.]{0,100}(?:abgewiesen|rejet|respint)|rejette l'appel|rejette le recours|\b(?:le|la|les) rejette\b|rejette ledit|rejette (?:cet|ces) |\bconfirme\b|bestätigt|confermat|respinge", x)
    x = re.sub(r"soweit (?:darauf )?(?:einzutreten ist|eingetreten werden kann)|dans la mesure (?:où il est |de sa )?recevab\w*|nella misura in cui è ammissibile", "", x)
    nicht = re.search(r"nicht eingetreten|irrecevable|inammissibil|irricevibil|n'entre pas en matière", x)
    erste = not (gut or ab or teil) and not re.search(r"berufung|beschwerde|appel|recours|appello|ricorso|reclamo|rekurs", x[:700]) and re.search(r"klage wird|demande|conclusions|petizione|azione", x[:700])
    if erste:
        return "erste_instanz"
    if teil or (gut and ab):
        return "teilweise"
    if gut:
        return "gutgeheissen"
    if ab:
        return "abgewiesen"
    if nicht:
        return "nicht_eingetreten"
    return "unklar"


def berufung_von(t):
    """Wer hat das Rechtsmittel ergriffen (Arbeitnehmer/in oder Arbeitgeber/in)?"""
    kopf = re.sub(r"\s+", " ", t[:5000])
    w_ag = r"\b(?:employeu\w*|Arbeitgeber\w*|datore|datrice|défenderesse|Beklagte\w*|convenut\w*|société|SA\b|Sàrl|AG\b|GmbH|Sagl)"
    w_an = r"\b(?:employée?|travailleu\w*|Arbeitnehmer\w*|lavorat\w*|dipendente|demandeu\w*|Kläger\w*|attor\w*|attrice)"
    rolle = r"(?:appelante?|Berufungskläger\w*|appellante|recourante?|Beschwerdeführer\w*|ricorrente)"
    v = re.search(r"(?:appel|recours) interjeté par [^,]{0,70},(?: à [^,]{0,50},)? (demand|défend)", kopf)
    if v:
        return "AN" if v.group(1) == "demand" else "AG"
    m = re.search(rolle, kopf)
    if not m:
        return None
    fenster = kopf[max(0, m.start() - 260):m.start()]
    cut = list(re.finditer(r"\bgegen\b|\bcontre\b|d'avec|\bcontro\b|\bin Sachen\b|\bParteien\b|\bEntre\b|\bEn la cause\b|\bnella causa\b|Gerichtsschreiber\w*|greffi\w+", fenster))
    if cut:
        fenster = fenster[cut[-1].end():]
    fenster += kopf[m.start():m.end()]
    ag = re.search(w_ag, fenster)
    an = re.search(w_an, fenster)
    # Bezeichnung «(ci-après: l'employée)» o.ä. nahe beim Rollenwort gewinnt
    if ag and not an:
        return "AG"
    if an and not ag:
        return "AN"
    if not ag and not an:
        f2 = fenster
        if re.search(r"\b(?:Monsieur|Madame|Herr|Frau|Signora?)\b", f2):
            return "AN"
        return None
    if ag and an:
        return "AG" if ag.start() > an.start() else "AN"
    return None


def main():
    rows = A.lade("kantone_texte.jsonl.gz")
    # zweite Quelle (opencaselaw.ch, CC0): nur Urteile, die bei entscheidsuche fehlen
    if os.path.exists(os.path.join(D, "kantone_ocl_texte.jsonl.gz")):
        rows += A.lade("kantone_ocl_texte.jsonl.gz")
    if not rows:
        print("keine kantonalen Daten")
        return
    bger = json.load(open(os.path.join(D, "urteile.json"), encoding="utf-8"))["urteile"]
    btexte = {r["ref"]: r["text"] for r in A.lade("texte.jsonl.gz")}
    # Index Bundesgericht: (Kanton, Datum Vorinstanz) -> Urteile
    bidx = defaultdict(list)
    for b in bger:
        if b.get("kanton") and b.get("vorinstanz_datum"):
            bidx[(b["kanton"], b["vorinstanz_datum"])].append(b)
    bkopf = defaultdict(list)
    for b in bger:
        if b.get("kanton"):
            bkopf[b["kanton"]].append((b, re.sub(r"\s+", " ", btexte.get(b["ref"], "")[:8000])))
    korr = {}
    kp = os.path.join(D, "korrekturen_kantone.json")
    if os.path.exists(kp):
        korr = json.load(open(kp, encoding="utf-8"))
    out, raus = [], Counter()
    for r in rows:
        t = r["text"]
        g = gericht(r.get("hierarchy", ""))
        if not g:
            raus["gericht"] += 1
            continue
        if (r.get("ref") or "").startswith("TPRAC"):  # Prud'hommes de l'administration cantonale VD: öffentliches Personalrecht
            raus["oeffentlich"] += 1
            continue
        arts = Counter(ART_RX.findall(t))
        kopf = t[:2500]
        if not ist_arbeitsrecht(t):
            raus["kein_arbeitsrecht"] += 1
            continue
        arbeitsgericht = re.search(r"prud.?hom|Arbeitsgericht|Pretura|arbeitsrechtliche Forderung|Forderung aus Arbeitsvertrag", kopf, re.I)
        zivil = arbeitsgericht or re.search(r"courd.appelcivile|chambredesprud|zivilkammer|cameracivile|chambrecivile", re.sub(r"[\s’]", "", kopf).lower().replace("'", "'"))
        if not zivil and len(re.findall(r"\bStPO\b|\bCPP\b|Beschuldigt|imputat[oa]|Staatsanwaltschaft|Ministère public|Ministero pubblico", t)) >= 3:
            raus["strafrecht"] += 1
            continue
        if not arbeitsgericht and len(OEFFENTLICH.findall(t)) >= 2:
            raus["oeffentlich"] += 1
            continue
        kt = g[:2]
        rec_t = {"gegenstand": r.get("title", ""), "art": dict(arts), "_text": t}
        th = A.themen(rec_t)
        disp = dispositiv(t)
        e = ergebnis(disp)
        # Abgleich mit dem Bundesgericht
        bstatus, bref = None, None
        kand = bidx.get((kt, r["date"][:10]), [])
        if kand:
            zk = set(ZAHL.findall(t))
            best = None
            for b in kand:
                zb = set(ZAHL.findall(btexte.get(b["ref"], "")))
                ov = len(zk & zb)
                if best is None or ov > best[0]:
                    best = (ov, b)
            if best and (best[0] >= 2 or len(kand) == 1):
                b = best[1]
                bref = b["ref"]
                bstatus = {"gutgeheissen": "aufgehoben", "teilweise": "aufgehoben", "kreuz": "aufgehoben",
                           "abgewiesen": "bestaetigt", "nicht_eingetreten": "bestaetigt"}.get(b["ergebnis"], "offen")
        if bref is None and len(r["ref"]) >= 6:
            # das Bundesgericht nennt die Dossiernummer der Vorinstanz oft im Kopf (C/…/…, LA…, 12.20…)
            rx = re.compile(r"(?<![\w./])" + re.escape(r["ref"]) + r"(?![\w/]|\.\d)")
            for b, kopf_b in bkopf.get(kt, ()):
                if rx.search(kopf_b):
                    bref = b["ref"]
                    bstatus = {"gutgeheissen": "aufgehoben", "teilweise": "aufgehoben", "kreuz": "aufgehoben",
                               "abgewiesen": "bestaetigt", "nicht_eingetreten": "bestaetigt"}.get(b["ergebnis"], "offen")
                    break
        if bstatus == "aufgehoben":
            raus["vom_bger_geaendert"] += 1
            continue
        fb = "337c" if "fristlos" in th else "336a" if ("missbraeuchlich" in th or "sperrfrist" in th) else "glg" if "gleichstellung" in th else None
        bst, _ = ENT.bestes(t, fb, kantonal=True) if (fb or arts.get("336a") or arts.get("337c")) else (None, [])
        rec = {"id": r["id"], "ref": r["ref"], "date": r["date"][:10], "lang": r["lang"], "gericht": g, "kanton": kt,
               "ergebnis": e, "berufung_von": berufung_von(t), "themen": th, "bger": bref, "bger_status": bstatus,
               "entsch": {"art": bst["art"], "mt": bst["v"], "quelle": "auto"} if bst else None,
               "merkmale": ENT.merkmale(t), "laenge": r.get("laenge"),
               "url": (r.get("meta") or {}).get("att_content_url")}
        k_ = dict(korr.get(r["id"], {}))
        mp_ = k_.pop("merkmale_patch", None)
        rec.update(k_)
        if mp_:
            rec["merkmale"] = {**(rec.get("merkmale") or {}), **mp_}
        if rec.get("ausschliessen"):
            raus["manuell"] += 1
            continue
        out.append(rec)
    json.dump({"stand": date.today().isoformat(), "urteile": out, "ausgeschlossen": dict(raus)},
              open(os.path.join(D, "kantone.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(rows), "geholt;", len(out), "ausgewertet; ausgeschlossen:", dict(raus))
    print("Gerichte:", Counter(x["gericht"] for x in out).most_common())
    print("Ergebnis:", Counter(x["ergebnis"] for x in out))
    print("Berufung von:", Counter(x["berufung_von"] for x in out))
    print("BGer:", Counter(x["bger_status"] for x in out))
    print("Themen:", Counter(t for x in out for t in x["themen"]))
    print("Entschädigung:", Counter(x["entsch"]["art"] for x in out if x["entsch"]))


if __name__ == "__main__":
    main()
