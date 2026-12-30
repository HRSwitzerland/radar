# HR Radar

Tägliche Newsplattform für HR-Profis in der Schweiz: Arbeitsrecht, Gesetze, Lohn und Vorsorge, Arbeitsmarkt, Gesundheit und Führung, HR-Tech und KI, HR-Praxis, dazu die Rubrik Legal & Compliance mit Rechtsänderungen für Unternehmen und KMU. Jeder Beitrag mit Quellen.

## Aufbau
- `data/articles.json` – einzige Inhaltsquelle: Einstellungen (`site`), Artikel, Kennzahlen, Termine
- `build.py` – erzeugt alle Seiten: `python3 build.py` (prüft Pflichtfelder und bricht bei Fehlern ab)
- `assets/style.css` – Design
- `tools.py` – Rechner (Kündigung/Sperrfrist, Lohnfortzahlung, Ferien, BVG) und Hilfsfunktionen; die Rechner laufen im Browser
- Erzeugt: `aenderungen.html` (Zeitleiste aus `effective`-Daten und `termine`), `woche/<JJJJ-WW>.html` (Wochenrückblicke), `rechner/`, `index.html`, `artikel/<id>.html`, `rubrik/<rubrik>.html`, `archiv.html`, `suche.html` + `search.json`, `newsletter.html`, `ueber.html`, `feed.xml`, `feeds/<rubrik>.xml`

## Anrede: du / tu (Pflicht, seit 24.12.2026)
Marc hat am 24.12.2026 entschieden: **die ganze Website und der Newsletter duzen die Leserinnen und Leser, auf Deutsch und auf Französisch** («wirklich alles»).
- **Deutsch:** «du», «dein», «dir», «dich»; Handlungsempfehlungen als Imperativ in der Du-Form («Prüfe, ob dein Reglement …», «Halte fest …», «Lass dir … bestätigen»), nicht «Prüfen Sie». Gilt für Titel, Teaser, Text, takeaways, Themenseiten, Praxisfragen, Aufhänger, Oberflächentexte und E-Mails. Grussformel in E-Mails: «Hallo».
- **Französisch:** «tu», «ton/ta/tes», «toi»; Imperativ in der Tu-Form («Vérifie si ton règlement …», «Assure-toi que …», «Ne te fie pas …»), nicht «vous»/«Vérifiez»/«Veuillez». Grussformel: «Bonjour».
- **Italienisch:** «tu», «tuo/tua», «ti»; Imperativ in der Tu-Form («Verifica se il tuo regolamento …», «Assicurati che …»), nicht «Lei»/«Verifichi». Grussformel: «Ciao».
- **Englisch:** «you», Imperativ («Check whether your regulations …»), sachlich und ohne «Dear Sir or Madam». Grussformel: «Hello».
- **Ausnahme:** Mustertexte, die HR an Mitarbeitende, Behörden oder Arbeitgeber schickt (Kündigungsschreiben, Verwarnung, Freistellung, Formulierungsbeispiele in Anführungszeichen für Gespräche), bleiben in der formellen Anrede «Sie» bzw. «vous». «Sie»/«sie» in der dritten Person (die Klägerin, die Behörde) ist davon nicht betroffen.

## Artikelformat (in `articles`, neue Artikel OBEN einfügen)
```json
{
  "id": "slug-a-z-0-9",
  "published": "JJJJ-MM-TT",
  "date": "JJJJ-MM-TT (Datum des Ereignisses, optional)",
  "category": "arbeitsrecht | gesetze | lohn | arbeitsmarkt | gesundheit | digital | praxis | legal",
  "featured": true,
  "tags": ["Stichwort"],
  "title": "...",
  "teaser": "1-2 Sätze für Karten und Einleitung",
  "summary": "In 30 Sekunden: 2-4 Sätze",
  "sections": [{"h": "Zwischentitel", "p": "Absatz"}],
  "takeaways": ["Konkreter Hinweis, ohne vorangestelltes «Das heisst für HR:»"],
  "refs": ["Art. 336 OR"],
  "effective": "JJJJ-MM-TT (optional)",
  "sources": [{"label": "Quelle, Datum", "url": "https://..."}]
}
```
Optional `"themen": ["slug", ...]` (höchstens 3): legt die Themenseiten-Verweise eines Beitrags fest, wenn die automatische Zuordnung über Tags und Titelwörter falsch läuft (z.B. «Krankheit» im Titel eines ALV-Urteils führt sonst zur Themenseite Sperrfristen).

## Juristische Qualitätskontrolle (Pflicht vor jedem Push, seit 23.12.2026)
Nach einer externen Prüfung von Marc so festgelegt. Jeder neue oder geänderte Beitrag zu einem Urteil oder einer Rechtsfrage (DE und FR) wird vor dem Commit gegen diese Liste geprüft; Unstimmigkeiten werden korrigiert, nicht nur gemeldet:
1. Originalentscheid bzw. Gesetzestext vollständig lesen (bei Urteilen über opencaselaw `get_decision`, nicht nur Regeste oder Zusammenfassung). Sachverhalt und Erwägungen auseinanderhalten.
2. Jede zitierte Bestimmung prüfen: Sieht sie die behauptete Rechtsfolge wirklich vor? Fachbegriffe exakt verwenden (z.B. AVIG: «Aufschub» nach Art. 11a ≠ «Einstellung in der Anspruchsberechtigung» nach Art. 30; «Mindestdienst» ≠ «Notdienst»; «Sperrfrist» nur für Art. 336c OR).
3. Keine Verallgemeinerung eines Einzelfalls: Titel und Takeaways dürfen nicht weiter gehen als das Urteil. Hängt das Ergebnis von den Umständen ab, das im Text und im Titel sagen («Wann …», «Unter welchen Voraussetzungen …»).
4. Offengelassene Fragen als offen kennzeichnen, auch in Takeaways und Newsletter-Texten. Hängige Rechtsmittel (Weiterzug ans Bundesgericht/Obergericht) in Teaser oder Zusammenfassung erwähnen.
5. Übertragbarkeit prüfen: Urteile zu öffentlichem Personalrecht (BPG, kantonale Personalgesetze), Steuer- oder Sozialversicherungsrecht nicht ungeprüft auf privatrechtliche Arbeitsverhältnisse übertragen; den Unterschied ausdrücklich benennen. Bei Empfehlungen zu Personendaten die Grenzen von Art. 328b OR und DSG (Zweck, Erforderlichkeit, Verhältnismässigkeit) nennen; eine Einwilligung rechtfertigt nicht jede Bearbeitung.
6. Takeaways, Teaser und Titel zuletzt gegen den Haupttext abgleichen: keine Abweichung im Inhalt (z.B. «nur die IV» im Takeaway, wenn das Urteil «IV oder eine andere Sozialversicherung» sagt).
7. Themenseiten-Verweise des Beitrags kontrollieren (Artikelseite nach dem Build ansehen); bei falscher Zuordnung `themen` setzen.
8. Die französische Fassung muss dieselben Präzisierungen enthalten.

`featured: true` macht einen Artikel zum Top-Thema auf der Startseite, aber nur am Tag seiner Veröffentlichung (Erscheinungstag = neuester Tag). Sobald neuere Artikel erscheinen, rückt automatisch der neueste Artikel nach oben.

Legal-Beiträge (`category: "legal"`) werden **nie Top-Thema**: `featured` bei Legal-Artikeln nicht setzen; build.py überspringt sie ohnehin. Auch sonst zeigt die Startseite Legal zurückhaltend (höchstens 1 Legal-Beitrag bei «Ebenfalls wichtig», 2 bei «Neueste Beiträge», keiner in der Wochenkarte, 1 im Hintergrund-Block; einstellbar in `HOME_MAX` in build.py). In der Rubrik Legal, im Archiv und im Newsletter erscheinen weiterhin alle Legal-Beiträge.

Jeden Tag ergänzt eine geplante Aufgabe neue Artikel, führt `build.py` aus und pusht. GitHub Pages veröffentlicht automatisch.

## Rubrik Legal & Compliance
`legal`: Gesetzes- und Verordnungsänderungen für Unternehmen und KMU ausserhalb des Arbeitsrechts, z.B. Gesellschaftsrecht, Handels- und Transparenzregister, Vertrags- und Haftpflichtrecht, Datenschutz, Wettbewerbs- und Kartellrecht, Geldwäscherei, Immaterialgüterrecht, Mehrwertsteuer-Verfahren, Digitalisierung (E-ID), Lieferketten und Nachhaltigkeit sowie EU-Recht mit Wirkung auf Schweizer Firmen. Arbeitsrechtliche Gesetzgebung bleibt in `gesetze`.

## Urteils-Feed (Bundesgericht)
- `.github/workflows/urteile.yml` ruft dreimal täglich `scripts/urteile_feed.py` auf (ca. 05:20, 11:50 und 15:50 Uhr Zürcher Winterzeit). Das Skript holt die Bundesgerichtsentscheide der letzten 45 Tage (bis 14.12.2026: 21 Tage) im Volltext von entscheidsuche.ch (offene Daten, Elasticsearch-Schnittstelle `_search.php`) und speichert die für HR und Legal relevanten unter `data/urteile/` (Volltext `<Nummer>.txt`, Übersicht `index.json` mit Nummer, Datum, Gegenstand, Ergebnis, Link zum Bundesgericht und Feld `erfasst` = erstmals aufgetaucht). Einträge älter als 60 Tage fallen weg.
- Grund: bger.ch, search.bger.ch, relevancy.bger.ch und bger.li blockieren automatische Abrufe (Bot-Schutz bzw. robots.txt). Diese Seiten nicht direkt abrufen und den Schutz nicht umgehen.
- entscheidsuche.ch übernimmt neue Urteile mit einigen Tagen Verzögerung. Ganz frische Urteile (z.B. nur bei caselaw.info gemeldet) deshalb als «noch zu prüfen» führen, bis der Volltext da ist.
- `data/urteile/` nur über die Action ändern; Auswahl der Abteilungen und Stichwörter in `REGELN` im Skript.

## Farben und Lesbarkeit
Jede Rubrik hat in `build.py` (`PALETTE`) eine Akzent- und eine Hintergrundfarbe. `build.py` leitet daraus automatisch eine helle und eine dunkle Variante (Dunkelmodus) ab und prüft bei jedem Build den Kontrast nach WCAG AA (mindestens 4,5:1) für Titel und Akzenttext auf dem Rubrik-Hintergrund. Ist ein Wert zu tief, bricht der Build mit «FEHLER Kontrast» ab. Farben nie direkt in HTML oder Artikeltexte schreiben, sondern nur über `PALETTE`.

Grundfarben in `assets/style.css` (je hell und dunkel definiert):
- Text auf Koralle (`--accent`) immer mit `--on-accent`, Text auf Gelb (`--sun`) immer mit `--on-sun`, nie `#fff`.
- Dunkle Flächen (Wochenkarte, Hintergrund-Block, Newsletter-Block) mit `--inverse`, `--on-inverse` und `--inverse-accent`, nie mit `--ink` als Hintergrund (kippt sonst im Dunkelmodus).
- Fokusring: `--focus`. Handschrift (Caveat) nur im Logo-Untertitel; `.hand` ist ein ruhiger Kicker in Grossbuchstaben.

## Impressum und Datenschutzerklärung
`build.py` (`build_legal`) erzeugt `impressum.html` und `datenschutz.html` erst, wenn in `data/articles.json` unter `site` die Felder `publisher` (ohne eckige Klammern) und `contact_email` ausgefüllt sind. Dann erscheinen auch die Links im Footer, auf der Über-Seite und bei der Newsletter-Einwilligung, und die Kontaktadresse steht im Footer, auf der Über-Seite und auf der Stellenseite.
Aktiv seit 30.11.2026: Herausgeber «HR Radar», Kontakt `newsletter@hr-radar.ch`. Bewusst ohne Personennamen; keinen Namen ergänzen, ausser der Herausgeber verlangt es. `site.publisher_about` beschreibt den Herausgeber ohne Namen (HR-Leiter, Rechtsanwalt, Betriebswirtschafter, spezialisiert auf Arbeitsrecht und HR-Praxis); der Text erscheint im Impressum, auf der Über-Seite und auf `redaktion.html` («So arbeitet die Redaktion», `build_redaktion`). Der Text ist ein Entwurf und muss vor dem Aktivieren rechtlich geprüft werden; bei neuen Diensten (z.B. anderes Hosting, eigene Schriften statt Google Fonts) den Text in `build_legal` anpassen.

## Fristen-Kalender
`build.py` (`build_calendar`) erzeugt bei jedem Build `termine.ics`: alle `effective`-Daten der Artikel und alle `termine`, kommend plus die letzten 60 Tage. Abonnieren über `aenderungen.html#kalender` (webcal-Link, Google Kalender, Link zum Kopieren für Outlook). Die Startseite verlinkt im Termine-Panel dorthin.

## Schriften
Seit 24.12.2026: Inter Tight (Titel, `--font-display`), Inter (Text, `--font-body`) und IBM Plex Mono liegen lokal in `assets/fonts/` (SIL Open Font License, Lizenzdateien im Ordner) und werden in `assets/style.css` per `@font-face` geladen. Der Newsletter lädt dieselben Dateien über `assets/email-fonts.css`. Keine Anfragen an Google Fonts. Fraunces und Nunito werden nicht mehr verwendet.

## Logo und Bildwelt
Logo seit 24.12.2026: Ordnerstapel (drei liegende Bundesordner in Violett, Grün, Koralle; `LOGO` in build.py). Ordner-Motiv: Titelbild der Startseite (`binder_stack_svg`), Ordnerrücken auf Rubrik-, Themen- und Übersichtsseiten (`.cat-big`), Kacheln der Startseite, Newsletter-Kopf. Logo-PNG, Favicons, Apple-Touch-Icon, feste Vorschaubilder (`assets/og/default.png`, Rubrikbilder) und das Newsletter-Kopfbild erzeugt `python3 scripts/brand_assets.py` (Playwright + Pillow), nur bei Designänderungen nötig. Die Bestätigungs-Mails (Double-Opt-in) erzeugt `python3 scripts/doi_vorlagen.py` nach `newsletter/vorlagen/`; das HTML liegt in Brevo in den Vorlagen #7 (DE) und #15 (FR) und muss dort nach Änderungen neu eingefügt werden (zuletzt 24.12.2026).

## Newsletter-Hinweise
`nl_inline()` in build.py: kurze Anmeldung (alle Rubriken und Eilmeldungen) auf der Startseite, unter jedem Artikel (Titel mit Rubrikname) und auf jeder Themenseite.

## Vorschaubilder pro Artikel
`og.py` zeichnet für jeden Artikel ein Vorschaubild (1200 x 630, `assets/og/artikel/<id>.png`) mit Rubrikfarbe, Logo, Rubrik, Titel und Datum, dazu Hinweise wie «gilt ab» oder «Hintergrund». `build.py` (`article_og`) zeichnet ein Bild nur neu, wenn sich Titel, Rubrik, Datum oder Hinweise ändern (`manifest.json`), und hängt `?v=` an die Adresse, damit LinkedIn und Teams neue Bilder laden. Benötigt Pillow; ohne Pillow gilt weiterhin das Rubrikbild. Schriften für die Bilder: `assets/og/fonts` (Inter, Inter Tight; SIL OFL). Nach Gestaltungsänderungen in `og.py` `OG_VERSION` in build.py erhöhen.

## Startseite: Aufbau
Reihenfolge: Top-Thema (ohne Illustration, mit erstem «Das heisst für HR»-Hinweis) und «Ebenfalls wichtig», dann «Auf einen Blick» (Kennzahlen, Termine). Jeder Beitrag erscheint nur einmal als Karte: Top-Thema, «Ebenfalls wichtig», Hintergrund-Block, «Neueste Beiträge» (auf dem Handy zuerst 6, Rest per Knopf). «Die Rubriken» ist ein kompaktes Verzeichnis mit Beiträgen, die weiter oben noch nicht stehen. Nach «Neueste Beiträge» steht eine kurze Newsletter-Anmeldung (alle Rubriken und Eilmeldungen; Themenwahl auf `newsletter.html`).

## Themenseiten (Landingpages) und SEO
- `data/themen.json`: evergreen Themenseiten unter `thema/<slug>.html` (Grundlagen, FAQ, Rechner, automatisch verlinkte Beiträge über `match.tags` und `match.words`). Dazu `thema/index.html` und die automatische Seite `thema/neuerungen-<Jahr>.html` aus allen `effective`-Daten und `termine` des kommenden Jahres.
- `build.py` erzeugt pro Seite Canonical-URL, Open-Graph- und Twitter-Tags, strukturierte Daten (NewsArticle, BreadcrumbList, CollectionPage, FAQPage, WebSite mit Suche), `sitemap.xml`, `robots.txt` und `404.html`.
- Vorschaubilder für soziale Medien liegen in `assets/og/` (je Rubrik ein Bild, dazu `default.png`, `logo.png`, `favicon.png`).
- Bei eigener Domain: `site.url` in `data/articles.json` anpassen, dann stimmen Canonical-URLs, Sitemap und robots.txt automatisch.

## Wochenrückblick
Wochenseiten entstehen automatisch aus allen Artikeln einer ISO-Kalenderwoche (Top 5: Top-Thema, dann Anzahl Quellen).
Optional ergänzt die Freitags-Ausgabe eine redaktionelle Einordnung in `weeks`:
```json
"weeks": [{"id": "2026-48", "title": "Kurzer Titel der Woche", "intro": "3-5 Sätze Einordnung"}]
```

## Hintergrundartikel (mit Freigabe)
- Entwürfe liegen als einzelne Datei in `data/drafts/<id>.json` (gleiches Format wie ein Artikel, dazu `"type": "hintergrund"`).
- `build.py` erzeugt dafür eine Vorschau unter `vorschau/<id>.html` (noindex, nirgends verlinkt, mit Entwurfs-Banner).
- Freigabe: Datei aus `data/drafts/` löschen, Artikel mit `published` = Freigabedatum OBEN in `articles` einfügen, `python3 build.py`, pushen.
- Veröffentlichte Hintergrundartikel erscheinen auf der Startseite («Hintergrund & Analyse») und unter `hintergrund.html`.

## Newsletter (jeden Dienstag) und Eilmeldungen
- Ausgaben stehen in `newsletters`: `{"id": "JJJJ-WW", "label": "KW WW/JJJJ", "date": "JJJJ-MM-TT", "title": "...", "intro": "...", "aufhaenger": "...", "lead": "<artikel-id>"}`. Eine Ausgabe enthält alle Beiträge der letzten 7 Tage, pro Rubrik höchstens 4. Die Redaktion legt jeden Dienstag in der Morgenausgabe eine Ausgabe an.
- **Aufhänger (`"aufhaenger"`, seit KW 52/2026):** kurzer, gern augenzwinkernder bis leicht satirischer Wochenrückblick (3-4 Sätze, ca. 60-90 Wörter) mit einem Aufhänger aus der Woche. Er steht oben im Newsletter in einem gelben Kasten «Die Woche mit einem Augenzwinkern» und ersetzt dort die nüchterne Einleitung (`intro` bleibt für Vorschautext und Webarchiv). Witz über Situationen und Abläufe, nie über Personen, Firmen in Schwierigkeiten, Betroffene oder Parteien; politisch neutral; keine erfundenen Fakten. Der letzte Satz sagt, was das für HR heisst. Jede Ausgabe bekommt einen neuen Aufhänger zu den Themen ihrer eigenen Woche; das Beispiel zeigt nur den Ton und wird nie wiederverwendet. Fehlt das Feld, zeigt der Newsletter wie früher die Einleitung (`intro`). Beispiel KW 52/2026: «Kurz vor Weihnachten hat das Parlament noch einmal aufgeräumt wie andere ihren Schreibtisch: zwölf Sonntagsverkäufe abgelehnt, die sechste Ferienwoche für Lernende mit einer einzigen Stimme versenkt und die Zuwanderungsabgabe mitten in der Nacht gestrichen. […] Für dich heisst das vor allem: Kurzarbeit nachrechnen, Quellensteuertarife einspielen und dann mit gutem Gewissen in die Festtage.» Französisch über `fr_todo.py newsletters` mitübersetzen (Wortwitz sinngemäss, nicht wörtlich).
- **Top-Thema der Ausgabe bewusst wählen:** In der Ausgabe `"lead": "<artikel-id>"` setzen, mit dem wichtigsten und aktuellsten Thema der Woche (keine Legal-Beiträge). Ein `featured`-Beitrag vom Vortag wird nicht automatisch Top-Thema; Beiträge mit überholtem Zeitbezug («ab heute», «morgen entscheidet …») nur nehmen, wenn sie vorher aktualisiert wurden. Ohne `lead` wählt `newsletter.py` wie bisher (featured, sonst Hintergrund, sonst neuester Beitrag).
- Eilmeldung: im Artikel `"alert": true` setzen (nur bei sehr grosser Tragweite).
- `build.py` legt Versandaufträge in `newsletter/outbox/` ab (nur wenn nicht schon in `newsletter/sent/` und höchstens 3 Tage alt). Webversionen: `newsletter/archiv/<id>.html`.
- **Versandzeit (seit 29.12.2026):** Die wöchentliche Ausgabe geht in allen Sprachen (DE, FR, IT, EN) am Ausgabetag um **08:45 Uhr Zürcher Zeit** raus. `send_newsletter.py` legt die Kampagne bei Brevo mit `scheduledAt` an, wenn der Auftrag früher bereitliegt (Morgenausgabe); ist 08:45 schon vorbei, wird sofort versendet. Eilmeldungen und Testversände gehen weiterhin sofort raus. Zeit ändern: `ISSUE_SEND_TIME` in `send_newsletter.py`.
- Versand: GitHub Action `.github/workflows/newsletter.yml` ruft `send_newsletter.py` auf (Brevo-API). Benötigt Secret `BREVO_API_KEY` und Variablen `BREVO_LIST_ID`, `BREVO_ALERT_SEGMENT_ID`, `SENDER_EMAIL`, `SENDER_NAME`. Ohne Key passiert nichts.
- Themenwahl: Brevo-Kontaktattribute `THEMA_ARBEITSRECHT`, `THEMA_GESETZE`, `THEMA_LOHN`, `THEMA_ARBEITSMARKT`, `THEMA_GESUNDHEIT`, `THEMA_DIGITAL`, `THEMA_PRAXIS`, `THEMA_LEGAL`, `EILMELDUNG` (Typ Boolean), `VORNAME` (Text).
- Anmeldeformular: Formular-URL von Brevo in `site.newsletter_form_action` eintragen.
- **Dankeschön-PDF für neue Abonnenten (seit 28.12.2026):** Bis 28.2.2027 gibt es die Jahreswechsel-Checkliste 2027 und den HR-Fristenkalender 2027, ab 1.3.2027 nur noch den Fristenkalender (`GIFT_SWITCH` und `gift_slugs()` in `build.py`; danach zeigt die Checklisten-Seite einen direkten Download). PDFs pro Sprache erzeugen mit `python3 scripts/checkliste_pdf.py <slug> <de|fr|it|en>` → `assets/downloads/hr-radar-<slug>.pdf` bzw. `-<lang>.pdf`. Ändert sich der Inhalt einer dieser Themenseiten (inkl. Übersetzungen), die PDFs neu erzeugen.


## Redaktionsplan und Suchbegriffe (SEO), Stand 30.11.2026
Ziel: mehr Besucher aus Google, Google News und Discover. Ausführlich im Projekt-Dokument «seo-keyword-plan.md». Vor jedem Push gilt die Liste «Juristische Qualitätskontrolle» oben. Hintergrund-Aufgabe und Frage der Woche: zuerst den Plan «Themenlücken schliessen» weiter unten prüfen und das nächste offene Thema nehmen. Für jeden Artikel-Lauf gilt:

**Herausgeber**
- Den Herausgeber auf der Seite nie mit Namen nennen, auch nicht in Artikeln, Newslettern oder Bildern. Erlaubt ist nur die Beschreibung aus `site.publisher_about`.

**Prioritäten bei der Themenwahl**
1. Jahreswechsel und neue Werte (Dezember bis Ende Januar besonders wichtig): Beträge, Fristen und Pflichten ab 1. Januar, z.B. Sozialversicherungswerte, Mindestlöhne, Lohnausweis, Familienzulagen, Quellensteuer, neue Gesetze für Unternehmen.
2. Bundesgerichtsurteile zum Arbeitsrecht: hier ist die Konkurrenz klein. Jedes relevante Urteil als eigener Beitrag.
3. Fragen aus Sicht von Arbeitgebern und HR: Beobachter und ch.ch schreiben für Angestellte; HR Radar beantwortet die Arbeitgeberseite vollständig und kostenlos.

**Titel, IDs und Tags**
- «Arbeitsrecht Schweiz» gehört der Übersichtsseite `thema/arbeitsrecht-schweiz.html` (seit 14.12.2026; Link im Footer jeder Seite und in der Rubrik Arbeitsrecht). Neue Themenseiten zum Arbeitsrecht dort im passenden Abschnitt als Link (`items`) ergänzen; in Artikeln beim ersten allgemeinen Bezug auf das Schweizer Arbeitsrecht nicht diesen Begriff als Titel anderer Seiten verwenden.
- Den wichtigsten Suchbegriff an den Anfang des Titels, so wie HR-Leute suchen (z.B. «Mindestlohn 2027», «Lohnfortzahlung bei Krankheit», «Kündigung während Sperrfrist»). Konkret, ohne Clickbait, höchstens ca. 90 Zeichen.
- Ist der Titel länger als 60 Zeichen, zusätzlich `"seo_title"` setzen: höchstens 60 Zeichen, Suchbegriff zuerst (z.B. «BGer 4A_223/2026: Fristlose nach Arztzeugnis ist Retorsion»). Er erscheint in Google und im Browser-Tab; die Überschrift auf der Seite bleibt der volle Titel. build.py meldet fehlende Suchtitel.
- Querverweise: build.py verlinkt automatisch die erste Erwähnung bekannter Themen im Fliesstext auf die Themenseite (`INLINE_THEME_LINKS`, höchstens 3 pro Beitrag), zeigt bei Beiträgen ohne `see_also` die inhaltlich nächsten Beiträge als «Lesen Sie auch» (gemeinsame Tags und Rechtsgrundlagen) und wählt «Das könnte Sie auch interessieren» nach Verwandtschaft statt nur nach Rubrik. Gute Tags und `refs` verbessern diese Verlinkung direkt.
- Gibt es zum gleichen Thema schon einen Beitrag, beide mit `"see_also": ["andere-id"]` gegenseitig verlinken (Kasten «Lies auch»), Aussagen aufeinander abstimmen und Widersprüche im älteren Beitrag korrigieren (`"updated"` setzen).
- `takeaways` stehen in der Box «Das heisst für HR» bzw. «Das heisst für Legal»; die einzelnen Punkte deshalb nicht mit «Das heisst für HR:» beginnen (build.py entfernt das sonst automatisch).
- Bundesgerichtsurteile: Geschäftsnummer in Titel und ID, z.B. Titel «BGer 4A_123/2026: …», ID `4a-123-2026` oder `4a-123-2026-stichwort`. In `refs` die Geschäftsnummer und die Gesetzesartikel.
- Jahreszahl in Titel und ID, wenn ein Wert oder eine Frist für ein bestimmtes Jahr gilt (z.B. «… 2027»).
- Tags so wählen, dass sie zu `match.tags` einer passenden Themenseite in `data/themen.json` passen (z.B. «Mindestlohn», «Lohnausweis», «AHV», «BVG», «Kündigung», «Sperrfrist»). So verlinkt build.py den Beitrag automatisch von der Themenseite und umgekehrt.
- Im Text auf die Arbeitgebersicht achten («Das heisst für HR» konkret und umsetzbar).

**Qualität vor Menge**
- Jeder Beitrag braucht eigenen Mehrwert: Einordnung, Folgen für HR, Beispiele oder Checkliste. Keine Beiträge, die nur eine Medienmitteilung umformulieren, und keine Serien gleichförmiger Seiten.
- Korrekturen an veröffentlichten Beiträgen: Text anpassen und im Artikel `"updated": "JJJJ-MM-TT"` setzen.

**Themenseiten pflegen und ergänzen**
- Jede Themenseite hat in `data/themen.json` ein Feld `"stand": "JJJJ-MM-TT"`. Es erscheint als «Stand» auf der Seite, als `dateModified` und als `lastmod` in der Sitemap. Nur bei einer echten inhaltlichen Änderung oder Prüfung auf das heutige Datum setzen, nicht bei jedem Lauf.
- Regelmässige Prüfung (seit 11.12.2026): Die Hintergrund-Aufgabe prüft jeden Freitag zusätzlich die zwei Themenseiten mit dem ältesten `stand` (Werte, Gesetzesstand, neue BGer-Urteile, FAQ, Links), korrigiert sie bei Bedarf und setzt `stand` auf das Prüfdatum.
- Neue Werte (z.B. Mindestlohn eines Kantons, Wegleitung Lohnausweis 2027, neue BVG-Werte) zusätzlich auf der passenden Themenseite nachführen: `mindestloehne`, `lohnausweis`, `sozialversicherungen-lohn` (Tabelle `compare`), `jahreswechsel-checkliste-2027`.
- Fehlende Themenseiten (die Hintergrund-Aufgabe legt freitags eine davon an und hakt sie hier ab):
  - [x] Kündigung älterer Mitarbeitender (erhöhte Fürsorgepflicht, BGer-Praxis) – erledigt am 04.12.2026: `kuendigung-aeltere-mitarbeitende`
  - [x] Krankentaggeldversicherung aus Arbeitgebersicht – erledigt am 11.12.2026: `krankentaggeldversicherung`
  - [x] Mobbing und sexuelle Belästigung: Pflichten des Arbeitgebers – erledigt am 18.12.2026: `mobbing-sexuelle-belaestigung`
  - [x] Arbeitszeit, Ruhezeit, Nacht- und Sonntagsarbeit, Pikettdienst – erledigt am 25.12.2026: `arbeitszeit-ruhezeit`
  - [ ] Bewerbungsgespräch: erlaubte Fragen und Referenzauskunft
  - [ ] Personaldossier und Aufbewahrungsfristen
  - [ ] Arbeitsbewilligungen (L, B, G) aus Arbeitgebersicht
  - [ ] Lernende: Rechte und Pflichten im Betrieb
  - [ ] Austritt und Offboarding (Checkliste)
- Erledigt am 30.11.2026: `mindestloehne`, `lohnausweis`, Ausbau `sozialversicherungen-lohn` (Werte 2026/2027), Seite `redaktion.html`.

**Themenlücken schliessen (Plan vom 22.12.2026, von Marc beauftragt)**
Zu einigen Themenseiten gibt es kaum Beiträge, deshalb fehlen dort Querverweise. Die Hintergrund-Aufgabe (Mo/Mi/Fr) und die Frage der Woche (Fr) nehmen diese Themen in der folgenden Reihenfolge. Der Plan gilt verbindlich, ausser es gibt an dem Tag ein deutlich dringenderes Thema; dann wird das geplante Thema auf den nächsten Lauf verschoben, nicht gestrichen. Erledigtes hier abhaken ([x], Datum, id).
Pflicht für jeden dieser Beiträge: `tags` so setzen, dass sie zu `match.tags` der genannten Themenseite passen (sonst entsteht kein Querverweis), in `refs` die einschlägigen Gesetzesartikel, Arbeitgebersicht. Bei Praxisfragen `themen` mit dem slug der Themenseite.

Hintergrundartikel (montags und mittwochs; freitags gilt weiter die Regel mit Hintergrund, neuer Themenseite und Prüfung):
  - [ ] Mi 23.12.2026 · Lohnausweis 2027 ohne Fehler ausfüllen: häufige Fehler, Gehaltsnebenleistungen, Geschenke (neue Regel erst ab Steuerjahr 2027) → `lohnausweis`
  - [ ] Mo 28.12.2026 · Konkurrenzverbot: Voraussetzungen, Dauer und Gebiet, Karenzentschädigung, Konventionalstrafe, BGer-Praxis → `konkurrenzverbot`
  - [ ] Mi 30.12.2026 · Arbeitsvertrag: Was hinein muss (Informationspflicht Art. 330b OR), Schriftform, typische Klauseln aus Arbeitgebersicht → `arbeitsvertrag`
  - [ ] Mo 04.01.2027 · Probezeit: Dauer, Verlängerung bei Krankheit, Kündigung in der Probezeit, Fehler bei Vertragsklauseln → `probezeit`
  - [ ] Mi 06.01.2027 · Aufhebungsvertrag: wann er gültig ist (gleichwertige Zugeständnisse), Folgen für ALV und Sperrfrist, Mustervorgehen → `aufhebungsvertrag`
  - [ ] Mo 11.01.2027 · Freistellung: Lohn, Anrechnung von Ferien und Überstunden, Zwischenverdienst, Rückruf → `freistellung`
  - [ ] Mi 13.01.2027 · Mutterschaft und Vaterschaft im Betrieb: Kündigungsschutz, EO, Ferienkürzung, Rückkehr → `mutterschaft-vaterschaft`
  - [ ] Mo 18.01.2027 · Krankentaggeldversicherung in der Praxis: Leistungsende, Übertritt in die Einzelversicherung, Kündigung bei langer Krankheit → `krankentaggeldversicherung`
  - [ ] Mi 20.01.2027 · Kündigung älterer Mitarbeitender: Vorgehen Schritt für Schritt, aktuelle Rechtsprechung → `kuendigung-aeltere-mitarbeitende`

Frage der Woche (freitags):
  - [x] Fr 25.12.2026 · «Müssen Ferien während der Freistellung bezogen werden?» → `freistellung`, `ferien` – erledigt am 25.12.2026: `ferien-waehrend-freistellung-beziehen`
  - [ ] Fr 01.01.2027 · «Verlängert sich die Probezeit, wenn jemand krank ist?» → `probezeit`
  - [ ] Fr 08.01.2027 · «Gilt ein Konkurrenzverbot auch ohne Entschädigung?» → `konkurrenzverbot`
  - [ ] Fr 15.01.2027 · «Gehören Geschenke und Gutscheine in den Lohnausweis?» → `lohnausweis`
  - [ ] Fr 22.01.2027 · «Darf man nach der Rückkehr aus dem Mutterschaftsurlaub kündigen?» → `mutterschaft-vaterschaft`

## SEO-Feinschliff
- `SEO_OVERRIDES` in build.py setzt Suchmaschinen-Titel und -Beschreibungen für Übersichtsseiten, Rubriken und Rechner.
- Themenseiten können mit `"kicker"` die kleine Überschrift über dem Titel setzen (sonst «Thema» bzw. «Vergleich» bei Seiten mit `compare`).
- Titel über 65 Zeichen erhalten keinen Zusatz «· HR Radar»; Beschreibungen werden auf 158 Zeichen gekürzt.
- Seiten ohne eigene strukturierte Daten erhalten automatisch ein WebPage-JSON-LD.
- Rechner verlinken unter «Mehr zum Thema» auf Themenseiten, die den Rechner in `tools` führen.

## Französische Fassung (hr-radar.ch/fr/)

Seit 20.12.2026 gibt es die ganze Website auch auf Französisch (Wunsch von Marc: «alles zweisprachig»). Anrede auf Französisch: «tu» (siehe «Anrede: du / tu»).

- **Aufbau:** `build.py` baut zuerst Deutsch und ruft sich dann mit `HR_LANG=fr` selbst auf; die französischen Seiten landen in `fr/`. `i18n.py` übersetzt die Oberfläche (Wörterbuch `data/fr/ui.json`), stellt Rechtsverweise um (Art. 335c OR → art. 335c CO, BGE → ATF, BGer → TF) und setzt Sprachumschalter und hreflang.
- **Inhalte** liegen als Überlagerung in `data/fr/` (articles.json mit articles/weeks/newsletters/termine, themen.json, urteile.json, praxisfragen.json, software.json). Im französischen Lauf erscheint nur, was übersetzt ist; Links auf noch nicht übersetzte Seiten zeigen automatisch auf die deutsche Fassung.
- **Neue oder geänderte Einträge** übersetzt die geplante Aufgabe «HR Radar – Übersetzung FR» (mehrmals täglich): `python3 scripts/fr_todo.py <art> <anzahl>` gibt die nächsten offenen Einträge aus (`--ids id1,id2` für bestimmte Einträge) (neueste zuerst; ein Eintrag gilt wieder als offen, sobald sich das deutsche Original ändert), danach übersetzen und mit `python3 scripts/fr_merge.py <art> <datei>` übernehmen. fr_merge prüft, dass Struktur und Links unverändert bleiben. Seit 20.12.2026 übersetzen die Redaktionsaufgaben (News werktags, Wochenende, Hintergrund, Frage der Woche) alles, was sie neu schreiben oder ändern, im gleichen Lauf selbst (`--ids`); die Übersetzungsaufgabe arbeitet den älteren Bestand ab.
- **Übersetzungsregeln:** Französisch der Schweiz (Romandie): «CO», «LTr», «LPP», «LAA», «LACI», «LAFam», «Tribunal fédéral», «CCT», «AVS», «AC», «APG», «indemnités journalières maladie», «délai de congé», «période de protection», «licenciement immédiat», «congé abusif», Beträge wie «CHF 23'040», Daten «1er janvier 2027». Inhalt genau wiedergeben, nichts hinzufügen oder weglassen; Namen, Geschäftsnummern, Zahlen und Links unverändert. Quellenangaben (sources) bleiben im Original.
- **Oberflächentexte:** Nach jedem Build listen `fr/_missing_ui.json` (sicher deutsch) und `data/fr/_kontrolle_unuebersetzt.json` (alle unverändert gebliebenen Texte, häufigste zuerst; enthält auch Namen) deutsche Oberflächentexte ohne Übersetzung; Übersetzungen als `{"exact": {...}}` (Zahlen als `{n}`) mit `fr_merge.py ui` ergänzen. Firmen- und Produktnamen bleiben.
- **Newsletter FR:** eigene Ausgabe für eine eigene Brevo-Liste. Aktiv, sobald `site.newsletter_form_action_fr` (Brevo-Formular der französischen Liste) gesetzt ist und im Repository die Variablen `BREVO_LIST_ID_FR` (und optional `BREVO_ALERT_SEGMENT_ID_FR`) hinterlegt sind. Bis dahin zeigt fr/newsletter.html einen Hinweis.
- Vorlagen (Word/PDF) gibt es vorerst nur auf Deutsch.

## Vier Sprachen: Italienisch (hr-radar.ch/it/) und Englisch (hr-radar.ch/en/)

Seit 24.12.2026 gibt es die Website zusätzlich auf Italienisch und Englisch (Wunsch von Marc: «so dass wir alle Sprachen haben»). Alles, was oben für Französisch steht, gilt sinngemäss auch für `it` und `en`:

- **Aufbau:** `build.py` baut Deutsch und danach fr, it und en (`HR_LANG=it|en`). Überlagerungen in `data/it/` und `data/en/`, Wörterbücher `data/it/ui.json` und `data/en/ui.json`, fehlende Oberflächentexte in `it/_missing_ui.json` bzw. `en/_missing_ui.json`. hreflang verbindet alle vier Sprachen plus `x-default` (Deutsch); jede Sprache hat eine eigene Sitemap.
- **Werkzeuge:** `fr_todo.py` und `fr_merge.py` haben die Option `--lang it|en` (ohne Option: fr). Beispiel: `python3 scripts/fr_todo.py articles 3 --lang it --ids id1`, danach `python3 scripts/fr_merge.py articles datei.json --lang it`.
- **PFLICHT für alle Redaktionsaufgaben:** Was neu geschrieben oder geändert wird, im gleichen Lauf in **alle drei** Sprachen übersetzen (fr, it, en), jeweils mit `--ids`. Termine (`termine` in `data/<lang>/articles.json`, Schlüssel = deutsches Label) ebenfalls ergänzen.
- **Italienisch (Svizzera italiana):** «CO», «LL» (ArG), «OLL 1», «LPD», «LPP», «LAINF», «LADI», «LAVS», «LAI», «LIPG», «LPar», «Tribunale federale», sentenze «TF 4A_123/2026», «DTF» (BGE), «CCL», «disdetta», «periodo di protezione», «licenziamento immediato», «disdetta abusiva», «URC», «IFPDT»; «art. 336c cpv. 1 lett. b CO»; Beträge «CHF 23'040»; Daten «1° gennaio 2027».
- **Englisch (britische Schreibweise):** «CO» (Code of Obligations), «ArG» (Employment Act), «FADP», «GEA» (Gender Equality Act), «FDPIC»; Abkürzungen wie AHV, IV, BVG, UVG, AVIG, RAV bleiben und werden beim ersten Vorkommen erklärt; «Federal Supreme Court», Urteile «FSC 4A_123/2026», Leitentscheide «BGE 150 III 1»; «Art. 336c para. 1 let. b CO»; «CLA», «notice period», «protection period», «summary dismissal», «unfair dismissal»; Beträge «CHF 23,040»; Daten «1 January 2027».
- **Newsletter IT/EN:** eigene Brevo-Listen und Segmente wie bei FR; Schalter `site.newsletter_form_action_it|en`, `site.brevo_list_id_it|en`, `site.brevo_alert_segment_id_it|en` (bzw. Repo-Variablen `BREVO_LIST_ID_IT|EN`, `BREVO_ALERT_SEGMENT_ID_IT|EN`). Double-Opt-in-Vorlagen: `newsletter/vorlagen/bestaetigung-it.html` und `-en.html`. Eingerichtet am 24.12.2026: IT = Liste #7, Segment «HR Radar Flash IT» #3, DOI-Vorlage #17, Formular «HR Radar Newsletter Iscrizione IT»; EN = Liste #8, Segment «HR Radar Flash EN» #4, DOI-Vorlage #18, Formular «HR Radar Newsletter Sign-up EN» (Weiterleitungen auf /it/ bzw. /en/newsletter-danke.html und newsletter-bestaetigt.html).

### Französischer Newsletter einschalten (Checkliste)

Code ist fertig: Sobald `site.newsletter_form_action_fr` gesetzt ist, zeigt fr/newsletter.html das Formular, und der Build legt für jede Ausgabe und Eilmeldung zusätzlich einen Auftrag `…-fr.json` mit französischem Betreff («HR Radar Semaine …», «Flash HR Radar: …») an. send_newsletter.py schickt ihn an `BREVO_LIST_ID_FR` bzw. das Segment `BREVO_ALERT_SEGMENT_ID_FR`.

In Brevo (einmalig, von Hand):
1. Kontakte → Listen: neue Liste «HR Radar Newsletter FR» anlegen (ID notieren).
2. Formulare: das deutsche Anmeldeformular duplizieren, Name «HR Radar Newsletter FR», Liste auf die FR-Liste umstellen. Felder und Attribute (Rubriken, EILMELDUNG) unverändert lassen.
3. Im Duplikat Double-Opt-in-Vorlage auf Französisch: HTML aus `newsletter/vorlagen/bestaetigung-fr.html` als neue Vorlage einfügen; Weiterleitungen auf https://hr-radar.ch/fr/newsletter-danke.html und https://hr-radar.ch/fr/newsletter-bestaetigt.html; Formulartexte (Erfolg/Fehler) französisch.
4. Segment «HR Radar Flashs FR»: Liste FR UND EILMELDUNG ist wahr (ID notieren).
5. Formular-Action-URL (…sibforms.com/serve/…) in data/articles.json unter `site.newsletter_form_action_fr` eintragen, IDs der FR-Liste und des FR-Segments als `site.brevo_list_id_fr` und `site.brevo_alert_segment_id_fr` eintragen (Claude kann sie über die Brevo-Verbindung auslesen; alternativ Repo-Variablen `BREVO_LIST_ID_FR`/`BREVO_ALERT_SEGMENT_ID_FR`, die Vorrang haben).

## Urteils-Statistik und Entschädigungs-Schätzer

- Seiten: `urteile/statistik.html` und `rechner/entschaedigung.html`, erzeugt von `statistik.py` (aus `build.py`).
- Daten: `data/urteilsstatistik/`. Der Workflow «Urteils-Statistik Daten holen» (monatlich am 3.) holt die
  Bundesgerichtsurteile 4A/4D ab 2016 und die kantonalen Arbeitsrechtsurteile von entscheidsuche.ch
  (`scripts/urteilsstatistik_holen.py`, `scripts/urteilsstatistik_kantone.py`) und wertet sie aus
  (`scripts/urteilsstatistik_auswerten.py`, `scripts/urteilsstatistik_kantone_auswerten.py`,
  Entschädigungserkennung in `scripts/urteilsstatistik_entsch.py`).
- Kantonale Urteile, die das Bundesgericht gutgeheissen oder zurückgewiesen hat, fallen weg (Abgleich über Kanton, Datum, Inhalt).
- Manuelle Korrekturen: `korrekturen.json` (Bundesgericht, Schlüssel = Aktenzeichen) und
  `korrekturen_kantone.json` (kantonal, Schlüssel = entscheidsuche-ID; `{"ausschliessen": true}` entfernt ein Urteil).
- Genugtuung (Fallart «Persönlichkeitsverletzung oder Mobbing»): `genugtuung.json`, von Hand geprüfte Urteile
- Zweite Quelle: `kantone_ocl_texte.jsonl.gz` aus dem offenen Datensatz von opencaselaw.ch (Hugging Face voilaj/swiss-caselaw, CC0), Workflow-Teil `ocl`. Nur obere kantonale Zivilinstanzen; Doppel zu entscheidsuche werden über Referenz, Genfer Dossiernummer (C/…) und gemeinsame Frankenbeträge ausgeschieden.
- Handkorrekturen: `korrekturen.json` (Bundesgericht, Schlüssel = Referenz) und `korrekturen_kantone.json` (Schlüssel = id). `"entsch": null` streicht einen unklaren Betrag, `"merkmale_patch": {"dienstjahre": …, "alter": …}` setzt oder löscht (null) Dienstjahre/Alter. Alle Entschädigungen wurden im Dez. 2026 einzeln geprüft; neue Urteile mit Betrag beim nächsten Lauf nachprüfen. Am 30./31. Dez. 2026 zweite Durchsicht aller Schätzer-Urteile: Dienstjahre und Alter aus dem Sachverhalt ergänzt bzw. korrigiert, Parallelfälle desselben Arbeitgebers und kantonale Doppel zu BGer-Urteilen gestrichen, BGer-Urteile mit aufgehobener Entschädigung entfernt.
  (Bundesgericht und kantonal) mit zugesprochenem Betrag in CHF oder 0 = abgewiesen und Kategorie
  (mobbing, ruf, diskrim, andere). Wird nicht automatisch nachgeführt; neue Urteile von Hand ergänzen.
- Abgangsentschädigung (Art. 339b–339d OR) und Hinweis für ältere Mitarbeitende (ab 55) erscheinen im Schätzer als
  Regeln; die Zahlen für ältere Mitarbeitende kommen aus den Urteilen zur missbräuchlichen Kündigung.
- Kündigungskosten-Schätzer, Zusatzteil: `assets/schaetzer-bericht.js` (Wahl Schnell/Detailliert, vor/nach der Kündigung,
  Risikoanalyse, Vergleichsrechnung, PDF-Bericht mit pdfmake aus `assets/vendor/`). Das PDF entsteht im Browser; übermittelt
  wird nur die E-Mail an das Brevo-Newsletterformular. Texte in FR/IT/EN und die Gesetzestexte FR/IT stehen in
  `scripts/schaetzer_i18n/` (Texte mit `T('…')` markieren, dann `python3 scripts/schaetzer_i18n/erzeugen.py`).
  EN zeigt im Anhang den deutschen Gesetzestext (keine amtliche englische Fassung).
