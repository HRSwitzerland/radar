/* Kündigungscheck: Vergleichsrechnung und PDF-Kurzbericht (HR Radar).
   Das PDF entsteht vollständig im Browser (pdfmake). Übermittelt wird nur die E-Mail-Adresse
   an das Newsletter-Formular. Falldaten verlassen das Gerät nicht. */
(function () {
  'use strict';
  var UP = window.ES_UP || '../';
  // Pfad zu assets/ aus der eigenen Skriptadresse (die Sprachversionen liegen eine Ebene tiefer)
  var ASSETS = (document.currentScript && document.currentScript.src || '').replace(/schaetzer-bericht\.js.*$/, '') || (UP + 'assets/');
  var LANG = window.ES_LANG || 'de';
  var I18N = (window.ES_I18N || {})[LANG] || {};
  // Übersetzung: deutscher Text als Schlüssel, {0}, {1} … als Platzhalter
  function T(s) { var t = I18N[s] || s; for (var i = 1; i < arguments.length; i++) t = t.split('{' + (i - 1) + '}').join(arguments[i]); return t; }
  var ART = {
    '336a': T('Missbräuchliche Kündigung (Art. 336 und 336a OR)'),
    '337c': T('Ungerechtfertigte fristlose Kündigung (Art. 337c OR)'),
    'glg': T('Diskriminierende Kündigung (Art. 5 GlG)'),
    'gt': T('Persönlichkeitsverletzung oder Mobbing: Genugtuung (Art. 328 und 49 OR)')
  };
  var ARTK = { '336a': T('Missbräuchliche Kündigung'), '337c': T('Ungerechtfertigte fristlose Kündigung'), 'glg': T('Diskriminierende Kündigung') };
  var FK = { rache: T('Rachekündigung'), krankheit: T('Krankheit'), schwanger: T('Schwangerschaft'), gewerkschaft: T('Gewerkschaft oder Personalvertretung'), eigenschaft: T('persönliche Eigenschaft oder Grundrecht'), dienst: T('Militär-, Zivil- oder Schutzdienst'), vereitelung: T('Vereitelung von Ansprüchen'),
    persoenlichkeit: T('Persönlichkeitsverletzung'), verdacht: T('unbewiesener Verdacht'), anhoerung: T('ohne Anhörung oder Verwarnung'), mitverschulden: T('Mitverschulden') };
  var GK = { mobbing: T('Mobbing oder sexuelle Belästigung'), ruf: T('Rufschädigung oder ungerechtfertigter Verdacht'), diskrim: T('Diskriminierung'), andere: T('verletzende Kündigung oder andere Verletzung der Fürsorgepflicht') };
  var MV = { '0': T('keines'), '0-0.2': T('leicht (Abzug 0–20 %)'), '0.2-0.5': T('erheblich (Abzug 20–50 %)'), '0.5-1': T('schwer (Abzug 50–100 %)') };

  function $(id) { return document.getElementById(id); }
  function r2(x) { return Math.round(x * 2) / 2; }
  function fm(x) { return LANG === 'en' ? r2(x).toString() : r2(x).toString().replace('.', ','); }
  function ml(x) { return r2(x) === 1 ? T('Monatslohn') : T('Monatslöhne'); }
  function grp(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '’'); }
  function chf(x) { return 'CHF ' + grp(Math.round(x / 100) * 100); }
  function chf5(x) { return 'CHF ' + grp(Math.round(x / 500) * 500); }
  function chfR(a, b) { return 'CHF ' + grp(Math.round(a / 500) * 500) + '–' + grp(Math.round(b / 500) * 500); }
  function numv(id) { var el = $(id); if (!el) return null; var v = parseFloat((el.value || '').replace(/[’' ]/g, '').replace(',', '.')); return isNaN(v) ? null : v; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function modus() { var r = document.querySelector('input[name=es-modus]:checked'); return r ? r.value : 'nach'; }
  function mvKey(mv) { if (!mv || !mv.b) return '0'; return (mv.a === 0 ? '0' : String(mv.a)) + '-' + String(mv.b); }

  /* ---------- Vergleichsrechnung ---------- */
  function fristDefault(dj) { if (dj === null || dj === undefined) return 2; return dj < 1 ? 1 : (dj < 9 ? 2 : 3); }
  // ordentliche Kündigungsfrist: Eingabe in Schritt 2, sonst nach Dienstjahren (Art. 335c OR)
  function fristS(S) { return (S && S.kfr !== null && S.kfr !== undefined) ? S.kfr : fristDefault(S ? S.dj : null); }
  // Verlustrisiko nach rechtlicher Einstufung des Sachverhalts (nicht nach der Quote in publizierten Urteilen:
  // vor Gericht kommen vor allem Grenzfälle, klare Fälle enden mit Vergleich oder werden nicht eingeklagt)
  var P_STUFE = [0.2, 0.5, 0.75];
  function chanceP(S) {
    var st = stufe(S, modus() === 'vor');
    if (st === null) return { p: 1, nichts: 0, quelle: 'keine' };
    return { p: P_STUFE[st], nichts: 0, stufe: st, quelle: '' };
  }
  // Rechtliche Einstufung: 0 gering, 1 mittel, 2 hoch
  function djVertrauen(S) { return !!(S && S.fk && ['dieb', 'konk', 'sex'].indexOf(S.fk.c) >= 0); }
  function djSchwelle(S) { return S && S.fk && S.fk.c === 'gew' ? 999 : (djVertrauen(S) ? 15 : 5); }
  var W_FAK = { rache: 2, gewerkschaft: 2, schwanger: 2, eigenschaft: 2, dienst: 2, vereitelung: 1, krankheit: 1, verdacht: 1, anhoerung: 1 };
  // ältere Person mit erhöhter Fürsorgepflicht der Arbeitgeberin
  function altFp(S) { return S.al !== null && S.dj !== null && ((S.al >= 55 && S.dj >= 10) || (S.al >= 60 && S.dj >= 5)); }
  function stufe(S, vor) {
    if (!S || S.art === 'gt') return null;
    var facA = S.fac || [], pv = facA.indexOf('persoenlichkeit') >= 0;
    if (S.null0) return pv ? 1 : 0;
    var fac = S.facU || facA.filter(function (k) { return k !== 'persoenlichkeit'; }), st = 0, n = 0;
    // Bei fristloser Kündigung sind Verwarnung und Zeitpunkt über die eigenen Fragen erfasst, «ohne Anhörung oder Verwarnung» zählt dort nicht zusätzlich.
    // Die Sperrfristen bei Krankheit (Art. 336c OR) gelten für die fristlose Kündigung nicht; die übrigen Umstände betreffen nur die ordentliche Kündigung.
    if (S.art === '337c') fac = fac.filter(function (k) { return ['anhoerung', 'krankheit', 'schwanger', 'gewerkschaft', 'eigenschaft', 'dienst', 'vereitelung'].indexOf(k) < 0; });
    // In der Probezeit gibt es keine Sperrfristen, und eine Kündigung wegen Krankheit ist grundsätzlich zulässig
    if (S.pz) fac = fac.filter(function (k) { return k !== 'krankheit'; });
    if (S.art === '337c' && S.fk) {
      // Fristlos: zu spät, ohne Verwarnung oder nur Verdacht = hoch; schwere Verfehlung oder Wiederholung trotz Verwarnung,
      // rasch umgesetzt = gering, bei einer einzelnen Verfehlung ab 5 Dienstjahren mittel, ab 15 hoch (vgl. BGer 4A_444/2026).
      // Bei Diebstahl, Treuebruch und sexueller Belästigung wiegt die Dienstzeit wenig: erst ab 15 Dienstjahren mittel.
      // Bei einem tätlichen Angriff oder einer ernsthaften Drohung zählt die Dienstzeit nicht (ein Wutausbruch wie der Handywurf ist «eher leicht»).
      if (S.fk.z === 'nein' || S.fk.g === 'ohne' || S.fk.g === 'verdacht') st = 2;
      else if (S.fk.g === 'schwer' && S.dj !== null) st = S.dj >= djSchwelle(S) ? (djVertrauen(S) || S.dj < 15 ? 1 : 2) : 0;
      // Grenzfall (einmalig, eher leicht, ohne Verwarnung): mittel, nach zehn Dienstjahren hoch
      // Grenzfall trotz Verwarnung (Leistung, Krankschreibung): nur ausnahmsweise ein wichtiger Grund (vgl. BGer 4C.249/2003)
      else if (S.fk.g === 'mittel' || S.fk.g === 'lverw') st = S.dj !== null && S.dj >= 10 ? 2 : 1;
      if (st > 0) n = 1;
    } else if (S.art === '337c') { st = 2; n = 1; }
    else if (S.art === 'glg') { st = 2; n = 1; } // Art. 6 GlG: Glaubhaftmachen genügt
    else if (S.keine && !S.pz) { if ((S.grund === 'wirt' && S.nb === 'ja') || (S.grund === 'pers' && S.dk === 'nein')) { st = 1; n = 1; } }
    fac.forEach(function (k) { if (W_FAK[k] !== undefined) { st = Math.max(st, W_FAK[k]); n++; } });
    // Erhöhte Fürsorgepflicht bei älteren Mitarbeitenden (BGE 132 III 115, BGer 4A_384/2014, 4A_117/2023): ab 55 Jahren und 10 Dienstjahren,
    // kurz vor der Pensionierung (ab 60) schon ab 5 Dienstjahren. Ohne Anhörung oder ohne dokumentierte Eskalation bei persönlichen Gründen: hoch.
    var alt = altFp(S);
    var ohneVerfahren = fac.indexOf('anhoerung') >= 0 || (S.keine && S.grund === 'pers' && S.dk === 'nein');
    if (alt && S.art !== '337c' && !S.pz && ohneVerfahren) st = 2;
    else if (alt && S.al >= 55 && S.dj >= 10 && S.art !== '337c') st = Math.max(st, 1);
    if (n >= 2) st = Math.min(2, st + 1); // mehrere Vorwürfe zugleich
    // Mitverschulden senkt die Höhe der Entschädigung, nicht die Wahrscheinlichkeit, dass die Kündigung nicht hält
    if (pv) st = Math.max(st, 1);
    if (vor && fac.indexOf('schwanger') >= 0) st = 2;
    return st;
  }
  // Prozesskosten nach Streitwert (6 Monatslöhne Entschädigung plus allenfalls Lohn für die Kündigungsfrist):
  // Anwalts- und Gerichtskosten sind standardmässig nicht eingerechnet (stark abhängig von Kanton, Aufwand und Instanz;
  // Schlichtung ohne Parteientschädigung, bis CHF 30’000 Streitwert keine Gerichtskosten, Art. 113 f. ZPO). Eigene Annahmen lassen sich ergänzen.
  var KOSTEN_HINWEIS = 'Ohne Anwalts- und Gerichtskosten gerechnet. Im Schlichtungsverfahren gibt es keine Parteientschädigung (Art. 113 ZPO), und bis CHF 30’000 Streitwert fallen keine Gerichtskosten an (Art. 113 und 114 ZPO). Eigene Anwaltskosten und eine allfällige Parteientschädigung vor Gericht hängen von Kanton, Aufwand und Instanz ab; du kannst sie unter «Annahmen» ergänzen.';
  function vgCalc(S, inp) {
    if (!S || S.art === 'gt' || !S.lohn || S.null0) return null;
    var mlohn = S.lohn * (S.fak13 || 1);
    var frist = S.art === '337c' ? (inp.frist === null || inp.frist === undefined ? fristS(S) : inp.frist) : 0;
    var rest = frist * mlohn;
    var sw = 6 * mlohn + rest;
    var gk = inp.gk === null ? 0 : inp.gk;
    var anwalt = inp.anwalt === null ? 0 : inp.anwalt;
    var partei = inp.partei === null ? 0 : inp.partei;
    var ch = chanceP(S);
    var komp = { lo: S.lo * mlohn, med: S.med * mlohn, hi: S.hi * mlohn };
    var verl = {}, erw = {};
    ['lo', 'med', 'hi'].forEach(function (k) { verl[k] = komp[k] + rest + gk + partei + anwalt; erw[k] = ch.p * (komp[k] + rest + gk + partei) + anwalt; });
    var oben = erw.med;
    var unten = ch.p * (komp.lo + rest);
    var res = { mlohn: mlohn, frist: frist, rest: rest, sw: sw, gk: gk, anwalt: anwalt, partei: partei, p: ch.p, nichts: ch.nichts, quelle: ch.quelle,
      komp: komp, verl: verl, erw: erw, oben: oben, unten: Math.min(unten, oben), angebot: inp.angebot, kosten: gk + partei + anwalt };
    if (inp.angebot !== null && inp.angebot > 0) {
      res.urteil = inp.angebot <= oben
        ? T('Der Betrag von {0} liegt unter den erwarteten Kosten eines Prozesses von rund {1}. Ein Vergleich in dieser Höhe ist für die Arbeitgeberin im Mittel wirtschaftlich günstiger als ein Prozess.', chf(inp.angebot), chf5(oben))
        : T('Der Betrag von {0} liegt über den erwarteten Kosten eines Prozesses von rund {1}. Rein rechnerisch wäre ein Prozess im Mittel günstiger, sofern die Annahmen zutreffen. Zu bedenken sind aber Zeitaufwand, Unsicherheit und Reputation.', chf(inp.angebot), chf5(oben));
    }
    return res;
  }
  function vgInputs() {
    // nur selbst geänderte Annahmen zählen; sonst gelten die nach Streitwert abgestuften Standardwerte
    function nd(id) { var el = $(id); return el && el.dataset.dirty ? numv(id) : null; }
    return { frist: nd('vg-frist'), anwalt: nd('vg-anwalt'), partei: nd('vg-partei'), gk: nd('vg-gk'), angebot: numv('vg-angebot') };
  }

  // Box in den Reiter «Risikoanalyse/Vergleich» setzen (sonst wie früher unter das Ergebnis)
  function setzeBox(box) {
    var p = $('es-p-vg'), out = $('es-out');
    if (p) { p.innerHTML = ''; p.appendChild(box); return; }
    var res = out && out.querySelector('.es-result'), akt = res && res.querySelector('.es-akt');
    if (akt) { res.insertBefore(box, akt); return; }
    if (res && res.nextSibling) out.insertBefore(box, res.nextSibling); else if (out) out.appendChild(box);
  }
  // eigene Annahmen und abgehakte Punkte überstehen die Live-Aktualisierung
  var KEEP = {}, HAKEN = {}, OFFEN = false;
  function merken() {
    var dd = document.querySelector('#es-vg .es-vg-ann'); if (dd) OFFEN = dd.open;
    ['vg-frist', 'vg-anwalt', 'vg-partei', 'vg-gk', 'vg-angebot'].forEach(function (id) { var el = $(id); if (el && el.dataset.dirty) KEEP[id] = el.value; });
    [].forEach.call(document.querySelectorAll('.es-check input'), function (i) { HAKEN[i.parentNode.textContent.trim()] = i.checked; });
  }
  function zurueck(box) {
    var dd = box.querySelector('.es-vg-ann'); if (dd && OFFEN) dd.open = true;
    Object.keys(KEEP).forEach(function (id) { var el = $(id); if (el) { el.value = KEEP[id]; el.dataset.dirty = '1'; } });
    [].forEach.call(box.querySelectorAll('input[id^=vg-]'), function (i) { i.addEventListener('input', function () { i.dataset.dirty = '1'; }); });
  }
  function haken(box) {
    [].forEach.call(box.querySelectorAll('.es-check input'), function (i) {
      var k = i.parentNode.textContent.trim(); if (HAKEN[k]) i.checked = true;
      i.addEventListener('change', function () { HAKEN[k] = i.checked; });
    });
  }
  function vgRender(S) {
    merken();
    var box = $('es-vg');
    if (box) box.remove();
    var out = $('es-out');
    if (!out || !S) return;
    box = document.createElement('section');
    box.id = 'es-vg';
    box.className = 'es-vg';
    if (S.art === 'gt') {
      box.innerHTML = '<h3>' + T('Lohnt sich ein Vergleich?') + '</h3><p class="es-vg-note">' + T('Für die Genugtuung gibt es keine Auswertung zur Erfolgschance vor Gericht. Die Vergleichsrechnung steht deshalb nur für Kündigungen zur Verfügung. Der PDF-Bericht enthält die Spanne und die ähnlichsten Urteile.') + '</p>';
    } else if (S.null0) {
      box.innerHTML = '<h3>' + T('Lohnt sich ein Vergleich?') + '</h3><p class="es-vg-note">' + ((S.fac || []).indexOf('persoenlichkeit') >= 0 ? T('Nach deinen Angaben ist die Kündigung nicht missbräuchlich; offen bleibt eine allfällige Genugtuung. Die Vergleichsrechnung für eine Entschädigung entfällt.') : T('Nach deinen Angaben ist die Kündigung nicht missbräuchlich. Ein Vergleich drängt sich nicht auf; die Vergleichsrechnung entfällt.')) + '</p>';
    } else if (!S.lohn) {
      box.innerHTML = '<h3>' + T('Lohnt sich ein Vergleich?') + '</h3><p class="es-vg-note">' + T('Gib in Schritt 1 den <b>Monatslohn</b> ein. Dann rechnet der Kündigungscheck aus, bis zu welchem Betrag ein Vergleich wirtschaftlich günstiger ist als ein Prozess.') + '</p>';
    } else {
      box.innerHTML = '<h3>' + T('Lohnt sich ein Vergleich?') + '</h3>' +
        '<p class="es-vg-note">' + T('Die Rechnung vergleicht einen Vergleich mit den erwarteten Kosten eines Prozesses.') + '</p>' +
        '<div id="es-vg-res" class="es-vg-res"></div>' +
        '<details class="es-vg-ann"><summary>' + T('Annahmen anpassen und Angebot prüfen') + '</summary>' +
        '<div class="calc-grid es-vg-grid">' +
        kostenFelder(true) +
        '<div class="field"><label for="vg-angebot">' + T('Angebot oder Forderung prüfen (CHF)') + '</label><input id="vg-angebot" type="number" min="0" step="500" placeholder="' + T('freiwillig') + '"><small>' + T('z.B. die Forderung der Gegenseite') + '</small></div>' +
        '</div></details>';
    }
    setzeBox(box);
    zurueck(box);
    if (S.art !== 'gt' && S.lohn && !S.null0) {
      var upd = function () { vgShow(S); };
      [].forEach.call(box.querySelectorAll('input'), function (i) { i.addEventListener('input', upd); });
      vgShow(S);
    }
  }
  // Eingabefelder für eigene Annahmen zu Anwalts- und Gerichtskosten (leer = nicht eingerechnet)
  function kostenFelder(lang) {
    var f = function (id, lab, hint) { return '<div class="field"><label for="' + id + '">' + T(lab) + '</label><input id="' + id + '" type="number" min="0" step="500" placeholder="' + T('nicht eingerechnet') + '"><small>' + T(hint) + '</small></div>'; };
    return f('vg-anwalt', 'Eigene Anwaltskosten bis zum Urteil (CHF)', 'freiwillig, z.B. gemäss Offerte') +
      f('vg-partei', lang ? 'Parteientschädigung an die Gegenseite, falls verloren (CHF)' : 'Parteientschädigung, falls verloren (CHF)', 'im Schlichtungsverfahren keine (Art. 113 ZPO)') +
      f('vg-gk', 'Gerichtskosten, falls verloren (CHF)', 'bis CHF 30’000 Streitwert keine (Art. 114 ZPO)');
  }
  function vgShow(S) {
    var d = vgCalc(S, vgInputs());
    var el = $('es-vg-res');
    if (!el || !d) return;
    var h = '<div class="es-vg-kpis">' +
      '<div><span>' + T('Wirtschaftlich sinnvoller Vergleich') + '</span><b>' + chfR(d.unten, d.oben) + '</b></div>' +
      '<div><span>' + T('Erwartete Kosten eines Prozesses') + '</span><b>' + chf5(d.oben) + '</b></div>' +
      '<div><span>' + T('Falls der Prozess verloren geht') + '</span><b>' + chfR(d.verl.lo, d.verl.hi) + '</b></div></div>';
    h += '<p class="es-vg-txt">' + T('Bis rund <b>{0}</b> ist ein Vergleich für die Arbeitgeberin im Mittel günstiger als ein Prozess.', chf5(d.oben)) + ' ' +
      (d.p < 1 ? T('Eingerechnet ist das geschätzte Verlustrisiko von rund {0} % nach der rechtlichen Einstufung deines Falls.', Math.round(d.p * 100)) + ' ' : '') +
      (d.anwalt ? T('Die eigenen Anwaltskosten fallen bei einem Prozess in jedem Fall an. Ein Einstieg in die Verhandlung im unteren Bereich, um {0}, ist realistisch.', chf5(d.unten)) : T('Ein Einstieg in die Verhandlung im unteren Bereich, um {0}, ist realistisch.', chf5(d.unten))) + '</p>';
    if (d.urteil) h += '<p class="es-vg-urteil">' + esc(d.urteil) + '</p>';
    h += '<p class="es-vg-note">' + (d.kosten ? T('Eingerechnet sind deine Annahmen zu Anwalts- und Gerichtskosten.') : T(KOSTEN_HINWEIS) + ' ' + T('Mit eigenen Anwaltskosten lohnt sich ein Vergleich auch noch bei einem entsprechend höheren Betrag.')) + '</p>';
    h += '<p class="es-vg-note">' + T('Nicht eingerechnet: Zeitaufwand, Verfahrensdauer und Reputation. Lohn für die Kündigungsfrist unterliegt den Sozialversicherungsbeiträgen, eine gerichtlich festgesetzte Entschädigung nach Art. 336a oder 337c Abs. 3 OR nicht. Bei einem Vergleich gilt das nur, wenn die Entschädigung klar ausgewiesen ist.') + '</p>';
    el.innerHTML = h;
  }

  /* ---------- Vor der Kündigung: Risikoanalyse ---------- */
  function vorRender(S) {
    merken();
    var box = $('es-vg'); if (box) box.remove();
    var out = $('es-out'); if (!out || !S) return;
    box = document.createElement('section'); box.id = 'es-vg'; box.className = 'es-vg es-vor';
    var sperrK = S.art !== 'gt' && S.art !== '337c' && (S.fac || []).indexOf('schwanger') >= 0;
    var h = '<h3>' + (sperrK ? T('Kosten') : T('Kosten, falls die Kündigung angefochten wird')) + '</h3>';
    if (S.art === 'gt') {
      h += '<p class="es-vg-note">' + T('Bei einer Persönlichkeitsverletzung geht es um die Genugtuung oben. Kläre die Vorwürfe ab und nimm die Fürsorgepflicht wahr, bevor du über eine Kündigung entscheidest.') + '</p>';
    } else {
      h += '<div id="es-vg-res"></div>';
      if (S.lohn && !S.null0 && !sperrK) h += '<details class="es-vg-ann"><summary>' + T('Annahmen zu den Kosten anpassen') + '</summary><div class="calc-grid es-vg-grid">' +
        kostenFelder(false) + '</div></details>';
    }
    box.innerHTML = h;
    setzeBox(box);
    zurueck(box);
    if (S.art !== 'gt') {
      [].forEach.call(box.querySelectorAll('input[id^=vg-]'), function (i) { i.addEventListener('input', function () { vorShow(S); }); });
      vorShow(S);
    } else chip(null);
  }
  function vorShow(S) {
    var el = $('es-vg-res'); if (!el) return;
    var V = S.lohn ? vgCalc(S, vgInputs()) : null, A = ampel(S, V, true);
    var h = '';
    if (S.null0) { el.innerHTML = h + '<p class="es-vg-txt">' + ((S.fac || []).indexOf('persoenlichkeit') >= 0 ? T('Aus der Kündigung selbst ist nach deinen Angaben keine Entschädigung zu erwarten. Wegen der möglichen Persönlichkeitsverletzung bleibt aber das Risiko einer Genugtuung.') : T('Nach deinen Angaben ist kein Kostenrisiko aus einer missbräuchlichen Kündigung zu erwarten. Bleib bei der sauberen Dokumentation, damit das so bleibt.')) + '</p>'; chip(A); return; }
    if (V) h += '<div class="es-vg-kpis"><div><span>' + (V.kosten ? T('Falls angefochten und verloren: Kosten total') : T('Falls angefochten und verloren: Kosten ohne Anwalt und Gericht')) + '</span><b>' + chfR(V.verl.lo, V.verl.hi) + '</b></div>' +
      '<div><span>' + T('Geschätztes Verlustrisiko') + '</span><b>' + T('rund {0} %', Math.round(V.p * 100)) + '</b></div></div>';
    else h += '<p class="es-vg-note">' + T('Mit dem Monatslohn aus Schritt 1 siehst du das Kostenrisiko auch in Franken.') + '</p>';
    if ((S.fac || []).indexOf('schwanger') >= 0 && S.art !== '337c' && !S.pz) { el.innerHTML = '<p class="es-vg-urteil">' + T('<b>Kein Prozessrisiko, sondern ein Lohnrisiko:</b> Eine nichtige Kündigung muss nicht angefochten werden. Sie beendet das Arbeitsverhältnis nicht, der Lohn ist weiter geschuldet, bis gültig gekündigt wird.') + '</p>'; chip(A); return; }
    if ((S.fac || []).indexOf('schwanger') >= 0 && !S.pz) h += '<p class="es-vg-urteil">' + T('<b>Achtung Sperrfrist:</b> Während der Schwangerschaft und 16 Wochen nach der Geburt ist eine Kündigung durch die Arbeitgeberin nichtig (Art. 336c OR).') + '</p>';
    chip(A);
    if (V) h += '<p class="es-vg-note">' + (V.kosten ? T('Eingerechnet sind deine Annahmen zu Anwalts- und Gerichtskosten.') : T(KOSTEN_HINWEIS)) + '</p>';
    h += '<p class="es-vg-note">' + T('Die Einstufung beruht auf einer rechtlichen Beurteilung deiner Angaben, etwa Grund, Belege, Zeitpunkt, Alter und Dienstjahre, nicht auf der Quote in veröffentlichten Urteilen: Vor Gericht kommen vor allem Grenzfälle. Sie ist eine Orientierung und ersetzt keine Beratung im Einzelfall.') + '</p>';
    el.innerHTML = h;
  }
  // Einstufung zusätzlich oben im Ergebnis und in der Kurzleiste zeigen
  function chip(A) {
    var c = $('es-chip'), b = $('es-bar-chip');
    [c, b].forEach(function (x) {
      if (!x) return;
      if (A) { x.textContent = A.t; x.style.color = A.c; x.style.background = A.b; x.hidden = false; } else { x.hidden = true; x.textContent = ''; }
    });
  }

  /* ---------- Formular Kurzbericht ---------- */
  function setStatus(t, ok) { var s = $('es-b-status'); if (s) { s.textContent = t; s.className = 'es-b-status' + (ok ? ' ok' : (t ? ' err' : '')); } }
  // Newsletter-Anmeldung über das versteckte Brevo-Formular; erfüllt, sobald die Antwort im iframe da ist (spätestens nach 4 s)
  function nlAnmelden(mail) {
    return new Promise(function (ok) {
      var f = $('es-b-nlf'), fr = $('es-b-frame'), done = false;
      function fin() { if (!done) { done = true; ok(); } }
      if (!f) { fin(); return; }
      if (fr) fr.addEventListener('load', fin, { once: true });
      setTimeout(fin, 4000);
      f.querySelector('input[name=EMAIL]').value = mail;
      try { f.submit(); } catch (e) { fin(); }
    });
  }
  function nlSchon() { var r = document.querySelector('input[name=es-b-nlw]:checked'); return !!(r && r.value === 'schon'); }
  function nlWahl() {
    var schon = nlSchon();
    ['es-b-mailf', 'es-b-nll', 'es-b-pv-neu'].forEach(function (id) { var el = $(id); if (el) el.hidden = schon; });
    var p = $('es-b-pv-schon'); if (p) p.hidden = !schon;
    setStatus('');
  }
  var pdfLaden = null;
  function ladePdfmake() {
    if (window.pdfMake && window.pdfMake.vfs) return Promise.resolve();
    if (pdfLaden) return pdfLaden;
    function sc(src) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
    pdfLaden = sc(ASSETS + 'vendor/pdfmake.min.js').then(function () { return sc(ASSETS + 'vendor/vfs_inter.js'); });
    return pdfLaden;
  }

  /* ---------- PDF ---------- */
  var C = { ink: '#211c33', muted: '#6b6580', line: '#e6e1ef', lila: '#5a46d6', lilab: '#f4f1fd', coral: '#ff6f59', sun: '#fff7df', mint: '#eef8f2', green: '#1f8a62', soft: '#f7f6fa' };
  var PDF_FONTS = { Inter: { normal: 'Inter-Regular.ttf', bold: 'Inter-SemiBold.ttf', italics: 'Inter-Italic.ttf', bolditalics: 'Inter-SemiBoldItalic.ttf' },
    Display: { normal: 'InterDisplay-SemiBold.ttf', bold: 'InterDisplay-Bold.ttf', italics: 'InterDisplay-SemiBold.ttf', bolditalics: 'InterDisplay-Bold.ttf' } };
  var ICO_INFO = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.2" fill="none" stroke="#6b6580" stroke-width="1.7"/><path d="M12 10.6v6" stroke="#6b6580" stroke-width="1.9" stroke-linecap="round"/><circle cx="12" cy="7.4" r="1.2" fill="#6b6580"/></svg>';
  var ICO_WARN = '<svg viewBox="0 0 24 24"><path d="M12 3.5 2.8 19.5h18.4z" fill="none" stroke="#b3261e" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9.5v4.6" stroke="#b3261e" stroke-width="1.9" stroke-linecap="round"/><circle cx="12" cy="16.8" r="1.1" fill="#b3261e"/></svg>';
  function dstr(d) { return ('0' + d.getDate()).slice(-2) + '.' + ('0' + (d.getMonth() + 1)).slice(-2) + '.' + d.getFullYear(); }
  function iso2ch(v) { if (!v) return ''; var p = v.split('-'); return p.length === 3 ? p[2] + '.' + p[1] + '.' + p[0] : v; }
  function plain(html) { var t = document.createElement('div'); t.innerHTML = (html || '').replace(/<\/p>/g, '\n'); return (t.textContent || '').trim(); }

  function merkmale(c) {
    var p = [];
    if (c.d !== null && c.d !== undefined) p.push(r2(c.d) === 1 ? T('{0} Dienstjahr', fm(c.d)) : T('{0} Dienstjahre', fm(c.d)));
    if (c.al) p.push(T('{0} Jahre', c.al));
    (c.f || []).forEach(function (k) { if (k !== 'mitverschulden') p.push(FK[k] || k); });
    return p.join(', ') || '–';
  }

  // Empfehlungen aus Arbeitgebersicht, passend zu den Angaben: [{t: Titel, d: Erklärung}], wichtigste zuerst (höchstens 6)
  function empf(S, vor) {
    var e = [], fac = S.fac || [], gt = S.art === 'gt';
    function has(k) { return fac.indexOf(k) >= 0; }
    function add(t, d) { e.push({ t: T(t), d: d }); }
    var alt = !gt && S.art !== '337c' && altFp(S);
    var abg = !gt && S.al !== null && S.dj !== null && S.al >= 50 && S.dj >= 20;
    var sperr = S.dj === null ? 90 : (S.dj < 1 ? 30 : (S.dj < 5 ? 90 : 180));
    var pz = !!S.pz;
    if (vor) {
      if (pz && S.art === '337c') add('Ordentlich kündigen statt fristlos', T('In der Probezeit beträgt die Kündigungsfrist nur 7 Tage (Art. 335b OR). Eine ordentliche Kündigung kostet also wenig und vermeidet das Risiko einer ungerechtfertigten fristlosen Kündigung (Art. 337c OR). Sie muss vor dem Ende der Probezeit zugehen.'));
      if (pz && S.art !== '337c') add('Probezeit nutzen', T('In der Probezeit gilt eine Kündigungsfrist von 7 Tagen (Art. 335b OR), und es gibt keine Sperrfristen bei Krankheit, Schwangerschaft oder Dienst. Die Kündigung muss vor dem Ende der Probezeit zugehen. Missbräuchlich oder diskriminierend darf sie auch in der Probezeit nicht sein.'));
      if (has('schwanger') && !pz) add('Nicht während der Sperrfrist kündigen', T('Während der Schwangerschaft und 16 Wochen nach der Geburt ist eine Kündigung nichtig (Art. 336c OR). Warte das Ende der Sperrfrist ab.'));
      if (has('dienst') && S.art !== '337c' && pz) add('Dienstpflicht ist kein Kündigungsgrund', T('Militär-, Zivil- oder Schutzdienst und andere gesetzliche Pflichten dürfen kein Kündigungsgrund sein (Art. 336 Abs. 1 lit. e OR).'));
      if (has('dienst') && S.art !== '337c' && !pz) add('Dienstpflicht ist kein Kündigungsgrund', T('Militär-, Zivil- oder Schutzdienst und andere gesetzliche Pflichten dürfen kein Kündigungsgrund sein (Art. 336 Abs. 1 lit. e OR). Während des Dienstes, bei mehr als elf Diensttagen auch vier Wochen davor und danach, ist eine Kündigung zudem nichtig (Art. 336c OR).'));
      if (has('krankheit') && S.art !== '337c' && !pz) add('Sperrfrist bei Krankheit beachten', T('Nach der Probezeit gilt: ist die Person krank oder verunfallt, ist eine Kündigung während {0} Tagen nichtig (Art. 336c OR). Kündige erst danach und halte den Zeitpunkt fest.', sperr));
      if (gt || has('persoenlichkeit')) add('Konflikt abklären, Person schützen', T('Mobbing- oder Belästigungsvorwürfe untersuchen, etwa durch eine externe Stelle, und Schutzmassnahmen treffen (Art. 328 OR). Eine Kündigung ersetzt diese Pflicht nicht.'));
      if (S.keine && S.grund === 'wirt' && S.nb === 'ja') add('Wahren Grund benennen', T('Wird die Stelle neu besetzt, trägt der wirtschaftliche Grund nicht. Benenne und dokumentiere den wahren Grund, etwa Leistung oder Verhalten. Soll der wirtschaftliche Grund gelten, warte mindestens sechs Monate, bis du die Stelle neu ausschreibst.'));
      if (S.keine && S.grund === 'wirt' && S.nb !== 'ja') add('Wegfall der Stelle belegen', T('Halte fest, warum die Stelle wegfällt, etwa Reorganisation, Umsatzrückgang oder neue Aufgabenverteilung. Schreibe die Stelle mindestens sechs Monate lang nicht neu aus, sonst wirkt der Grund vorgeschoben.'));
      if (S.keine && S.grund === 'pers' && S.dk === 'nein' && !pz) add('Eskalation nachholen', T('Bevor du kündigst: Mängel besprechen, schriftlich verwarnen und eine Frist zur Verbesserung setzen. So wird aus einem Risikofall meist ein sauberer Fall.'));
      if (S.art === '337c' && S.fk && S.fk.z === 'nein') add('Rasch handeln oder ordentlich kündigen', T('Fristlos kündigen kannst du nur innert zwei bis drei Arbeitstagen, nachdem der Grund bekannt ist. Ist diese Frist vorbei, kündige ordentlich und stelle die Person allenfalls frei.'));
      if (S.art === '337c' && S.fk && S.fk.g === 'lverw') add('Ordentliche Kündigung prüfen', T('In dieser Konstellation rechtfertigt auch eine Verwarnung die fristlose Kündigung nur ausnahmsweise. Sicherer ist eine ordentliche Kündigung, allenfalls mit Freistellung.'));
      if (S.art === '337c' && S.fk && S.fk.g === 'mittel') add('Verwarnung statt fristloser Kündigung prüfen', T('Bei einem einmaligen, eher leichten Vorfall ist eine fristlose Kündigung ein Grenzfall. Sicherer ist eine schriftliche Verwarnung mit Androhung der fristlosen Kündigung im Wiederholungsfall oder eine ordentliche Kündigung mit Freistellung.'));
      if (S.art === '337c' && S.fk && S.fk.g === 'schwer' && S.dj !== null && S.dj >= djSchwelle(S)) add('Dienstzeit mitbedenken', T('Je länger jemand angestellt ist, desto höher ist die Hürde für eine fristlose Kündigung wegen eines einmaligen Vorfalls. Nach über neun Dienstjahren reichte etwa ein Handywurf in Richtung des Vorgesetzten nicht (BGer 4A_444/2026). Prüfe, ob eine ordentliche Kündigung mit Freistellung genügt.'));
      if (S.art === '337c') add('Fristlos nur im Ausnahmefall', T('Nur bei schwerer Verfehlung oder wiederholtem Fehlverhalten trotz Verwarnung, und innert zwei bis drei Arbeitstagen nach Kenntnis.'));
      if (S.art === '337c' && !pz) add('Lieber ordentlich kündigen und freistellen', T('Reicht der Grund für eine fristlose Kündigung nicht klar aus, kündige ordentlich und stelle die Person frei: Das kostet meist weniger. Ist das Fehlverhalten noch nicht schwer genug für eine Kündigung, sprich zuerst eine schriftliche Verwarnung aus.'));
      if (alt) add('Alternativen im Unternehmen prüfen', S.dj >= 10 ? T('Bei älteren Mitarbeitenden mit langer Dienstzeit frühzeitig informieren, anhören und mildere Lösungen prüfen und festhalten, etwa eine andere Stelle, ein tieferes Pensum, Weiterbildung oder eine Frühpensionierung.') : T('Bei Mitarbeitenden kurz vor der Pensionierung frühzeitig informieren, anhören und mildere Lösungen prüfen und festhalten, etwa eine andere Stelle, ein tieferes Pensum oder eine Frühpensionierung.'));
      if (abg) add('Abgangsentschädigung klären', T('Ab 50 Jahren und 20 Dienstjahren ist eine Abgangsentschädigung geschuldet, soweit Pensionskassenleistungen des Arbeitgebers sie nicht abdecken (Art. 339b bis 339d OR).'));
      if (has('verdacht')) add('Vorwürfe abklären und belegen', T('Sachverhalt untersuchen, Beweise sichern und die Person anhören, bevor du entscheidest. Ein unbewiesener Vorwurf erhöht die Entschädigung deutlich.'));
      if (has('rache')) add('Zeitlichen Abstand zu Forderungen wahren', T('Hat die Person kürzlich Ansprüche geltend gemacht oder sich beschwert, muss der Kündigungsgrund klar davon unabhängig und belegt sein (Art. 336 Abs. 1 lit. d OR).'));
      if (has('eigenschaft')) add('Sachlichen Grund belegen', T('Persönliche Eigenschaften wie Herkunft, Religion, Alter oder sexuelle Orientierung und die Ausübung von Grundrechten dürfen kein Kündigungsgrund sein (Art. 336 Abs. 1 lit. a und b OR). Stütze die Kündigung auf einen davon unabhängigen, dokumentierten Grund.'));
      if (has('vereitelung')) add('Zeitpunkt der Kündigung prüfen', T('Eine Kündigung kurz vor einem Anspruch, etwa einem Bonus, einem Dienstjubiläum oder einer Vorsorgeleistung, ist missbräuchlich, wenn sie diesen vereiteln soll (Art. 336 Abs. 1 lit. c OR). Halte den davon unabhängigen Grund fest.'));
      if (has('gewerkschaft')) add('Unabhängigen Grund belegen', T('Bei Gewerkschaftstätigkeit oder Personalvertretung nur mit klar dokumentiertem, davon unabhängigem Grund kündigen (Art. 336 Abs. 2 OR).'));
      if (S.art === 'glg') add('Schutz nach einer Beschwerde beachten', T('Hat sich die Person über eine Diskriminierung oder Belästigung beschwert oder ein Verfahren eingeleitet, ist eine Kündigung ohne begründeten Anlass anfechtbar, während des Verfahrens und sechs Monate danach. Das Gericht kann die Wiedereinstellung anordnen (Art. 10 GlG).'));
      if (S.art === 'glg' || has('schwanger')) add('Geschlechtsneutral begründen', T('Kein Bezug zu Geschlecht, Schwangerschaft oder Familie. Macht die Person eine Diskriminierung glaubhaft, musst du den sachlichen Grund beweisen (Art. 6 GlG).'));
      if (!gt) add('Grund sauber dokumentieren', T('Kündigungsgrund sachlich festhalten: Gespräche, Zielvereinbarungen und Vorfälle mit Datum. Auf Verlangen musst du die Kündigung schriftlich begründen (Art. 335 Abs. 2 OR).'));
      if (!gt && !pz && S.art !== '337c' && !(S.keine && S.grund === 'wirt') && !(S.keine && S.dk)) add('Vorher verwarnen', T('Bei Leistungs- oder Verhaltensmängeln zuerst schriftlich verwarnen und eine Frist zur Verbesserung setzen. So ist der Grund belegt und die Kündigung nachvollziehbar.'));
      if (!gt && (has('anhoerung') || alt)) add('Anhören statt überrumpeln', T('Gib der Person Gelegenheit, Stellung zu nehmen, bevor du entscheidest. Eine brüske Kündigung ohne Anhörung kann missbräuchlich sein.'));
      if (S.mv && S.mv.b) add('Fehlverhalten festhalten', T('Ein Mitverschulden der Person senkt die Entschädigung, aber nur, wenn es belegt ist. Halte Vorfälle schriftlich fest.'));
      var A = !gt ? ampel(S, S.lohn ? vgCalc(S, { frist: null, anwalt: null, partei: null, gk: null, angebot: null }) : null, true) : null;
      if (A && A.st === 2 && !has('schwanger') && !S.null0) add('Einvernehmliche Lösung prüfen', T('Bei hohem Risiko ist eine Aufhebungsvereinbarung mit Abgangszahlung oft günstiger als ein Rechtsstreit. Die geschätzte Spanne hilft als Verhandlungsbasis.'));
      if (!gt) add('Respektvoll kündigen', T('Kündigungsgespräch vorbereiten und unter vier Augen sachlich führen. Freistellung, ein faires Zeugnis und Unterstützung bei der Stellensuche entschärfen Konflikte.'));
    } else {
      if (pz && S.art === '337c') add('Probezeit prüfen', T('War die fristlose Kündigung ungerechtfertigt, ist der Lohn nur bis zum Ende der Kündigungsfrist von 7 Tagen geschuldet (Art. 335b und 337c OR), dazu allenfalls eine Entschädigung. Hat die Person wegen Krankheit, Unfall oder Dienst gefehlt, verlängert sich die Probezeit entsprechend.'));
      if (pz && S.art !== '337c') add('Probezeit prüfen', T('Ging die Kündigung vor dem Ende der Probezeit zu, gilt die Frist von 7 Tagen, und Sperrfristen gelten nicht (Art. 335b und 336c OR). Hat die Person wegen Krankheit, Unfall oder Dienst gefehlt, verlängert sich die Probezeit entsprechend.'));
      if (has('schwanger') && !pz) add('Gültigkeit der Kündigung prüfen', T('Wurde während der Schwangerschaft gekündigt, ist die Kündigung nichtig (Art. 336c OR). Kläre das sofort und sprich sie allenfalls nach der Sperrfrist neu aus.'));
      if (has('krankheit') && S.art !== '337c' && !pz) add('Sperrfrist prüfen', T('War die Person beim Aussprechen der Kündigung krank oder verunfallt und lief die Sperrfrist von {0} Tagen noch, ist die Kündigung nichtig (Art. 336c OR) und muss danach neu ausgesprochen werden. Wird sie erst während der Kündigungsfrist krank, verlängert sich die Frist um die Dauer der Arbeitsunfähigkeit, höchstens um die Sperrfrist.', sperr));
      if (has('dienst') && S.art !== '337c' && !pz) add('Gültigkeit der Kündigung prüfen', T('Wurde während des Dienstes gekündigt, bei mehr als elf Diensttagen auch in den vier Wochen davor oder danach, ist die Kündigung nichtig (Art. 336c OR).'));
      if (S.art === 'glg') add('Kündigungsschutz nach Art. 10 GlG prüfen', T('Folgte die Kündigung auf eine Beschwerde oder ein Verfahren wegen Diskriminierung oder Belästigung, ist sie ohne begründeten Anlass anfechtbar, während des Verfahrens und sechs Monate danach. Das Gericht kann die Wiedereinstellung anordnen (Art. 10 GlG).'));
      if (S.art === '337c' && S.fk && S.fk.g === 'mittel') add('Grenzfall: Vergleich prüfen', T('Bei einem einmaligen, eher leichten Vorfall halten Gerichte eine fristlose Kündigung oft nicht für gerechtfertigt. Rechne mit Lohn bis Ende der ordentlichen Frist und einer Entschädigung, und prüfe einen Vergleich.'));
      if (S.art === '337c' && S.fk && S.fk.g === 'schwer' && S.dj !== null && S.dj >= djSchwelle(S)) add('Dienstzeit mitbedenken', T('Nach langer Dienstzeit beurteilen Gerichte eine fristlose Kündigung wegen eines einmaligen Vorfalls streng. Nach über neun Dienstjahren reichte etwa ein Handywurf in Richtung des Vorgesetzten nicht (BGer 4A_444/2026). Rechne mit Lohn bis Ende der ordentlichen Frist und einer Entschädigung, und prüfe einen Vergleich.'));
      if (S.art === '337c') add('Rechtfertigung kritisch prüfen', T('Ist der wichtige Grund nicht klar belegt, schuldet die Arbeitgeberin den Lohn bis zum Ende der ordentlichen Kündigungsfrist und allenfalls eine Entschädigung. Ein frühes Angebot kann einen Prozess vermeiden.'));
      if (gt || has('persoenlichkeit')) add('Konflikt abklären, Person schützen', T('Mobbing- oder Belästigungsvorwürfe untersuchen, etwa durch eine externe Stelle, und Schutzmassnahmen treffen (Art. 328 OR). Eine Kündigung ersetzt diese Pflicht nicht.'));
      if (S.keine && S.grund === 'wirt' && S.nb === 'ja') add('Wahren Grund benennen', T('Wird die Stelle neu besetzt, trägt der wirtschaftliche Grund nicht. Benenne und dokumentiere den wahren Grund, etwa Leistung oder Verhalten. Soll der wirtschaftliche Grund gelten, warte mindestens sechs Monate, bis du die Stelle neu ausschreibst.'));
      if (S.keine && S.grund === 'wirt' && S.nb !== 'ja') add('Wegfall der Stelle belegen', T('Halte fest, warum die Stelle wegfällt, etwa Reorganisation, Umsatzrückgang oder neue Aufgabenverteilung. Schreibe die Stelle mindestens sechs Monate lang nicht neu aus, sonst wirkt der Grund vorgeschoben.'));
      add('Unterlagen sichern', T('Gesprächsnotizen, Verwarnungen, E-Mails und Belege zum Kündigungsgrund jetzt zusammenstellen. Im Streitfall zählt, was dokumentiert ist.'));
      if (has('verdacht')) add('Beweise sichern', T('Stützt sich die Kündigung auf einen Verdacht, sichere jetzt die Beweise. Ein unbewiesener Vorwurf erhöht die Entschädigung deutlich.'));
      if (alt) add('Unterstützung anbieten', T('Bei älteren Mitarbeitenden mit langer Dienstzeit Unterstützung bei der Stellensuche, Outplacement oder eine Lösung mit der Pensionskasse anbieten. Das entschärft den Konflikt und zeigt, dass die Fürsorgepflicht ernst genommen wird.'));
      if (abg) add('Abgangsentschädigung klären', T('Ab 50 Jahren und 20 Dienstjahren ist eine Abgangsentschädigung geschuldet, soweit Pensionskassenleistungen des Arbeitgebers sie nicht abdecken (Art. 339b bis 339d OR).'));
      if (!gt) add('Begründung sachlich und einheitlich', T('Verlangt die Person eine schriftliche Begründung, gib sie sachlich und deckungsgleich mit den Unterlagen (Art. 335 Abs. 2 OR). Widersprüche schaden vor Gericht.'));
      if (S.art === '336a' || S.art === 'glg') add('Fristen im Blick behalten', T('Eine Entschädigung wegen missbräuchlicher Kündigung setzt eine schriftliche Einsprache bis zum Ende der Kündigungsfrist voraus; die Klage muss innert 180 Tagen nach dem Austritt folgen (Art. 336b OR).'));
      if (S.mv && S.mv.b) add('Fehlverhalten festhalten', T('Ein Mitverschulden der Person senkt die Entschädigung, aber nur, wenn es belegt ist. Halte Vorfälle schriftlich fest.'));
      if (!S.null0) add('Vergleich prüfen', T('Ein Vergleich vor der Schlichtungsbehörde ist oft günstiger als ein Urteil. Weise die Entschädigung im Vergleich klar aus; dann fallen darauf keine Sozialversicherungsbeiträge an.'));
      add('Fair abschliessen', T('Ein korrektes, wohlwollendes Arbeitszeugnis und ein respektvoller Austritt verhindern, dass sich der Streit ausweitet.'));
    }
    return e.slice(0, 6);
  }
  // Empfehlungen als abhakbare Liste oben im Reiter «Ergebnis»
  function empfRender(S) {
    var old = $('es-empf'); if (old) old.remove();
    var pe = $('es-p-empf') || $('es-p-erg'); if (!pe || !S) return;
    var vor = modus() === 'vor', L = empf(S, vor);
    if (!L.length) return;
    var box = document.createElement('section'); box.id = 'es-empf'; box.className = 'es-empf';
    box.innerHTML = '<h3>' + (vor ? T('So minderst du das Risiko') : T('So milderst du die Folgen')) + '</h3>' +
      '<ul class="es-tipps es-tipps-auf">' + L.map(function (x) { return '<li><details><summary><span class="es-tipp-ico" aria-hidden="true"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/></svg></span><b>' + esc(x.t) + '</b></summary><p>' + esc(x.d) + '</p></details></li>'; }).join('') + '</ul>' +
      '<p class="es-vg-note">' + T('Tippe auf einen Punkt für die Erklärung. Im PDF-Bericht stehen alle Empfehlungen zusammen mit der Begründung. Die Empfehlungen richten sich nach deinen Angaben und ersetzen keine Beratung im Einzelfall.') + '</p>';
    pe.insertBefore(box, pe.firstChild);
  }

  // Ampel: rechtliche Einstufung des Sachverhalts (siehe stufe)
  function ampel(S, V, vor) {
    var st = stufe(S, vor);
    if (st === null) return null;
    var r = [{ t: T('Geringes Kostenrisiko'), c: '#1f8a62', b: '#e3f6ec' }, { t: T('Mittleres Kostenrisiko'), c: '#b9780a', b: '#fff3d6' }, { t: T('Hohes Kostenrisiko'), c: '#d9452f', b: '#ffece6' }][st];
    r.st = st; return r;
  }

  // Gesetzestexte (Fedlex, OR Stand 1.10.2026, GlG Stand 1.7.2020); Auslassungen mit […]
  var GESETZ = {
    'OR 335': ['Art. 335 OR', '1 Ein unbefristetes Arbeitsverhältnis kann von jeder Vertragspartei gekündigt werden.\n2 Der Kündigende muss die Kündigung schriftlich begründen, wenn die andere Partei dies verlangt.'],
    'OR 335b': ['Art. 335b Abs. 1 und 3 OR', '1 Das Arbeitsverhältnis kann während der Probezeit jederzeit mit einer Kündigungsfrist von sieben Tagen gekündigt werden; als Probezeit gilt der erste Monat eines Arbeitsverhältnisses.\n3 Bei einer effektiven Verkürzung der Probezeit infolge Krankheit, Unfall oder Erfüllung einer nicht freiwillig übernommenen gesetzlichen Pflicht erfolgt eine entsprechende Verlängerung der Probezeit.'],
    'OR 335c': ['Art. 335c Abs. 1 OR', '1 Das Arbeitsverhältnis kann im ersten Dienstjahr mit einer Kündigungsfrist von einem Monat, im zweiten bis und mit dem neunten Dienstjahr mit einer Frist von zwei Monaten und nachher mit einer Frist von drei Monaten je auf das Ende eines Monats gekündigt werden.'],
    'OR 336': ['Art. 336 Abs. 1 und 2 OR', '1 Die Kündigung eines Arbeitsverhältnisses ist missbräuchlich, wenn eine Partei sie ausspricht: a. wegen einer Eigenschaft, die der anderen Partei kraft ihrer Persönlichkeit zusteht, es sei denn, diese Eigenschaft stehe in einem Zusammenhang mit dem Arbeitsverhältnis oder beeinträchtige wesentlich die Zusammenarbeit im Betrieb; b. weil die andere Partei ein verfassungsmässiges Recht ausübt, es sei denn, die Rechtsausübung verletze eine Pflicht aus dem Arbeitsverhältnis oder beeinträchtige wesentlich die Zusammenarbeit im Betrieb; c. ausschliesslich um die Entstehung von Ansprüchen der anderen Partei aus dem Arbeitsverhältnis zu vereiteln; d. weil die andere Partei nach Treu und Glauben Ansprüche aus dem Arbeitsverhältnis geltend macht; e. weil die andere Partei schweizerischen obligatorischen Militär- oder Schutzdienst oder schweizerischen Zivildienst leistet oder eine nicht freiwillig übernommene gesetzliche Pflicht erfüllt.\n2 Die Kündigung des Arbeitsverhältnisses durch den Arbeitgeber ist im Weiteren missbräuchlich, wenn sie ausgesprochen wird: a. weil der Arbeitnehmer einem Arbeitnehmerverband angehört oder nicht angehört oder weil er eine gewerkschaftliche Tätigkeit rechtmässig ausübt; b. während der Arbeitnehmer gewählter Arbeitnehmervertreter in einer betrieblichen oder in einer dem Unternehmen angeschlossenen Einrichtung ist, und der Arbeitgeber nicht beweisen kann, dass er einen begründeten Anlass zur Kündigung hatte; c. im Rahmen einer Massenentlassung, ohne dass die Arbeitnehmervertretung oder, falls es keine solche gibt, die Arbeitnehmer, konsultiert worden sind (Art. 335f).'],
    'OR 336a': ['Art. 336a OR', '1 Die Partei, die das Arbeitsverhältnis missbräuchlich kündigt, hat der anderen Partei eine Entschädigung auszurichten.\n2 Die Entschädigung wird vom Richter unter Würdigung aller Umstände festgesetzt, darf aber den Betrag nicht übersteigen, der dem Lohn des Arbeitnehmers für sechs Monate entspricht. Schadenersatzansprüche aus einem anderen Rechtstitel sind vorbehalten.\n3 Ist die Kündigung nach Artikel 336 Absatz 2 Buchstabe c missbräuchlich, so darf die Entschädigung nicht mehr als den Lohn des Arbeitnehmers für zwei Monate betragen.'],
    'OR 336b': ['Art. 336b OR', '1 Wer gestützt auf Artikel 336 und 336a eine Entschädigung geltend machen will, muss gegen die Kündigung längstens bis zum Ende der Kündigungsfrist beim Kündigenden schriftlich Einsprache erheben.\n2 Ist die Einsprache gültig erfolgt und einigen sich die Parteien nicht über die Fortsetzung des Arbeitsverhältnisses, so kann die Partei, der gekündigt worden ist, ihren Anspruch auf Entschädigung geltend machen. Wird nicht innert 180 Tagen nach Beendigung des Arbeitsverhältnisses eine Klage anhängig gemacht, ist der Anspruch verwirkt.'],
    'OR 336c': ['Art. 336c Abs. 1 lit. b und c, Abs. 2 OR (Auszug)', '1 Nach Ablauf der Probezeit darf der Arbeitgeber das Arbeitsverhältnis nicht kündigen: […] b. während der Arbeitnehmer ohne eigenes Verschulden durch Krankheit oder durch Unfall ganz oder teilweise an der Arbeitsleistung verhindert ist, und zwar im ersten Dienstjahr während 30 Tagen, ab zweitem bis und mit fünftem Dienstjahr während 90 Tagen und ab sechstem Dienstjahr während 180 Tagen; c. während der Schwangerschaft und in den 16 Wochen nach der Niederkunft einer Arbeitnehmerin; […]\n2 Die Kündigung, die während einer der in Absatz 1 festgesetzten Sperrfristen erklärt wird, ist nichtig; ist dagegen die Kündigung vor Beginn einer solchen Frist erfolgt, aber die Kündigungsfrist bis dahin noch nicht abgelaufen, so wird deren Ablauf unterbrochen und erst nach Beendigung der Sperrfrist fortgesetzt.'],
    'OR 337': ['Art. 337 OR', '1 Aus wichtigen Gründen kann der Arbeitgeber wie der Arbeitnehmer jederzeit das Arbeitsverhältnis fristlos auflösen; er muss die fristlose Vertragsauflösung schriftlich begründen, wenn die andere Partei dies verlangt.\n2 Als wichtiger Grund gilt namentlich jeder Umstand, bei dessen Vorhandensein dem Kündigenden nach Treu und Glauben die Fortsetzung des Arbeitsverhältnisses nicht mehr zugemutet werden darf.\n3 Über das Vorhandensein solcher Umstände entscheidet der Richter nach seinem Ermessen, darf aber in keinem Fall die unverschuldete Verhinderung des Arbeitnehmers an der Arbeitsleistung als wichtigen Grund anerkennen.'],
    'OR 337c': ['Art. 337c OR', '1 Entlässt der Arbeitgeber den Arbeitnehmer fristlos ohne wichtigen Grund, so hat dieser Anspruch auf Ersatz dessen, was er verdient hätte, wenn das Arbeitsverhältnis unter Einhaltung der Kündigungsfrist oder durch Ablauf der bestimmten Vertragszeit beendigt worden wäre.\n2 Der Arbeitnehmer muss sich daran anrechnen lassen, was er infolge der Beendigung des Arbeitsverhältnisses erspart hat und was er durch anderweitige Arbeit verdient oder zu verdienen absichtlich unterlassen hat.\n3 Der Richter kann den Arbeitgeber verpflichten, dem Arbeitnehmer eine Entschädigung zu bezahlen, die er nach freiem Ermessen unter Würdigung aller Umstände festlegt; diese Entschädigung darf jedoch den Lohn des Arbeitnehmers für sechs Monate nicht übersteigen.'],
    'OR 328': ['Art. 328 Abs. 1 OR', '1 Der Arbeitgeber hat im Arbeitsverhältnis die Persönlichkeit des Arbeitnehmers zu achten und zu schützen, auf dessen Gesundheit gebührend Rücksicht zu nehmen und für die Wahrung der Sittlichkeit zu sorgen. Er muss insbesondere dafür sorgen, dass Arbeitnehmerinnen und Arbeitnehmer nicht sexuell belästigt werden und dass den Opfern von sexuellen Belästigungen keine weiteren Nachteile entstehen.'],
    'OR 49': ['Art. 49 Abs. 1 OR', '1 Wer in seiner Persönlichkeit widerrechtlich verletzt wird, hat Anspruch auf Leistung einer Geldsumme als Genugtuung, sofern die Schwere der Verletzung es rechtfertigt und diese nicht anders wiedergutgemacht worden ist.'],
    'OR 339b': ['Art. 339b Abs. 1 OR', '1 Endigt das Arbeitsverhältnis eines mindestens 50 Jahre alten Arbeitnehmers nach 20 oder mehr Dienstjahren, so hat ihm der Arbeitgeber eine Abgangsentschädigung auszurichten.'],
    'OR 339c': ['Art. 339c Abs. 1–3 OR', '1 Die Höhe der Entschädigung kann durch schriftliche Abrede, Normalarbeitsvertrag oder Gesamtarbeitsvertrag bestimmt werden, darf aber den Betrag nicht unterschreiten, der dem Lohn des Arbeitnehmers für zwei Monate entspricht.\n2 Ist die Höhe der Entschädigung nicht bestimmt, so ist sie vom Richter unter Würdigung aller Umstände nach seinem Ermessen festzusetzen, darf aber den Betrag nicht übersteigen, der dem Lohn des Arbeitnehmers für acht Monate entspricht.\n3 Die Entschädigung kann herabgesetzt werden oder wegfallen, wenn das Arbeitsverhältnis vom Arbeitnehmer ohne wichtigen Grund gekündigt oder vom Arbeitgeber aus wichtigem Grund fristlos aufgelöst wird, oder wenn dieser durch die Leistung der Entschädigung in eine Notlage versetzt würde.'],
    'GlG 3': ['Art. 3 Abs. 1 und 2 GlG', '1 Arbeitnehmerinnen und Arbeitnehmer dürfen aufgrund ihres Geschlechts weder direkt noch indirekt benachteiligt werden, namentlich nicht unter Berufung auf den Zivilstand, auf die familiäre Situation oder, bei Arbeitnehmerinnen, auf eine Schwangerschaft.\n2 Das Verbot gilt insbesondere für die Anstellung, Aufgabenzuteilung, Gestaltung der Arbeitsbedingungen, Entlöhnung, Aus- und Weiterbildung, Beförderung und Entlassung.'],
    'GlG 5': ['Art. 5 Abs. 2 und 4 GlG (Auszug)', '2 Besteht die Diskriminierung in der Ablehnung einer Anstellung oder in der Kündigung eines obligationenrechtlichen Arbeitsverhältnisses, so hat die betroffene Person lediglich Anspruch auf eine Entschädigung. Diese ist unter Würdigung aller Umstände festzusetzen und wird auf der Grundlage des voraussichtlichen oder tatsächlichen Lohnes errechnet.\n4 […] Die Entschädigung bei Diskriminierung in der Kündigung eines obligationenrechtlichen Arbeitsverhältnisses nach Absatz 2 und bei Diskriminierung durch sexuelle Belästigung nach Absatz 3 darf den Betrag nicht übersteigen, der sechs Monatslöhnen entspricht.']
  };
  var GESETZ_L = (window.ES_GESETZ || {})[LANG];
  if (GESETZ_L) GESETZ = GESETZ_L;
  function gesetze(S, vor) {
    var k = [];
    if (S.art === '336a') k = ['OR 336', 'OR 336a', 'OR 336b'];
    else if (S.art === '337c') k = ['OR 337', 'OR 337c', 'OR 335c'];
    else if (S.art === 'glg') k = ['GlG 3', 'GlG 5', 'OR 336b'];
    else k = ['OR 328', 'OR 49'];
    if (S.pz && S.art !== 'gt') k.push('OR 335b');
    if (S.art !== 'gt' && S.art !== '337c' && !S.pz && (vor || ['krankheit', 'schwanger', 'dienst'].some(function (x) { return (S.fac || []).indexOf(x) >= 0; }))) k.push('OR 336c');
    if (vor && S.art !== 'gt') k.unshift('OR 335');
    if (S.gt && S.art !== 'gt') k.push('OR 328', 'OR 49');
    if (S.al !== null && S.dj !== null && S.al >= 50 && S.dj >= 20) k.push('OR 339b', 'OR 339c');
    return k;
  }

  function h2(t, n) { return { margin: [0, 16, 0, 6], headlineLevel: 1, stack: [{ text: n ? [{ text: n + '   ', color: C.lila }, t] : t, style: 'h2' }, { canvas: [{ type: 'line', x1: 0, y1: 3, x2: 495, y2: 3, lineWidth: 0.6, lineColor: C.line }] }] }; }
  var LAY = { hLineWidth: function (i, node) { return (i === 0 || i === node.table.body.length) ? 0 : 0.5; }, vLineWidth: function () { return 0; }, hLineColor: function () { return C.line; }, paddingLeft: function (i) { return i === 0 ? 0 : 6; }, paddingRight: function () { return 6; }, paddingTop: function () { return 4.5; }, paddingBottom: function () { return 4.5; } };
  function kvList(rows) { // Liste Bezeichnung / Wert
    return { table: { widths: [104, '*'], body: rows.map(function (r) { return [{ text: r[0], style: 'k' }, { text: r[1] || '–', style: 'v' }]; }) }, layout: LAY };
  }
  function kv4(rows) { // zweispaltige Angaben: Label, Wert, Label, Wert
    var body = [];
    for (var i = 0; i < rows.length; i += 2) {
      var a = rows[i], b = rows[i + 1] || ['', ''];
      body.push([{ text: a[0], style: 'k' }, { text: a[1] || '–', style: 'v' }, { text: b[0], style: 'k' }, { text: b[1] || (b[0] ? '–' : ''), style: 'v' }]);
    }
    return { table: { widths: [78, '*', 78, '*'], body: body }, layout: LAY };
  }
  function kpi(label, value, sub, fill) {
    return { table: { dontBreakRows: true, widths: ['*'], body: [[{ stack: [{ text: label, style: 'kpil' }, { text: value, style: 'kpiv' }, sub ? { text: sub, style: 'kpis' } : ''], fillColor: fill || C.soft, margin: [10, 8, 10, 8] }]] }, layout: 'noBorders' };
  }
  function row3(a, b, c) { return { columns: [a, { width: 9, text: '' }, b].concat(c ? [{ width: 9, text: '' }, c] : []) }; }

  function linkZurSchaetzung() {
    var h = location.hash || ''; if (h.indexOf('art=') < 0) return '';
    var can = document.querySelector('link[rel=canonical]');
    var base = can && /^https:\/\//.test(can.href) ? can.href : location.href.split('#')[0];
    return base.split('#')[0] + h;
  }
  function baueDoc(S, V, M) {
    var vor = M.modus === 'vor', gt = S.art === 'gt';
    var jetzt = new Date();
    var ref = 'HRR-' + jetzt.getFullYear() + ('0' + (jetzt.getMonth() + 1)).slice(-2) + ('0' + jetzt.getDate()).slice(-2) + '-' + Math.random().toString(16).slice(2, 6).toUpperCase();
    var zeit = dstr(jetzt) + ', ' + T('{0} Uhr', ('0' + jetzt.getHours()).slice(-2) + ':' + ('0' + jetzt.getMinutes()).slice(-2));
    var m = S.lohn ? S.lohn * (S.fak13 || 1) : 0;
    var A = ampel(S, V, vor);
    var c = [], nr = 0;
    function sec(t) { nr += 1; return h2(t, String(nr)); }
    var titel = gt ? T('Risikoeinschätzung Genugtuung') : (vor ? T('Risikoeinschätzung vor einer Kündigung') : T('Risikoeinschätzung nach einer Kündigung'));
    var wer = [M.name, M.fkt].filter(Boolean).join(', ') + (M.firma ? ' · ' + M.firma : '');

    // Kopf
    c.push({ columns: [
      { width: 24, svg: window.ES_LOGO || '<svg viewBox="0 0 40 40"></svg>', fit: [24, 24] },
      { width: '*', stack: [{ text: 'HR Radar', style: 'brand' }, { text: 'hr-radar.ch', style: 'brandsub' }], margin: [7, 1, 0, 0] },
      { width: 190, stack: [{ text: zeit, style: 'meta', alignment: 'right' }, { text: T('Referenz {0}', ref), style: 'meta', alignment: 'right', noWrap: true }].concat(M.von ? [{ text: T('Erstellt von {0}', M.von), style: 'meta', alignment: 'right' }] : []), margin: [0, 2, 0, 0] }
    ] });
    c.push({ canvas: [{ type: 'line', x1: 0, y1: 0, x2: 495, y2: 0, lineWidth: 0.6, lineColor: C.line }], margin: [0, 10, 0, 18] });
    c.push({ text: T('Kündigungscheck').toUpperCase(), style: 'eyebrow' });
    c.push({ text: titel, style: 'h1', margin: [0, 3, 0, 0] });
    if (wer) c.push({ text: wer, style: 'sub', margin: [0, 4, 0, 0] });

    // Hinweis: neutral, mit Symbol
    c.push({ margin: [0, 14, 0, 0], table: { widths: ['*'], body: [[{ border: [true, true, true, true], margin: [8, 7, 10, 7], columns: [
      { width: 15, svg: ICO_INFO, fit: [13, 13], margin: [0, 0.5, 0, 0] },
      { width: '*', text: [{ text: T('Statistische Schätzung, keine Rechtsberatung.') + ' ', bold: true }, T('Grundlage sind veröffentlichte Schweizer Gerichtsurteile. Gerichte entscheiden nach Ermessen; im Einzelfall kann das Ergebnis deutlich abweichen.')], style: 'small', color: C.muted, margin: [4, 0, 0, 0] }] }]] },
      layout: { hLineWidth: function () { return 0.7; }, vLineWidth: function () { return 0.7; }, hLineColor: function () { return C.line; }, vLineColor: function () { return C.line; } } });

    // 1. Sachverhalt
    c.push(sec(T('Sachverhalt')));
    var links = [], rechts = [];
    function lr(arr, k, v) { if (v) arr.push([k, v]); }
    lr(links, T('Person'), M.name); lr(links, T('Funktion'), M.fkt); lr(links, T('Arbeitgeber'), M.firma);
    if (!gt) {
      lr(links, T('Alter'), S.al !== null ? T('{0} Jahre', S.al) : ''); lr(links, T('Dienstjahre'), S.dj !== null ? fm(S.dj) : ''); if (S.pz) lr(links, T('Probezeit'), T('ja, Kündigung in der Probezeit'));
      lr(links, T('Monatslohn brutto'), S.lohn ? chf(S.lohn) + (S.fak13 > 1 ? ' (13×)' : '') : '');
      lr(rechts, vor ? T('Geplante Kündigung') : T('Kündigung vom'), iso2ch(M.datum));
      lr(rechts, T('Art'), S.keine ? (S.grund === 'wirt' ? T('Ordentliche Kündigung aus wirtschaftlichen Gründen') : (S.grund === 'pers' ? T('Ordentliche Kündigung aus persönlichen Gründen') : T('Ordentliche Kündigung ohne besonderen Grund'))) : (ARTK[S.art] || ''));
      if (S.keine && S.grund === 'wirt' && S.nb) lr(rechts, T('Stelle neu besetzt'), S.nb === 'ja' ? T('ja') : T('nein'));
      if (S.keine && S.grund === 'pers' && S.dk) lr(rechts, T('Eskalation dokumentiert'), S.dk === 'ja' ? T('ja') : T('nein'));
      if (S.fk) { if (S.fk.cl) lr(rechts, T('Vorfall'), S.fk.cl + (S.fk.sl ? ' (' + S.fk.sl + ')' : '')); if (S.fk.c) { lr(rechts, T('Belegt'), S.fk.b === 'nein' ? T('nein, erst ein Verdacht') : T('ja')); if (S.fk.b === 'ja') lr(rechts, T('Vorher verwarnt'), S.fk.v === 'ja' ? T('ja') : T('nein')); if (S.fk.kd) lr(rechts, T('Kader- oder Vertrauensstellung'), S.fk.kd === 'ja' ? T('ja') : T('nein')); } lr(rechts, T('Einstufung'), { schwer: T('schwere Verfehlung'), mittel: T('Grenzfall ohne Verwarnung'), lverw: T('Grenzfall trotz Verwarnung'), verw: T('Fehlverhalten trotz Verwarnung'), ohne: T('ohne vorherige Verwarnung'), verdacht: T('Verdacht') }[S.fk.g] || ''); lr(rechts, T('Innert 2–3 Arbeitstagen'), S.fk.z === 'ja' ? T('ja') : T('nein')); lr(rechts, T('Ordentliche Kündigungsfrist'), T('{0} Monate', fm(fristS(S)))); }
      var umst = (S.facU || S.fac || []).filter(function (k) { return k !== 'persoenlichkeit'; }).map(function (k) { return FK[k] || k; }).join(', ');
      lr(rechts, T('Umstände'), umst || T('keine'));
      if (S.gt) lr(rechts, T('Persönlichkeitsverletzung'), GK[S.gt.k] || T('ja'));
      lr(rechts, T('Mitverschulden'), MV[mvKey(S.mv)] || T('keines'));
    } else {
      lr(rechts, T('Art'), T('Genugtuung')); lr(rechts, T('Verletzung'), GK[S.k] || ''); lr(rechts, T('Mitverschulden'), MV[mvKey(S.mv)] || T('keines'));
    }
    if (!links.length) { links = rechts; rechts = []; }
    c.push(rechts.length ? { columns: [{ width: '*', stack: [{ text: T('Person').toUpperCase(), style: 'colh' }, kvList(links)] }, { width: 18, text: '' }, { width: '*', stack: [{ text: T('Kündigung').toUpperCase(), style: 'colh' }, kvList(rechts)] }] } : kvList(links));
    if (M.sv) c.push({ margin: [0, 10, 0, 0], table: { widths: [2.5, '*'], body: [[{ text: '', fillColor: C.lila }, { stack: [{ text: T('Sachverhalt').toUpperCase(), style: 'colh' }, { text: M.sv, style: 'body' }], margin: [8, 1, 0, 1] }]] }, layout: 'noBorders' });

    // Einschätzung: Ampel
    if (A) c.push(sec(vor ? T('Einschätzung: Kostenrisiko, falls die Kündigung angefochten wird') : T('Einschätzung: Kostenrisiko')));
    if (A) c.push({ margin: [0, 2, 0, 10], columns: [
      { width: 'auto', table: { body: [[{ text: [{ text: '●  ', color: A.c }, A.t], bold: true, fontSize: 10.5, color: A.c, fillColor: A.b, margin: [10, 5, 12, 5] }]] }, layout: 'noBorders' },
      { width: '*', text: (function () { var cp = chanceP(S); return S.null0 ? T('Nach den Angaben ist keine Entschädigung aus der Kündigung zu erwarten.') : (cp.stufe !== undefined ? T('Rechtliche Einstufung des Sachverhalts; geschätztes Verlustrisiko vor Gericht rund {0} %.', Math.round(cp.p * 100)) : ''); })(), style: 'small', color: C.muted, margin: [10, 5, 0, 0] }] });

    // 2. Ergebnis
    if (!A) c.push(sec(T('Ergebnis')));
    if (gt) {
      c.push(row3(kpi(T('Übliche Genugtuung'), chfR(S.lo, S.hi), T('mittlere Hälfte der Urteile')), kpi(T('Am häufigsten'), T('rund {0}', chf5(S.med)), T('in Franken'))));
    } else if (S.null0) {
      c.push(row3(kpi(T('Erwartete Entschädigung'), T('keine'), T('Kündigung nach den Angaben nicht missbräuchlich'), C.mint),
        kpi(T('Grund'), S.grund === 'wirt' ? T('Stelle fällt weg') : T('Eskalation dokumentiert'), S.grund === 'wirt' ? T('wirtschaftliche Gründe') : T('persönliche Gründe'))));
      c.push({ text: T('Restrisiko: Missbräuchlich kann eine Kündigung trotzdem sein, wenn der wahre Grund ein anderer ist oder die Art der Kündigung verletzend war. Das muss die gekündigte Person beweisen.'), style: 'body', margin: [0, 6, 0, 0] });
    } else {
      if (vor && S.art !== '337c' && (S.fac || []).indexOf('schwanger') >= 0) c.push({ margin: [0, 0, 0, 10], table: { widths: ['*'], body: [[{ stack: [{ columns: [{ width: 16, svg: ICO_WARN, fit: [13, 13] }, { width: '*', text: T('Achtung: Diese Kündigung wäre nichtig'), bold: true, color: '#b3261e', fontSize: 10.5 }] }, { text: T('Nach der Probezeit darf während der Schwangerschaft und bis 16 Wochen nach der Geburt nicht gekündigt werden (Art. 336c Abs. 1 lit. c OR). Eine Kündigung in dieser Zeit hat keine Wirkung: Das Arbeitsverhältnis läuft weiter, samt Lohn. Kündige erst nach Ablauf der Sperrfrist, und nur aus einem Grund ohne Bezug zur Schwangerschaft.'), style: 'small', margin: [0, 3, 0, 0] }, { text: T('Die Beträge unten gelten für eine Kündigung nach der Sperrfrist, falls die Person einen Zusammenhang mit der Schwangerschaft geltend macht.'), style: 'small', italics: true, margin: [0, 3, 0, 0] }], fillColor: '#fff3f0', margin: [10, 8, 10, 8] }]] }, layout: 'noBorders' });
      c.push(row3(
        kpi(T('Übliche Entschädigung'), fm(S.lo) + '–' + fm(S.hi) + ' ' + ml(S.hi), m ? chf(S.lo * m) + ' – ' + chf(S.hi * m) : T('mittlere Hälfte der ähnlichsten Urteile')),
        kpi(T('Am häufigsten'), T('rund {0}', fm(S.med) + ' ' + ml(S.med)), m ? '≈ ' + chf(S.med * m) : ''),
        (function () { var cp = chanceP(S); return cp.stufe !== undefined ? kpi(T('Geschätztes Verlustrisiko'), T('rund {0} %', Math.round(cp.p * 100)), T('rechtliche Einstufung des Falls'), C.mint) : kpi(T('Maximum nach Gesetz'), T('6 Monatslöhne'), ''); })()
      ));
    }

    if (S.art === '337c' && !S.null0) {
      // Fristlos: woher die Kosten kommen
      var frK = V ? V.frist : fristS(S), mK = S.lohn ? S.lohn * (S.fak13 || 1) : 0;
      var rgK = function (a, b) { return (a === b ? fm(a) : fm(a) + '–' + fm(b)) + ' ' + ml(b); };
      var cfK = function (a, b) { return mK ? (a === b ? chf(a * mK) : chf(a * mK) + ' – ' + chf(b * mK)) : ''; };
      var bK = [[{ text: T('So setzen sich die Kosten zusammen, falls die fristlose Kündigung nicht hält'), style: 'small', bold: true, colSpan: 3 }, '', ''],
        [{ text: [{ text: T('Lohn bis zum Ende der ordentlichen Kündigungsfrist'), bold: true }, ' ' + T('(Art. 337c Abs. 1 OR), abzüglich dessen, was die Person in dieser Zeit anderswo verdient')], style: 'small' }, { text: S.pz ? T('7 Tage') : rgK(frK, frK), style: 'small', bold: true }, { text: cfK(frK, frK), style: 'small' }],
        [{ text: [{ text: T('Zusätzlich eine Entschädigung'), bold: true }, ' ' + T('(Art. 337c Abs. 3 OR), höchstens 6 Monatslöhne')], style: 'small' }, { text: rgK(S.lo, S.hi), style: 'small', bold: true }, { text: cfK(S.lo, S.hi), style: 'small' }]];
      if (V) bK.push([{ text: [{ text: T('Anwalts- und Gerichtskosten'), bold: true }, ' ' + (V.kosten ? T('(Annahmen)') : T('(nicht eingerechnet)'))], style: 'small' }, { text: '', style: 'small' }, { text: V.kosten ? chf(V.kosten) : '–', style: 'small' }]);
      bK.push([{ text: T('Zusammen'), style: 'small', bold: true }, { text: S.pz ? T('7 Tage') + ' + ' + rgK(S.lo, S.hi) : rgK(frK + S.lo, frK + S.hi), style: 'small', bold: true }, { text: V ? chf(V.verl.lo) + ' – ' + chf(V.verl.hi) : '', style: 'small', bold: true }]);
      c.push({ margin: [0, 8, 0, 0], table: { widths: ['*', 92, 110], body: bK }, layout: LAY });
    }
    if (!gt && S.gt) c.push({ margin: [0, 6, 0, 0], stack: [row3(
      kpi(T('Zusätzlich möglich: Genugtuung'), chfR(S.gt.lo, S.gt.hi), T('nur bei schwerer Persönlichkeitsverletzung'), C.sun),
      kpi(T('Am häufigsten'), T('rund {0}', chf5(S.gt.med)), T('in Franken')))] });

    // 3. Vergleich
    if (!gt && vor && V && !(S.art !== '337c' && (S.fac || []).indexOf('schwanger') >= 0)) {
      c.push({ text: !V.kosten ? (S.art === '337c' ? T('Falls die Kündigung angefochten wird und das Gericht der Person recht gibt, kostet das die Arbeitgeberin rund {0} für den Lohn bis zum Ende der Kündigungsfrist und die Entschädigung, ohne Anwalts- und Gerichtskosten.', chfR(V.verl.lo, V.verl.hi)) : T('Falls die Kündigung angefochten wird und das Gericht der Person recht gibt, kostet das die Arbeitgeberin rund {0} für die Entschädigung, ohne Anwalts- und Gerichtskosten.', chfR(V.verl.lo, V.verl.hi))) + ' ' + T('Im Schlichtungsverfahren gibt es keine Parteientschädigung, und bis CHF 30’000 Streitwert fallen keine Gerichtskosten an (Art. 113 und 114 ZPO).') : (S.art === '337c' ? T('Falls die Kündigung angefochten wird und das Gericht der Person recht gibt, kostet das die Arbeitgeberin insgesamt rund {0}, inklusive Lohn für die Kündigungsfrist, Anwalts- und Gerichtskosten (Annahmen: eigene Anwaltskosten {1}, Parteientschädigung {2}, Gerichtskosten {3}).', chfR(V.verl.lo, V.verl.hi), chf(V.anwalt), chf(V.partei), V.gk ? chf(V.gk) : T('keine')) : T('Falls die Kündigung angefochten wird und das Gericht der Person recht gibt, kostet das die Arbeitgeberin insgesamt rund {0}, inklusive Anwalts- und Gerichtskosten (Annahmen: eigene Anwaltskosten {1}, Parteientschädigung {2}, Gerichtskosten {3}).', chfR(V.verl.lo, V.verl.hi), chf(V.anwalt), chf(V.partei), V.gk ? chf(V.gk) : T('keine'))), style: 'body', margin: [0, 6, 0, 0] });
    }
    if (!gt && !vor && !S.null0) {
      c.push(sec(T('Vergleich oder Prozess?')));
      if (!V) {
        c.push({ text: T('Für die Rechnung in Franken im Kündigungscheck den Monatslohn eingeben.'), style: 'body' });
      } else {
        c.push(row3(
          kpi(T('Wirtschaftlich sinnvoller Vergleich'), chfR(V.unten, V.oben), T('Einstieg im unteren Bereich'), C.mint),
          kpi(T('Erwartete Kosten eines Prozesses'), chf5(V.oben), T('gewichtet mit dem geschätzten Verlustrisiko')),
          kpi(T('Falls der Prozess verloren geht'), chfR(V.verl.lo, V.verl.hi), V.kosten ? T('inkl. deiner Annahmen zu Anwalts- und Gerichtskosten') : T('exkl. Anwalts- und Gerichtskosten'), C.sun)));
        var ann = [];
        if (S.art === '337c') ann.push(S.pz ? T('Lohn für 7 Tage Kündigungsfrist {0}', chf(V.rest)) : V.frist === 1 ? T('Lohn für 1 Monat Kündigungsfrist {0}', chf(V.rest)) : T('Lohn für {0} Monate Kündigungsfrist {1}', fm(V.frist), chf(V.rest)));
        if (V.kosten) {
          ann.push(T('Gerichtskosten {0}', V.gk ? chf(V.gk) : T('keine (bis CHF 30’000)')));
          ann.push(T('Parteientschädigung {0}', chf(V.partei)));
          ann.push(T('eigene Anwaltskosten {0}', chf(V.anwalt)));
        } else ann.push(T('Anwalts- und Gerichtskosten nicht eingerechnet (Schlichtung ohne Parteientschädigung, bis CHF 30’000 Streitwert keine Gerichtskosten)'));
        if (V.p < 1) ann.push(T('geschätztes Verlustrisiko rund {0} %', Math.round(V.p * 100)));
        c.push({ text: T('Ein Vergleich bis rund {0} ist für die Arbeitgeberin im Mittel günstiger als ein Prozess.', chf5(V.oben)) + ' ' + (V.urteil ? V.urteil : ''), style: 'body', margin: [0, 6, 0, 2] });
        c.push({ text: T('Annahmen:') + ' ' + ann.join('; ') + '. ' + T('Lohn ist sozialversicherungspflichtig, eine gerichtlich festgesetzte Entschädigung nach Art. 336a bzw. 337c Abs. 3 OR nicht.'), style: 'small', color: C.muted });
      }
    }

    // Link zur Schätzung als QR-Code: Die Angaben stecken im Teil hinter «#», der nicht an den Server geht; Name und Sachverhalt sind nicht dabei
    var lnk = linkZurSchaetzung();
    if (lnk) c.push({ margin: [0, 8, 0, 0], columns: [
      { width: 62, qr: lnk, fit: 62, foreground: C.ink },
      { width: '*', margin: [8, 4, 0, 0], stack: [
        { text: T('Schätzung online öffnen und Angaben ändern'), bold: true, fontSize: 9.2 },
        { text: T('QR-Code scannen oder Link öffnen: Die Angaben zum Fall stecken im Link selbst und werden nicht bei HR Radar gespeichert. Name und Sachverhalt sind nicht enthalten.'), style: 'small', color: C.muted, margin: [0, 2, 0, 2] },
        { text: T('Zur Schätzung'), link: lnk, color: C.lila, fontSize: 8.5 }] }] });

    // 4. Prüfliste / Tipps (vor der Kündigung vor den Urteilen)
    var tp = empf(S, vor);
    function tipBlock() { return [sec(vor ? T('Empfehlung: So senkst du das Risiko') : T('Empfehlung: So gehst du jetzt vor')),
      { ul: tp.map(function (x) { return { text: [{ text: x.t + ': ', bold: true }, x.d], style: 'body', margin: [0, 0, 0, 5] }; }), markerColor: C.lila }]; }
    if (tp.length) c.push.apply(c, tipBlock());

    // Begründung und Urteile
    if (!S.null0) {
    c.push(sec(T('Begründung und ähnlichste Urteile')));
    var beg = gt
      ? T('Grundlage sind {0} von Hand geprüfte Urteile mit zugesprochener Genugtuung; Urteile zur gleichen Art der Verletzung und neuere Urteile zählen stärker.', S.n)
      : T('Der Kündigungscheck vergleicht den Fall mit {0} Urteilen mit bezifferter Entschädigung; am stärksten zählen die rund {1} Urteile mit den passendsten Umständen, neuere stärker als ältere.', S.n, S.eff) +
        (S.dj !== null || S.al !== null ? ' ' + T('Dienstjahre und Alter sind umgerechnet.') : '') + (S.tr ? ' ' + T('Treffsicherheit: {0} % der nachgerechneten Urteile lagen in der Spanne.', S.tr.spanne) : '');
    if (S.mv && S.mv.b) beg += ' ' + T('Mitverschulden: Abzug {0} % (Erfahrungswert).', Math.round(S.mv.a * 100) + '–' + Math.round(S.mv.b * 100));
    c.push({ text: beg, style: 'body', margin: [0, 0, 0, 5] });
    var tb = [[{ text: T('Urteil'), style: 'th' }, { text: T('Gericht, Jahr'), style: 'th' }, { text: gt ? T('Verletzung') : T('Merkmale'), style: 'th' }, { text: T('Zugesprochen'), style: 'th', alignment: 'right' }]];
    (S.top || []).slice(0, vor ? 3 : 4).forEach(function (u) {
      tb.push([{ text: u.r, link: u.u, color: C.lila, style: 'td' }, { text: u.g + ', ' + u.y + (u.z ? '' : (u.b ? ' ' + T('(BGer bestätigt)') : '')), style: 'td' },
        { text: gt ? (GK[u.k] || '–') : merkmale(u), style: 'td' }, { text: gt ? chf(u.b) : fm(u.m) + ' ' + ml(u.m), style: 'td', alignment: 'right', noWrap: true }]);
    });
    c.push({ table: { headerRows: 1, widths: [98, 100, '*', 58], body: tb }, layout: LAY });
    if (S.fe && S.fe.n) {
      var fe = S.fe, ft = T('In {0} veröffentlichten Urteilen zum Grund «{1}» hielt die fristlose Kündigung in {2} % der Fälle, über alle Gründe in {3} %.', fe.n, fe.lab, fe.p, fe.tp);
      if (fe.sub) ft += ' ' + T('{0}: {1} % ({2} Urteile).', fe.sub.lab, fe.sub.p, fe.sub.n);
      ft += ' ' + T('Die Quoten vergleichen die Gründe untereinander; vor Gericht kommen vor allem Grenzfälle. Die Ampel stützt sich auf die rechtliche Einstufung.');
      c.push({ text: T('Vergleichbare Urteile zur fristlosen Kündigung'), bold: true, fontSize: 10, margin: [0, 10, 0, 3] });
      c.push({ text: ft, style: 'body', margin: [0, 0, 0, 5] });
      var tf = [[{ text: T('Urteil'), style: 'th' }, { text: T('Gericht, Jahr'), style: 'th' }, { text: T('Merkmale'), style: 'th' }, { text: T('Ergebnis'), style: 'th', alignment: 'right' }]];
      (fe.top || []).slice(0, 4).forEach(function (x) {
        var mk = []; if (x[4] >= 0) mk.push(T('{0} Dienstjahre', fm(x[4]))); if (x[1] === 1) mk.push(T('vorher verwarnt')); if (x[2] === 0) mk.push(T('nur Verdacht')); if (x[3] === 1) mk.push(T('Kader oder Vertrauensstellung'));
        var url = x[9] ? 'https://entscheidsuche.ch/docs/' + x[9] : 'https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index.php?lang=de&type=simple_query&query_words=' + encodeURIComponent(x[7]) + '&top_subcollection_aza=all&from_date=&to_date=&x=0&y=0';
        tf.push([{ text: x[7], link: url, color: C.lila, style: 'td' }, { text: x[8] + ', ' + x[6], style: 'td' }, { text: mk.join(', ') || '–', style: 'td' }, { text: x[5] ? T('hielt') : T('hielt nicht'), style: 'td', alignment: 'right', noWrap: true }]);
      });
      c.push({ table: { headerRows: 1, widths: [98, 100, '*', 58], body: tf }, layout: LAY });
    }
    }



    // Anhang: Rechtsgrundlagen
    var gs = gesetze(S, vor);
    c.push({ text: T('Anhang: Rechtsgrundlagen'), style: 'h2', pageBreak: 'before', margin: [0, 0, 0, 4] });
    c.push({ text: T('Wortlaut nach Fedlex (OR Stand 1. Oktober 2026, GlG Stand 1. Juli 2020). Auslassungen sind mit […] gekennzeichnet.'), style: 'small', color: C.muted, margin: [0, 0, 0, 6] });
    var endnote = { text: T('Datengrundlage: veröffentlichte Urteile des Bundesgerichts (seit 2000) und kantonaler Rechtsmittelinstanzen (seit 1996), entscheidsuche.ch und opencaselaw.ch; Beträge, Dienstjahre und Alter von Hand geprüft; Datenstand {0}. Methode: {1}. Der Bericht wurde im Browser erstellt; die Falldaten wurden nicht an HR Radar übermittelt.', iso2ch(window.ES_STAND || ''), T('hr-radar.ch/urteile/statistik.html')), style: 'small', color: C.muted, margin: [0, 12, 0, 0] };
    gs.forEach(function (k) {
      var g = GESETZ[k]; if (!g) return;
      c.push({ stack: [{ text: g[0], bold: true, fontSize: 9.5, margin: [0, 6, 0, 2] }].concat(g[1].split('\n').map(function (p) { return { text: p, style: 'law' }; })), unbreakable: true });
    });
    endnote.margin = [0, 14, 0, 0]; c.push(endnote);

    return {
      pageSize: 'A4', pageMargins: [50, 40, 50, 50],
      pageBreakBefore: function (node) { return node.headlineLevel === 1 && node.startPosition && node.startPosition.top > 841 - 50 - 110; },
      info: { title: T('Risikoeinschätzung') + (M.name ? ' ' + M.name : ''), author: 'HR Radar', subject: T('Kündigungscheck'), creator: 'hr-radar.ch' },
      content: c,
      footer: function (cur, tot) {
        return { margin: [50, 16, 50, 0], columns: [
          { text: 'HR Radar · ' + T('Kündigungscheck') + ' · ' + T('Statistische Schätzung, keine Rechtsberatung'), style: 'foot' },
          { text: T('Seite {0} von {1}', cur, tot), style: 'foot', alignment: 'right', width: 80 }] };
      },
      defaultStyle: { font: 'Inter', fontSize: 9, color: C.ink, lineHeight: 1.28 },
      styles: {
        brand: { font: 'Display', fontSize: 12.5, bold: true }, brandsub: { fontSize: 7.6, color: C.muted }, meta: { fontSize: 7.6, color: C.muted },
        eyebrow: { fontSize: 7.4, bold: true, color: C.lila, characterSpacing: 1.2 },
        h1: { font: 'Display', fontSize: 21, bold: true, lineHeight: 1.1 }, sub: { fontSize: 10, color: C.muted },
        h2: { font: 'Display', fontSize: 12.5, bold: false, color: C.ink },
        colh: { fontSize: 7.2, bold: true, color: C.muted, characterSpacing: 0.6, margin: [0, 0, 0, 2] },
        k: { fontSize: 8.2, color: C.muted }, v: { fontSize: 8.8 }, body: { fontSize: 9 }, small: { fontSize: 7.8, lineHeight: 1.3 },
        th: { fontSize: 7.6, color: C.muted, bold: true }, td: { fontSize: 8.3 },
        kpil: { fontSize: 7.6, color: C.muted }, kpiv: { font: 'Display', fontSize: 13, bold: true, margin: [0, 2, 0, 1] }, kpis: { fontSize: 7.4, color: C.muted },
        law: { fontSize: 8.4, margin: [0, 0, 0, 2] }, foot: { fontSize: 7, color: C.muted }
      }
    };
  }

  function dateiname(M) {
    var n = (M.name || T('Fall')).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40);
    var d = new Date();
    return 'HR-Radar_' + T('Risikoeinschaetzung') + '_' + n + '_' + d.getFullYear() + ('0' + (d.getMonth() + 1)).slice(-2) + ('0' + d.getDate()).slice(-2) + '.pdf';
  }

  function berichtSenden(ev) {
    ev.preventDefault();
    if (window.esHashJetzt) window.esHashJetzt();
    var S = window.ES_LAST;
    if (!S) { setStatus(T('Bitte zuerst oben eine Schätzung berechnen.')); return; }
    function val(id) { var el = $(id); return el ? (el.value || '').trim() : ''; }
    var M = { name: val('es-b-name'), fkt: val('es-b-fkt'), firma: val('es-b-firma'), datum: val('es-b-datum'), von: val('es-b-von'), sv: val('es-b-sv'), modus: modus() };
    var mail = ($('es-b-mail').value || '').trim(), schon = nlSchon();
    var fehl = [];
    if (!schon && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail)) fehl.push(T('gültige E-Mail-Adresse'));
    if (!schon && !$('es-b-nl').checked) fehl.push(T('Einverständnis zum Newsletter'));
    if (!$('es-b-ok').checked) fehl.push(T('Bestätigung, dass es keine Rechtsberatung ist'));
    if (fehl.length) { setStatus(T('Bitte noch ergänzen: {0}.', fehl.join(', '))); return; }
    var V = S.art !== 'gt' ? vgCalc(S, $('es-vg-res') ? vgInputs() : { frist: null, anwalt: null, partei: null, gk: null, angebot: null }) : null;
    setStatus(T('PDF wird erstellt …'), true);
    var nl = schon ? Promise.resolve() : nlAnmelden(mail);
    if (!schon) { try { localStorage.setItem('hrr_nl', '1'); } catch (e) { } }
    ladePdfmake().then(function () {
      return new Promise(function (ok) { window.pdfMake.createPdf(baueDoc(S, V, M), null, PDF_FONTS).download(dateiname(M), ok); setTimeout(ok, 3000); });
    }).then(function () {
      setStatus(schon ? T('Fertig: Das PDF wurde heruntergeladen.') : T('Fertig: Das PDF wurde heruntergeladen. Bitte bestätige noch deine Newsletter-Anmeldung im E-Mail, das du gleich erhältst.'), true);
      if (window.goatcounter && window.goatcounter.count) { try { window.goatcounter.count({ path: 'schaetzer-pdf' + (LANG === 'de' ? '' : '-' + LANG), title: 'Kündigungscheck: PDF heruntergeladen (' + LANG.toUpperCase() + ')', event: true }); } catch (e) { } }
      return nl;
    }).then(function () {
      // Weiter zur Dankesseite; der Hash trägt die Schätzung mit, damit man zurückkommt
      setTimeout(function () { location.href = UP + 'rechner/danke.html' + (schon ? '' : '?nl=1') + location.hash; }, 1200);
    }).catch(function () { setStatus(T('Das PDF konnte nicht erstellt werden. Bitte lade die Seite neu und versuche es nochmals.')); });
  }

  window.esNach = function () {
    var S = window.ES_LAST;
    if (modus() === 'vor') vorRender(S); else { vgRender(S); chip(S && S.art !== 'gt' ? ampel(S, S.lohn ? vgCalc(S, { frist: null, anwalt: null, partei: null, gk: null, angebot: null }) : null, false) : null); }
    empfRender(S);
    var tv = $('es-t-vg'); if (tv) tv.textContent = modus() === 'vor' ? T('Risikoanalyse') : T('Vergleich');
    if (window.esUmschalten) window.esUmschalten();
  };
  document.addEventListener('DOMContentLoaded', function () {
    var f = $('es-bf');
    if (f) f.addEventListener('submit', berichtSenden);
    try { if (localStorage.getItem('hrr_nl') === '1') { var sr = document.querySelector('input[name=es-b-nlw][value=schon]'); if (sr) sr.checked = true; } } catch (e) { }
    [].forEach.call(document.querySelectorAll('input[name=es-b-nlw]'), function (r) { r.addEventListener('change', nlWahl); });
    nlWahl();
    var modi = document.querySelectorAll('input[name=es-modus]');
    var umschalten = function () {
      var vor = modus() === 'vor';
      var h = $('es-b-h'); if (h) h.textContent = T('Empfehlung und Bericht');
      var l = $('es-b-datum-l'); if (l) l.textContent = vor ? T('Geplantes Kündigungsdatum') : T('Datum der Kündigung');
      var t = $('es-b-sv'); if (t) t.placeholder = vor ? T('Warum soll gekündigt werden, und was ist bisher passiert (Gespräche, Verwarnungen, Absenzen, Forderungen der Person)?') : T('Was ist passiert, warum wurde gekündigt, und wie lief die Kündigung ab (Gespräch, Verwarnungen, Fristen)?');
    };
    [].forEach.call(modi, function (r) { r.addEventListener('change', function () { umschalten(); if (window.ES_LAST) window.esNach(); }); });
    umschalten();
    window.esUmschalten = umschalten;
    var sv = $('es-b-sv'), cnt = $('es-b-svn');
    if (sv && cnt) sv.addEventListener('input', function () { cnt.textContent = sv.value.length; });
  });
  window.esMerken = merken;
  window.esBericht = { vgCalc: vgCalc, baueDoc: baueDoc, stufe: stufe, empf: empf };
})();
