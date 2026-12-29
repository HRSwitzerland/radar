#!/usr/bin/env python3
"""Verschickt Versandaufträge aus newsletter/outbox/ über die Brevo-API und verschiebt sie nach newsletter/sent/.

Läuft in GitHub Actions (.github/workflows/newsletter.yml). Benötigt:
  Secret   BREVO_API_KEY            API-Schlüssel aus Brevo (SMTP & API > API Keys)
  Variable BREVO_LIST_ID            ID der Newsletter-Liste (alle Abonnenten)
  Variable BREVO_ALERT_SEGMENT_ID   ID des Segments "EILMELDUNG ist wahr" (optional; ohne: keine Eilmeldungen)
  Variable SENDER_EMAIL            bei Brevo verifizierte Absenderadresse
  Variable SENDER_NAME             Absendername, z.B. "HR Radar"
Ohne API-Key passiert nichts (der Lauf endet ohne Fehler).
"""
import json
import os
import shutil
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    ZURICH = ZoneInfo("Europe/Zurich")
except Exception:  # ohne Zeitzonendaten: Mitteleuropäische Zeit mit einfacher Sommerzeitregel
    ZURICH = None

# Wöchentliche Ausgaben (type "issue") gehen am Ausgabetag um 08:45 Uhr Zürcher Zeit raus, in allen Sprachen
# (von Marc am 29.12.2026 so festgelegt). Liegt der Auftrag vorher bereit, wird die Kampagne bei Brevo auf
# diese Zeit geplant; ist es schon später, wird sofort versendet. Eilmeldungen und Tests gehen immer sofort.
ISSUE_SEND_TIME = (8, 45)


def zurich_offset(d):
    if ZURICH is not None:
        return datetime(d.year, d.month, d.day, 12, tzinfo=ZURICH).utcoffset()
    # Sommerzeit: letzter Sonntag im März bis letzter Sonntag im Oktober
    def last_sunday(month):
        x = datetime(d.year, month, 31)
        return (x - timedelta(days=(x.weekday() + 1) % 7)).date()
    return timedelta(hours=2 if last_sunday(3) <= d < last_sunday(10) else 1)


def issue_send_time(job):
    """Geplanter Versandzeitpunkt (aware datetime) einer Ausgabe oder None."""
    try:
        d = datetime.strptime(job.get("date", ""), "%Y-%m-%d").date()
    except ValueError:
        return None
    off = zurich_offset(d)
    return datetime(d.year, d.month, d.day, *ISSUE_SEND_TIME, tzinfo=timezone(off))

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTBOX = os.path.join(ROOT, "newsletter", "outbox")
SENT = os.path.join(ROOT, "newsletter", "sent")
API = "https://api.brevo.com/v3"


def call(method, path, key, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"api-key": key, "content-type": "application/json", "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read().decode() or "{}"
        return json.loads(raw)


SITE = {}
try:
    SITE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "articles.json"), encoding="utf-8")).get("site", {})
except Exception:
    pass


def main():
    key = os.environ.get("BREVO_API_KEY", "").strip()
    if not key:
        print("BREVO_API_KEY fehlt: Versand ist noch nicht eingerichtet. Nichts zu tun.")
        return 0
    if not os.path.isdir(OUTBOX):
        print("Kein Versand-Ausgang vorhanden.")
        return 0
    list_id = os.environ.get("BREVO_LIST_ID", "").strip()
    alert_seg = os.environ.get("BREVO_ALERT_SEGMENT_ID", "").strip()
    sender = {"email": os.environ.get("SENDER_EMAIL", "").strip(), "name": os.environ.get("SENDER_NAME", "HR Radar").strip()}
    if not list_id or not sender["email"]:
        print("BREVO_LIST_ID oder SENDER_EMAIL fehlt. Bitte als Repository-Variablen hinterlegen.")
        return 1
    os.makedirs(SENT, exist_ok=True)
    failures = 0
    for name in sorted(os.listdir(OUTBOX)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(OUTBOX, name)
        job = json.load(open(path, encoding="utf-8"))
        lang = job.get("lang", "de")
        if lang != "de":
            # Ausgabe in einer anderen Sprache (fr, it, en): eigene Liste und eigenes Eilmeldungs-Segment
            # Repo-Variablen haben Vorrang, sonst die (nicht geheimen) IDs aus data/articles.json -> site
            L = lang.upper()
            lid = os.environ.get(f"BREVO_LIST_ID_{L}", "").strip() or str(SITE.get(f"brevo_list_id_{lang}", "")).strip()
            seg = os.environ.get(f"BREVO_ALERT_SEGMENT_ID_{L}", "").strip() or str(SITE.get(f"brevo_alert_segment_id_{lang}", "")).strip()
            if not lid:
                print(f"{name}: keine Liste für {L} (BREVO_LIST_ID_{L}) konfiguriert, übersprungen.")
                continue
        else:
            lid, seg = list_id, alert_seg
        if job["type"] == "test":
            # Testversand: Kampagne anlegen, aber nur als Test an die angegebenen Adressen schicken, nie an die Liste.
            recipients = {"listIds": [int(lid)]}
        elif job["type"] == "alert":
            if not seg:
                print(f"{name}: kein Eilmeldungs-Segment konfiguriert, übersprungen.")
                continue
            recipients = {"segmentIds": [int(seg)]}
        else:
            recipients = {"listIds": [int(lid)]}
        body = {"name": job["id"], "subject": job["subject"], "previewText": job.get("preheader", ""),
                "sender": sender, "replyTo": sender["email"], "htmlContent": job["html"], "recipients": recipients, "inlineImageActivation": False}
        when = issue_send_time(job) if job["type"] == "issue" else None
        if when is not None and when <= datetime.now(timezone.utc) + timedelta(minutes=5):
            when = None  # Versandzeit erreicht oder vorbei: sofort versenden
        if when is not None:
            body["scheduledAt"] = when.isoformat()
        try:
            created = call("POST", "/emailCampaigns", key, body)
            cid = created["id"]
            if job["type"] == "test":
                call("POST", f"/emailCampaigns/{cid}/sendTest", key, {"emailTo": job["test_to"]})
            elif when is not None:
                # Mit scheduledAt angelegte Kampagnen plant Brevo selbst ein; falls sie doch als Entwurf bleibt, einplanen
                status = call("GET", f"/emailCampaigns/{cid}", key).get("status", "")
                if status == "draft":
                    call("PUT", f"/emailCampaigns/{cid}/status", key, {"status": "queued"})
                job["scheduled_at"] = when.isoformat()
            else:
                call("POST", f"/emailCampaigns/{cid}/sendNow", key)
            job["brevo_campaign_id"] = cid
            with open(os.path.join(SENT, name), "w", encoding="utf-8") as f:
                json.dump({k: v for k, v in job.items() if k != "html"}, f, ensure_ascii=False, indent=1)
            os.remove(path)
            what = ('Test verschickt an ' + ', '.join(job['test_to'])) if job['type'] == 'test' else (
                f"geplant für {job['scheduled_at']}" if job.get('scheduled_at') else 'versendet')
            print(f"{name}: {what} (Kampagne {cid}).")
        except Exception as exc:  # Fehler melden, aber andere Aufträge weiter versuchen
            detail = ""
            if hasattr(exc, "read"):
                try:
                    detail = " " + exc.read().decode()[:500]
                except Exception:
                    pass
            if "no contacts associated" in detail:
                # Liste/Segment ist (noch) leer: kein Fehler, Auftrag als erledigt ablegen, damit er nicht endlos wiederholt wird
                job["skipped"] = "keine Empfänger in Liste/Segment"
                with open(os.path.join(SENT, name), "w", encoding="utf-8") as f:
                    json.dump({k: v for k, v in job.items() if k != "html"}, f, ensure_ascii=False, indent=1)
                os.remove(path)
                print(f"{name}: keine Empfänger in der Liste bzw. im Segment, nichts versendet.")
                continue
            failures += 1
            print(f"{name}: Fehler beim Versand: {exc}{detail}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
