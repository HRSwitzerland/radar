# Inhalte der Szenario-Seiten «Kündigung: typische Fälle» (Deutsch).
# ampel.py ergänzt für jede Variante die Ampel aus dem Kündigungscheck und schreibt data/kuendigungsfaelle.json.
P = "al=35&dj=3&l=6000"          # Beispielperson für die Varianten
P_ALT = "al=58&dj=20&l=7500"     # ältere, langjährige Person

FOLGEN_337 = ("Eine ungerechtfertigte fristlose Kündigung beendet das Arbeitsverhältnis trotzdem sofort. Du schuldest aber den Lohn bis zum Ende der "
              "ordentlichen Kündigungsfrist, abzüglich dessen, was die Person dadurch spart oder anderswo verdient (Art. 337c Abs. 1 und 2 OR), und zusätzlich "
              "eine Entschädigung von bis zu sechs Monatslöhnen (Art. 337c Abs. 3 OR).")
RASCH = ("Sobald du vom Grund weisst, musst du rasch entscheiden. Das Bundesgericht gesteht in der Regel zwei bis drei Arbeitstage Bedenkzeit zu. "
         "Braucht es Abklärungen, müssen diese sofort beginnen und zügig abgeschlossen werden. Wer zuwartet, zeigt, dass die Zusammenarbeit doch zumutbar war, "
         "und verliert das Recht zur fristlosen Kündigung.")

FAELLE = [
# ------------------------------------------------------------------ Fristlos
{
 "slug": "fristlose-kuendigung-diebstahl", "typ": "fristlos", "gruppe": "dieb",
 "short": "Diebstahl und Spesenbetrug",
 "title": "Fristlose Kündigung wegen Diebstahl oder Spesenbetrug",
 "seo_title": "Fristlose Kündigung wegen Diebstahl: Wann sie hält",
 "description": "Diebstahl, Spesenbetrug, manipulierte Zeiterfassung: Wann eine fristlose Kündigung hält, was Gerichte entschieden haben und wie du vorgehst.",
 "kurz": "Diebstahl am Arbeitsplatz ist ein klassischer Grund, aber nicht jeder Fall trägt eine fristlose Kündigung.",
 "lead": "Diebstahl, Veruntreuung, Spesenbetrug oder eine manipulierte Zeiterfassung zerstören das Vertrauen und gehören zu den klassischen Gründen für eine fristlose Kündigung. Entscheidend sind drei Fragen: Ist der Vorfall bewiesen, wie schwer wiegt er, und hast du rasch reagiert?",
 "kurzgesagt": [
  "Ein bewiesener Diebstahl am Arbeitsplatz kann eine fristlose Kündigung auch ohne vorherige Verwarnung rechtfertigen, selbst bei geringem Wert.",
  "Je länger und tadelloser die Anstellung, desto genauer schauen Gerichte hin, ob der Vertrauensbruch wirklich endgültig ist.",
  "Ein blosser Verdacht reicht meist nicht: Lässt sich der Vorwurf nicht beweisen, gilt die Kündigung in der Regel als ungerechtfertigt.",
  "Nach Kenntnis des Vorfalls bleiben dir in der Regel nur wenige Arbeitstage für den Entscheid."
 ],
 "sections": [
  {"h": "Wann ein Diebstahl die fristlose Kündigung trägt",
   "p": ["Straftaten bei der Arbeit, etwa ein Diebstahl zulasten des Unternehmens, von Kolleginnen und Kollegen oder von Kundschaft, gelten als klassischer wichtiger Grund nach Art. 337 OR. Das gilt auch für Spesenbetrug und für eine bewusst falsch erfasste Arbeitszeit: Wer sich auf Kosten des Arbeitgebers bereichert, verletzt die Treuepflicht schwer.",
         "Gerichte wägen trotzdem den Einzelfall ab: Betrag und Wiederholung, Stellung der Person, Dauer und Verlauf der Anstellung, frühere Verwarnungen und wie das Unternehmen mit ähnlichen Fällen umgegangen ist. Bei Personen in einer Vertrauensstellung, etwa an der Kasse, im Lager oder im Kader, genügt oft schon ein kleiner Betrag."]},
  {"h": "Beweis, Anhörung und Tempo",
   "p": ["Du musst den wichtigen Grund beweisen. Sichere deshalb sofort die Beweise (zulässige Videoaufnahmen, Protokolle, Quittungen, Zeugenaussagen) und höre die Person an, bevor du entscheidest. Die Anhörung ist keine Formvorschrift, hilft aber, Missverständnisse auszuschliessen, und zeigt dem Gericht ein faires Vorgehen.",
         RASCH]},
  {"h": "Was passiert, wenn die Kündigung nicht hält",
   "p": [FOLGEN_337, "Bist du unsicher, ob der Vorfall für eine fristlose Kündigung reicht, ist eine ordentliche Kündigung mit sofortiger Freistellung oft die günstigere Lösung: Sie kostet den Lohn während der Kündigungsfrist, aber kein Prozessrisiko wegen des wichtigen Grundes."]}
 ],
 "varianten": [
  {"s": "Erheblicher Betrag oder wiederholt, Vorfall belegt, sofort reagiert", "h": "art=337c&" + P + "&fw=dieb&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Einmalig und geringer Wert, belegt, keine Vertrauensstellung", "h": "art=337c&" + P + "&fw=dieb&fs=leicht&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Einmalig und geringer Wert, aber Kader- oder Vertrauensstellung", "h": "art=337c&" + P + "&fw=dieb&fs=leicht&fb=ja&fv=nein&fkd=ja&fz=ja"},
  {"s": "Geringer Wert, aber schon einmal wegen Gleichem verwarnt", "h": "art=337c&" + P + "&fw=dieb&fs=leicht&fb=ja&fv=ja&fz=ja"},
  {"s": "Nur ein Verdacht, der Vorfall ist nicht belegt", "h": "art=337c&" + P + "&fw=dieb&fs=schwer&fb=nein&fz=ja"},
  {"s": "Belegt, aber erst nach mehr als einer Woche gekündigt", "h": "art=337c&" + P + "&fw=dieb&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=nein"}
 ],
 "beispiele": [
  {"az": "4A_177/2017", "g": "Bundesgericht", "j": 2017, "h": True, "t": "Eine Kassiererin (seit 2004 angestellt) wird bei der Mitarbeiterkontrolle mit nicht bezahlten Crackern und Aufschnitt in der Handtasche erwischt. Die fristlose Kündigung war auch ohne vorherige Verwarnung gerechtfertigt."},
  {"az": "4A_228/2015", "g": "Bundesgericht", "j": 2015, "h": True, "t": "Ein Mitarbeiter eines Betriebsrestaurants, seit elf Jahren angestellt und bereits wegen anderer Verfehlungen verwarnt, versteckt eine Flasche Wein aus dem Lager in seiner Tasche. Das Bundesgericht hielt die fristlose Kündigung für gerechtfertigt."},
  {"az": "4A_524/2025", "g": "Bundesgericht", "j": 2026, "h": False, "t": "In einem Uhrenzulieferer verschwinden Beutel mit Goldspänen; eine Videoaufnahme zeigt einen Mitarbeiter an der Lagerschublade. Der Diebstahl liess sich nicht beweisen: Die fristlose Kündigung war ungerechtfertigt, zusätzlich zum Lohn wurden CHF 10'000 Entschädigung fällig."}
 ],
 "checkliste": [
  {"t": "Vorfall sofort dokumentieren", "d": "Was, wann, wer, welcher Wert; Belege und Zeugen sichern."},
  {"t": "Person anhören", "d": "Vorwurf konkret benennen, Stellungnahme protokollieren."},
  {"t": "Innert zwei bis drei Arbeitstagen entscheiden", "d": "Bei nötigen Abklärungen sofort starten und den Zeitablauf festhalten."},
  {"t": "Kündigung schriftlich und begründet zustellen", "d": "Die Begründung muss auf Verlangen ohnehin schriftlich geliefert werden (Art. 337 Abs. 1 OR)."},
  {"t": "Bei Zweifeln ordentlich kündigen und freistellen", "d": "Vor allem bei geringem Wert, langer tadelloser Anstellung oder unklarer Beweislage."}
 ],
 "faq": [
  {"q": "Rechtfertigt schon ein kleiner Diebstahl die fristlose Kündigung?", "a": "Das kann sein. Das Bundesgericht hat die fristlose Kündigung einer Kassiererin bestätigt, die Lebensmittel von geringem Wert nicht bezahlt hatte. Entscheidend sind die Stellung der Person, die Umstände und ob das Vertrauen endgültig zerstört ist. Bei langer tadelloser Anstellung und einmaligem Bagatellfall ist das Risiko höher."},
  {"q": "Muss ich vor einer fristlosen Kündigung wegen Diebstahl verwarnen?", "a": "Nein, wenn der Vorfall schwer wiegt. Eine Verwarnung braucht es bei weniger schweren Verfehlungen; erst wenn diese trotz Verwarnung wiederholt werden, ist die fristlose Kündigung gerechtfertigt."},
  {"q": "Darf ich fristlos kündigen, solange die Strafuntersuchung läuft?", "a": "Du musst nicht auf das Strafverfahren warten, trägst aber das Beweisrisiko im Arbeitsprozess. Kündigst du, ohne den Vorfall belegen zu können, wird die Kündigung in der Regel als ungerechtfertigt beurteilt. Abwarten bis zum Strafurteil ist dagegen meist zu spät für eine fristlose Kündigung."}
 ],
 "refs": ["Art. 337 OR", "Art. 337c OR", "Art. 321a OR"],
 "check": "art=337c&fw=dieb", "thema": "fristlose-kuendigung",
 "verwandt": ["fristlose-kuendigung-verdacht", "fristlose-kuendigung-konkurrenz", "fristlose-kuendigung-fernbleiben"]
},
{
 "slug": "fristlose-kuendigung-konkurrenz", "typ": "fristlos", "gruppe": "konk",
 "short": "Konkurrenz und Abwerben",
 "title": "Fristlose Kündigung wegen Konkurrenzierung oder Abwerben",
 "seo_title": "Fristlose Kündigung wegen Konkurrenz oder Abwerben",
 "description": "Konkurrenzierung, Abwerben von Kundschaft oder Personal, Geheimnisverrat: Wann die Treuepflicht verletzt ist und eine fristlose Kündigung hält.",
 "kurz": "Wer den Arbeitgeber aktiv konkurrenziert oder abwirbt, verletzt die Treuepflicht. Vorbereiten allein genügt meist nicht.",
 "lead": "Während des Arbeitsverhältnisses gilt die Treuepflicht: Wer den Arbeitgeber aktiv konkurrenziert, Kundschaft oder Personal abwirbt oder Geschäftsgeheimnisse weitergibt, liefert einen wichtigen Grund für die fristlose Kündigung. Die blosse Vorbereitung einer späteren Selbständigkeit oder eines Stellenwechsels ist dagegen grundsätzlich erlaubt.",
 "kurzgesagt": [
  "Aktives Konkurrenzieren, Abwerben und Geheimnisverrat während der Anstellung können eine fristlose Kündigung ohne Verwarnung rechtfertigen.",
  "Einen Wechsel oder eine Selbständigkeit vorbereiten ist erlaubt, solange die Person dem Arbeitgeber dabei nicht schadet.",
  "Für Kaderleute gilt eine strengere Treuepflicht.",
  "Konkurrenzfälle verlangen oft Abklärungen; diese müssen sofort beginnen."
 ],
 "sections": [
  {"h": "Was die Treuepflicht verbietet",
   "p": ["Nach Art. 321a OR muss die Person die berechtigten Interessen des Arbeitgebers wahren. Während der Anstellung darf sie ihn nicht konkurrenzieren, keine Kundschaft und kein Personal für sich oder einen Konkurrenten abwerben und keine Geschäftsgeheimnisse verwerten oder weitergeben. Das gilt auch während der Kündigungsfrist und einer Freistellung.",
         "Erlaubt ist, eine künftige Tätigkeit vorzubereiten: eine Firma gründen, Räume mieten, sich bewerben. Die Grenze ist überschritten, sobald die Person schon während der Anstellung für die eigene oder eine fremde Konkurrenz tätig wird, Kundschaft aktiv umlenkt oder Unterlagen mitnimmt."]},
  {"h": "Kader und Vertrauensstellung",
   "p": ["Je höher die Stellung, desto strenger beurteilen Gerichte die Treuepflicht. Bei Geschäftsführern, Verkaufsleitern oder Schlüsselpersonen mit Kundenkontakt kann schon ein einzelnes Abwerbegespräch genügen. Ein vertragliches Konkurrenzverbot für die Zeit nach dem Austritt (Art. 340 OR) ändert an der Treuepflicht während der Anstellung nichts, verschärft aber die Beurteilung."]},
  {"h": "Tempo und Beweis",
   "p": [RASCH, "Bei Konkurrenzfällen ist der Zeitablauf ein häufiger Streitpunkt, etwa wenn das Unternehmen schon länger von den Aktivitäten weiss und erst reagiert, wenn die Person selber kündigt. " + FOLGEN_337]}
 ],
 "varianten": [
  {"s": "Aktiv konkurrenziert oder Kundschaft abgeworben, belegt", "h": "art=337c&" + P + "&fw=konk&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Erst vorbereitet oder Nebenerwerb ohne Konkurrenz", "h": "art=337c&" + P + "&fw=konk&fs=leicht&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Vorbereitung durch eine Kaderperson", "h": "art=337c&" + P + "&fw=konk&fs=leicht&fb=ja&fv=nein&fkd=ja&fz=ja"},
  {"s": "Nur Hinweise, Abwerben nicht belegt", "h": "art=337c&" + P + "&fw=konk&fs=schwer&fb=nein&fz=ja"},
  {"s": "Belegt, aber erst Wochen nach Kenntnis gekündigt", "h": "art=337c&" + P + "&fw=konk&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=nein"}
 ],
 "beispiele": [
  {"az": "4A_177/2023", "g": "Bundesgericht", "j": 2023, "h": True, "t": "Ein Kadermitarbeiter mit Konkurrenzverbot bereitet vor seiner Kündigung eine konkurrierende Tätigkeit vor und untergräbt das Geschäftsmodell seines Arbeitgebers. Die fristlose Kündigung war gerechtfertigt."},
  {"az": "4A_206/2019", "g": "Bundesgericht", "j": 2019, "h": False, "t": "Ein Konzern kündigt einem Kadermann wegen Konkurrenzvorwürfen fristlos, aber erst nach einer längeren Bedenkzeit. Das Bundesgericht hielt fest, dass auch eine hohe Stellung keine zusätzliche Bedenkzeit rechtfertigt: Die fristlose Kündigung war ungerechtfertigt."},
  {"az": "BGE 130 III 28", "g": "Bundesgericht", "j": 2003, "h": True, "u": "urteile/bge-130-iii-28.html", "t": "Ein Mitarbeiter leitet ohne Wissen seines Vorgesetzten dessen gesamte E-Mails in sein eigenes Postfach um. Die fristlose Entlassung war gerechtfertigt; das Urteil betont zudem, dass rasch gehandelt werden muss."}
 ],
 "checkliste": [
  {"t": "Aktivitäten sichern", "d": "E-Mails, Kundenkorrespondenz, Handelsregistereinträge, Aussagen von Kundschaft."},
  {"t": "Sofort abklären, nicht beobachten", "d": "Wer weiss und zuwartet, verliert das Recht zur fristlosen Kündigung."},
  {"t": "Person anhören", "d": "Konfrontiere sie mit den Belegen und halte die Antwort fest."},
  {"t": "Zugänge sperren", "d": "Bei Kündigung sofort Systemzugänge, Kundendaten und Geräte sichern."},
  {"t": "Konkurrenzverbot prüfen", "d": "Gilt es nach dem Austritt, und fällt es bei einer Arbeitgeberkündigung weg (Art. 340c Abs. 2 OR)?"}
 ],
 "faq": [
  {"q": "Darf ein Mitarbeiter während der Kündigungsfrist eine eigene Firma gründen?", "a": "Gründen und vorbereiten ja. Konkurrenzieren, Kundschaft abwerben oder Personal mitnehmen darf er bis zum letzten Arbeitstag nicht, auch nicht während einer Freistellung."},
  {"q": "Ist ein Nebenerwerb ein Grund für eine fristlose Kündigung?", "a": "In der Regel nicht, solange er den Arbeitgeber nicht konkurrenziert und die Arbeitsleistung nicht beeinträchtigt. Bei einem vertraglichen Verbot oder bei Arbeit während einer Krankschreibung kann es anders aussehen."},
  {"q": "Fällt das Konkurrenzverbot weg, wenn ich fristlos kündige?", "a": "Bei einer gerechtfertigten fristlosen Kündigung wegen Treuebruchs bleibt es bestehen. Kündigst du ohne begründeten Anlass, den die Person zu verantworten hat, fällt es weg (Art. 340c Abs. 2 OR)."}
 ],
 "refs": ["Art. 321a OR", "Art. 337 OR", "Art. 340 OR", "Art. 340c OR"],
 "check": "art=337c&fw=konk", "thema": "konkurrenzverbot",
 "verwandt": ["fristlose-kuendigung-diebstahl", "fristlose-kuendigung-verdacht", "fristlose-kuendigung-krankheit-vorgetaeuscht"]
},
{
 "slug": "fristlose-kuendigung-belaestigung", "typ": "fristlos", "gruppe": "sex",
 "short": "Sexuelle Belästigung",
 "title": "Fristlose Kündigung wegen sexueller Belästigung",
 "seo_title": "Fristlose Kündigung wegen sexueller Belästigung",
 "description": "Sexuelle Belästigung am Arbeitsplatz: Wann eine fristlose Kündigung hält, wie du den Vorwurf abklärst und was Gerichte entschieden haben.",
 "kurz": "Übergriffe rechtfertigen die fristlose Kündigung. Entscheidend sind eine rasche, faire Abklärung und Beweise.",
 "lead": "Als Arbeitgeber musst du Mitarbeitende vor sexueller Belästigung schützen. Körperliche Übergriffe oder anhaltende Belästigung rechtfertigen eine fristlose Kündigung auch ohne Verwarnung. Bei einer einzelnen anzüglichen Bemerkung ist dagegen meist zuerst eine Verwarnung angezeigt.",
 "kurzgesagt": [
  "Der Arbeitgeber muss Belästigung verhindern und Vorwürfen nachgehen (Art. 328 OR, Art. 4 GlG).",
  "Körperliche Übergriffe und anhaltende Belästigung können eine fristlose Kündigung ohne Verwarnung rechtfertigen.",
  "Eine einzelne anzügliche Bemerkung führt meist zuerst zu einer Verwarnung.",
  "Die Abklärung muss sofort beginnen, fair sein und die beschuldigte Person anhören."
 ],
 "sections": [
  {"h": "Schutzpflicht und wichtiger Grund",
   "p": ["Sexuelle Belästigung ist jedes unerwünschte Verhalten sexueller Natur, das die Würde verletzt: Übergriffe, Annäherungsversuche unter Druck, anzügliche Bemerkungen, das Zeigen von pornografischem Material. Der Arbeitgeber muss vorbeugen und bei Vorwürfen handeln; versäumt er das, kann er der betroffenen Person eine Entschädigung schulden (Art. 5 Abs. 3 GlG).",
         "Gegenüber der belästigenden Person ist die fristlose Kündigung gerechtfertigt, wenn das Verhalten schwer wiegt: körperliche Übergriffe, Drohungen, anhaltende Belästigung trotz Abwehr. Bei leichteren Fällen verlangen Gerichte meist, dass zuerst verwarnt wurde."]},
  {"h": "Die Abklärung entscheidet",
   "p": ["Vorwürfe stehen oft Aussage gegen Aussage. Kläre deshalb sofort und strukturiert ab: Aussagen der betroffenen Person und von Zeugen aufnehmen, Nachrichten sichern, die beschuldigte Person mit den konkreten Vorwürfen konfrontieren und anhören. Eine externe Untersuchung kann sinnvoll sein; sie muss aber zügig abgeschlossen werden.",
         "Nach Abschluss der Abklärung musst du rasch entscheiden. Die Rechtsprechung lässt dir für den Entscheid in der Regel zwei bis drei Arbeitstage. " + FOLGEN_337]},
  {"h": "Wenige Urteile, klare Linie",
   "p": ["Zu fristlosen Kündigungen wegen sexueller Belästigung sind nur wenige Urteile veröffentlicht. Vor Gericht landen vor allem strittige Fälle, etwa wenn Aussage gegen Aussage steht. Umso wichtiger sind eine saubere Abklärung und Belege; nachgewiesene Übergriffe haben die Gerichte als wichtigen Grund bestätigt."]}
 ],
 "varianten": [
  {"s": "Körperlicher Übergriff oder anhaltende Belästigung, belegt", "h": "art=337c&" + P + "&fw=sex&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Einzelne anzügliche Bemerkung, nicht verwarnt", "h": "art=337c&" + P + "&fw=sex&fs=leicht&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Anzügliche Bemerkungen trotz Verwarnung wiederholt", "h": "art=337c&" + P + "&fw=sex&fs=leicht&fb=ja&fv=ja&fz=ja"},
  {"s": "Vorwurf steht Aussage gegen Aussage, nicht belegt", "h": "art=337c&" + P + "&fw=sex&fs=schwer&fb=nein&fz=ja"}
 ],
 "beispiele": [
  {"az": "4A_105/2018", "g": "Bundesgericht", "j": 2018, "h": True, "u": "urteile/4a-105-2018.html", "t": "Das Bundesgericht bestätigte die fristlose Entlassung eines Arbeitnehmers wegen sexueller Belästigung am Arbeitsplatz."},
  {"az": "4A_62/2026", "g": "Bundesgericht", "j": 2026, "h": True, "t": "Gegen einen Vizepräsidenten eines IT-Konzerns werden Vorwürfe sexueller Belästigung erhoben; nach einer internen Untersuchung folgt die fristlose Kündigung. Die Gerichte hielten sie für gerechtfertigt."}
 ],
 "checkliste": [
  {"t": "Betroffene Person schützen", "d": "Sofortmassnahmen wie getrennte Einsätze, ohne sie zu benachteiligen."},
  {"t": "Aussagen und Belege sichern", "d": "Nachrichten, Zeugen, Zeitpunkte; alles schriftlich festhalten."},
  {"t": "Beschuldigte Person anhören", "d": "Mit konkreten Vorwürfen, nicht mit allgemeinen Andeutungen."},
  {"t": "Zügig abschliessen und entscheiden", "d": "Nach Abschluss der Abklärung innert weniger Arbeitstage."},
  {"t": "Bei leichteren Fällen verwarnen", "d": "Schriftlich, mit klarer Androhung der fristlosen Kündigung im Wiederholungsfall."}
 ],
 "faq": [
  {"q": "Reicht eine anzügliche Bemerkung für eine fristlose Kündigung?", "a": "Meist nicht. Bei einer einzelnen, eher leichten Bemerkung ist eine schriftliche Verwarnung angezeigt. Wiederholt sich das Verhalten trotz Verwarnung, ist die fristlose Kündigung in der Regel gerechtfertigt."},
  {"q": "Darf ich während einer internen Untersuchung freistellen?", "a": "Ja. Eine Freistellung während der Abklärung ist zulässig und schützt die Beteiligten. Die Untersuchung muss aber zügig geführt werden, sonst ist eine spätere fristlose Kündigung zu spät."},
  {"q": "Was riskiere ich, wenn ich nichts unternehme?", "a": "Wer Vorwürfen nicht nachgeht, verletzt die Fürsorgepflicht. Die belästigte Person kann eine Entschädigung von bis zu sechs Monatslöhnen verlangen, berechnet auf dem schweizerischen Durchschnittslohn,, wenn der Arbeitgeber nicht beweist, dass er das Zumutbare zur Verhinderung getan hat (Art. 5 Abs. 3 GlG)."}
 ],
 "refs": ["Art. 328 OR", "Art. 337 OR", "Art. 4 GlG", "Art. 5 GlG"],
 "check": "art=337c&fw=sex", "thema": "mobbing-sexuelle-belaestigung",
 "verwandt": ["fristlose-kuendigung-taetlichkeit", "fristlose-kuendigung-verdacht", "rachekuendigung"]
},
{
 "slug": "fristlose-kuendigung-taetlichkeit", "typ": "fristlos", "gruppe": "gew",
 "short": "Tätlichkeit und Drohung",
 "title": "Fristlose Kündigung wegen Tätlichkeit oder Drohung",
 "seo_title": "Fristlose Kündigung wegen Tätlichkeit oder Drohung",
 "description": "Angriff auf Kollegen, Drohung gegen den Chef: Wann Gewalt am Arbeitsplatz eine fristlose Kündigung rechtfertigt und wann ein Streit nicht reicht.",
 "kurz": "Ein tätlicher Angriff rechtfertigt die fristlose Kündigung, auch nach vielen Dienstjahren. Ein Gerangel ohne Verletzung oft nicht.",
 "lead": "Ein tätlicher Angriff auf Vorgesetzte, Kolleginnen oder Kundschaft und ernsthafte Drohungen gehören zu den klarsten Gründen für eine fristlose Kündigung, auch ohne Verwarnung und unabhängig von der Dienstzeit. Bei einem Gerangel, einem Wutausbruch ohne Verletzung oder einem Streit, den der Arbeitgeber mitverursacht hat, ist das Risiko deutlich höher.",
 "kurzgesagt": [
  "Körperliche Gewalt und ernsthafte Drohungen rechtfertigen die fristlose Kündigung meist ohne Verwarnung.",
  "Lange Dienstzeit ändert daran wenig: Gewalt muss niemand hinnehmen.",
  "Bei einem Gerangel ohne Verletzung kommt es auf die Umstände und eine allfällige Provokation an.",
  "Hat der Arbeitgeber den Konflikt mitverursacht, etwa durch Mobbing, hält die Kündigung oft nicht."
 ],
 "sections": [
  {"h": "Gewalt am Arbeitsplatz",
   "p": ["Wer eine andere Person im Betrieb angreift, verletzt oder ernsthaft bedroht, zerstört die Grundlage der Zusammenarbeit. Du bist zudem verpflichtet, die übrigen Mitarbeitenden zu schützen (Art. 328 OR). Gerichte bestätigen die fristlose Kündigung deshalb regelmässig, wenn der Angriff bewiesen ist.",
         "Weniger eindeutig sind Rangeleien, Schubsen, geworfene Gegenstände ohne Verletzung oder Drohungen im Affekt. Hier zählen der Anlass, eine allfällige Provokation, die Stellung der Beteiligten und ob die Person sich danach entschuldigt hat."]},
  {"h": "Sachverhalt sauber feststellen",
   "p": ["Befrage die Beteiligten und Zeugen einzeln und sofort, lass Verletzungen ärztlich dokumentieren und halte fest, wer den Streit begonnen hat. Stützt du dich nur auf die Schilderung einer Seite, riskierst du, dass das Gericht den Vorfall nicht als bewiesen ansieht.",
         RASCH, FOLGEN_337]}
 ],
 "varianten": [
  {"s": "Tätlicher Angriff oder ernsthafte Drohung, belegt", "h": "art=337c&" + P + "&fw=gew&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Tätlicher Angriff nach 20 Dienstjahren", "h": "art=337c&al=55&dj=20&l=6500&fw=gew&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Gerangel oder Wutausbruch ohne Verletzung", "h": "art=337c&" + P + "&fw=gew&fs=leicht&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Nur die Schilderung einer Seite, nicht belegt", "h": "art=337c&" + P + "&fw=gew&fs=schwer&fb=nein&fz=ja"}
 ],
 "beispiele": [
  {"az": "4A_448/2020", "g": "Bundesgericht", "j": 2020, "h": True, "t": "Ein seit neun Jahren angestellter Mitarbeiter packt einen Kollegen in der Mittagspause am Genick und verletzt ihn. Die fristlose Kündigung war gerechtfertigt."},
  {"az": "4A_60/2014", "g": "Bundesgericht", "j": 2014, "h": False, "t": "Ein Kellner, der vom Geschäftsführer über längere Zeit gemobbt worden war, gerät in eine Auseinandersetzung. Diese rechtfertigte die fristlose Kündigung nicht."}
 ],
 "checkliste": [
  {"t": "Beteiligte sofort trennen", "d": "Schutz geht vor; bei Bedarf freistellen."},
  {"t": "Alle Seiten und Zeugen befragen", "d": "Einzeln, zeitnah, mit Protokoll."},
  {"t": "Verletzungen dokumentieren", "d": "Arztzeugnis, Fotos, Polizeirapport falls vorhanden."},
  {"t": "Vorgeschichte prüfen", "d": "Gab es Provokationen, Konflikte oder Mobbing, für die das Unternehmen mitverantwortlich ist?"},
  {"t": "Innert weniger Arbeitstage entscheiden", "d": "Den Zeitablauf festhalten."}
 ],
 "faq": [
  {"q": "Muss ich nach einem Faustschlag zuerst verwarnen?", "a": "Nein. Ein tätlicher Angriff ist eine schwere Verfehlung, die eine fristlose Kündigung auch ohne vorherige Verwarnung rechtfertigt, sofern er bewiesen ist."},
  {"q": "Schützt eine lange Dienstzeit vor der fristlosen Kündigung?", "a": "Bei Gewalt kaum. Die Dienstzeit fliesst in die Abwägung ein, ein tätlicher Angriff wiegt aber in aller Regel schwerer."},
  {"q": "Was gilt bei einer Drohung?", "a": "Eine ernst gemeinte Drohung gegen Leib und Leben kann genügen. Eine unbedachte Äusserung im Streit, für die sich die Person entschuldigt, reicht meist nicht; hier ist eine Verwarnung angezeigt."}
 ],
 "refs": ["Art. 337 OR", "Art. 337c OR", "Art. 328 OR"],
 "check": "art=337c&fw=gew", "thema": "fristlose-kuendigung",
 "verwandt": ["fristlose-kuendigung-belaestigung", "fristlose-kuendigung-fernbleiben", "fristlose-kuendigung-verdacht"]
},
{
 "slug": "fristlose-kuendigung-fernbleiben", "typ": "fristlos", "gruppe": "abw",
 "short": "Fernbleiben und Arbeitsverweigerung",
 "title": "Fristlose Kündigung wegen Fernbleiben oder Arbeitsverweigerung",
 "seo_title": "Fristlose Kündigung wegen Arbeitsverweigerung",
 "description": "Unentschuldigtes Fernbleiben, eigenmächtige Ferien, Arbeitsverweigerung: Wann eine fristlose Kündigung hält und warum zuerst die Aufforderung zählt.",
 "kurz": "Der häufigste Streitfall. Meist hält die fristlose Kündigung nur, wenn vorher zur Rückkehr aufgefordert oder verwarnt wurde.",
 "lead": "Unentschuldigtes Fernbleiben, eigenmächtig bezogene Ferien und Arbeitsverweigerung sind der häufigste Anlass für Streit um eine fristlose Kündigung, und der Arbeitgeber verliert ihn oft. Der Grund: Gerichte verlangen in den meisten Fällen, dass die Person zuerst zur Rückkehr aufgefordert oder verwarnt wurde.",
 "kurzgesagt": [
  "Fehlt jemand unentschuldigt, fordere ihn zuerst schriftlich zur Rückkehr auf und drohe die fristlose Kündigung an.",
  "Eigenmächtige Ferien trotz ausdrücklichem Verbot und beharrliche Arbeitsverweigerung trotz Verwarnung rechtfertigen die fristlose Kündigung.",
  "Kommt die Person gar nicht mehr, kann ein Verlassen der Arbeitsstelle vorliegen (Art. 337d OR): Dann musst du nicht kündigen.",
  "Ist die Person krank, zählt das Arztzeugnis; ohne Aufforderung, ein Zeugnis vorzulegen, ist eine fristlose Kündigung riskant."
 ],
 "sections": [
  {"h": "Zuerst auffordern, dann kündigen",
   "p": ["Ein einzelner unentschuldigter Tag oder eine Verspätung wiegt selten so schwer, dass eine fristlose Kündigung ohne Vorwarnung hält. Schreibe der Person, fordere sie auf, sofort zur Arbeit zu erscheinen oder die Abwesenheit zu belegen, und kündige für den Weigerungsfall die fristlose Kündigung an. Reagiert sie nicht, ist die Kündigung viel besser abgestützt.",
         "Anders ist es bei eigenmächtig bezogenen Ferien trotz ausdrücklicher Verweigerung oder wenn jemand die Arbeit trotz Verwarnung beharrlich verweigert: Hier bestätigen Gerichte die fristlose Kündigung regelmässig. Nach mehreren Dienstjahren ohne Beanstandung wägen sie allerdings strenger ab, ob nicht eine Verwarnung genügt hätte."]},
  {"h": "Verlassen der Arbeitsstelle",
   "p": ["Bleibt die Person ohne wichtigen Grund endgültig weg, hat sie die Stelle verlassen (Art. 337d OR). Du musst dann nicht kündigen und kannst eine Entschädigung von einem Viertel eines Monatslohns verlangen, zuzüglich eines allfälligen weiteren Schadens. Wichtig ist, dass das Verlassen klar ist: Bei Krankheit oder unklarer Lage zuerst nachfragen und auffordern."]},
  {"h": "Folgen einer vorschnellen Kündigung",
   "p": [FOLGEN_337, "Gerade bei Abwesenheiten stellt sich nachträglich oft heraus, dass die Person krank war. Ein Arztzeugnis, auch ein nachgereichtes, hat vor Gericht grosses Gewicht; du kannst aber eine Untersuchung durch einen Vertrauensarzt verlangen."]}
 ],
 "varianten": [
  {"s": "Eigenmächtig Ferien genommen oder Arbeit verweigert, trotz ausdrücklichem Verbot", "h": "art=337c&" + P + "&fw=abw&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Unentschuldigt gefehlt, ohne vorherige Aufforderung zur Rückkehr", "h": "art=337c&" + P + "&fw=abw&fs=leicht&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Nach schriftlicher Verwarnung erneut gefehlt oder verweigert", "h": "art=337c&" + P + "&fw=abw&fs=leicht&fb=ja&fv=ja&fz=ja"},
  {"s": "Eigenmächtige Ferien nach 8 Dienstjahren", "h": "art=337c&al=42&dj=8&l=6500&fw=abw&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"}
 ],
 "beispiele": [
  {"az": "4A_138/2022", "g": "Bundesgericht", "j": 2022, "h": True, "t": "Ein Mitarbeiter war wegen Arbeitsverweigerung unter Androhung der fristlosen Entlassung verwarnt worden und weigert sich wenig später erneut, seinen Einsatz in der Reinigung zu leisten. Die fristlose Kündigung war gerechtfertigt."},
  {"az": "4A_21/2025", "g": "Bundesgericht", "j": 2025, "h": False, "t": "Eine Organisation entlässt einen Mitarbeiter im zehnten Dienstjahr fristlos wegen Abwesenheit, ohne ihn vorher aufzufordern, die Arbeit wieder aufzunehmen oder seine Arbeitsunfähigkeit zu belegen. Die fristlose Kündigung war ungerechtfertigt."}
 ],
 "checkliste": [
  {"t": "Schriftlich zur Rückkehr auffordern", "d": "Mit kurzer Frist und Androhung der fristlosen Kündigung."},
  {"t": "Nach einem Arztzeugnis fragen", "d": "Bei Krankheit nicht kündigen, sondern das Zeugnis verlangen, allenfalls Vertrauensarzt."},
  {"t": "Ferienverweigerung dokumentieren", "d": "Ausdrückliches Nein schriftlich, mit Begründung."},
  {"t": "Bei Arbeitsverweigerung verwarnen", "d": "Konkrete Weisung, schriftliche Verwarnung, dann bei Wiederholung handeln."},
  {"t": "Verlassen der Stelle prüfen", "d": "Bleibt die Person endgültig weg, Art. 337d OR statt Kündigung."}
 ],
 "faq": [
  {"q": "Nach wie vielen Tagen unentschuldigter Abwesenheit darf ich fristlos kündigen?", "a": "Eine feste Zahl gibt es nicht. Entscheidend ist, dass du die Person zuerst zur Rückkehr aufforderst und die Kündigung androhst. Bleibt sie trotzdem weg, ist die fristlose Kündigung in der Regel gerechtfertigt, oder es liegt bereits ein Verlassen der Stelle vor."},
  {"q": "Rechtfertigen eigenmächtige Ferien eine fristlose Kündigung?", "a": "Ja, wenn du den Ferienbezug ausdrücklich verweigert hast und die Person trotzdem geht. Hast du die Ferien nur nicht bewilligt, aber auch nicht klar verboten, ist das Risiko höher."},
  {"q": "Was gilt, wenn die Person nachträglich ein Arztzeugnis bringt?", "a": "Ein Arztzeugnis, auch ein rückwirkendes, hat vor Gericht grosses Gewicht. Bestehen Zweifel, kannst du eine vertrauensärztliche Untersuchung verlangen. Eine fristlose Kündigung wegen Fernbleibens ist in dieser Lage riskant."}
 ],
 "refs": ["Art. 337 OR", "Art. 337c OR", "Art. 337d OR", "Art. 321d OR"],
 "check": "art=337c&fw=abw", "thema": "fristlose-kuendigung",
 "verwandt": ["fristlose-kuendigung-krankheit-vorgetaeuscht", "kuendigung-ungenuegende-leistung", "fristlose-kuendigung-taetlichkeit"]
},
{
 "slug": "fristlose-kuendigung-krankheit-vorgetaeuscht", "typ": "fristlos", "gruppe": "krank",
 "short": "Vorgetäuschte Krankheit",
 "title": "Fristlose Kündigung wegen vorgetäuschter Krankheit",
 "seo_title": "Fristlose Kündigung wegen vorgetäuschter Krankheit",
 "description": "Krank geschrieben, aber beim Nebenjob oder in den Ferien: Wann eine fristlose Kündigung wegen vorgetäuschter Krankheit hält und wie du vorgehst.",
 "kurz": "Nur wenn die Täuschung feststeht, hält die fristlose Kündigung. Das Arztzeugnis hat vor Gericht viel Gewicht.",
 "lead": "Eine vorgetäuschte Krankheit ist Betrug am Arbeitgeber und kann eine fristlose Kündigung rechtfertigen. In der Praxis scheitern die meisten Fälle aber am Beweis: Ein Arztzeugnis hat vor Gericht grosses Gewicht, und nicht jede Aktivität während einer Krankschreibung zeigt, dass die Person arbeitsfähig war.",
 "kurzgesagt": [
  "Steht fest, dass die Krankheit vorgetäuscht war, ist die fristlose Kündigung in der Regel gerechtfertigt.",
  "Eine Tätigkeit während der Krankschreibung beweist nicht automatisch eine Täuschung; je nach Krankheit ist sie erlaubt oder sogar empfohlen.",
  "Arbeit für andere während einer Krankschreibung kann dagegen genügen.",
  "Bei Zweifeln am Arztzeugnis: Vertrauensarzt verlangen, bevor du kündigst."
 ],
 "sections": [
  {"h": "Das Arztzeugnis und seine Grenzen",
   "p": ["Ein Arztzeugnis ist ein starkes Beweismittel, aber kein unumstösslicher Beweis. Zweifel ergeben sich etwa, wenn es rückwirkend ausgestellt wurde, auf blossen Angaben der Person beruht oder ihr Verhalten der bescheinigten Arbeitsunfähigkeit klar widerspricht. Du kannst eine Untersuchung durch einen Vertrauensarzt verlangen; die Kosten trägt der Arbeitgeber.",
         "Arbeitsunfähig heisst nicht bettlägerig. Wer wegen einer Rückenverletzung nicht auf dem Bau arbeiten kann, darf spazieren gehen; wer psychisch erkrankt ist, darf unter Umständen in die Ferien fahren. Entscheidend ist, ob das Verhalten mit der konkreten Arbeitsunfähigkeit vereinbar ist und die Genesung nicht gefährdet."]},
  {"h": "Wann die fristlose Kündigung hält",
   "p": ["Gerechtfertigt ist sie, wenn die Täuschung feststeht, etwa weil die Person während der Krankschreibung einer anderen Erwerbstätigkeit nachgeht, die ihrer Arbeit vergleichbar ist, oder wenn sie die Krankheit nachweislich erfunden hat. Ist die Arbeitsunfähigkeit dagegen nicht widerlegt, war die Kündigung meist ungerechtfertigt.",
         "Beachte auch den Kündigungsschutz: Eine ordentliche Kündigung während der Sperrfrist wäre nichtig (Art. 336c OR), die fristlose Kündigung aus wichtigem Grund bleibt möglich. " + FOLGEN_337]}
 ],
 "varianten": [
  {"s": "Krankheit klar vorgetäuscht, belegt", "h": "art=337c&" + P + "&fw=krank&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Tätigkeit während der Krankschreibung, Arbeitsunfähigkeit nicht widerlegt", "h": "art=337c&" + P + "&fw=krank&fs=leicht&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Nur ein Verdacht, ohne Vertrauensarzt", "h": "art=337c&" + P + "&fw=krank&fs=schwer&fb=nein&fz=ja"}
 ],
 "beispiele": [
  {"az": "4A_379/2021", "g": "Bundesgericht", "j": 2021, "h": True, "t": "Ein Kundenberater übt während seiner Arbeitsunfähigkeit eine andere Erwerbstätigkeit aus. Die fristlose Kündigung war gerechtfertigt, eine vorherige Verwarnung war nicht nötig."}
 ],
 "checkliste": [
  {"t": "Zweifel konkret festhalten", "d": "Was widerspricht der bescheinigten Arbeitsunfähigkeit, mit Datum und Belegen."},
  {"t": "Vertrauensarzt verlangen", "d": "Schriftlich, bevor du Schlüsse ziehst."},
  {"t": "Person anhören", "d": "Oft gibt es eine Erklärung, die mit der Krankheit vereinbar ist."},
  {"t": "Keine Überwachung ohne Grundlage", "d": "Privatdetektive und Observationen sind nur eingeschränkt zulässig und heikel im Prozess."},
  {"t": "Rasch entscheiden", "d": "Sobald die Täuschung feststeht, innert weniger Arbeitstage."}
 ],
 "faq": [
  {"q": "Darf ein krankgeschriebener Mitarbeiter in die Ferien fahren?", "a": "Das kommt auf die Krankheit an. Ist die Reise mit der Arbeitsunfähigkeit vereinbar und gefährdet die Genesung nicht, ist sie erlaubt. Die Person sollte dich informieren; du kannst eine Bestätigung des Arztes verlangen."},
  {"q": "Kann ich ein Arztzeugnis anzweifeln?", "a": "Ja, bei begründeten Zweifeln. Verlange eine vertrauensärztliche Untersuchung. Nur das eigene Gefühl reicht vor Gericht nicht, um das Zeugnis zu entkräften."},
  {"q": "Gilt die Sperrfrist auch bei einer fristlosen Kündigung?", "a": "Nein. Die Sperrfristen nach Art. 336c OR gelten nur für ordentliche Kündigungen. Eine fristlose Kündigung aus wichtigem Grund ist auch während einer Krankheit möglich."}
 ],
 "refs": ["Art. 337 OR", "Art. 337c OR", "Art. 324a OR", "Art. 336c OR"],
 "check": "art=337c&fw=krank", "thema": "arztzeugnis",
 "verwandt": ["kuendigung-nach-krankheit", "fristlose-kuendigung-fernbleiben", "fristlose-kuendigung-verdacht"]
},
{
 "slug": "fristlose-kuendigung-verdacht", "typ": "fristlos", "gruppe": "verdacht",
 "short": "Kündigung auf Verdacht",
 "title": "Fristlose Kündigung auf Verdacht: Wann sie hält",
 "seo_title": "Fristlose Kündigung auf Verdacht: Risiko für Arbeitgeber",
 "description": "Fristlos kündigen, obwohl der Vorwurf nicht bewiesen ist? Was das Bundesgericht zur Verdachtskündigung sagt und wie du das Risiko senkst.",
 "kurz": "Das Beweisrisiko trägt der Arbeitgeber. Lässt sich der Vorwurf nicht belegen, ist die Kündigung meist ungerechtfertigt.",
 "lead": "Oft steht am Anfang nur ein Verdacht: Geld fehlt, eine Kollegin erhebt Vorwürfe, Daten sind abgeflossen. Kündigst du fristlos und kannst den Vorwurf später nicht beweisen, gilt die Kündigung in der Regel als ungerechtfertigt. Nur ausnahmsweise kann schon ein schwerer Verdacht genügen.",
 "kurzgesagt": [
  "Erweist sich der Verdacht als unbegründet oder lässt er sich nicht beweisen, trägst du die Folgen: Die Kündigung ist meist ungerechtfertigt.",
  "Das Bundesgericht schliesst nicht aus, dass der Verdacht einer schweren Verfehlung genügt, wenn der Arbeitgeber alles Zumutbare zur Abklärung getan hat.",
  "Abklärungen müssen sofort beginnen; wer zuwartet, verliert das Recht zur fristlosen Kündigung.",
  "Oft ist eine ordentliche Kündigung mit Freistellung die sicherere Lösung."
 ],
 "sections": [
  {"h": "Was das Bundesgericht sagt",
   "p": ["Erweist sich ein Verdacht als unbegründet, muss der Arbeitgeber die Folgen des fehlenden Beweises tragen: Die fristlose Kündigung gilt dann in der Regel als ungerechtfertigt. Eine Ausnahme kann gelten, wenn die Person die Aufklärung auf unlautere Weise verhindert hat.",
         "Gleichzeitig schliesst das Bundesgericht nicht aus, dass schon der Verdacht einer schweren Straftat oder Verfehlung eine fristlose Kündigung rechtfertigen kann, selbst wenn sich der Vorwurf später nicht beweisen lässt. Voraussetzung ist, dass der Verdacht ernsthaft war und der Arbeitgeber alles Zumutbare unternommen hat, um den Sachverhalt abzuklären. Darauf solltest du dich aber nicht verlassen: In den veröffentlichten Urteilen hielt eine Kündigung auf blossen Verdacht nur selten."]},
  {"h": "Sofort und fair abklären",
   "p": ["Sobald ein konkreter Verdacht besteht, musst du die nötigen Abklärungen unverzüglich einleiten. Lässt du Tage oder Wochen verstreichen, ist eine spätere fristlose Kündigung verspätet. Während der Abklärung kannst du die Person freistellen.",
         "Zu einer fairen Abklärung gehören: Belege sichern, Zeugen befragen, die Person mit den konkreten Vorwürfen konfrontieren und anhören. Halte jeden Schritt mit Datum fest. " + FOLGEN_337]}
 ],
 "varianten": [
  {"s": "Schwerer Verdacht (z. B. Diebstahl), nicht bewiesen", "h": "art=337c&" + P + "&fw=dieb&fs=schwer&fb=nein&fz=ja"},
  {"s": "Verdacht inzwischen belegt oder zugegeben", "h": "art=337c&" + P + "&fw=dieb&fs=schwer&fb=ja&fv=nein&fkd=nein&fz=ja"},
  {"s": "Stattdessen ordentlich kündigen, Stelle fällt nicht weg, Gründe dokumentiert", "h": "art=keine&" + P + "&g=pers&dk=ja"}
 ],
 "beispiele": [
  {"az": "4C.317/2005", "ref": "4C-317/2005", "g": "Bundesgericht", "j": 2006, "h": True, "t": "Die Arbeitgeberin hatte alle ihr zumutbaren Abklärungen vorgenommen, um einem Tatverdacht nachzugehen. Der Verdacht rechtfertigte die fristlose Kündigung, auch wenn sich das Verhalten später als nicht strafbar erweisen sollte."},
  {"az": "4A_524/2025", "g": "Bundesgericht", "j": 2026, "h": False, "t": "Goldspäne verschwinden, ein Video zeigt den Mitarbeiter an der betreffenden Schublade. Der Diebstahl liess sich nicht beweisen: Die fristlose Kündigung war ungerechtfertigt."},
  {"az": "BGE 138 I 113", "g": "Bundesgericht", "j": 2011, "h": None, "u": "urteile/bge-138-i-113.html", "t": "Bei einem konkreten Verdacht müssen die Abklärungen unverzüglich beginnen; wer zuwartet, verwirkt das Recht zur fristlosen Kündigung (öffentliches Personalrecht, im Privatrecht ebenso herangezogen)."}
 ],
 "checkliste": [
  {"t": "Abklärung sofort starten", "d": "Noch am gleichen oder nächsten Arbeitstag, Zeitablauf dokumentieren."},
  {"t": "Person freistellen", "d": "Schützt Beweise und Beteiligte, ohne die Kündigung vorwegzunehmen."},
  {"t": "Belege und Zeugen sichern", "d": "Vor dem Gespräch mit der verdächtigten Person."},
  {"t": "Anhören und protokollieren", "d": "Konkrete Vorwürfe, Gelegenheit zur Stellungnahme."},
  {"t": "Ergebnis ehrlich bewerten", "d": "Reicht es nicht für einen Beweis, lieber ordentlich kündigen."}
 ],
 "faq": [
  {"q": "Darf ich auf blossen Verdacht fristlos kündigen?", "a": "Das ist riskant. Lässt sich der Vorwurf vor Gericht nicht beweisen, gilt die Kündigung in der Regel als ungerechtfertigt. Nur ausnahmsweise genügt ein schwerer Verdacht, wenn du alles Zumutbare zur Abklärung getan hast."},
  {"q": "Wie lange darf eine interne Untersuchung dauern?", "a": "So lange wie nötig, aber ohne Verzögerung. Sie muss sofort beginnen und zügig geführt werden. Nach Abschluss bleiben dir für den Entscheid in der Regel zwei bis drei Arbeitstage."},
  {"q": "Muss ich das Strafverfahren abwarten?", "a": "Nein, und meist wäre es dann zu spät für eine fristlose Kündigung. Endet das Strafverfahren ohne Verurteilung, wird die Kündigung aber häufig als ungerechtfertigt beurteilt."}
 ],
 "refs": ["Art. 337 OR", "Art. 337c OR"],
 "check": "art=337c&fb=nein", "thema": "fristlose-kuendigung",
 "verwandt": ["fristlose-kuendigung-diebstahl", "fristlose-kuendigung-belaestigung", "fristlose-kuendigung-konkurrenz"]
},
# ------------------------------------------------------------------ Ordentlich
{
 "slug": "kuendigung-nach-krankheit", "typ": "ordentlich", "faktor": "krankheit",
 "short": "Kündigung nach langer Krankheit",
 "title": "Kündigung nach langer Krankheit: Was nach der Sperrfrist gilt",
 "seo_title": "Kündigung nach langer Krankheit: Sperrfrist und Risiko",
 "description": "Nach Ablauf der Sperrfrist darf gekündigt werden, auch während die Krankheit andauert. Wann die Kündigung trotzdem missbräuchlich ist und was du prüfen musst.",
 "kurz": "Nach der Sperrfrist ist die Kündigung zulässig. Riskant wird sie, wenn das Unternehmen die Krankheit mitverursacht hat.",
 "lead": "Ist die Sperrfrist abgelaufen, darfst du auch einer Person kündigen, die noch krank ist. Die Kündigung ist dann weder nichtig noch automatisch missbräuchlich. Ein Risiko besteht vor allem, wenn das Unternehmen die Krankheit mitverursacht hat, etwa durch fehlenden Schutz vor Mobbing, oder wenn die Person nach vielen Dienstjahren ohne Gespräch entlassen wird.",
 "kurzgesagt": [
  "Während der Sperrfrist ist eine ordentliche Kündigung nichtig: 30 Tage im ersten Dienstjahr, 90 Tage ab dem zweiten, 180 Tage ab dem sechsten.",
  "Nach Ablauf der Sperrfrist darfst du kündigen, auch während die Krankheit andauert.",
  "Missbräuchlich ist die Kündigung nur ausnahmsweise, etwa wenn der Arbeitgeber die Krankheit verursacht hat.",
  "Jede neue, nicht zusammenhängende Krankheit löst eine eigene Sperrfrist aus."
 ],
 "sections": [
  {"h": "Sperrfrist richtig berechnen",
   "p": ["Nach der Probezeit darfst du während einer unverschuldeten Arbeitsunfähigkeit wegen Krankheit oder Unfall nicht kündigen: im ersten Dienstjahr während 30 Tagen, ab dem zweiten bis und mit fünften Dienstjahr während 90 Tagen und ab dem sechsten Dienstjahr während 180 Tagen (Art. 336c Abs. 1 lit. b OR). Eine Kündigung in dieser Zeit ist nichtig; du musst sie nach Ablauf wiederholen.",
         "Die Sperrfrist gilt pro Krankheit. Ein Rückfall derselben Krankheit startet keine neue Frist, eine neue, unabhängige Krankheit dagegen schon. Fällt die Krankheit in eine bereits laufende Kündigungsfrist, steht diese still und verlängert sich bis zum nächsten Endtermin, meist dem Monatsende (Art. 336c Abs. 2 und 3 OR)."]},
  {"h": "Nach der Sperrfrist: Wann es heikel wird",
   "p": ["Das Bundesgericht hat bestätigt, dass nach Ablauf der Sperrfrist auch während einer andauernden Krankheit gekündigt werden darf. Hat ein Konflikt am Arbeitsplatz zur Erkrankung geführt, ist die Kündigung grundsätzlich nicht missbräuchlich. Anders kann es sein, wenn der Arbeitgeber die Krankheit unmittelbar verursacht hat, etwa weil er trotz Hinweisen nichts gegen Mobbing unternommen hat.",
         "Missbräuchlich ist auch eine Kündigung wegen einer Krankheit, welche die Arbeit gar nicht beeinträchtigt (Art. 336 Abs. 1 lit. a OR). Bei älteren, langjährigen Mitarbeitenden verlangen Gerichte zudem, dass du die Person vorher anhörst und mildere Lösungen prüfst."]},
  {"h": "Lohn, Krankentaggeld und Austritt",
   "p": ["Kläre vor der Kündigung, wie es mit dem Krankentaggeld weitergeht. Viele Policen zahlen für einen laufenden Fall auch nach dem Austritt weiter; die Person muss zudem über ihr Recht informiert werden, in die Einzelversicherung überzutreten. Fehlt diese Information, kann das teuer werden."]}
 ],
 "varianten": [
  {"s": "Sperrfrist abgelaufen, Krankheit nicht durch das Unternehmen verursacht", "h": "art=336a&" + P + "&f=krankheit"},
  {"s": "Wie oben, aber ohne vorheriges Gespräch mit der Person", "h": "art=336a&" + P + "&f=krankheit.anhoerung"},
  {"s": "58 Jahre, 20 Dienstjahre, vorher angehört", "h": "art=336a&" + P_ALT + "&f=krankheit"},
  {"s": "58 Jahre, 20 Dienstjahre, ohne Anhörung", "h": "art=336a&" + P_ALT + "&f=krankheit.anhoerung"}
 ],
 "beispiele": [
  {"az": "BGer 4A_396/2022", "g": "Bundesgericht", "j": 2022, "h": None, "u": "urteile/4a-396-2022.html", "t": "Nach Ablauf der Sperrfrist darf auch während einer andauernden Krankheit gekündigt werden. Hat ein Konflikt am Arbeitsplatz zur psychischen Erkrankung geführt, ist die Kündigung grundsätzlich nicht missbräuchlich."},
  {"az": "BGE 132 III 257", "g": "Bundesgericht", "j": 2006, "h": None, "u": "urteile/bge-132-iii-257.html", "t": "Die Kündigung einer Arbeitnehmerin wegen ihrer Rauchallergie war missbräuchlich, weil der Arbeitgeber nicht das zum Schutz ihrer Gesundheit Zumutbare unternommen hatte."},
  {"az": "BGE 120 II 124", "g": "Bundesgericht", "j": 1994, "h": None, "u": "urteile/bge-120-ii-124.html", "t": "Jede Krankheit und jeder Unfall hat eine eigene Sperrfrist; die Fristen werden nicht zu einem Jahresguthaben zusammengezählt."}
 ],
 "checkliste": [
  {"t": "Sperrfrist genau berechnen", "d": "Beginn der Arbeitsunfähigkeit, Dienstjahr, dieselbe oder neue Krankheit."},
  {"t": "Zustellung nach Ablauf planen", "d": "Massgebend ist der Zugang der Kündigung, nicht das Datum auf dem Brief."},
  {"t": "Gespräch führen", "d": "Vor allem bei langjährigen Mitarbeitenden: anhören, Alternativen prüfen, festhalten."},
  {"t": "Eigene Rolle prüfen", "d": "Gab es Hinweise auf Mobbing oder Überlastung, auf die das Unternehmen nicht reagiert hat?"},
  {"t": "Krankentaggeld und Übertritt klären", "d": "Versicherung informieren, Person über das Übertrittsrecht aufklären."}
 ],
 "faq": [
  {"q": "Darf ich einer kranken Mitarbeiterin kündigen?", "a": "Nach Ablauf der Sperrfrist ja, auch wenn sie noch krank ist. Während der Sperrfrist ist eine ordentliche Kündigung nichtig."},
  {"q": "Ist eine Kündigung wegen häufiger Krankheit missbräuchlich?", "a": "Nicht, wenn die Absenzen den Betrieb tatsächlich beeinträchtigen. Missbräuchlich ist eine Kündigung wegen einer Krankheit, welche die Arbeit nicht beeinträchtigt, oder wenn der Arbeitgeber die Krankheit selbst verursacht hat."},
  {"q": "Was passiert, wenn ich während der Sperrfrist kündige?", "a": "Die Kündigung ist nichtig, also wirkungslos. Du musst sie nach Ablauf der Sperrfrist neu aussprechen. Der Lohn ist bis dahin im Rahmen der Lohnfortzahlung oder des Krankentaggelds geschuldet."}
 ],
 "refs": ["Art. 336c OR", "Art. 336 OR", "Art. 336a OR", "Art. 324a OR"],
 "check": "art=336a&f=krankheit", "thema": "sperrfristen",
 "verwandt": ["fristlose-kuendigung-krankheit-vorgetaeuscht", "kuendigung-ungenuegende-leistung", "kuendigung-schwangerschaft"]
},
{
 "slug": "rachekuendigung", "typ": "ordentlich", "faktor": "rache",
 "short": "Kündigung nach Lohnforderung oder Beschwerde",
 "title": "Rachekündigung: Kündigung nach Lohnforderung oder Beschwerde",
 "seo_title": "Rachekündigung: Kündigung nach Forderung oder Beschwerde",
 "description": "Kündigung kurz nach einer Lohnforderung, Überstundenklage oder Beschwerde: Wann sie als Rachekündigung missbräuchlich ist und wie du dich absicherst.",
 "kurz": "Kündigst du kurz nach einer berechtigten Forderung, vermuten Gerichte schnell Rache. Der wahre Grund muss belegt sein.",
 "lead": "Eine Kündigung, weil die Person berechtigte Ansprüche geltend macht, etwa ausstehenden Lohn, Überstunden oder Schutz vor Mobbing, ist missbräuchlich (Art. 336 Abs. 1 lit. d OR). Sie bleibt gültig, kann aber eine Entschädigung von bis zu sechs Monatslöhnen kosten. Nach einer Beschwerde wegen Diskriminierung kann das Gericht die Kündigung sogar aufheben.",
 "kurzgesagt": [
  "Missbräuchlich ist die Kündigung, wenn die geltend gemachten Ansprüche der ausschlaggebende Grund waren.",
  "Folgt die Kündigung kurz auf die Forderung, ist das ein starkes Indiz; du musst dann einen anderen, echten Grund belegen.",
  "Die Forderung muss nicht berechtigt sein; es genügt, dass die Person sie in guten Treuen erhoben hat.",
  "Nach einer Beschwerde wegen Diskriminierung schützt Art. 10 GlG besonders: während des Verfahrens und sechs Monate danach."
 ],
 "sections": [
  {"h": "Wann eine Kündigung als Rache gilt",
   "p": ["Die Person muss Ansprüche aus dem Arbeitsverhältnis nach Treu und Glauben geltend gemacht haben: Lohn, Überstunden, Ferien, Spesen, ein korrektes Arbeitszeugnis, Schutz vor Mobbing oder Belästigung. Ob sie recht hatte, spielt keine Rolle, solange sie nicht rechtsmissbräuchlich vorging.",
         "Missbräuchlich ist die Kündigung nur, wenn die Forderung für den Entschluss ursächlich war. Die Person muss das beweisen, Gerichte lassen aber Indizien genügen: eine Kündigung wenige Tage oder Wochen nach der Forderung, vorher keine Kritik, gute Beurteilungen. Dann musst du einen anderen, echten Grund plausibel machen."]},
  {"h": "Nach einer Diskriminierungsbeschwerde",
   "p": ["Hat sich eine Person im Betrieb über Diskriminierung oder sexuelle Belästigung beschwert oder ein Verfahren nach dem Gleichstellungsgesetz eingeleitet, ist eine Kündigung ohne begründeten Anlass anfechtbar: während des Verfahrens und sechs Monate danach (Art. 10 GlG). Das Gericht kann die Kündigung aufheben und die provisorische Wiedereinstellung anordnen."]},
  {"h": "So senkst du das Risiko",
   "p": ["Dokumentiere Leistungs- oder Verhaltensprobleme laufend, nicht erst nach der Forderung. Behandle die Forderung sachlich und getrennt von der Kündigungsfrage. Und wenn eine Kündigung aus anderen Gründen unumgänglich ist: Lege die Gründe schriftlich dar und lass zwischen Forderung und Kündigung nicht den Eindruck einer Reaktion entstehen.",
         "Die Person muss schriftlich bis zum Ende der Kündigungsfrist Einsprache erheben und innert 180 Tagen nach dem Ende des Arbeitsverhältnisses klagen (Art. 336b OR). Ohne Einsprache entfällt die Entschädigung."]}
 ],
 "varianten": [
  {"s": "Kündigung kurz nach einer Lohn- oder Überstundenforderung", "h": "art=336a&" + P + "&f=rache"},
  {"s": "Gleichzeitig Leistungsprobleme, aber nicht dokumentiert", "h": "art=keine&" + P + "&g=pers&dk=nein"},
  {"s": "Leistungsprobleme schon vorher sauber dokumentiert", "h": "art=keine&" + P + "&g=pers&dk=ja"},
  {"s": "Kündigung nach einer Beschwerde wegen Diskriminierung", "h": "art=glg&" + P}
 ],
 "beispiele": [
  {"az": "BGE 136 III 513", "g": "Bundesgericht", "j": 2010, "h": None, "u": "urteile/bge-136-iii-513.html", "t": "Eine Rachekündigung liegt nur vor, wenn die gutgläubig geltend gemachten Ansprüche für die Kündigung ursächlich waren. Der Arbeitgeber muss konfliktförderndes Verhalten nicht auf Dauer hinnehmen."},
  {"az": "OGer BE ZK 18 152", "g": "Obergericht Bern", "j": 2018, "h": None, "u": "urteile/oger-be-zk-18-152.html", "t": "Nach einer innerbetrieblichen Beschwerde wegen Diskriminierung kündigte ein Spital das Arbeitsverhältnis. Das Obergericht bejahte eine Rachekündigung nach Art. 10 GlG."},
  {"az": "BGE 125 III 277", "g": "Bundesgericht", "j": 1999, "h": None, "u": "urteile/bge-125-iii-277.html", "t": "Ist die Teilnahme an einem rechtmässigen Streik das ausschlaggebende Motiv, ist die Kündigung missbräuchlich."}
 ],
 "checkliste": [
  {"t": "Zeitlichen Zusammenhang prüfen", "d": "Liegt eine Forderung oder Beschwerde erst wenige Wochen zurück?"},
  {"t": "Echten Grund belegen", "d": "Mit Unterlagen, die vor der Forderung entstanden sind."},
  {"t": "Forderung sachlich erledigen", "d": "Berechtigte Ansprüche zahlen, strittige schriftlich begründet ablehnen."},
  {"t": "Nach einer GlG-Beschwerde besonders vorsichtig sein", "d": "Während des Verfahrens und sechs Monate danach nur mit begründetem Anlass kündigen."},
  {"t": "Kündigung begründen", "d": "Auf Verlangen schriftlich (Art. 335 Abs. 2 OR), sachlich und mit dem echten Grund."}
 ],
 "faq": [
  {"q": "Was ist eine Rachekündigung?", "a": "Eine Kündigung, weil die Person nach Treu und Glauben Ansprüche aus dem Arbeitsverhältnis geltend gemacht hat, etwa Lohn oder Überstunden. Sie ist missbräuchlich, bleibt aber gültig; das Gericht kann eine Entschädigung von bis zu sechs Monatslöhnen zusprechen."},
  {"q": "Wie viel Zeit muss zwischen Forderung und Kündigung liegen?", "a": "Eine feste Frist gibt es nicht. Je kürzer der Abstand und je weniger vorher dokumentiert ist, desto eher vermutet das Gericht einen Zusammenhang. Entscheidend ist, dass du einen anderen, echten Grund belegen kannst."},
  {"q": "Kann das Gericht die Kündigung aufheben?", "a": "Bei einer missbräuchlichen Kündigung nach OR nicht, es gibt nur eine Entschädigung. Nach einer Beschwerde wegen Diskriminierung kann das Gericht die Kündigung nach Art. 10 GlG aufheben."}
 ],
 "refs": ["Art. 336 OR", "Art. 336a OR", "Art. 336b OR", "Art. 10 GlG"],
 "check": "art=336a&f=rache", "thema": "missbraeuchliche-kuendigung",
 "verwandt": ["kuendigung-ungenuegende-leistung", "kuendigung-schwangerschaft", "fristlose-kuendigung-belaestigung"]
},
{
 "slug": "kuendigung-schwangerschaft", "typ": "ordentlich", "faktor": "schwanger",
 "short": "Schwangerschaft und Mutterschaft",
 "title": "Kündigung bei Schwangerschaft und nach der Geburt",
 "seo_title": "Kündigung bei Schwangerschaft: Was Arbeitgeber dürfen",
 "description": "Kündigungsschutz während der Schwangerschaft und 16 Wochen nach der Geburt, Probezeit, Rückkehr aus dem Mutterschaftsurlaub: was für Arbeitgeber gilt.",
 "kurz": "Während der Schwangerschaft und 16 Wochen nach der Geburt ist eine ordentliche Kündigung nichtig.",
 "lead": "Nach der Probezeit ist eine ordentliche Kündigung während der ganzen Schwangerschaft und in den 16 Wochen nach der Geburt nichtig (Art. 336c OR). Der Schutz beginnt mit der Befruchtung, auch wenn noch niemand davon weiss. Eine Kündigung wegen der Schwangerschaft ist zudem immer diskriminierend, auch in der Probezeit.",
 "kurzgesagt": [
  "Während der Schwangerschaft und 16 Wochen nach der Niederkunft ist eine ordentliche Kündigung nichtig.",
  "Massgebend ist der Zugang der Kündigung; die Schwangerschaft beginnt mit der Befruchtung.",
  "Wurde vor der Schwangerschaft gekündigt, steht die Kündigungsfrist still und läuft danach weiter.",
  "In der Probezeit gibt es keine Sperrfrist, eine Kündigung wegen der Schwangerschaft verstösst aber gegen das Gleichstellungsgesetz."
 ],
 "sections": [
  {"h": "Sperrfrist während Schwangerschaft und nach der Geburt",
   "p": ["Nach Ablauf der Probezeit darfst du einer Mitarbeiterin während der Schwangerschaft und in den 16 Wochen nach der Niederkunft nicht ordentlich kündigen (Art. 336c Abs. 1 lit. c OR). Eine trotzdem ausgesprochene Kündigung ist nichtig. Das Bundesgericht lässt die Schwangerschaft mit der Befruchtung beginnen: Fällt sie vor den Zugang der Kündigung, ist diese nichtig, auch wenn die Frau selbst noch nichts wusste.",
         "Hast du gekündigt, bevor die Schwangerschaft begann, bleibt die Kündigung gültig. Die Kündigungsfrist steht aber während der Schwangerschaft und der 16 Wochen still und läuft danach weiter, in der Regel bis zum nächsten Monatsende (Art. 336c Abs. 2 und 3 OR)."]},
  {"h": "Probezeit, Rückkehr und fristlose Kündigung",
   "p": ["In der Probezeit gelten keine Sperrfristen. Eine Kündigung wegen der Schwangerschaft ist aber eine Diskriminierung nach dem Gleichstellungsgesetz (Art. 3 GlG) und kann eine Entschädigung von bis zu sechs Monatslöhnen kosten. Kündigst du kurz nach Bekanntwerden der Schwangerschaft, musst du einen anderen Grund belegen können.",
         "Auch nach der Rückkehr aus dem Mutterschaftsurlaub ist eine Kündigung wegen der Mutterschaft oder wegen Teilzeitwunsch heikel. Zulässig bleibt eine Kündigung aus echten wirtschaftlichen oder persönlichen Gründen nach Ablauf der 16 Wochen. Eine fristlose Kündigung aus wichtigem Grund ist jederzeit möglich; die Sperrfristen gelten dafür nicht."]}
 ],
 "varianten": [
  {"s": "Kündigung während der Schwangerschaft (nach der Probezeit)", "h": "art=336a&" + P + "&f=schwanger"},
  {"s": "Kündigung in der Probezeit kurz nach Bekanntgabe der Schwangerschaft", "h": "art=336a&al=31&dj=0.2&l=5800&pz=1&f=schwanger"},
  {"s": "Nach den 16 Wochen, die Stelle fällt wirklich weg", "h": "art=keine&" + P + "&g=wirt&nb=nein"}
 ],
 "beispiele": [
  {"az": "BGE 143 III 21", "g": "Bundesgericht", "j": 2016, "h": None, "u": "urteile/bge-143-iii-21.html", "t": "Die Schwangerschaft beginnt mit der Befruchtung. Im entschiedenen Fall lag diese kurz vor dem Zugang der Kündigung, die Kündigung fiel deshalb in die Sperrfrist und war nichtig."},
  {"az": "BGE 134 III 108", "g": "Bundesgericht", "j": 2007, "h": None, "u": "urteile/bge-134-iii-108.html", "t": "Der Schutz vor missbräuchlicher Kündigung gilt auch in der Probezeit, wobei deren Zweck zu berücksichtigen ist."}
 ],
 "checkliste": [
  {"t": "Probezeit prüfen", "d": "Ist sie abgelaufen, gilt die Sperrfrist ab der Befruchtung."},
  {"t": "Zugang der Kündigung festhalten", "d": "Das Datum der Zustellung entscheidet, nicht das Datum des Briefs."},
  {"t": "Bei später bekannter Schwangerschaft", "d": "Prüfen, ob die Kündigung nichtig ist oder die Frist stillsteht; im Zweifel neu kündigen."},
  {"t": "Anderen Grund belegen", "d": "Bei Kündigungen in der Probezeit oder nach der Rückkehr besonders sorgfältig dokumentieren."},
  {"t": "Mutterschaftsurlaub und Lohn korrekt abwickeln", "d": "14 Wochen Mutterschaftsentschädigung, Ferienanspruch, Stillzeiten."}
 ],
 "faq": [
  {"q": "Darf ich einer schwangeren Mitarbeiterin kündigen?", "a": "Nach der Probezeit nicht ordentlich; die Kündigung wäre nichtig. Möglich bleibt nur eine fristlose Kündigung aus wichtigem Grund. In der Probezeit ist eine Kündigung zulässig, aber nicht wegen der Schwangerschaft."},
  {"q": "Was gilt, wenn die Mitarbeiterin erst nach der Kündigung von der Schwangerschaft erfährt?", "a": "Massgebend ist, ob die Schwangerschaft beim Zugang der Kündigung schon begonnen hatte. Dann ist die Kündigung nichtig. Begann sie erst danach, steht die Kündigungsfrist während der Schwangerschaft und 16 Wochen nach der Geburt still."},
  {"q": "Wie lange gilt der Kündigungsschutz nach der Geburt?", "a": "16 Wochen nach der Niederkunft. Der Mutterschaftsurlaub dauert 14 Wochen; die Sperrfrist reicht also zwei Wochen darüber hinaus."}
 ],
 "refs": ["Art. 336c OR", "Art. 3 GlG", "Art. 5 GlG", "Art. 329f OR"],
 "check": "art=336a&f=schwanger", "thema": "mutterschaft-vaterschaft",
 "verwandt": ["kuendigung-nach-krankheit", "rachekuendigung", "kuendigung-wirtschaftliche-gruende"]
},
{
 "slug": "kuendigung-ungenuegende-leistung", "typ": "ordentlich", "faktor": "pers",
 "short": "Ungenügende Leistung",
 "title": "Kündigung wegen ungenügender Leistung",
 "seo_title": "Kündigung wegen ungenügender Leistung: Risiko und Vorgehen",
 "description": "Kündigung wegen schlechter Leistung: zulässig, aber nur gut vorbereitet. Dokumentation, Verwarnung, ältere Mitarbeitende und warum fristlos fast nie hält.",
 "kurz": "Eine ordentliche Kündigung wegen Leistung ist zulässig. Fristlos hält sie fast nie.",
 "lead": "Wegen ungenügender Leistung darfst du ordentlich kündigen; in der Schweiz gilt die Kündigungsfreiheit. Das Risiko liegt woanders: Fehlt jede Dokumentation, behauptet die Person schnell, der wahre Grund sei ein anderer, etwa eine Krankheit, ihr Alter oder eine Forderung. Eine fristlose Kündigung wegen Leistung hält dagegen fast nie.",
 "kurzgesagt": [
  "Ungenügende Leistung ist ein zulässiger Grund für eine ordentliche Kündigung.",
  "Dokumentierte Gespräche, Ziele und Verwarnungen schützen vor dem Vorwurf eines vorgeschobenen Grundes.",
  "Bei älteren, langjährigen Mitarbeitenden verlangen Gerichte mehr: anhören, Hilfe anbieten, Alternativen prüfen.",
  "Eine fristlose Kündigung wegen schlechter Leistung ist fast nie gerechtfertigt."
 ],
 "sections": [
  {"h": "Kündigungsfreiheit mit Grenzen",
   "p": ["Für eine ordentliche Kündigung braucht es keinen besonderen Grund. Ungenügende Leistung, wiederholte Fehler oder fehlende Eignung sind ohne Weiteres zulässig. Auf Verlangen musst du die Kündigung schriftlich begründen (Art. 335 Abs. 2 OR), und die Begründung muss zutreffen.",
         "Missbräuchlich wird es, wenn die Leistung nur vorgeschoben ist und der wahre Grund verpönt ist: eine Krankheit ohne Einfluss auf die Arbeit, eine Schwangerschaft, eine Forderung der Person, ihr Alter. Ohne Unterlagen kannst du dann kaum zeigen, dass die Leistung der echte Grund war."]},
  {"h": "Gut vorbereitet kündigen",
   "p": ["Halte Mängel in Gesprächen fest, setze klare Ziele und eine Frist zur Verbesserung und verwarne schriftlich, bevor du kündigst. Das ist gesetzlich nicht vorgeschrieben, aber der beste Schutz. Achte darauf, dass Zwischenzeugnis und Beurteilungen zum Kündigungsgrund passen: Wer eben noch «stets zu unserer vollsten Zufriedenheit» bescheinigt hat, ist unglaubwürdig.",
         "Bei älteren Mitarbeitenden mit vielen Dienstjahren gilt eine erhöhte Fürsorgepflicht. Informiere früh, höre die Person an und prüfe mildere Massnahmen wie eine andere Aufgabe."]},
  {"h": "Fristlos wegen Leistung: fast nie",
   "p": ["Schlechte Leistung ist kein wichtiger Grund für eine fristlose Kündigung, solange die Person nicht absichtlich schlecht arbeitet oder schwere Fehler trotz Verwarnung wiederholt. In den veröffentlichten Urteilen hielt eine fristlose Kündigung wegen Leistung nur selten."]}
 ],
 "varianten": [
  {"s": "Ordentliche Kündigung, Mängel sauber dokumentiert", "h": "art=keine&" + P + "&g=pers&dk=ja"},
  {"s": "Ordentliche Kündigung, nichts oder nur teilweise dokumentiert", "h": "art=keine&" + P + "&g=pers&dk=nein"},
  {"s": "58 Jahre, 20 Dienstjahre, dokumentiert, ohne Anhörung", "h": "art=keine&" + P_ALT + "&g=pers&dk=ja&f=anhoerung"},
  {"s": "Fristlose Kündigung wegen ungenügender Leistung", "h": "art=337c&" + P + "&fw=leist&fb=ja&fv=nein&fkd=nein&fz=ja"}
 ],
 "beispiele": [
  {"az": "BGE 125 III 70", "g": "Bundesgericht", "j": 1998, "h": None, "u": "urteile/bge-125-iii-70.html", "t": "Eine Störung des Betriebsklimas rechtfertigt eine Kündigung nur, wenn der Arbeitgeber vorher alle zumutbaren Massnahmen ergriffen hat, um die Lage zu entspannen."},
  {"az": "BGE 132 III 115", "g": "Bundesgericht", "j": 2005, "h": None, "u": "urteile/bge-132-iii-115.html", "t": "Die Kündigung eines 63-jährigen Mitarbeiters nach 44 Dienstjahren, kurz vor der Pensionierung und ohne zureichende Gründe, war missbräuchlich."}
 ],
 "checkliste": [
  {"t": "Mängel konkret festhalten", "d": "Beispiele, Daten, Auswirkungen, nicht nur Eindrücke."},
  {"t": "Ziele und Frist setzen", "d": "Schriftlich vereinbaren und nachhalten."},
  {"t": "Schriftlich verwarnen", "d": "Mit Hinweis, dass ohne Verbesserung die Kündigung folgt."},
  {"t": "Zeugnisse und Beurteilungen abgleichen", "d": "Keine Widersprüche zum Kündigungsgrund."},
  {"t": "Andere Motive ausschliessen", "d": "Krankheit, Schwangerschaft, Forderungen, Alter: Gibt es einen zeitlichen Zusammenhang?"}
 ],
 "faq": [
  {"q": "Muss ich vor einer Kündigung wegen Leistung verwarnen?", "a": "Gesetzlich nicht. Eine Verwarnung mit Frist zur Verbesserung ist aber der beste Beleg dafür, dass die Leistung der echte Grund war, und bei älteren, langjährigen Mitarbeitenden praktisch ein Muss."},
  {"q": "Kann ich wegen schlechter Leistung fristlos kündigen?", "a": "Fast nie. Schlechte Leistung ist kein wichtiger Grund, ausser die Person arbeitet absichtlich schlecht oder wiederholt schwere Fehler trotz Verwarnung."},
  {"q": "Was riskiere ich ohne Dokumentation?", "a": "Die Kündigung bleibt gültig. Behauptet die Person aber einen verpönten Grund, fehlt dir der Gegenbeweis. Das Gericht kann dann eine Entschädigung von bis zu sechs Monatslöhnen zusprechen."}
 ],
 "refs": ["Art. 335 OR", "Art. 336 OR", "Art. 336a OR", "Art. 337 OR"],
 "check": "art=keine&g=pers", "thema": "kuendigung",
 "verwandt": ["kuendigung-wirtschaftliche-gruende", "rachekuendigung", "kuendigung-nach-krankheit"]
},
{
 "slug": "kuendigung-wirtschaftliche-gruende", "typ": "ordentlich", "faktor": "wirt",
 "short": "Stellenabbau und Umstrukturierung",
 "title": "Kündigung aus wirtschaftlichen Gründen: Stellenabbau und Umstrukturierung",
 "seo_title": "Kündigung aus wirtschaftlichen Gründen: Was Arbeitgeber beachten",
 "description": "Stellenabbau, Reorganisation, Auslagerung: Wann die Kündigung aus wirtschaftlichen Gründen sicher ist und wann Massenentlassung, Alter oder Neubesetzung Risiken bringen.",
 "kurz": "Fällt die Stelle wirklich weg, ist das Risiko gering. Heikel sind Neubesetzung, ältere Mitarbeitende und Massenentlassungen.",
 "lead": "Wirtschaftliche Gründe wie ein Stellenabbau, eine Reorganisation oder eine Auslagerung sind ein legitimer Kündigungsgrund. Das Risiko ist gering, wenn die Stelle tatsächlich wegfällt. Heikel wird es, wenn die Stelle gleich wieder besetzt wird, wenn ältere, langjährige Mitarbeitende betroffen sind oder wenn die Schwelle zur Massenentlassung erreicht ist.",
 "kurzgesagt": [
  "Fällt die Stelle weg, ist die Kündigung in aller Regel nicht missbräuchlich.",
  "Wird die Stelle kurz darauf neu besetzt, spricht das für einen vorgeschobenen Grund.",
  "Bei älteren, langjährigen Mitarbeitenden: frühzeitig informieren, anhören und interne Alternativen prüfen.",
  "Ab bestimmten Schwellen gelten die Regeln zur Massenentlassung mit Konsultation und Meldung ans Arbeitsamt."
 ],
 "sections": [
  {"h": "Wann der wirtschaftliche Grund trägt",
   "p": ["Ein Unternehmen darf sich neu organisieren, Aufgaben zusammenlegen oder auslagern. Die Kündigung ist dann sachlich begründet, auch wenn es dem Unternehmen insgesamt gut geht. Wichtig ist, dass der Grund stimmt: Wird die Stelle unter anderem Titel gleich wieder ausgeschrieben, liegt der Verdacht nahe, dass ein anderer Grund dahintersteht.",
         "Bei der Auswahl hast du Spielraum, aber er ist nicht grenzenlos: Eine Auswahl nach verpönten Kriterien wie Schwangerschaft, Gewerkschaftszugehörigkeit oder einer Krankheit ohne Einfluss auf die Arbeit ist missbräuchlich. Gewählte Arbeitnehmervertreter dürfen nur aus begründetem Anlass entlassen werden; wirtschaftliche Gründe können genügen (Art. 336 Abs. 2 lit. b OR)."]},
  {"h": "Ältere Mitarbeitende und Massenentlassung",
   "p": ["Gegenüber älteren Mitarbeitenden mit vielen Dienstjahren gilt eine erhöhte Fürsorgepflicht. Informiere früh, höre die Person an und prüfe, ob es eine andere Stelle im Unternehmen gibt. Eine Kündigung kurz vor der Pensionierung ohne Gespräch und ohne Prüfung von Alternativen ist riskant.",
         "Eine Massenentlassung liegt vor, wenn innert 30 Tagen in Betrieben mit mehr als 20 und weniger als 100 Mitarbeitenden mindestens 10, in Betrieben mit 100 bis 299 Mitarbeitenden mindestens 10 Prozent und in grösseren Betrieben mindestens 30 Personen aus wirtschaftlichen Gründen entlassen werden (Art. 335d OR). Dann musst du die Arbeitnehmervertretung oder die Belegschaft vorher konsultieren und das kantonale Arbeitsamt informieren. Fehlt die Konsultation, ist die Kündigung missbräuchlich; die Entschädigung beträgt bis zu zwei Monatslöhne (Art. 336a Abs. 3 OR). Ab 250 Mitarbeitenden und mindestens 30 Kündigungen besteht zudem eine Sozialplanpflicht (Art. 335i OR)."]}
 ],
 "varianten": [
  {"s": "Stelle fällt ersatzlos weg", "h": "art=keine&" + P + "&g=wirt&nb=nein"},
  {"s": "Stelle wird neu besetzt oder es ist geplant", "h": "art=keine&" + P + "&g=wirt&nb=ja"},
  {"s": "58 Jahre, 20 Dienstjahre, Stelle fällt weg, vorher angehört", "h": "art=keine&" + P_ALT + "&g=wirt&nb=nein"},
  {"s": "58 Jahre, 20 Dienstjahre, Stelle fällt weg, ohne Anhörung", "h": "art=keine&" + P_ALT + "&g=wirt&nb=nein&f=anhoerung"}
 ],
 "beispiele": [
  {"az": "BGE 138 III 359", "g": "Bundesgericht", "j": 2012, "h": None, "u": "urteile/bge-138-iii-359.html", "t": "Auch gegenüber einem gewählten Arbeitnehmervertreter kann ein wirtschaftlicher Grund einen begründeten Anlass zur Kündigung darstellen."},
  {"az": "BGE 123 III 176", "g": "Bundesgericht", "j": 1997, "h": None, "u": "urteile/bge-123-iii-176.html", "t": "Bei einer Massenentlassung muss die Konsultation vor dem Entscheid stattfinden, damit die Arbeitnehmenden noch Einfluss nehmen können."},
  {"az": "BGE 132 III 115", "g": "Bundesgericht", "j": 2005, "h": None, "u": "urteile/bge-132-iii-115.html", "t": "Die Kündigung eines 63-jährigen Mitarbeiters nach 44 Dienstjahren, kurz vor der Pensionierung und ohne zureichende Gründe, war missbräuchlich."}
 ],
 "checkliste": [
  {"t": "Grund schriftlich festhalten", "d": "Welche Stelle fällt weg, warum, ab wann."},
  {"t": "Auswahl nachvollziehbar treffen", "d": "Sachliche Kriterien, keine verpönten Motive."},
  {"t": "Schwellen der Massenentlassung prüfen", "d": "Alle Kündigungen innert 30 Tagen zusammenzählen."},
  {"t": "Ältere Mitarbeitende früh einbeziehen", "d": "Gespräch, Alternativen, Unterstützung; alles dokumentieren."},
  {"t": "Neubesetzung vermeiden oder begründen", "d": "Wird eine ähnliche Stelle geschaffen, den Unterschied belegen."}
 ],
 "faq": [
  {"q": "Darf ich kündigen, obwohl das Unternehmen Gewinn macht?", "a": "Ja. Auch ein gesundes Unternehmen darf sich neu organisieren und Stellen streichen. Entscheidend ist, dass der Grund tatsächlich besteht und nicht vorgeschoben ist."},
  {"q": "Ab wann gilt eine Massenentlassung?", "a": "Wenn innert 30 Tagen aus Gründen, die nicht in der Person liegen, in Betrieben mit 21 bis 99 Mitarbeitenden mindestens 10, mit 100 bis 299 mindestens 10 Prozent und ab 300 Mitarbeitenden mindestens 30 Personen entlassen werden."},
  {"q": "Muss ich älteren Mitarbeitenden eine andere Stelle anbieten?", "a": "Eine allgemeine Pflicht gibt es nicht. Bei langjährigen, älteren Mitarbeitenden erwarten Gerichte aber, dass du vorher informierst, anhörst und zumutbare Alternativen prüfst."}
 ],
 "refs": ["Art. 335 OR", "Art. 335d OR", "Art. 335f OR", "Art. 336 OR", "Art. 336a OR"],
 "check": "art=keine&g=wirt", "thema": "massenentlassung",
 "verwandt": ["kuendigung-ungenuegende-leistung", "kuendigung-schwangerschaft", "rachekuendigung"]
}
]
