"""Szenario-Seiten «Kündigung: typische Fälle» (kuendigung/<slug>.html und kuendigung/index.html).

Inhalte: data/kuendigungsfaelle.json (Deutsch), Übersetzungen später in data/<sprache>/kuendigungsfaelle.json
({"faelle": {slug: {title, seo_title, description, kurz, lead, kurzgesagt, sections, varianten: [s], beispiele: [t], checkliste, faq}}}).
Ohne Übersetzung entstehen die Seiten nur auf Deutsch.
Die Zahlen (Urteile, Quoten, Entschädigungen) kommen aus denselben Daten wie der Kündigungscheck (statistik.py),
die Ampel je Variante aus dem Kündigungscheck selbst (Prüfung: scripts/faelle_ampel.py bzw. Tests).
"""
import json
import os

import i18n
import statistik

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = "kuendigung"
# Oberflächentexte je Sprache (die Fallinhalte stehen in data/(<sprache>/)kuendigungsfaelle.json)
TX = {
 "de": {
 "rf_h": "Typische Fälle", "rf_t": "Was bei Diebstahl, Konkurrenz, Krankheit, Schwangerschaft oder Stellenabbau gilt, wie Gerichte entschieden haben und wie der Check typische Varianten einschätzt:", "rf_all": "Alle typischen Fälle im Überblick",
  "amp": {"gering": "Geringes Kostenrisiko", "mittel": "Mittleres Kostenrisiko", "hoch": "Hohes Kostenrisiko"},
  "typ": {"fristlos": "Fristlose Kündigung", "ordentlich": "Ordentliche Kündigung"},
  "fk": {"dieb": "Diebstahl, Betrug oder Spesenbetrug", "konk": "Konkurrenz, Abwerben oder Treuebruch", "sex": "Sexuelle Belästigung",
         "gew": "Tätlichkeit oder Drohung", "abw": "Fernbleiben, eigenmächtige Ferien oder Arbeitsverweigerung",
         "krank": "Krankheit vorgetäuscht oder Arbeit trotz Krankschreibung", "leist": "Ungenügende Leistung", "verdacht": "blosser Verdacht, nicht bewiesen"},
  "fak": {"rache": "eine Rachekündigung", "krankheit": "eine Krankheit", "schwanger": "eine Schwangerschaft"},
  "ml1": "Monatslohn", "mln": "Monatslöhne", "dez": ",",
  "st_h": "Was die Urteile zeigen", "st_l": "Zur Urteilsstatistik",
  "st_fk": "<b>{n} veröffentlichte Urteile</b> betrafen eine fristlose Kündigung wegen «{lab}». In <b>{p} Prozent</b> hielt das Gericht sie für gerechtfertigt.",
  "st_vd": "<b>{n} veröffentlichte Urteile</b> betrafen eine fristlose Kündigung auf einen Verdacht, der im Prozess nicht bewiesen war. In <b>{p} Prozent</b> hielt das Gericht sie trotzdem für gerechtfertigt.",
  "k0": "gerechtfertigt", "k1": "ungerechtfertigt",
  "st_e": " War die Kündigung ungerechtfertigt, sprachen die Gerichte neben dem Lohn bis zum Ende der Kündigungsfrist meist <b>{lo} bis {hi} {ml}</b> Entschädigung zu",
  "st_e1": " (Median {med}, {n} Urteile mit Betrag).", "st_e2": " (alle Fälle fristloser Kündigung, Median {med}).",
  "st_klein": " Die Zahl der Urteile ist klein, die Quote deshalb nur ein grober Hinweis.",
  "st_hin": " Zum Vergleich: über alle Gründe hinweg waren es {p} Prozent. Vor Gericht landen vor allem Grenzfälle; die Quote ist keine Wahrscheinlichkeit für deinen Fall.",
  "st_fak": "In <b>{n} Urteilen</b>, in denen {lab} eine Rolle spielte und eine Entschädigung wegen missbräuchlicher Kündigung zugesprochen wurde, lag sie meist bei <b>{lo} bis {hi} {ml}</b> (Median {med}).",
  "st_all": "Beurteilt ein Gericht eine Kündigung als missbräuchlich, spricht es meist <b>{lo} bis {hi} {ml}</b> Entschädigung zu (Median {med}, {n} Urteile mit Betrag).",
  "st_nichts": " In rund <b>{p} Prozent</b> der ausgewerteten Urteile zur missbräuchlichen Kündigung gab es aber gar nichts, weil das Gericht die Kündigung nicht als missbräuchlich beurteilte.",
  "st_richt": " Vor Gericht landen vor allem strittige Fälle; das ist ein Richtwert, keine Wahrscheinlichkeit für deinen Fall.",
  "bger": "BGer", "ansehen": "Ansehen", "aria": "Beispiel im Kündigungscheck öffnen: ",
  "person": "35 Jahre, 3 Dienstjahre, Monatslohn CHF 6'000, Kündigung geplant; abweichende Angaben stehen in der Zeile",
  "amp_h": "So schätzt der Kündigungscheck typische Varianten ein",
  "amp_n": "Beispielperson: {p}. Öffne eine Zeile, um das Beispiel im Check anzusehen und anzupassen.",
  "th_sit": "Situation", "th_risk": "Kostenrisiko", "th_bsp": "Beispiel",
  "rspr": "Aus der Rechtsprechung", "th_link": " Die Grundlagen findest du auf der Themenseite {a}.",
  "cta1": "Deinen Fall prüfen", "cta2": "Wie steht es um deinen Fall?",
  "cta_t": "Der Kündigungscheck zeigt in wenigen Schritten das Kostenrisiko, die mögliche Entschädigung und was du vorher beachten solltest. Kostenlos und anonym.",
  "cta_b": "Kündigungscheck starten", "kcheck": "Kündigungscheck",
  "hub": "Kündigung: typische Fälle", "kurz": "Kurz gesagt", "check": "Checkliste", "faq": "Häufige Fragen", "refs": "Rechtsgrundlagen",
  "aehnl": "Ähnliche Fälle", "alle": "Alle typischen Fälle", "stand": "Stand",
  "note": "Ohne Gewähr. Allgemeine Information, keine Rechtsberatung. Massgebend sind Gesetz, Vertrag, GAV und die Umstände des Einzelfalls.",
  "nl_h": "Neue Urteile zur Kündigung nicht verpassen",
  "nl_t": "Jeden Dienstag die neuen Urteile, Gesetzesänderungen und Fristen für HR, kompakt im Postfach. Kostenlos und jederzeit abbestellbar.",
  "hub_hand": "Aus der Praxis", "hub_h1": "Kündigung: typische Fälle und ihr Risiko",
  "hub_lead": "Diebstahl, Konkurrenz, Krankheit, Schwangerschaft oder Stellenabbau: Für die häufigsten Situationen zeigen wir, was gilt, wie Gerichte entschieden haben und wie hoch das Kostenrisiko für Arbeitgeber ist.",
  "hub_cta": "Eigenen Fall prüfen", "hub_cta_t": "Der Kündigungscheck schätzt Kostenrisiko und Entschädigung für deinen konkreten Fall, gestützt auf veröffentlichte Urteile.",
  "hub_fl": "Eine fristlose Kündigung braucht einen wichtigen Grund und muss rasch erfolgen. Hält sie nicht, schuldest du den Lohn bis zum Ende der Kündigungsfrist und eine Entschädigung von bis zu sechs Monatslöhnen.",
  "hub_or": "Eine ordentliche Kündigung braucht keinen besonderen Grund. Riskant wird sie bei Sperrfristen und wenn der wahre Grund verpönt ist; dann drohen Nichtigkeit oder eine Entschädigung.",
  "hub_gr": "Grundlagen", "hub_gew": "Ohne Gewähr, keine Rechtsberatung.",
  "l_kue": "Kündigung", "l_fl": "Fristlose Kündigung", "l_mi": "Missbräuchliche Kündigung", "l_sp": "Sperrfristen", "l_st": "Urteilsstatistik",
  "hub_title": "Kündigung: Typische Fälle und das Risiko für Arbeitgeber",
  "hub_desc": "Fristlose und ordentliche Kündigung in typischen Fällen: Diebstahl, Konkurrenz, Belästigung, Krankheit, Schwangerschaft, Stellenabbau. Was gilt und wie hoch das Risiko ist.",
  "lb": "Typische Fälle", "lb_alle": "Alle Fälle",
 },
 "fr": {
 "rf_h": "Cas typiques", "rf_t": "Ce qui s’applique en cas de vol, de concurrence, de maladie, de grossesse ou de suppression de postes, comment les tribunaux ont jugé et comment le check évalue des variantes typiques :", "rf_all": "Tous les cas typiques en un coup d’œil",
  "amp": {"gering": "Risque de coûts faible", "mittel": "Risque de coûts moyen", "hoch": "Risque de coûts élevé"},
  "typ": {"fristlos": "Licenciement immédiat", "ordentlich": "Licenciement ordinaire"},
  "fk": {"dieb": "vol, fraude ou fraude aux frais", "konk": "concurrence, débauchage ou violation du devoir de fidélité", "sex": "harcèlement sexuel",
         "gew": "voies de fait ou menaces", "abw": "absence, vacances prises sans accord ou refus de travailler",
         "krank": "maladie simulée ou travail malgré un arrêt maladie", "leist": "prestations insuffisantes", "verdacht": "simple soupçon, non prouvé"},
  "fak": {"rache": "un congé-représailles", "krankheit": "une maladie", "schwanger": "une grossesse"},
  "ml1": "mois de salaire", "mln": "mois de salaire", "dez": ",",
  "st_h": "Ce que montrent les arrêts", "st_l": "Vers la statistique des arrêts",
  "st_fk": "<b>{n} arrêts publiés</b> portaient sur un licenciement immédiat pour « {lab} ». Dans <b>{p} pour cent</b> des cas, le tribunal l’a jugé justifié.",
  "st_vd": "<b>{n} arrêts publiés</b> portaient sur un licenciement immédiat fondé sur un soupçon qui n’a pas été prouvé au procès. Dans <b>{p} pour cent</b> des cas, le tribunal l’a tout de même jugé justifié.",
  "k0": "justifié", "k1": "injustifié",
  "st_e": " Lorsque le licenciement était injustifié, les tribunaux ont alloué, en plus du salaire jusqu’à la fin du délai de congé, le plus souvent une indemnité de <b>{lo} à {hi} {ml}</b>",
  "st_e1": " (médiane {med}, {n} arrêts avec montant).", "st_e2": " (tous les cas de licenciement immédiat, médiane {med}).",
  "st_klein": " Le nombre d’arrêts est faible ; le taux n’est donc qu’une indication approximative.",
  "st_hin": " À titre de comparaison : tous motifs confondus, le taux était de {p} pour cent. Ce sont surtout les cas limites qui arrivent devant les tribunaux ; le taux n’est pas une probabilité pour ton cas.",
  "st_fak": "Dans <b>{n} arrêts</b> où {lab} a joué un rôle et où une indemnité pour congé abusif a été allouée, celle-ci se situait le plus souvent entre <b>{lo} et {hi} {ml}</b> (médiane {med}).",
  "st_all": "Lorsqu’un tribunal juge un licenciement abusif, il alloue le plus souvent une indemnité de <b>{lo} à {hi} {ml}</b> (médiane {med}, {n} arrêts avec montant).",
  "st_nichts": " Dans environ <b>{p} pour cent</b> des arrêts analysés sur le congé abusif, il n’y a toutefois rien eu, parce que le tribunal n’a pas jugé le licenciement abusif.",
  "st_richt": " Ce sont surtout les cas litigieux qui arrivent devant les tribunaux ; c’est une valeur indicative, pas une probabilité pour ton cas.",
  "bger": "TF", "ansehen": "Voir", "aria": "Ouvrir l’exemple dans le check licenciement : ",
  "person": "35 ans, 3 ans de service, salaire mensuel CHF 6'000, licenciement prévu ; les données qui diffèrent figurent dans la ligne",
  "amp_h": "Comment le check licenciement évalue des variantes typiques",
  "amp_n": "Personne type : {p}. Ouvre une ligne pour voir l’exemple dans le check et l’adapter.",
  "th_sit": "Situation", "th_risk": "Risque de coûts", "th_bsp": "Exemple",
  "rspr": "Jurisprudence", "th_link": " Tu trouveras les bases sur la page thématique {a}.",
  "cta1": "Vérifier ton cas", "cta2": "Qu’en est-il de ton cas ?",
  "cta_t": "Le check licenciement montre en quelques étapes le risque de coûts, l’indemnité possible et ce à quoi tu dois faire attention avant. Gratuit et anonyme.",
  "cta_b": "Lancer le check licenciement", "kcheck": "Check licenciement",
  "hub": "Licenciement : cas typiques", "kurz": "En bref", "check": "Liste de contrôle", "faq": "Questions fréquentes", "refs": "Bases légales",
  "aehnl": "Cas similaires", "alle": "Tous les cas typiques", "stand": "État",
  "note": "Sans garantie. Information générale, pas de conseil juridique. Font foi la loi, le contrat, la CCT et les circonstances du cas d’espèce.",
  "nl_h": "Ne manque aucun nouvel arrêt sur le licenciement",
  "nl_t": "Chaque mardi les nouveaux arrêts, modifications légales et délais pour les RH, en bref dans ta boîte mail. Gratuit et résiliable en tout temps.",
  "hub_hand": "Tiré de la pratique", "hub_h1": "Licenciement : cas typiques et leur risque",
  "hub_lead": "Vol, concurrence, maladie, grossesse ou suppression de postes : pour les situations les plus fréquentes, nous montrons ce qui s’applique, comment les tribunaux ont jugé et quel est le risque de coûts pour l’employeur.",
  "hub_cta": "Vérifier ton propre cas", "hub_cta_t": "Le check licenciement estime le risque de coûts et l’indemnité pour ton cas concret, sur la base d’arrêts publiés.",
  "hub_fl": "Un licenciement immédiat exige de justes motifs et doit intervenir rapidement. S’il ne tient pas, tu dois le salaire jusqu’à la fin du délai de congé et une indemnité pouvant aller jusqu’à six mois de salaire.",
  "hub_or": "Un licenciement ordinaire n’exige pas de motif particulier. Il devient risqué en cas de période de protection et lorsque le vrai motif est réprouvé ; la nullité ou une indemnité menacent alors.",
  "hub_gr": "Bases", "hub_gew": "Sans garantie, pas de conseil juridique.",
  "l_kue": "Licenciement", "l_fl": "Licenciement immédiat", "l_mi": "Congé abusif", "l_sp": "Périodes de protection", "l_st": "Statistique des arrêts",
  "hub_title": "Licenciement : cas typiques et risque pour l’employeur",
  "hub_desc": "Licenciement immédiat et ordinaire dans des cas typiques : vol, concurrence, harcèlement, maladie, grossesse, suppression de postes. Ce qui s’applique et quel est le risque.",
  "lb": "Cas typiques", "lb_alle": "Tous les cas",
 },
 "it": {
 "rf_h": "Casi tipici", "rf_t": "Cosa vale in caso di furto, concorrenza, malattia, gravidanza o soppressione di posti, come hanno deciso i tribunali e come il check valuta varianti tipiche:", "rf_all": "Tutti i casi tipici in sintesi",
  "amp": {"gering": "Rischio di costi basso", "mittel": "Rischio di costi medio", "hoch": "Rischio di costi alto"},
  "typ": {"fristlos": "Licenziamento immediato", "ordentlich": "Disdetta ordinaria"},
  "fk": {"dieb": "furto, truffa o frode sulle spese", "konk": "concorrenza, sottrazione di clienti o violazione del dovere di fedeltà", "sex": "molestie sessuali",
         "gew": "vie di fatto o minacce", "abw": "assenza, vacanze prese senza permesso o rifiuto di lavorare",
         "krank": "malattia simulata o lavoro nonostante un’incapacità per malattia", "leist": "prestazioni insufficienti", "verdacht": "semplice sospetto, non provato"},
  "fak": {"rache": "una disdetta per ritorsione", "krankheit": "una malattia", "schwanger": "una gravidanza"},
  "ml1": "mese di salario", "mln": "mesi di salario", "dez": ",",
  "st_h": "Cosa mostrano le sentenze", "st_l": "Alla statistica delle sentenze",
  "st_fk": "<b>{n} sentenze pubblicate</b> riguardavano un licenziamento immediato per «{lab}». Nel <b>{p} per cento</b> dei casi il tribunale lo ha ritenuto giustificato.",
  "st_vd": "<b>{n} sentenze pubblicate</b> riguardavano un licenziamento immediato basato su un sospetto non provato nel processo. Nel <b>{p} per cento</b> dei casi il tribunale lo ha comunque ritenuto giustificato.",
  "k0": "giustificato", "k1": "ingiustificato",
  "st_e": " Se il licenziamento era ingiustificato, i tribunali hanno riconosciuto, oltre al salario fino alla fine del termine di disdetta, per lo più un’indennità da <b>{lo} a {hi} {ml}</b>",
  "st_e1": " (mediana {med}, {n} sentenze con importo).", "st_e2": " (tutti i casi di licenziamento immediato, mediana {med}).",
  "st_klein": " Il numero di sentenze è esiguo, la quota è quindi solo un’indicazione approssimativa.",
  "st_hin": " A titolo di confronto: considerando tutti i motivi, la quota era del {p} per cento. Davanti ai tribunali arrivano soprattutto casi limite; la quota non è una probabilità per il tuo caso.",
  "st_fak": "In <b>{n} sentenze</b> in cui {lab} ha avuto un ruolo ed è stata riconosciuta un’indennità per disdetta abusiva, questa era per lo più compresa tra <b>{lo} e {hi} {ml}</b> (mediana {med}).",
  "st_all": "Se un tribunale giudica abusiva una disdetta, riconosce per lo più un’indennità da <b>{lo} a {hi} {ml}</b> (mediana {med}, {n} sentenze con importo).",
  "st_nichts": " In circa il <b>{p} per cento</b> delle sentenze analizzate sulla disdetta abusiva non è però stato riconosciuto nulla, perché il tribunale non ha giudicato abusiva la disdetta.",
  "st_richt": " Davanti ai tribunali arrivano soprattutto casi controversi; è un valore indicativo, non una probabilità per il tuo caso.",
  "bger": "TF", "ansehen": "Vedi", "aria": "Apri l’esempio nel check disdetta: ",
  "person": "35 anni, 3 anni di servizio, salario mensile CHF 6'000, disdetta prevista; i dati diversi sono indicati nella riga",
  "amp_h": "Come il check disdetta valuta varianti tipiche",
  "amp_n": "Persona di esempio: {p}. Apri una riga per vedere l’esempio nel check e adattarlo.",
  "th_sit": "Situazione", "th_risk": "Rischio di costi", "th_bsp": "Esempio",
  "rspr": "Dalla giurisprudenza", "th_link": " Le basi si trovano nella pagina tematica {a}.",
  "cta1": "Verifica il tuo caso", "cta2": "Come sta il tuo caso?",
  "cta_t": "Il check disdetta mostra in pochi passi il rischio di costi, l’indennità possibile e a cosa prestare attenzione prima. Gratuito e anonimo.",
  "cta_b": "Avvia il check disdetta", "kcheck": "Check disdetta",
  "hub": "Disdetta: casi tipici", "kurz": "In breve", "check": "Lista di controllo", "faq": "Domande frequenti", "refs": "Basi legali",
  "aehnl": "Casi simili", "alle": "Tutti i casi tipici", "stand": "Stato",
  "note": "Senza garanzia. Informazione generale, nessuna consulenza legale. Fanno stato la legge, il contratto, il CCL e le circostanze del singolo caso.",
  "nl_h": "Non perdere le nuove sentenze sulla disdetta",
  "nl_t": "Ogni martedì le nuove sentenze, modifiche di legge e scadenze per le HR, in breve nella tua casella. Gratuito e disdicibile in ogni momento.",
  "hub_hand": "Dalla pratica", "hub_h1": "Disdetta: casi tipici e il loro rischio",
  "hub_lead": "Furto, concorrenza, malattia, gravidanza o soppressione di posti: per le situazioni più frequenti mostriamo cosa vale, come hanno deciso i tribunali e quanto è alto il rischio di costi per il datore di lavoro.",
  "hub_cta": "Verifica il tuo caso", "hub_cta_t": "Il check disdetta stima rischio di costi e indennità per il tuo caso concreto, sulla base di sentenze pubblicate.",
  "hub_fl": "Un licenziamento immediato richiede una causa grave e deve avvenire rapidamente. Se non regge, devi il salario fino alla fine del termine di disdetta e un’indennità fino a sei mesi di salario.",
  "hub_or": "Una disdetta ordinaria non richiede un motivo particolare. Diventa rischiosa in caso di periodi di protezione e se il vero motivo è riprovevole; allora incombono nullità o un’indennità.",
  "hub_gr": "Basi", "hub_gew": "Senza garanzia, nessuna consulenza legale.",
  "l_kue": "Disdetta", "l_fl": "Licenziamento immediato", "l_mi": "Disdetta abusiva", "l_sp": "Periodi di protezione", "l_st": "Statistica delle sentenze",
  "hub_title": "Disdetta: casi tipici e rischio per il datore di lavoro",
  "hub_desc": "Licenziamento immediato e disdetta ordinaria in casi tipici: furto, concorrenza, molestie, malattia, gravidanza, soppressione di posti. Cosa vale e quanto è alto il rischio.",
  "lb": "Casi tipici", "lb_alle": "Tutti i casi",
 },
 "en": {
 "rf_h": "Typical cases", "rf_t": "What applies in cases of theft, competition, illness, pregnancy or job cuts, how courts have decided and how the check assesses typical variants:", "rf_all": "All typical cases at a glance",
  "amp": {"gering": "Low cost risk", "mittel": "Medium cost risk", "hoch": "High cost risk"},
  "typ": {"fristlos": "Summary dismissal", "ordentlich": "Ordinary dismissal"},
  "fk": {"dieb": "theft, fraud or expense fraud", "konk": "competition, poaching or breach of loyalty", "sex": "sexual harassment",
         "gew": "assault or threats", "abw": "absence, unauthorised holidays or refusal to work",
         "krank": "faked illness or working while signed off sick", "leist": "poor performance", "verdacht": "mere suspicion, not proven"},
  "fak": {"rache": "retaliation", "krankheit": "an illness", "schwanger": "a pregnancy"},
  "ml1": "month’s salary", "mln": "months’ salary", "dez": ".",
  "st_h": "What the rulings show", "st_l": "To the court ruling statistics",
  "st_fk": "<b>{n} published rulings</b> concerned a summary dismissal for “{lab}”. In <b>{p} per cent</b> of them, the court held it to be justified.",
  "st_vd": "<b>{n} published rulings</b> concerned a summary dismissal based on a suspicion that was not proven in court. In <b>{p} per cent</b> of them, the court nevertheless held it to be justified.",
  "k0": "justified", "k1": "unjustified",
  "st_e": " Where the dismissal was unjustified, the courts usually awarded, in addition to the salary until the end of the notice period, compensation of <b>{lo} to {hi} {ml}</b>",
  "st_e1": " (median {med}, {n} rulings with an amount).", "st_e2": " (all cases of summary dismissal, median {med}).",
  "st_klein": " The number of rulings is small, so the rate is only a rough indication.",
  "st_hin": " For comparison: across all reasons, it was {p} per cent. It is mainly borderline cases that end up in court; the rate is not a probability for your case.",
  "st_fak": "In <b>{n} rulings</b> in which {lab} played a role and compensation for abusive dismissal was awarded, it was usually <b>{lo} to {hi} {ml}</b> (median {med}).",
  "st_all": "If a court finds a dismissal abusive, it usually awards compensation of <b>{lo} to {hi} {ml}</b> (median {med}, {n} rulings with an amount).",
  "st_nichts": " In around <b>{p} per cent</b> of the rulings analysed on abusive dismissal, however, nothing was awarded, because the court did not find the dismissal abusive.",
  "st_richt": " It is mainly disputed cases that end up in court; this is a guide value, not a probability for your case.",
  "bger": "FSC", "ansehen": "View", "aria": "Open the example in the dismissal check: ",
  "person": "aged 35, 3 years of service, monthly salary CHF 6'000, dismissal planned; different details are given in the row",
  "amp_h": "How the dismissal check assesses typical variants",
  "amp_n": "Example person: {p}. Open a row to see the example in the check and adjust it.",
  "th_sit": "Situation", "th_risk": "Cost risk", "th_bsp": "Example",
  "rspr": "From the case law", "th_link": " You will find the basics on the topic page {a}.",
  "cta1": "Check your case", "cta2": "How does your case look?",
  "cta_t": "In a few steps, the dismissal check shows the cost risk, possible compensation and what you should watch out for beforehand. Free and anonymous.",
  "cta_b": "Start the dismissal check", "kcheck": "Dismissal check",
  "hub": "Dismissal: typical cases", "kurz": "In brief", "check": "Checklist", "faq": "Frequently asked questions", "refs": "Legal basis",
  "aehnl": "Similar cases", "alle": "All typical cases", "stand": "As of",
  "note": "Without guarantee. General information, not legal advice. The law, the contract, any collective agreement and the circumstances of the individual case are decisive.",
  "nl_h": "Never miss a new ruling on dismissal",
  "nl_t": "Every Tuesday the new rulings, legal changes and deadlines for HR, in brief in your inbox. Free and you can unsubscribe at any time.",
  "hub_hand": "From practice", "hub_h1": "Dismissal: typical cases and their risk",
  "hub_lead": "Theft, competition, illness, pregnancy or job cuts: for the most common situations, we show what applies, how courts have decided and how high the cost risk is for employers.",
  "hub_cta": "Check your own case", "hub_cta_t": "The dismissal check estimates the cost risk and compensation for your specific case, based on published rulings.",
  "hub_fl": "A summary dismissal requires good cause and must be made quickly. If it does not hold up, you owe the salary until the end of the notice period and compensation of up to six months’ salary.",
  "hub_or": "Ordinary notice does not require any particular reason. It becomes risky during protection periods and when the real reason is a prohibited one; the notice may then be void or compensation may be due.",
  "hub_gr": "Basics", "hub_gew": "Without guarantee, not legal advice.",
  "l_kue": "Termination", "l_fl": "Summary dismissal", "l_mi": "Abusive dismissal", "l_sp": "Protection periods", "l_st": "Court ruling statistics",
  "hub_title": "Dismissal: typical cases and the risk for employers",
  "hub_desc": "Summary and ordinary dismissal in typical cases: theft, competition, harassment, illness, pregnancy, job cuts. What applies and how high the risk is.",
  "lb": "Typical cases", "lb_alle": "All cases",
 },
}
L = TX.get(i18n.LANG, TX["de"])
AMP = {k: ({"gering": "g", "mittel": "m", "hoch": "h"}[k], v) for k, v in L["amp"].items()}
TYP = L["typ"]
FK_LABEL = L["fk"]
FAKTOR_LABEL = L["fak"]
_CACHE = {}


def daten():
    """Deutsche Fälle, in übersetzten Läufen mit der Übersetzung überlagert; ohne Übersetzung leer."""
    if "f" in _CACHE:
        return _CACHE["f"]
    try:
        F = json.load(open(os.path.join(ROOT, "data", "kuendigungsfaelle.json"), encoding="utf-8"))["faelle"]
    except Exception:
        F = []
    if i18n.TR:
        try:
            T = json.load(open(os.path.join(i18n.LANG_DIR, "kuendigungsfaelle.json"), encoding="utf-8"))["faelle"]
        except Exception:
            T = {}
        out = []
        for f in F:
            t = T.get(f["slug"])
            if not t:
                continue
            g = dict(f)
            for k in ("short", "title", "seo_title", "description", "kurz", "lead", "kurzgesagt", "sections", "checkliste", "faq"):
                if t.get(k):
                    g[k] = t[k]
            if t.get("varianten"):
                g["varianten"] = [dict(v, s=s) for v, s in zip(f["varianten"], t["varianten"])]
            if t.get("beispiele"):
                g["beispiele"] = [dict(b, t=s) for b, s in zip(f["beispiele"], t["beispiele"])]
            out.append(g)
        F = out
    _CACHE["f"] = F
    return F


def zahlen():
    """Kennzahlen pro Fristlos-Gruppe und pro Umstand, aus denselben Daten wie der Kündigungscheck."""
    if "z" in _CACHE:
        return _CACHE["z"]
    Z = {"fk": {}, "fak": {}, "all336": None, "all337": None, "aus": {}}
    try:
        R, B, K = statistik.auswerten()
        d = statistik.rechner_daten(R, K)
        gw = {x["ref"]: statistik.gw(x["date"]) for x in R["entsch"]}
        T = json.load(open(os.path.join(ROOT, "data", "urteilsstatistik", "fristlos_tags.json"), encoding="utf-8"))["urteile"]
    except Exception:
        _CACHE["z"] = Z
        return Z
    G = [u for u in T if u["gruppe"] not in ("x", "unk") and not u.get("dup")]
    grp = {u["ref"]: u for u in G}
    FQ = statistik.fristlos_quoten()

    def spanne(rows):
        rows = [(x["m"], gw.get(x["r"], 1)) for x in rows if x["m"] and x["m"] > 0]
        if len(rows) < 5:
            return None
        v = sorted(m for m, _ in rows)
        return {"n": len(rows), "med": statistik.median(rows), "lo": v[int(len(v) * 0.25)], "hi": v[min(len(v) - 1, int(len(v) * 0.75))]}
    for g in ("dieb", "konk", "sex", "gew", "abw", "krank", "leist", "verdacht"):
        a = [u for u in G if (u["beweis"] == "v" if g == "verdacht" else u["gruppe"] == g)]
        rows = [x for x in d if x["a"] == "337c" and x["r"] in grp and (grp[x["r"]]["beweis"] == "v" if g == "verdacht" else grp[x["r"]]["gruppe"] == g)]
        qg = FQ.get("gruppen", {}).get(g) or {}
        Z["fk"][g] = {"n": len(a), "p": qg["p"] if qg.get("p") is not None else 0, "e": spanne(rows)}  # Quote nach Aktualität gewichtet wie in der Urteils-Statistik
    Z["p_alle"] = (FQ.get("alle") or {}).get("p") or 0
    for f in ("rache", "krankheit", "schwanger"):
        Z["fak"][f] = spanne([x for x in d if x["a"] == "336a" and f in (x.get("f") or [])])
    Z["all336"] = spanne([x for x in d if x["a"] == "336a"])
    Z["all337"] = spanne([x for x in d if x["a"] == "337c"])
    Z["aus"] = statistik.ausgang_stats()
    _CACHE["z"] = Z
    return Z


def _m(x):
    s = f"{x:.1f}".rstrip("0").rstrip(".")
    return s.replace(".", L["dez"])


def _mlw(x):
    return L["ml1"] if x == 1 else L["mln"]


def stat_box(B, f, up):
    e = B.e
    Z = zahlen()
    box = lambda inner: f'<div class="kf-stat"><p class="kf-stat-h">{L["st_h"]}</p>{inner}<p class="kf-stat-l"><a href="{up}urteile/statistik.html">{L["st_l"]}</a></p></div>'
    if f["typ"] == "fristlos":
        z = Z["fk"].get(f["gruppe"])
        if not z or not z["n"]:
            return ""
        lab = FK_LABEL.get(f["gruppe"], "")
        satz = (L["st_fk"].format(n=z["n"], lab=e(lab), p=z["p"]) if f["gruppe"] != "verdacht" else L["st_vd"].format(n=z["n"], p=z["p"]))
        bar = (f'<span class="kf-bar" aria-hidden="true"><span style="width:{z["p"]}%"></span></span><span class="kf-bar-k"><span><i class="k0"></i>{L["k0"]} {z["p"]} %</span>'
               f'<span><i class="k1"></i>{L["k1"]} {100 - z["p"]} %</span></span>')
        ee = z["e"] or Z["all337"]
        ent = (L["st_e"].format(lo=_m(ee["lo"]), hi=_m(ee["hi"]), ml=_mlw(ee["hi"]))
               + (L["st_e1"].format(med=_m(ee["med"]), n=ee["n"]) if z["e"] else L["st_e2"].format(med=_m(ee["med"])))) if ee else ""
        hin = L["st_hin"].format(p=Z.get("p_alle", 0)) + (L["st_klein"] if z["n"] < 15 else "")
        return box(f"<p>{satz}</p>{bar}<p>{ent}{hin}</p>")
    z = Z["fak"].get(f.get("faktor")) if f.get("faktor") in FAKTOR_LABEL else None
    a6 = (Z["aus"] or {}).get("336a", {})
    if z:
        satz = L["st_fak"].format(n=z["n"], lab=FAKTOR_LABEL[f["faktor"]], lo=_m(z["lo"]), hi=_m(z["hi"]), ml=_mlw(z["hi"]), med=_m(z["med"]))
    elif Z["all336"]:
        z = Z["all336"]
        satz = L["st_all"].format(lo=_m(z["lo"]), hi=_m(z["hi"]), ml=_mlw(z["hi"]), med=_m(z["med"]), n=z["n"])
    else:
        return ""
    nichts = L["st_nichts"].format(p=a6["nichts"]) if a6.get("nichts") else ""
    return box(f"<p>{satz}{nichts}{L['st_richt']}</p>")


def _bger(az):
    return ("https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&type=simple_query&query_words="
            + az.replace(" ", "+") + "&top_subcollection_aza=all&from_date=&to_date=&x=0&y=0")


def _az(az):
    """Aktenzeichen zur Anzeige: Bundesgerichtsurteile mit «BGer» (fr/it «TF», en «FSC»), BGE in fr/it als ATF/DTF."""
    if az.startswith("BGer "):
        az = az[5:]
    if az.startswith("BGE "):
        return {"fr": "ATF ", "it": "DTF "}.get(i18n.LANG, "BGE ") + az[4:]
    if az.startswith(("OGer", "KGer", "AGer", "AppGer")):
        return az
    return L["bger"] + " " + az


def chip(a):
    k, t = AMP[a]
    return f'<span class="kf-a {k}">{t}</span>'


def seite(B, f, alle, up="../"):
    e = B.e
    url = f"{B.SITE_URL}{DIR}/{f['slug']}.html"
    check = f"{up}rechner/entschaedigung.html#{f['check']}&s=1"
    kurz = "".join(f"<li>{e(x)}</li>" for x in f["kurzgesagt"])
    secs = "".join(f"<h2>{e(s['h'])}</h2>" + "".join(f"<p>{e(p)}</p>" for p in s["p"]) for s in f["sections"])
    rows = "".join(f'<tr><th scope="row">{e(v["s"])}</th><td>{chip(v["a"])}</td><td><a href="{up}rechner/entschaedigung.html#{e(v["h"])}" aria-label="{e(L["aria"] + v["s"])}">{L["ansehen"]}</a></td></tr>'
                   for v in f["varianten"] if v.get("a") in AMP)
    amp = (f'<h2>{L["amp_h"]}</h2><p class="kf-note">{e(L["amp_n"].format(p=L["person"]))}</p>'
           f'<div class="cmp-wrap"><table class="cmp kf-amp"><thead><tr><th scope="col">{L["th_sit"]}</th><th scope="col">{L["th_risk"]}</th><th scope="col"><span class="sr-only">{L["th_bsp"]}</span></th></tr></thead><tbody>{rows}</tbody></table></div>') if rows else ""
    bsp = ""
    for b in f["beispiele"]:
        href = (up + b["u"]) if b.get("u") else _bger(b.get("ref") or b["az"])
        ext = "" if b.get("u") else ' target="_blank" rel="noopener"'
        aus = ""
        if b.get("h") is True:
            aus = f'<span class="kf-o h1">{L["k0"]}</span>'
        elif b.get("h") is False:
            aus = f'<span class="kf-o h0">{L["k1"]}</span>'
        bsp += f'<li><div class="kf-b1"><a href="{href}"{ext}><b>{e(_az(b["az"]))}</b></a>{aus}</div><p>{e(b["t"])}</p></li>'
    bsp = f'<h2>{L["rspr"]}</h2><ul class="kf-bsp">{bsp}</ul>' if bsp else ""
    cl = "".join(f'<li><label><input type="checkbox"><span><b>{e(c["t"])}</b>{(" – " + e(c["d"])) if c.get("d") else ""}</span></label></li>' for c in f["checkliste"])
    faq = "".join(f'<details class="faq-item"><summary>{e(q["q"])}</summary><p>{e(q["a"])}</p></details>' for q in f["faq"])
    refs = "".join(f'<span class="ref">{e(r)}</span>' for r in f["refs"])
    by = {x["slug"]: x for x in alle}
    verw = "".join(f'<a class="kf-card" href="{x["slug"]}.html"><span class="kf-k">{e(TYP[x["typ"]])}</span><b>{e(x["short"])}</b><span>{e(x["kurz"])}</span></a>'
                   for x in (by.get(s) for s in f.get("verwandt", [])) if x)
    th = next((t for t in B.THEMEN if t["slug"] == f.get("thema")), None)
    th_link = L["th_link"].format(a=f'<a href="{up}thema/{th["slug"]}.html">{e(th.get("short") or th["title"].split(":")[0])}</a>') if th else ""
    def cta(h):
        return (f'<div class="kf-cta"><div><b>{h}</b><p>{L["cta_t"]}</p></div>'
                f'<a class="btn red" href="{check}">{L["cta_b"]}</a></div>')
    body = f"""<section class="cat-hero" style="{B.cat_style('arbeitsrecht')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B.ICONS['arbeitsrecht']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="index.html">{L['hub']}</a></div><span class="hand">{e(TYP[f['typ']])}</span><h1>{e(f['title'])}</h1><p class="lead">{e(f['lead'])}</p></div>
</div></section>
<div class="narrow theme-body kf" style="{B.cat_style('arbeitsrecht')}">
  <div class="kf-kurz"><p class="kf-kurz-h">{L['kurz']}</p><ul>{kurz}</ul></div>
  {cta(L['cta1'])}
  <div class="body">{secs}</div>
  {amp}
  {stat_box(B, f, up)}
  {bsp}
  <h2>{L['check']}</h2><ul class="checklist">{cl}</ul>
  <h2>{L['faq']}</h2><div class="faq">{faq}</div>
  <p class="refs-label">{L['refs']}</p><div class="refs">{refs}</div>
  {cta(L['cta2'])}
  {f'<h2>{L["aehnl"]}</h2><div class="kf-cards">{verw}</div>' if verw else ''}
  <p class="theme-note">{L['note']}{th_link} <a href="index.html">{L['alle']}</a>. {L['stand']}: {B.d_short(f.get('stand') or B.DATA['updated'])}.</p>
  {B.nl_inline(up, L["nl_h"], L["nl_t"], narrow=True)}
</div>"""
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": f["title"], "description": f["description"], "url": url, "inLanguage": i18n.HREFLANG.get(i18n.LANG, "de-CH"),
           "dateModified": f.get("stand") or B.DATA["updated"], "publisher": B.PUBLISHER_LD, "about": [i18n.legal_tr(r) for r in f["refs"]]},
          B.breadcrumb([("Home", B.SITE_URL), (L["hub"], B.SITE_URL + DIR + "/"), (f["title"], url)]),
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in f["faq"]]}]
    B.write(f"{DIR}/{f['slug']}.html", B.layout(f["seo_title"], body, 1, desc=f["description"], active="kcheck", ld=ld, cat="arbeitsrecht"))


def hub(B, F, up="../"):
    e = B.e

    def cards(typ):
        return "".join(f'<a class="kf-card" href="{f["slug"]}.html"><b>{e(f["short"])}</b><span>{e(f["kurz"])}</span></a>' for f in F if f["typ"] == typ)
    url = f"{B.SITE_URL}{DIR}/"
    body = f"""<section class="cat-hero" style="{B.cat_style('arbeitsrecht')}"><div class="wrap">
  <span class="cat-big" aria-hidden="true">{B.ICONS['arbeitsrecht']}</span>
  <div><div class="crumbs"><a href="{up}index.html">Home</a> › <a href="{up}rechner/entschaedigung.html">{L['kcheck']}</a></div><span class="hand">{L['hub_hand']}</span><h1>{L['hub_h1']}</h1><p class="lead">{L['hub_lead']}</p></div>
</div></section>
<div class="narrow theme-body kf" style="{B.cat_style('arbeitsrecht')}">
  <div class="kf-cta"><div><b>{L['hub_cta']}</b><p>{L['hub_cta_t']}</p></div><a class="btn red" href="{up}rechner/entschaedigung.html">{L['cta_b']}</a></div>
  <h2>{TYP['fristlos']}</h2><p>{L['hub_fl']}</p>
  <div class="kf-cards">{cards('fristlos')}</div>
  <h2>{TYP['ordentlich']}</h2><p>{L['hub_or']}</p>
  <div class="kf-cards">{cards('ordentlich')}</div>
  <p class="theme-note">{L['hub_gr']}: <a href="{up}thema/kuendigung.html">{L['l_kue']}</a> · <a href="{up}thema/fristlose-kuendigung.html">{L['l_fl']}</a> · <a href="{up}thema/missbraeuchliche-kuendigung.html">{L['l_mi']}</a> · <a href="{up}thema/sperrfristen.html">{L['l_sp']}</a> · <a href="{up}urteile/statistik.html">{L['l_st']}</a>. {L['hub_gew']}</p>
</div>"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": L["hub_h1"], "url": url, "inLanguage": i18n.HREFLANG.get(i18n.LANG, "de-CH"),
           "hasPart": [{"@type": "WebPage", "name": f["title"], "url": f"{url}{f['slug']}.html"} for f in F]},
          B.breadcrumb([("Home", B.SITE_URL), (L["hub"], url)])]
    B.write(f"{DIR}/index.html", B.layout(L["hub_title"], body, 1, desc=L["hub_desc"], active="kcheck", ld=ld, cat="arbeitsrecht"))


def links_block(B, slugs, up, titel=None):
    """Kleiner Block mit Links auf Szenario-Seiten (für Themenseiten und den Kündigungscheck)."""
    e = B.e
    F = {f["slug"]: f for f in daten()}
    xs = [F[s] for s in slugs if s in F]
    if not xs:
        return ""
    li = "".join(f'<a class="topic" href="{up}{DIR}/{f["slug"]}.html">{e(f["short"])}</a>' for f in xs)
    return f'<div class="kf-links"><b>{e(titel or L["lb"])}:</b> {li} <a class="topic" href="{up}{DIR}/index.html">{L["lb_alle"]}</a></div>'


THEMA_FAELLE = {
    "fristlose-kuendigung": ["fristlose-kuendigung-diebstahl", "fristlose-kuendigung-konkurrenz", "fristlose-kuendigung-fernbleiben", "fristlose-kuendigung-taetlichkeit", "fristlose-kuendigung-verdacht", "fristlose-kuendigung-krankheit-vorgetaeuscht", "fristlose-kuendigung-belaestigung"],
    "missbraeuchliche-kuendigung": ["rachekuendigung", "kuendigung-ungenuegende-leistung", "kuendigung-wirtschaftliche-gruende", "kuendigung-nach-krankheit", "kuendigung-schwangerschaft"],
    "kuendigung": ["kuendigung-ungenuegende-leistung", "kuendigung-wirtschaftliche-gruende", "kuendigung-nach-krankheit", "rachekuendigung", "fristlose-kuendigung-diebstahl"],
    "sperrfristen": ["kuendigung-nach-krankheit", "kuendigung-schwangerschaft", "fristlose-kuendigung-krankheit-vorgetaeuscht"],
    "mutterschaft-vaterschaft": ["kuendigung-schwangerschaft"],
    "konkurrenzverbot": ["fristlose-kuendigung-konkurrenz"],
    "arztzeugnis": ["fristlose-kuendigung-krankheit-vorgetaeuscht", "kuendigung-nach-krankheit"],
    "mobbing-sexuelle-belaestigung": ["fristlose-kuendigung-belaestigung", "rachekuendigung"],
    "massenentlassung": ["kuendigung-wirtschaftliche-gruende"],
    "kuendigung-aeltere-mitarbeitende": ["kuendigung-wirtschaftliche-gruende", "kuendigung-ungenuegende-leistung", "kuendigung-nach-krankheit"],
    "lohnfortzahlung-krankheit": ["kuendigung-nach-krankheit", "fristlose-kuendigung-krankheit-vorgetaeuscht"],
    "probezeit": ["kuendigung-schwangerschaft"],
    "kuendigungsgespraech": ["kuendigung-ungenuegende-leistung", "kuendigung-wirtschaftliche-gruende"],
}


def theme_block(B, slug, up):
    return links_block(B, THEMA_FAELLE.get(slug, []), up)


def build(B):
    F = daten()
    if not F:
        return
    for f in F:
        seite(B, f, F)
    hub(B, F)
