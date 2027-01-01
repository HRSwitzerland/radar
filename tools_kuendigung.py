"""Kündigungsfrist- und Sperrfristrechner (rechner/kuendigung.html) in allen vier Sprachen.

Bildet ab: Probezeit mit Verlängerung um ausgefallene Arbeitstage (Art. 335b Abs. 3 OR, BGE 148 III 126),
gesetzliche und vertragliche Kündigungsfrist (Art. 335c OR), Sperrfristen bei Krankheit/Unfall (auch mehrere,
mit Rückfall), Schwangerschaft und Niederkunft sowie Militär-, Zivil- und Schutzdienst (Art. 336c Abs. 1 OR),
Nichtigkeit einer Kündigung zur Unzeit mit frühestem gültigem Zugang und den Stillstand der Kündigungsfrist
mit Rückrechnung vom Endtermin (Art. 336c Abs. 2 und 3 OR, BGE 134 III 354).
Die Texte stehen in TXT (de, fr, it, en); die Seite erhält nur die Texte ihrer Sprache.
"""
import json

import i18n

_L = ["de", "fr", "it", "en"].index(i18n.LANG) if i18n.LANG in ("de", "fr", "it", "en") else 0

TXT = {
 # Formular
 "start": ("Eintrittsdatum", "Date d’entrée", "Data di entrata", "Start date"),
 "notice": ("Kündigung zugegangen am", "Congé reçu le", "Disdetta ricevuta il", "Notice received on"),
 "notice_h": ("Massgebend ist der Zugang beim Empfänger, nicht das Versanddatum.", "La date de réception par le destinataire est déterminante, pas la date d’envoi.", "Determinante è la ricezione da parte del destinatario, non la data d’invio.", "What counts is receipt by the recipient, not the date of dispatch."),
 "probe": ("Probezeit", "Temps d’essai", "Periodo di prova", "Probation period"),
 "p0": ("keine", "aucun", "nessuno", "none"),
 "p1": ("1 Monat (gesetzlich)", "1 mois (légal)", "1 mese (legale)", "1 month (statutory)"),
 "p2": ("2 Monate", "2 mois", "2 mesi", "2 months"),
 "p3": ("3 Monate", "3 mois", "3 mesi", "3 months"),
 "who": ("Wer kündigt?", "Qui résilie ?", "Chi disdice?", "Who gives notice?"),
 "ag": ("Arbeitgeber", "L’employeur", "Il datore di lavoro", "The employer"),
 "an": ("Arbeitnehmer/in", "Le travailleur ou la travailleuse", "Il lavoratore o la lavoratrice", "The employee"),
 "frist": ("Kündigungsfrist", "Délai de congé", "Termine di disdetta", "Notice period"),
 "f0": ("gesetzlich (Art. 335c OR)", "légal (art. 335c CO)", "legale (art. 335c CO)", "statutory (Art. 335c CO)"),
 "fm": ("{0} (vertraglich)", "{0} (contractuel)", "{0} (contrattuale)", "{0} (contractual)"),
 "termin": ("Kündigungstermin", "Terme de congé", "Termine finale", "Termination date"),
 "tme": ("auf Ende eines Monats", "pour la fin d’un mois", "per la fine di un mese", "end of a month"),
 "tany": ("auf jeden Tag (nur wenn vereinbart)", "n’importe quel jour (seulement si convenu)", "per qualsiasi giorno (solo se convenuto)", "any day (only if agreed)"),
 "lg_au": ("Krankheit oder Unfall (optional)", "Maladie ou accident (facultatif)", "Malattia o infortunio (facoltativo)", "Illness or accident (optional)"),
 "h_au": ("Zählt für die Sperrfrist bei einer Kündigung durch den Arbeitgeber und für die Verlängerung der Probezeit. Jede neue Krankheit oder jeder neue Unfall hat eine eigene Sperrfrist, ein Rückfall nicht.",
          "Compte pour la période de protection en cas de congé donné par l’employeur et pour la prolongation du temps d’essai. Chaque nouvelle maladie ou chaque nouvel accident a sa propre période de protection, une rechute non.",
          "Conta per il periodo di protezione in caso di disdetta del datore di lavoro e per il prolungamento del periodo di prova. Ogni nuova malattia o nuovo infortunio ha un proprio periodo di protezione, una ricaduta no.",
          "Counts for the protection period when the employer gives notice and for extending the probation period. Every new illness or accident has its own protection period, a relapse does not."),
 "au_von": ("Arbeitsunfähigkeit {0}: ab", "Incapacité de travail {0} : dès le", "Incapacità lavorativa {0}: dal", "Incapacity for work {0}: from"),
 "bis": ("bis und mit", "jusqu’au (inclus)", "fino al (compreso)", "up to and including"),
 "ursache": ("Ursache", "Cause", "Causa", "Cause"),
 "neu": ("andere Krankheit oder Unfall", "autre maladie ou accident", "altra malattia o infortunio", "different illness or accident"),
 "rf": ("Rückfall von Nr. {0}", "rechute du n° {0}", "ricaduta del n. {0}", "relapse of no. {0}"),
 "plus": ("+ weitere Arbeitsunfähigkeit", "+ autre incapacité de travail", "+ altra incapacità lavorativa", "+ another incapacity for work"),
 "lg_sw": ("Schwangerschaft (optional)", "Grossesse (facultatif)", "Gravidanza (facoltativo)", "Pregnancy (optional)"),
 "sw2": ("Geburt oder errechneter Termin", "Naissance ou terme prévu", "Parto o termine previsto", "Birth or expected due date"),
 "sw1": ("Schwangerschaft seit (falls bekannt)", "Grossesse depuis le (si connu)", "Gravidanza dal (se noto)", "Pregnant since (if known)"),
 "lg_md": ("Militär-, Zivil- oder Schutzdienst (optional)", "Service militaire, civil ou de protection civile (facultatif)", "Servizio militare, civile o di protezione civile (facoltativo)", "Military, civilian or civil protection service (optional)"),
 "md1": ("Dienst ab", "Service dès le", "Servizio dal", "Service from"),
 "calc": ("Berechnen", "Calculer", "Calcola", "Calculate"),
 # Einheiten
 "mo1": ("Monat", "mois", "mese", "month"), "mon": ("Monate", "mois", "mesi", "months"),
 # Fehler
 "e_req": ("Bitte Eintrittsdatum und Zugang der Kündigung eingeben.", "Saisis la date d’entrée et la date de réception du congé.", "Inserisci la data di entrata e la data di ricezione della disdetta.", "Please enter the start date and the date the notice was received."),
 "e_before": ("Die Kündigung ging vor Stellenantritt zu. Ob die Frist ab Zugang oder ab Stellenantritt läuft, wird von den Kantonen unterschiedlich gehandhabt. Dieser Fall wird hier nicht berechnet.",
              "Le congé a été reçu avant l’entrée en fonction. Les cantons divergent sur le point de savoir si le délai court dès la réception ou dès l’entrée en fonction. Ce cas n’est pas calculé ici.",
              "La disdetta è stata ricevuta prima dell’entrata in servizio. I cantoni divergono sulla questione se il termine decorra dalla ricezione o dall’entrata in servizio. Questo caso non viene calcolato qui.",
              "The notice was received before the start of employment. Cantons differ on whether the period runs from receipt or from the start of employment. This case is not calculated here."),
 "e_au": ("Bitte bei der Arbeitsunfähigkeit {0} ein gültiges Beginn- und Enddatum eingeben.", "Saisis une date de début et de fin valables pour l’incapacité de travail {0}.", "Inserisci una data d’inizio e di fine valide per l’incapacità lavorativa {0}.", "Please enter a valid start and end date for incapacity for work {0}."),
 "e_md": ("Bitte beim Dienst ein gültiges Beginn- und Enddatum eingeben.", "Saisis une date de début et de fin valables pour le service.", "Inserisci una data d’inizio e di fine valide per il servizio.", "Please enter a valid start and end date for the service."),
 "e_sw": ("Bitte die Geburt oder den errechneten Termin eingeben.", "Saisis la date de naissance ou le terme prévu.", "Inserisci la data del parto o il termine previsto.", "Please enter the date of birth or the expected due date."),
 "e_sw2": ("Der Beginn der Schwangerschaft muss vor der Geburt liegen.", "Le début de la grossesse doit précéder la naissance.", "L’inizio della gravidanza deve precedere il parto.", "The start of the pregnancy must be before the birth."),
 # Ergebnis
 "r_end": ("Ende des Arbeitsverhältnisses: <b>{0}</b>", "Fin des rapports de travail : <b>{0}</b>", "Fine del rapporto di lavoro: <b>{0}</b>", "End of employment: <b>{0}</b>"),
 "r_nichtig": ("Die Kündigung ist <b>nichtig</b>.", "Le congé est <b>nul</b>.", "La disdetta è <b>nulla</b>.", "The notice is <b>void</b>."),
 "p_in": ("Die Kündigung ging am {0} und damit in der Probezeit zu (Probezeit bis {1}).", "Le congé a été reçu le {0}, donc pendant le temps d’essai (temps d’essai jusqu’au {1}).", "La disdetta è stata ricevuta il {0}, quindi durante il periodo di prova (periodo di prova fino al {1}).", "The notice was received on {0}, i.e. during the probation period (probation until {1})."),
 "p_ext": ("Wegen Krankheit, Unfall oder Dienst fielen in der Probezeit {0} Arbeitstage aus. Die Probezeit verlängert sich um diese Tage: von {1} auf {2} (Art. 335b Abs. 3 OR, BGE 148 III 126).",
           "Pour cause de maladie, d’accident ou de service, {0} jours de travail ont été perdus pendant le temps d’essai. Celui-ci est prolongé d’autant : du {1} au {2} (art. 335b al. 3 CO, ATF 148 III 126).",
           "A causa di malattia, infortunio o servizio sono andati persi {0} giorni lavorativi durante il periodo di prova. Questo si prolunga di altrettanti giorni: dal {1} al {2} (art. 335b cpv. 3 CO, DTF 148 III 126).",
           "Illness, accident or service caused {0} working days to be lost during probation. The probation period is extended by these days: from {1} to {2} (Art. 335b para. 3 CO, BGE 148 III 126)."),
 "p_7": ("In der Probezeit gilt eine Frist von 7 Tagen auf jeden beliebigen Tag (Art. 335b Abs. 1 OR), sofern nichts anderes vereinbart ist.", "Pendant le temps d’essai, le délai est de 7 jours pour n’importe quel jour (art. 335b al. 1 CO), sauf accord contraire.", "Durante il periodo di prova vale un termine di 7 giorni per qualsiasi giorno (art. 335b cpv. 1 CO), salvo accordo contrario.", "During probation a notice period of 7 days to any day applies (Art. 335b para. 1 CO), unless otherwise agreed."),
 "p_nosperr": ("Sperrfristen nach Art. 336c OR gelten in der Probezeit nicht.", "Les périodes de protection selon l’art. 336c CO ne s’appliquent pas pendant le temps d’essai.", "I periodi di protezione secondo l’art. 336c CO non si applicano durante il periodo di prova.", "Protection periods under Art. 336c CO do not apply during probation."),
 "p_after": ("Die Probezeit endete am {0}{1}.", "Le temps d’essai a pris fin le {0}{1}.", "Il periodo di prova è terminato il {0}{1}.", "The probation period ended on {0}{1}."),
 "p_after_x": (", verlängert um {0} ausgefallene Arbeitstage", ", prolongé de {0} jours de travail perdus", ", prolungato di {0} giorni lavorativi persi", ", extended by {0} lost working days"),
 "o_dj": ("Zugang der Kündigung im {0}. Dienstjahr (massgebend ist der Zugang).", "Réception du congé pendant la {0}e année de service (la réception est déterminante).", "Ricezione della disdetta nel {0}° anno di servizio (determinante è la ricezione).", "Notice received in year {0} of service (receipt is decisive)."),
 "o_fv": ("Vertragliche Frist: {0}.", "Délai contractuel : {0}.", "Termine contrattuale: {0}.", "Contractual notice period: {0}."),
 "o_fg": ("Gesetzliche Frist im {0}. Dienstjahr: {1} auf Ende eines Monats (Art. 335c Abs. 1 OR).", "Délai légal pendant la {0}e année de service : {1} pour la fin d’un mois (art. 335c al. 1 CO).", "Termine legale nel {0}° anno di servizio: {1} per la fine di un mese (art. 335c cpv. 1 CO).", "Statutory notice period in year {0} of service: {1} to the end of a month (Art. 335c para. 1 CO)."),
 "o_end": ("Ordentliches Ende: {0} (Kündigungsfrist vom {1} bis {2}).", "Fin ordinaire : {0} (délai de congé du {1} au {2}).", "Fine ordinaria: {0} (termine di disdetta dal {1} al {2}).", "Regular end: {0} (notice period from {1} to {2})."),
 "o_an": ("Die Sperrfristen nach Art. 336c OR schützen nur vor Kündigungen durch den Arbeitgeber. Bei einer Kündigung durch die Arbeitnehmerin oder den Arbeitnehmer verlängern Krankheit, Schwangerschaft oder Dienst die Frist nicht.",
          "Les périodes de protection selon l’art. 336c CO ne protègent que contre le congé donné par l’employeur. Si le travailleur ou la travailleuse résilie, la maladie, la grossesse ou le service ne prolongent pas le délai.",
          "I periodi di protezione secondo l’art. 336c CO proteggono solo dalla disdetta del datore di lavoro. Se disdice il lavoratore o la lavoratrice, malattia, gravidanza o servizio non prolungano il termine.",
          "The protection periods under Art. 336c CO only protect against notice given by the employer. If the employee gives notice, illness, pregnancy or service do not extend the period."),
 "k_au": ("Arbeitsunfähigkeit {0}", "Incapacité de travail {0}", "Incapacità lavorativa {0}", "Incapacity for work {0}"),
 "k_new": ("{0} Tage im {1}. Dienstjahr (Art. 336c Abs. 1 lit. b OR)", "{0} jours pendant la {1}e année de service (art. 336c al. 1 let. b CO)", "{0} giorni nel {1}° anno di servizio (art. 336c cpv. 1 lett. b CO)", "{0} days in year {1} of service (Art. 336c para. 1 let. b CO)"),
 "k_rf": ("Rückfall von Nr. {0}: Rest der Sperrfrist von {1} Tagen", "Rechute du n° {0} : solde de la période de protection de {1} jours", "Ricaduta del n. {0}: resto del periodo di protezione di {1} giorni", "Relapse of no. {0}: remainder of the {1}-day protection period"),
 "k_used": ("Sperrfrist dieser Krankheit schon ausgeschöpft", "période de protection de cette maladie déjà épuisée", "periodo di protezione di questa malattia già esaurito", "protection period for this illness already used up"),
 "k_inprobe": ("beginnt in der Probezeit: keine Sperrfrist", "commence pendant le temps d’essai : pas de période de protection", "inizia durante il periodo di prova: nessun periodo di protezione", "starts during probation: no protection period"),
 "k_sw": ("Schwangerschaft und 16 Wochen nach der Geburt", "Grossesse et 16 semaines après l’accouchement", "Gravidanza e 16 settimane dopo il parto", "Pregnancy and 16 weeks after birth"),
 "k_sw_d": ("Art. 336c Abs. 1 lit. c OR", "art. 336c al. 1 let. c CO", "art. 336c cpv. 1 lett. c CO", "Art. 336c para. 1 let. c CO"),
 "k_sw_est": ("Beginn geschätzt: Termin minus 266 Tage (Art. 336c Abs. 1 lit. c OR)", "début estimé : terme moins 266 jours (art. 336c al. 1 let. c CO)", "inizio stimato: termine meno 266 giorni (art. 336c cpv. 1 lett. c CO)", "start estimated: due date minus 266 days (Art. 336c para. 1 let. c CO)"),
 "k_md": ("Militär-, Zivil- oder Schutzdienst", "Service militaire, civil ou de protection civile", "Servizio militare, civile o di protezione civile", "Military, civilian or civil protection service"),
 "k_md4": ("mehr als 11 Tage: auch 4 Wochen vorher und nachher (Art. 336c Abs. 1 lit. a OR)", "plus de 11 jours : aussi 4 semaines avant et après (art. 336c al. 1 let. a CO)", "più di 11 giorni: anche 4 settimane prima e dopo (art. 336c cpv. 1 lett. a CO)", "more than 11 days: also 4 weeks before and after (Art. 336c para. 1 let. a CO)"),
 "k_md0": ("nur während des Dienstes (Art. 336c Abs. 1 lit. a OR)", "seulement pendant le service (art. 336c al. 1 let. a CO)", "solo durante il servizio (art. 336c cpv. 1 lett. a CO)", "only during the service (Art. 336c para. 1 let. a CO)"),
 "k_h": ("Sperrfristen", "Périodes de protection", "Periodi di protezione", "Protection periods"),
 "k_c1": ("Grund", "Motif", "Motivo", "Reason"), "k_c2": ("Zeitraum", "Période", "Periodo", "Period"), "k_c3": ("Hinweis", "Remarque", "Nota", "Note"),
 "n_hit": ("Die Kündigung ging während einer Sperrfrist zu ({0}: {1} bis {2}). Eine Kündigung zur Unzeit ist nichtig (Art. 336c Abs. 2 OR).", "Le congé a été reçu pendant une période de protection ({0} : du {1} au {2}). Un congé donné en temps inopportun est nul (art. 336c al. 2 CO).", "La disdetta è stata ricevuta durante un periodo di protezione ({0}: dal {1} al {2}). Una disdetta in tempo inopportuno è nulla (art. 336c cpv. 2 CO).", "The notice was received during a protection period ({0}: {1} to {2}). Notice given at an improper time is void (Art. 336c para. 2 CO)."),
 "n_new": ("Die Kündigung muss neu ausgesprochen werden. Frühester Zugang für eine gültige Kündigung nach deinen Angaben: <b>{0}</b>.", "Le congé doit être donné à nouveau. Selon tes indications, la réception la plus précoce pour un congé valable est le <b>{0}</b>.", "La disdetta deve essere data di nuovo. Secondo le tue indicazioni, la ricezione più precoce per una disdetta valida è il <b>{0}</b>.", "Notice must be given again. Based on your entries, the earliest receipt for valid notice is <b>{0}</b>."),
 "s_sus": ("Während der Kündigungsfrist lief an {0} Tagen eine Sperrfrist. Die Kündigungsfrist stand so lange still und endet neu am {1} (Art. 336c Abs. 2 OR, Rückrechnung vom Endtermin nach BGE 134 III 354).",
           "Une période de protection a couru pendant {0} jours du délai de congé. Celui-ci a été suspendu d’autant et se termine désormais le {1} (art. 336c al. 2 CO, calcul à rebours depuis le terme selon l’ATF 134 III 354).",
           "Un periodo di protezione è decorso per {0} giorni durante il termine di disdetta. Questo è stato sospeso altrettanto e termina ora il {1} (art. 336c cpv. 2 CO, calcolo a ritroso dal termine secondo la DTF 134 III 354).",
           "A protection period ran on {0} days of the notice period. The notice period was suspended accordingly and now ends on {1} (Art. 336c para. 2 CO, counted back from the end date under BGE 134 III 354)."),
 "s_me": ("Weil das neue Ende nicht auf ein Monatsende fällt, verlängert sich das Arbeitsverhältnis bis zum nächsten Monatsende (Art. 336c Abs. 3 OR).", "Comme la nouvelle fin ne tombe pas à la fin d’un mois, les rapports de travail sont prolongés jusqu’à la fin du mois suivant (art. 336c al. 3 CO).", "Poiché la nuova fine non cade alla fine di un mese, il rapporto di lavoro si prolunga fino alla fine del mese successivo (art. 336c cpv. 3 CO).", "As the new end does not fall on the end of a month, employment continues until the next end of month (Art. 336c para. 3 CO)."),
 "s_none": ("Die Sperrfristen fallen nicht in die Kündigungsfrist und verlängern sie deshalb nicht.", "Les périodes de protection ne tombent pas dans le délai de congé et ne le prolongent donc pas.", "I periodi di protezione non cadono nel termine di disdetta e quindi non lo prolungano.", "The protection periods do not fall within the notice period and therefore do not extend it."),
 "h1": ("Die Verlängerung der Probezeit rechnet mit Arbeitstagen von Montag bis Freitag. Arbeitet die Person an anderen Tagen, kann das Ergebnis abweichen.", "La prolongation du temps d’essai est calculée en jours de travail du lundi au vendredi. Si la personne travaille d’autres jours, le résultat peut différer.", "Il prolungamento del periodo di prova è calcolato in giorni lavorativi dal lunedì al venerdì. Se la persona lavora in altri giorni, il risultato può differire.", "The extension of the probation period is calculated in working days from Monday to Friday. If the person works on other days, the result may differ."),
 "h2": ("Massgebend für die Schwangerschaft ist die Befruchtung, auch wenn noch niemand davon weiss (BGE 143 III 21). Nach der Geburt schützt die Sperrfrist 16 Wochen; ist der Mutterschaftsurlaub verlängert, weil das Neugeborene im Spital bleiben muss, gilt der Schutz bis zu dessen Ende.",
        "Pour la grossesse, la fécondation est déterminante, même si personne n’est encore au courant (ATF 143 III 21). Après la naissance, la protection dure 16 semaines ; si le congé de maternité est prolongé parce que le nouveau-né doit rester à l’hôpital, elle dure jusqu’à sa fin.",
        "Per la gravidanza è determinante la fecondazione, anche se nessuno ne è ancora a conoscenza (DTF 143 III 21). Dopo il parto la protezione dura 16 settimane; se il congedo di maternità è prolungato perché il neonato deve restare in ospedale, vale fino alla sua fine.",
        "For pregnancy, conception is decisive, even if nobody knows yet (BGE 143 III 21). After birth, protection lasts 16 weeks; if maternity leave is extended because the newborn must stay in hospital, protection lasts until it ends."),
 "h3": ("Kündigt der Arbeitgeber und hat der Arbeitnehmer seinen Vaterschaftsurlaub noch nicht vollständig bezogen, verlängert sich die Kündigungsfrist um die noch nicht bezogenen Tage (Art. 335c Abs. 3 OR).", "Si l’employeur résilie et que le travailleur n’a pas encore pris l’intégralité de son congé de paternité, le délai de congé est prolongé du nombre de jours non pris (art. 335c al. 3 CO).", "Se il datore di lavoro disdice e il lavoratore non ha ancora preso interamente il congedo di paternità, il termine di disdetta si prolunga dei giorni non ancora presi (art. 335c cpv. 3 CO).", "If the employer gives notice and the employee has not yet taken his full paternity leave, the notice period is extended by the days not yet taken (Art. 335c para. 3 CO)."),
}


def t(k, *a):
    s = TXT[k][_L]
    for i, x in enumerate(a):
        s = s.replace("{" + str(i) + "}", str(x))
    return s


def _row(i):
    extra = ""
    if i > 1:
        opts = f'<option value="0">{t("neu")}</option>' + "".join(f'<option value="{j}">{t("rf", j)}</option>' for j in range(1, i))
        extra = f'<div class="field"><label for="au{i}r">{t("ursache")}</label><select id="au{i}r">{opts}</select></div>'
    return (f'<div class="calc-grid kf-au"{" hidden" if i > 1 else ""} id="au{i}"><div class="field"><label for="au{i}a">{t("au_von", i)}</label><input type="date" id="au{i}a"></div>'
            f'<div class="field"><label for="au{i}b">{t("bis")}</label><input type="date" id="au{i}b"></div>{extra}</div>')


def _mo(n):
    return f"{n} {t('mo1') if n == 1 else t('mon')}"


FORM = f"""
<form class="calc" id="f" novalidate>
  <div class="calc-grid">
    <div class="field"><label for="start">{t("start")}</label><input type="date" id="start" required></div>
    <div class="field"><label for="notice">{t("notice")}</label><input type="date" id="notice" required><small>{t("notice_h")}</small></div>
    <div class="field"><label for="probe">{t("probe")}</label><select id="probe"><option value="0">{t("p0")}</option><option value="1" selected>{t("p1")}</option><option value="2">{t("p2")}</option><option value="3">{t("p3")}</option></select></div>
    <div class="field"><label for="who">{t("who")}</label><select id="who"><option value="ag">{t("ag")}</option><option value="an">{t("an")}</option></select></div>
    <div class="field"><label for="frist">{t("frist")}</label><select id="frist"><option value="0" selected>{t("f0")}</option>{"".join(f'<option value="{n}">{t("fm", _mo(n))}</option>' for n in (1, 2, 3, 4, 6))}</select></div>
    <div class="field"><label for="termin">{t("termin")}</label><select id="termin"><option value="me" selected>{t("tme")}</option><option value="any">{t("tany")}</option></select></div>
  </div>
  <fieldset class="calc-opt"><legend>{t("lg_au")}</legend>
    <p class="hint">{t("h_au")}</p>
    {_row(1)}{_row(2)}{_row(3)}
    <button type="button" class="btn ghost kf-plus" id="au-plus">{t("plus")}</button>
  </fieldset>
  <fieldset class="calc-opt"><legend>{t("lg_sw")}</legend>
    <div class="calc-grid"><div class="field"><label for="sw2">{t("sw2")}</label><input type="date" id="sw2"></div><div class="field"><label for="sw1">{t("sw1")}</label><input type="date" id="sw1"></div></div>
  </fieldset>
  <fieldset class="calc-opt"><legend>{t("lg_md")}</legend>
    <div class="calc-grid"><div class="field"><label for="md1">{t("md1")}</label><input type="date" id="md1"></div><div class="field"><label for="md2">{t("bis")}</label><input type="date" id="md2"></div></div>
  </fieldset>
  <button class="btn red" type="submit">{t("calc")}</button>
</form>
<div class="calc-result" id="res" hidden aria-live="polite"></div>
"""

JS = "var KT=" + json.dumps({k: v[_L] for k, v in TXT.items()}, ensure_ascii=False) + ";" + r"""
function T(k){var s=KT[k]||k;for(var i=1;i<arguments.length;i++)s=s.split('{'+(i-1)+'}').join(arguments[i]);return s;}
function isWd(d){var w=d.getUTCDay();return w>=1&&w<=5;}
function inIv(d,iv){for(var i=0;i<iv.length;i++){if(d>=iv[i].a&&d<=iv[i].b)return iv[i];}return null;}
function mo(n){return n+' '+(n===1?T('mo1'):T('mon'));}
function li(a){return '<ol>'+a.map(function(s){return '<li>'+s+'</li>';}).join('')+'</ol>';}
(function(){var b=$('au-plus');if(!b)return;b.addEventListener('click',function(){var r2=$('au2'),r3=$('au3');if(r2.hidden){r2.hidden=false;$('au2a').focus();}else if(r3.hidden){r3.hidden=false;$('au3a').focus();b.hidden=true;}});})();
$('f').addEventListener('submit',function(ev){ev.preventDefault();
  var start=parseD($('start').value),notice=parseD($('notice').value);
  if(!start||!notice){out('res','<p class="warn">'+T('e_req')+'</p>');return;}
  if(notice<start){out('res','<p class="warn">'+T('e_before')+'</p>');return;}
  var probe=+$('probe').value,who=$('who').value,fv=+$('frist').value,me=$('termin').value==='me'||fv===0;
  var AU=[],err='';
  [1,2,3].forEach(function(i){var a=parseD($('au'+i+'a').value),b=parseD($('au'+i+'b').value);if(!a&&!b)return;if(!a||!b||b<a){err=err||T('e_au',i);return;}var r=$('au'+i+'r');AU.push({n:i,a:a,b:b,r:r?+r.value:0});});
  var md1=parseD($('md1').value),md2=parseD($('md2').value);if((md1||md2)&&(!md1||!md2||md2<md1))err=err||T('e_md');
  var sw1=parseD($('sw1').value),sw2=parseD($('sw2').value);if(sw1&&!sw2)err=err||T('e_sw');else if(sw1&&sw2&&sw1>sw2)err=err||T('e_sw2');
  if(err){out('res','<p class="warn">'+err+'</p>');return;}
  var steps=[],hints=[];
  // Probezeit mit Verlängerung um ausgefallene Arbeitstage (Art. 335b Abs. 3 OR, BGE 148 III 126)
  var probeEnd=null,p0=null,lost=0;
  if(probe){p0=addDays(addMonths(start,probe),-1);probeEnd=p0;
    var abs=AU.map(function(x){return {a:x.a,b:x.b};});if(md1)abs.push({a:md1,b:md2});
    for(var d=start;d<=p0;d=addDays(d,1)){if(isWd(d)&&inIv(d,abs))lost++;}
    if(lost){var k=0,d2=p0,g=0;while(k<lost&&g<800){d2=addDays(d2,1);g++;if(isWd(d2)&&!inIv(d2,abs))k++;}probeEnd=d2;hints.push(T('h1'));}
  }
  if(probe&&notice<=probeEnd){
    var e7=addDays(notice,7);
    steps.push(T('p_in',fmt(notice),fmt(probeEnd)));
    if(lost)steps.push(T('p_ext',lost,fmt(p0),fmt(probeEnd)));
    steps.push(T('p_7'));steps.push(T('p_nosperr'));
    out('res','<p class="big">'+T('r_end',fmt(e7))+'</p>'+li(steps)+hints.map(function(h){return '<p class="hint">'+h+'</p>';}).join(''));return;}
  var dj=dienstjahr(start,notice),months=fv||(dj===1?1:(dj<=9?2:3));
  if(probe&&lost)steps.push(T('p_after',fmt(probeEnd),T('p_after_x',lost)));
  steps.push(T('o_dj',dj));var nHead=steps.length;
  steps.push(fv?T('o_fv',mo(months)):T('o_fg',dj,mo(months)));
  var raw=addMonths(notice,months),end=me?endOfMonth(raw):raw;
  var fStart=me?addDays(addMonths(end,-months),1):addDays(notice,1);if(me&&fStart<=notice)fStart=addDays(notice,1);
  steps.push(T('o_end',fmt(end),fmt(fStart),fmt(end)));
  // Sperrfristen (Art. 336c Abs. 1 OR), nur bei Kündigung durch den Arbeitgeber und nach der Probezeit
  var IV=[],rows=[],pe=probeEnd?addDays(probeEnd,1):null;
  if(who==='ag'){
    var used={};
    AU.forEach(function(x){
      var base=x.r?AU.filter(function(y){return y.n===x.r;})[0]:null,root=base||x;
      if(probeEnd&&x.a<=probeEnd){rows.push([T('k_au',x.n),fmt(x.a)+' – '+fmt(x.b),T('k_inprobe')]);return;}
      var djA=dienstjahr(start,root.a),max=djA===1?30:(djA<=5?90:180),left=max-(used[root.n]||0);
      if(left<=0){rows.push([T('k_au',x.n),fmt(x.a)+' – '+fmt(x.b),T('k_used')]);return;}
      var b=addDays(x.a,left-1);if(x.b<b)b=x.b;used[root.n]=(used[root.n]||0)+diffDays(x.a,b)+1;
      IV.push({a:x.a,b:b,t:T('k_au',x.n)});rows.push([T('k_au',x.n),fmt(x.a)+' – '+fmt(b),base?T('k_rf',base.n,max):T('k_new',max,djA)]);
    });
    if(sw2){var sa=sw1||addDays(sw2,-266),sb=addDays(sw2,112),a2=(pe&&sa<pe)?pe:sa;
      if(sb>=a2){IV.push({a:a2,b:sb,t:T('k_sw')});rows.push([T('k_sw'),fmt(a2)+' – '+fmt(sb),sw1?T('k_sw_d'):T('k_sw_est')]);}
      hints.push(T('h2'));}
    if(md1){var ln=diffDays(md1,md2)+1,a3=ln>11?addDays(md1,-28):md1,b3=ln>11?addDays(md2,28):md2;if(pe&&a3<pe)a3=pe;
      if(b3>=a3){IV.push({a:a3,b:b3,t:T('k_md')});rows.push([T('k_md'),fmt(a3)+' – '+fmt(b3),ln>11?T('k_md4'):T('k_md0')]);}}
    hints.push(T('h3'));
  } else if(AU.length||md1||sw2){steps.push(T('o_an'));}
  var tab=rows.length?'<h3>'+T('k_h')+'</h3><div class="calc-table-wrap"><table class="calc-table kf-sperr"><thead><tr><th scope="col">'+T('k_c1')+'</th><th scope="col">'+T('k_c2')+'</th><th scope="col">'+T('k_c3')+'</th></tr></thead><tbody>'+rows.map(function(r){return '<tr><th scope="row">'+r[0]+'</th><td>'+r[1]+'</td><td>'+r[2]+'</td></tr>';}).join('')+'</tbody></table></div>':'';
  var hin=hints.map(function(h){return '<p class="hint">'+h+'</p>';}).join('');
  var hit=inIv(notice,IV);
  if(hit){var d3=notice,g3=0;while(inIv(d3,IV)&&g3<2000){d3=addDays(d3,1);g3++;}
    out('res','<p class="big danger">'+T('r_nichtig')+'</p>'+li(steps.slice(0,nHead).concat([T('n_hit',hit.t,fmt(hit.a),fmt(hit.b)),T('n_new',fmt(d3))]))+tab+hin);return;}
  var total=diffDays(fStart,end)+1,cnt=0,d4=addDays(fStart,-1),sus=0,g4=0;
  while(cnt<total&&g4<4000){d4=addDays(d4,1);g4++;if(inIv(d4,IV))sus++;else cnt++;}
  if(sus){var fin=me?endOfMonth(d4):d4;steps.push(T('s_sus',sus,fmt(d4)));if(me&&+fin!==+d4)steps.push(T('s_me'));end=fin;}
  else if(IV.length)steps.push(T('s_none'));
  out('res','<p class="big">'+T('r_end',fmt(end))+'</p>'+li(steps)+tab+hin);
});
"""
