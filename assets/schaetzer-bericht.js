/* Kündigungskosten-Schätzer: Vergleichsrechnung und PDF-Kurzbericht (HR Radar).
   Das PDF entsteht vollständig im Browser (pdfmake). Übermittelt wird nur die E-Mail-Adresse
   an das Newsletter-Formular. Falldaten verlassen das Gerät nicht. */
(function () {
  'use strict';
  var UP = window.ES_UP || '../';
  var ART = {
    '336a': 'Missbräuchliche Kündigung (Art. 336 und 336a OR)',
    '337c': 'Ungerechtfertigte fristlose Kündigung (Art. 337c OR)',
    'glg': 'Diskriminierende Kündigung (Art. 5 GlG)',
    'gt': 'Persönlichkeitsverletzung oder Mobbing: Genugtuung (Art. 328 und 49 OR)'
  };
  var ARTK = { '336a': 'Missbräuchliche Kündigung', '337c': 'Ungerechtfertigte fristlose Kündigung', 'glg': 'Diskriminierende Kündigung' };
  var FK = { rache: 'Rachekündigung', krankheit: 'Krankheit', schwanger: 'Schwangerschaft', gewerkschaft: 'Gewerkschaft oder Personalvertretung',
    persoenlichkeit: 'Persönlichkeitsverletzung', verdacht: 'unbewiesener Verdacht', anhoerung: 'ohne Anhörung oder Verwarnung', mitverschulden: 'Mitverschulden' };
  var GK = { mobbing: 'Mobbing oder sexuelle Belästigung', ruf: 'Rufschädigung oder ungerechtfertigter Verdacht', diskrim: 'Diskriminierung', andere: 'verletzende Kündigung oder andere Verletzung der Fürsorgepflicht' };
  var MV = { '0': 'keines', '0-0.2': 'leicht (Abzug 0–20 %)', '0.2-0.5': 'erheblich (Abzug 20–50 %)', '0.5-1': 'schwer (Abzug 50–100 %)' };

  function $(id) { return document.getElementById(id); }
  function r2(x) { return Math.round(x * 2) / 2; }
  function fm(x) { return r2(x).toString().replace('.', ','); }
  function ml(x) { return r2(x) === 1 ? 'Monatslohn' : 'Monatslöhne'; }
  function grp(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '’'); }
  function chf(x) { return 'CHF ' + grp(Math.round(x / 100) * 100); }
  function chf5(x) { return 'CHF ' + grp(Math.round(x / 500) * 500); }
  function chfR(a, b) { return 'CHF ' + grp(Math.round(a / 500) * 500) + '–' + grp(Math.round(b / 500) * 500); }
  function numv(id) { var el = $(id); if (!el) return null; var v = parseFloat((el.value || '').replace(/[’' ]/g, '').replace(',', '.')); return isNaN(v) ? null : v; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function mvKey(mv) { if (!mv || !mv.b) return '0'; return (mv.a === 0 ? '0' : String(mv.a)) + '-' + String(mv.b); }

  /* ---------- Vergleichsrechnung ---------- */
  function fristDefault(dj) { if (dj === null || dj === undefined) return 2; return dj < 1 ? 1 : (dj < 9 ? 2 : 3); }
  function chanceP(S) {
    var A = window.US_AUS || {};
    if (S.art === '336a' || S.art === '337c') return S.au ? { p: 1 - S.au.nichts / 100, nichts: S.au.nichts, quelle: '' } : { p: 1, nichts: 0, quelle: 'keine' };
    if (S.art === 'glg' && A['336a']) return { p: 1 - A['336a'].nichts / 100, nichts: A['336a'].nichts, quelle: 'Für diskriminierende Kündigungen wird ersatzweise der Wert für missbräuchliche Kündigungen verwendet.' };
    return { p: 1, nichts: 0, quelle: 'keine' };
  }
  function vgCalc(S, inp) {
    if (!S || S.art === 'gt' || !S.lohn) return null;
    var mlohn = S.lohn * (S.fak13 || 1);
    var frist = S.art === '337c' ? (inp.frist === null ? fristDefault(S.dj) : inp.frist) : 0;
    var rest = frist * mlohn;
    var sw = 6 * mlohn + rest;
    var gk = inp.gk === null ? (sw > 30000 ? 3000 : 0) : inp.gk;
    var anwalt = inp.anwalt === null ? 8000 : inp.anwalt;
    var partei = inp.partei === null ? 5000 : inp.partei;
    var ch = chanceP(S);
    var komp = { lo: S.lo * mlohn, med: S.med * mlohn, hi: S.hi * mlohn };
    var verl = {}, erw = {};
    ['lo', 'med', 'hi'].forEach(function (k) { verl[k] = komp[k] + rest + gk + partei + anwalt; erw[k] = ch.p * (komp[k] + rest + gk + partei) + anwalt; });
    var oben = erw.med;
    var unten = ch.p * (komp.lo + rest);
    var res = { mlohn: mlohn, frist: frist, rest: rest, sw: sw, gk: gk, anwalt: anwalt, partei: partei, p: ch.p, nichts: ch.nichts, quelle: ch.quelle,
      komp: komp, verl: verl, erw: erw, oben: oben, unten: Math.min(unten, oben), angebot: inp.angebot };
    if (inp.angebot !== null && inp.angebot > 0) {
      res.urteil = inp.angebot <= oben
        ? 'Der Betrag von ' + chf(inp.angebot) + ' liegt unter den erwarteten Kosten eines Prozesses von rund ' + chf5(oben) + '. Ein Vergleich in dieser Höhe ist für die Arbeitgeberin im Mittel wirtschaftlich günstiger als ein Prozess.'
        : 'Der Betrag von ' + chf(inp.angebot) + ' liegt über den erwarteten Kosten eines Prozesses von rund ' + chf5(oben) + '. Rein rechnerisch wäre ein Prozess im Mittel günstiger, sofern die Annahmen zutreffen. Zu bedenken sind aber Zeitaufwand, Unsicherheit und Reputation.';
    }
    return res;
  }
  function vgInputs() {
    return { frist: numv('vg-frist'), anwalt: numv('vg-anwalt'), partei: numv('vg-partei'), gk: numv('vg-gk'), angebot: numv('vg-angebot') };
  }

  function vgRender(S) {
    var box = $('es-vg');
    if (box) box.remove();
    var out = $('es-out');
    if (!out || !S) return;
    var res = out.querySelector('.es-result');
    box = document.createElement('section');
    box.id = 'es-vg';
    box.className = 'es-vg';
    if (S.art === 'gt') {
      box.innerHTML = '<h3>Lohnt sich ein Vergleich?</h3><p class="es-vg-note">Für die Genugtuung gibt es keine Auswertung zur Erfolgschance vor Gericht. Die Vergleichsrechnung steht deshalb nur für Kündigungen zur Verfügung. Der PDF-Bericht unten enthält die Spanne und die ähnlichsten Urteile.</p>';
    } else if (!S.lohn) {
      box.innerHTML = '<h3>Lohnt sich ein Vergleich?</h3><p class="es-vg-note">Gib oben den <b>Monatslohn</b> ein und schätze neu. Dann rechnet der Schätzer aus, bis zu welchem Betrag ein Vergleich wirtschaftlich günstiger ist als ein Prozess.</p>';
    } else {
      var d = vgCalc(S, { frist: null, anwalt: null, partei: null, gk: null, angebot: null });
      box.innerHTML = '<h3>Lohnt sich ein Vergleich?</h3>' +
        '<p class="es-vg-note">Die Rechnung vergleicht einen Vergleich mit den erwarteten Kosten eines Prozesses.</p>' +
        '<div id="es-vg-res" class="es-vg-res"></div>' +
        '<details class="es-vg-ann"><summary>Annahmen anpassen und Angebot prüfen</summary>' +
        '<div class="calc-grid es-vg-grid">' +
        (S.art === '337c' ? '<div class="field"><label for="vg-frist">Nicht eingehaltene Kündigungsfrist (Monate)</label><input id="vg-frist" type="number" min="0" max="12" step="0.5" value="' + d.frist + '"><small>Lohn bis zum Ende der ordentlichen Frist (Art. 337c Abs. 1 OR)</small></div>' : '') +
        '<div class="field"><label for="vg-anwalt">Eigene Anwaltskosten bis zum Urteil (CHF)</label><input id="vg-anwalt" type="number" min="0" step="500" value="' + d.anwalt + '"><small>Annahme, bitte anpassen</small></div>' +
        '<div class="field"><label for="vg-partei">Parteientschädigung an die Gegenseite, falls verloren (CHF)</label><input id="vg-partei" type="number" min="0" step="500" value="' + d.partei + '"><small>je nach Kanton und Aufwand</small></div>' +
        '<div class="field"><label for="vg-gk">Gerichtskosten, falls verloren (CHF)</label><input id="vg-gk" type="number" min="0" step="500" value="' + d.gk + '"><small>bis CHF 30’000 Streitwert keine (Art. 114 ZPO)</small></div>' +
        '<div class="field"><label for="vg-angebot">Angebot oder Forderung prüfen (CHF)</label><input id="vg-angebot" type="number" min="0" step="500" placeholder="freiwillig"><small>z.B. die Forderung der Gegenseite</small></div>' +
        '</div></details>';
    }
    if (res && res.nextSibling) out.insertBefore(box, res.nextSibling); else out.appendChild(box);
    if (S.art !== 'gt' && S.lohn) {
      var upd = function () { vgShow(S); };
      [].forEach.call(box.querySelectorAll('input'), function (i) { i.addEventListener('input', upd); });
      vgShow(S);
    }
  }
  function vgShow(S) {
    var d = vgCalc(S, vgInputs());
    var el = $('es-vg-res');
    if (!el || !d) return;
    var h = '<div class="es-vg-kpis">' +
      '<div><span>Wirtschaftlich sinnvoller Vergleich</span><b>' + chfR(d.unten, d.oben) + '</b></div>' +
      '<div><span>Erwartete Kosten eines Prozesses</span><b>' + chf5(d.oben) + '</b></div>' +
      '<div><span>Falls der Prozess verloren geht</span><b>' + chfR(d.verl.lo, d.verl.hi) + '</b></div></div>';
    h += '<p class="es-vg-txt">Bis rund <b>' + chf5(d.oben) + '</b> ist ein Vergleich für die Arbeitgeberin im Mittel günstiger als ein Prozess. ' +
      (d.nichts ? 'Eingerechnet ist, dass Gerichte in rund ' + d.nichts + ' % der vergleichbaren Fälle nichts zusprechen. ' : '') +
      'Die eigenen Anwaltskosten fallen bei einem Prozess in jedem Fall an. Ein Einstieg in die Verhandlung im unteren Bereich, um ' + chf5(d.unten) + ', ist realistisch.</p>';
    if (d.urteil) h += '<p class="es-vg-urteil">' + esc(d.urteil) + '</p>';
    h += '<p class="es-vg-note">Nicht eingerechnet: Zeitaufwand, Verfahrensdauer und Reputation. Lohn für die Kündigungsfrist unterliegt den Sozialversicherungsbeiträgen, eine gerichtlich festgesetzte Entschädigung nach Art. 336a oder 337c Abs. 3 OR nicht. Bei einem Vergleich gilt das nur, wenn die Entschädigung klar ausgewiesen ist.</p>';
    el.innerHTML = h;
  }

  /* ---------- Formular Kurzbericht ---------- */
  function setStatus(t, ok) { var s = $('es-b-status'); if (s) { s.textContent = t; s.className = 'es-b-status' + (ok ? ' ok' : (t ? ' err' : '')); } }
  function nlAnmelden(mail) {
    var f = $('es-b-nlf');
    if (!f) return;
    f.querySelector('input[name=EMAIL]').value = mail;
    try { f.submit(); } catch (e) { /* Anmeldung ist optionaler Nebenschritt */ }
  }
  var pdfLaden = null;
  function ladePdfmake() {
    if (window.pdfMake && window.pdfMake.vfs) return Promise.resolve();
    if (pdfLaden) return pdfLaden;
    function sc(src) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
    pdfLaden = sc(UP + 'assets/vendor/pdfmake.min.js').then(function () { return sc(UP + 'assets/vendor/vfs_fonts.js'); });
    return pdfLaden;
  }

  /* ---------- PDF ---------- */
  var C = { ink: '#2b2540', muted: '#6b6580', line: '#e6e1ef', lila: '#5a46d6', lilab: '#efebff', coral: '#ff6f59', sun: '#fff4d1', mint: '#e3f6ec', green: '#1f8a62' };
  function dstr(d) { return ('0' + d.getDate()).slice(-2) + '.' + ('0' + (d.getMonth() + 1)).slice(-2) + '.' + d.getFullYear(); }
  function iso2ch(v) { if (!v) return ''; var p = v.split('-'); return p.length === 3 ? p[2] + '.' + p[1] + '.' + p[0] : v; }
  function plain(html) { var t = document.createElement('div'); t.innerHTML = (html || '').replace(/<\/p>/g, '\n'); return (t.textContent || '').trim(); }

  function fallText(c, S) {
    if (S.art === 'gt') return 'Genugtuung wegen ' + (GK[c.k] || 'Persönlichkeitsverletzung') + ': ' + chf(c.b) + ' zugesprochen.';
    var t = (ARTK[c.a] || 'Kündigung');
    var p = [];
    if (c.d !== null && c.d !== undefined) p.push('nach ' + fm(c.d) + (r2(c.d) === 1 ? ' Dienstjahr' : ' Dienstjahren'));
    if (c.al) p.push('Person ' + c.al + ' Jahre alt');
    t += p.length ? ' ' + p.join(', ') : '';
    var f = (c.f || []).filter(function (k) { return k !== 'mitverschulden'; }).map(function (k) { return FK[k] || k; });
    if (f.length) t += '; Umstände: ' + f.join(', ');
    t += '. Zugesprochen: ' + fm(c.m) + ' ' + ml(c.m);
    if (Math.abs(c.v - c.m) >= 0.25) t += ' (auf diesen Fall umgerechnet: ' + fm(c.v) + ')';
    t += '.';
    if (c.z) t += ' Urteil des Bundesgerichts.'; else if (c.b) t += ' Vom Bundesgericht bestätigt.';
    return t;
  }

  function tipps(S) {
    var t = [], fac = S.fac || [];
    if (S.art === '337c') t.push('Fristlos nur bei einer schweren Verfehlung oder nach einer Verwarnung kündigen, und innert weniger Arbeitstage, nachdem der Grund bekannt ist. Im Zweifel ist eine ordentliche Kündigung mit Freistellung oft günstiger.');
    if (fac.indexOf('anhoerung') >= 0) t.push('Vor einer Kündigung die Person anhören und bei Leistungs- oder Verhaltensmängeln schriftlich verwarnen. Eine brüske Kündigung ohne Gespräch erhöht die Entschädigung.');
    if (fac.indexOf('verdacht') >= 0) t.push('Vorwürfe vor der Kündigung sorgfältig abklären, Beweise sichern und die Person anhören. Ein unbewiesener Vorwurf, etwa eines Diebstahls, erhöht das Risiko deutlich.');
    if (fac.indexOf('rache') >= 0) t.push('Kündigungen kurz nach einer berechtigten Forderung (Lohn, Überstunden, Beschwerde) gelten schnell als Rachekündigung. Den sachlichen Grund und seinen zeitlichen Ablauf dokumentieren.');
    if (fac.indexOf('krankheit') >= 0) t.push('Sperrfristen prüfen (Art. 336c OR). Eine Kündigung wegen Krankheit ist nicht per se missbräuchlich, aber heikel, wenn die Arbeitsleistung nicht beeinträchtigt war.');
    if (fac.indexOf('schwanger') >= 0 || S.art === 'glg') t.push('Während der Schwangerschaft und 16 Wochen nach der Geburt ist eine Kündigung durch die Arbeitgeberin nichtig (Art. 336c OR). Das Diskriminierungsverbot nach dem Gleichstellungsgesetz gilt auch bei der Begründung.');
    if (fac.indexOf('gewerkschaft') >= 0) t.push('Gewerkschaftliche Tätigkeit und die Funktion als Personalvertretung sind besonders geschützt (Art. 336 Abs. 2 OR). Nur mit einem klar dokumentierten, davon unabhängigen Grund kündigen.');
    if (fac.indexOf('persoenlichkeit') >= 0 || S.art === 'gt') t.push('Konflikte und Mobbingvorwürfe vor einer Kündigung abklären, etwa mit einer internen Untersuchung, und die Fürsorgepflicht wahrnehmen (Art. 328 OR).');
    if (S.al !== null && S.al >= 55 && S.dj !== null && S.dj >= 10) t.push('Bei älteren Mitarbeitenden mit langer Dienstzeit gilt eine erhöhte Fürsorgepflicht: rechtzeitig informieren, anhören und mildere Lösungen prüfen.');
    t.push('Im Streitfall ist ein Vergleich vor der Schlichtungsbehörde oft günstiger als ein Urteil. Die Vergleichsrechnung in diesem Bericht hilft bei der Verhandlung.');
    return t;
  }

  function h2(t) { return { text: t, style: 'h2', margin: [0, 16, 0, 6], headlineLevel: 1 }; }
  function kv(rows) {
    return { table: { widths: [150, '*'], body: rows.map(function (r) { return [{ text: r[0], style: 'k' }, { text: r[1] || '–', style: 'v' }]; }) },
      layout: { hLineWidth: function () { return 0.5; }, vLineWidth: function () { return 0; }, hLineColor: function () { return C.line; }, paddingTop: function () { return 4; }, paddingBottom: function () { return 4; } } };
  }
  function kpi(label, value, sub, fill) {
    return { table: { dontBreakRows: true, widths: ['*'], body: [[{ stack: [{ text: label, style: 'kpil' }, { text: value, style: 'kpiv' }, sub ? { text: sub, style: 'kpis' } : ''], fillColor: fill || C.lilab, margin: [8, 7, 8, 7] }]] }, layout: 'noBorders' };
  }

  function baueDoc(S, V, M) {
    var jetzt = new Date();
    var ref = 'HRR-' + jetzt.getFullYear() + ('0' + (jetzt.getMonth() + 1)).slice(-2) + ('0' + jetzt.getDate()).slice(-2) + '-' + Math.random().toString(16).slice(2, 6).toUpperCase();
    var zeit = dstr(jetzt) + ', ' + ('0' + jetzt.getHours()).slice(-2) + ':' + ('0' + jetzt.getMinutes()).slice(-2) + ' Uhr';
    var gt = S.art === 'gt';
    var c = [];

    // Kopf
    c.push({ columns: [
      { width: 34, svg: window.ES_LOGO || '<svg viewBox="0 0 40 40"></svg>', fit: [34, 34] },
      { width: '*', stack: [{ text: 'HR Radar', style: 'brand' }, { text: 'Kündigungskosten-Schätzer · hr-radar.ch', style: 'brandsub' }], margin: [8, 2, 0, 0] },
      { width: 'auto', stack: [{ text: 'Abfrage vom ' + zeit, style: 'meta', alignment: 'right' }, { text: 'Referenz ' + ref, style: 'meta', alignment: 'right' }], margin: [0, 4, 0, 0] }
    ] });
    c.push({ canvas: [{ type: 'rect', x: 0, y: 0, w: 495, h: 3, color: C.lila }], margin: [0, 10, 0, 14] });
    c.push({ text: gt ? 'Risikoeinschätzung Genugtuung' : 'Risikoeinschätzung Kündigung', style: 'h1' });
    c.push({ text: (M.name ? M.name + (M.fkt ? ', ' + M.fkt : '') : '') + (M.firma ? ' · ' + M.firma : ''), style: 'sub', margin: [0, 2, 0, 10] });
    c.push({ table: { widths: ['*'], body: [[{ text: [{ text: 'Wichtig: ', bold: true }, 'Dieser Bericht ist eine statistische Schätzung anhand veröffentlichter Schweizer Gerichtsurteile. Er ist keine Rechtsberatung und ersetzt keine Beurteilung des Einzelfalls durch eine Fachperson. Gerichte entscheiden nach Ermessen und unter Würdigung aller Umstände; das Ergebnis im konkreten Fall kann deutlich abweichen.'], fillColor: C.sun, margin: [10, 8, 10, 8], style: 'small' }]] }, layout: 'noBorders' });

    // Angaben
    c.push(h2('1. Angaben zum Fall'));
    var rows = [['Betroffene Person', M.name], ['Funktion', M.fkt], ['Arbeitgeber', M.firma], ['Datum der Kündigung', iso2ch(M.datum)], ['Art des Falls', ART[S.art]]];
    if (!gt) {
      rows.push(['Dienstjahre', S.dj !== null ? fm(S.dj) : 'nicht angegeben']);
      rows.push(['Alter bei der Kündigung', S.al !== null ? S.al + ' Jahre' : 'nicht angegeben']);
      rows.push(['Monatslohn brutto', S.lohn ? chf(S.lohn) + (S.fak13 > 1 ? ' (mit 13. Monatslohn)' : '') : 'nicht angegeben']);
      var f = (S.fac || []).map(function (k) { return FK[k] || k; });
      rows.push(['Umstände', f.length ? f.join(', ') : 'keine angegeben']);
    } else {
      rows.push(['Art der Verletzung', GK[S.k] || '–']);
    }
    rows.push(['Mitverschulden', MV[mvKey(S.mv)] || 'keines']);
    rows.push(['Erstellt von', M.von]);
    c.push(kv(rows));
    c.push(h2('2. Sachverhalt'));
    c.push({ text: M.sv, style: 'body' });

    // Ergebnis
    c.push(h2('3. Ergebnis der Schätzung'));
    if (gt) {
      c.push({ columns: [kpi('Übliche Spanne', chfR(S.lo, S.hi), 'mittlere Hälfte der Urteile'), { width: 10, text: '' }, kpi('Am häufigsten', 'rund ' + chf5(S.med), 'Genugtuung in Franken')] });
    } else {
      var m = S.lohn ? S.lohn * (S.fak13 || 1) : 0;
      c.push({ columns: [
        kpi('Übliche Spanne', fm(S.lo) + '–' + fm(S.hi) + ' ' + ml(S.hi), m ? chf(S.lo * m) + ' – ' + chf(S.hi * m) : 'mittlere Hälfte der ähnlichsten Urteile'),
        { width: 10, text: '' },
        kpi('Am häufigsten', 'rund ' + fm(S.med) + ' ' + ml(S.med), m ? '≈ ' + chf(S.med * m) : ''),
        { width: 10, text: '' },
        kpi(S.au ? 'Gericht spricht nichts zu' : 'Maximum nach Gesetz', S.au ? 'in rund ' + S.au.nichts + ' %' : '6 Monatslöhne', S.au ? (S.art === '336a' ? 'Kündigung nicht missbräuchlich' : 'fristlose Kündigung gerechtfertigt') : '', S.au ? C.mint : C.lilab)
      ] });
      if (S.au) {
        var ev = r2(S.med * (1 - S.au.nichts / 100));
        c.push({ text: 'Rechnet man das Risiko ein, dass ein Gericht nichts zuspricht, entspricht die Entschädigung im Mittel rund ' + fm(ev) + ' ' + ml(ev) + (m ? ' (≈ ' + chf(ev * m) + ')' : '') + '. Die Spanne oben gilt für den Fall, dass das Gericht der gekündigten Person recht gibt.', style: 'body', margin: [0, 8, 0, 0] });
      }
    }

    // Vergleich
    if (!gt) {
      c.push(h2('4. Vergleich oder Prozess?'));
      if (!V) {
        c.push({ text: 'Ohne Angabe des Monatslohns lässt sich die Vergleichsrechnung nicht in Franken erstellen. Gib im Schätzer den Monatslohn ein, um sie in den Bericht aufzunehmen.', style: 'body' });
      } else {
        c.push({ columns: [kpi('Wirtschaftlich sinnvoller Vergleich', chfR(V.unten, V.oben), 'Einstieg im unteren Bereich realistisch', C.mint), { width: 10, text: '' }, kpi('Erwartete Kosten eines Prozesses', chf5(V.oben), 'gewichtet mit der Erfolgschance'), { width: 10, text: '' }, kpi('Falls der Prozess verloren geht', chfR(V.verl.lo, V.verl.hi), 'inkl. Anwalts- und Gerichtskosten', C.sun)] });
        var vr = [['Entschädigung (Spanne)', chf(V.komp.lo) + ' – ' + chf(V.komp.hi) + ', am häufigsten ' + chf(V.komp.med)]];
        if (S.art === '337c') vr.push(['Lohn bis Ende der Kündigungsfrist', fm(V.frist) + ' Monate: ' + chf(V.rest) + ' (abzüglich anderweitigem Verdienst)']);
        vr.push(['Gerichtskosten, falls verloren', V.gk ? chf(V.gk) : 'keine (Streitwert bis CHF 30’000, Art. 114 ZPO)']);
        vr.push(['Parteientschädigung, falls verloren', chf(V.partei) + ' (Annahme)']);
        vr.push(['Eigene Anwaltskosten', chf(V.anwalt) + ' (Annahme, fallen bei einem Prozess immer an)']);
        vr.push(['Chance, dass das Gericht nichts zuspricht', V.nichts ? 'rund ' + V.nichts + ' % der vergleichbaren Urteile' : 'nicht ausgewertet']);
        if (V.angebot) vr.push(['Geprüfter Betrag', chf(V.angebot)]);
        c.push({ text: '', margin: [0, 6, 0, 0] });
        c.push(kv(vr));
        c.push({ text: 'Bis rund ' + chf5(V.oben) + ' ist ein Vergleich für die Arbeitgeberin im Mittel günstiger als ein Prozess. ' + (V.urteil ? V.urteil + ' ' : '') + (V.quelle && V.quelle !== 'keine' ? V.quelle + ' ' : ''), style: 'body', margin: [0, 8, 0, 0] });
        c.push({ text: 'Nicht eingerechnet sind Zeitaufwand, Verfahrensdauer und Reputation. Lohn für die Kündigungsfrist unterliegt den Sozialversicherungsbeiträgen, eine gerichtlich festgesetzte Entschädigung nach Art. 336a oder 337c Abs. 3 OR nicht; bei einem Vergleich nur, wenn die Entschädigung klar ausgewiesen ist.', style: 'small', color: C.muted, margin: [0, 6, 0, 0] });
      }
    }

    // Begründung
    var n = gt ? 5 : 5;
    c.push(h2((gt ? '4' : '5') + '. Begründung'));
    var beg = [];
    if (gt) {
      beg.push('Grundlage sind ' + S.n + ' von Hand geprüfte Urteile des Bundesgerichts und kantonaler Gerichte, in denen eine Genugtuung zugesprochen wurde. Am stärksten zählen die Urteile zur gleichen Art der Verletzung; neuere Urteile zählen mehr als ältere.');
      beg.push('Eine Genugtuung gibt es nur bei einer schweren Verletzung der Persönlichkeit. War auch die Kündigung missbräuchlich, gilt die Entschädigung dafür einen Teil der Genugtuung bereits ab.');
    } else {
      beg.push('Der Schätzer vergleicht die Angaben mit ' + S.n + ' veröffentlichten Urteilen mit bezifferter Entschädigung. Am stärksten zählen die rund ' + S.eff + ' ähnlichsten: Je näher ein Urteil bei Dienstjahren, Alter und Umständen liegt und je neuer es ist, desto mehr Gewicht hat es.');
      if (S.dj !== null || S.al !== null) beg.push('Dienstjahre und Alter sind eingerechnet. Das Bundesgericht nennt beides ausdrücklich als Kriterien; Urteile mit weniger Dienstjahren oder jüngeren Personen werden auf diesen Fall hochgerechnet, solche mit mehr heruntergerechnet.');
      if ((S.fac || []).length) beg.push('Berücksichtigt sind die angegebenen Umstände (' + S.fac.map(function (k) { return FK[k] || k; }).join(', ') + '). Urteile mit denselben Umständen erhalten mehr Gewicht.');
      if (S.tr) beg.push('Treffsicherheit: Rechnet man den Schätzer für jedes Urteil nach, ohne dieses Urteil zu kennen, lag der tatsächliche Betrag in ' + S.tr.spanne + ' % der Fälle in der angegebenen Spanne; der wahrscheinlichste Wert lag im Mittel ' + String(S.tr.abw).replace('.', ',') + ' Monatslöhne daneben.');
      var exT = plain(S.ex); if (exT) beg.push(exT);
    }
    if (S.mv && S.mv.b) beg.push('Mitverschulden: Abzug von ' + Math.round(S.mv.a * 100) + ' bis ' + Math.round(S.mv.b * 100) + ' %. Die Spanne deckt diesen ganzen Bereich ab. Das ist ein Erfahrungswert, nicht aus den Urteilen berechnet.');
    beg.forEach(function (t) { c.push({ text: t, style: 'body', margin: [0, 0, 0, 5] }); });

    // Urteile
    c.push(h2((gt ? '5' : '6') + '. Die ähnlichsten Urteile'));
    var ul = (S.top || []).map(function (u) {
      return { stack: [
        { text: [{ text: u.r, bold: true, link: u.u, color: C.lila }, { text: '  ' + u.g + ', ' + u.y, color: C.muted }], style: 'body' },
        { text: fallText(u, S), style: 'body', margin: [0, 1, 0, 6] }
      ] };
    });
    c.push({ ul: ul, markerColor: C.lila });
    c.push({ text: 'Die Kurzbeschreibungen fassen die ausgewerteten Merkmale der Urteile zusammen. Den vollständigen Entscheid öffnest du über den Link bei der Urteilsnummer.', style: 'small', color: C.muted });

    // Tipps
    c.push(h2((gt ? '6' : '7') + '. So senkt die Arbeitgeberin das Risiko'));
    c.push({ ul: tipps(S).map(function (t) { return { text: t, style: 'body', margin: [0, 0, 0, 4] }; }), markerColor: C.coral });

    // Methodik
    c.push(h2('Methodik und Hinweise'));
    c.push({ text: 'Datengrundlage: veröffentlichte Urteile des Bundesgerichts (seit 2000) und der kantonalen Rechtsmittelinstanzen (seit 1996) aus entscheidsuche.ch und opencaselaw.ch, ohne kantonale Urteile, die das Bundesgericht aufgehoben hat. Die Beträge, Dienstjahre und Altersangaben wurden von Hand geprüft. Neuere Urteile zählen stärker: Ein zehn Jahre altes Urteil hat halb so viel Gewicht wie ein aktuelles. Datenstand: ' + iso2ch(window.ES_STAND || '') + '. Methode und alle Zahlen: hr-radar.ch/urteile/statistik.html', style: 'small' });
    c.push({ text: 'Dieser Bericht wurde im Browser erstellt; die Angaben zum Fall wurden nicht an HR Radar übermittelt. Er stellt keine Rechtsberatung dar. Für eine verbindliche Beurteilung wende dich an eine Fachperson für Arbeitsrecht oder an deinen Arbeitgeberverband.', style: 'small', margin: [0, 6, 0, 0] });

    return {
      pageSize: 'A4', pageMargins: [50, 44, 50, 54],
      pageBreakBefore: function (node, follow, nodesOnPage, prev) {
        // Überschrift nie allein unten auf der Seite: mindestens 90 pt Platz für den folgenden Inhalt
        return node.headlineLevel === 1 && node.startPosition && node.startPosition.top > 841 - 54 - 120;
      },
      info: { title: 'Risikoeinschätzung ' + (M.name || ''), author: 'HR Radar', subject: 'Kündigungskosten-Schätzer', creator: 'hr-radar.ch' },
      content: c,
      footer: function (cur, tot) {
        return { margin: [50, 18, 50, 0], columns: [
          { text: 'HR Radar · Kündigungskosten-Schätzer · Statistische Schätzung, keine Rechtsberatung', style: 'foot' },
          { text: 'Seite ' + cur + ' von ' + tot, style: 'foot', alignment: 'right', width: 80 }
        ] };
      },
      defaultStyle: { font: 'Roboto', fontSize: 9.5, color: C.ink, lineHeight: 1.25 },
      styles: {
        brand: { fontSize: 15, bold: true, color: C.ink }, brandsub: { fontSize: 8.5, color: C.muted },
        meta: { fontSize: 8, color: C.muted },
        h1: { fontSize: 20, bold: true, color: C.ink }, sub: { fontSize: 11, color: C.muted },
        h2: { fontSize: 12.5, bold: true, color: C.lila },
        k: { fontSize: 9, color: C.muted }, v: { fontSize: 9.5 },
        body: { fontSize: 9.5 }, small: { fontSize: 8.3, lineHeight: 1.3 },
        kpil: { fontSize: 7.8, color: C.muted }, kpiv: { fontSize: 13, bold: true, margin: [0, 2, 0, 1] }, kpis: { fontSize: 7.8, color: C.muted },
        foot: { fontSize: 7.5, color: C.muted }
      }
    };
  }

  function dateiname(M) {
    var n = (M.name || 'Fall').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40);
    var d = new Date();
    return 'HR-Radar_Risikoeinschaetzung_' + n + '_' + d.getFullYear() + ('0' + (d.getMonth() + 1)).slice(-2) + ('0' + d.getDate()).slice(-2) + '.pdf';
  }

  function berichtSenden(ev) {
    ev.preventDefault();
    var S = window.ES_LAST;
    if (!S) { setStatus('Bitte zuerst oben eine Schätzung berechnen.'); return; }
    var M = { name: ($('es-b-name').value || '').trim(), fkt: ($('es-b-fkt').value || '').trim(), firma: ($('es-b-firma').value || '').trim(),
      datum: $('es-b-datum').value || '', von: ($('es-b-von').value || '').trim(), sv: ($('es-b-sv').value || '').trim() };
    var mail = ($('es-b-mail').value || '').trim();
    var fehl = [];
    if (!M.name) fehl.push('Name der betroffenen Person');
    if (M.sv.length < 20) fehl.push('Sachverhalt (mindestens ein, zwei Sätze)');
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail)) fehl.push('gültige E-Mail-Adresse');
    if (!$('es-b-nl').checked) fehl.push('Einverständnis zum Newsletter');
    if (!$('es-b-ok').checked) fehl.push('Bestätigung, dass es keine Rechtsberatung ist');
    if (fehl.length) { setStatus('Bitte noch ergänzen: ' + fehl.join(', ') + '.'); return; }
    var V = S.art !== 'gt' ? vgCalc(S, $('es-vg-res') ? vgInputs() : { frist: null, anwalt: null, partei: null, gk: null, angebot: null }) : null;
    setStatus('PDF wird erstellt …', true);
    nlAnmelden(mail);
    ladePdfmake().then(function () {
      window.pdfMake.createPdf(baueDoc(S, V, M)).download(dateiname(M));
      setStatus('Fertig: Das PDF wurde heruntergeladen. Bitte bestätige noch deine Newsletter-Anmeldung im E-Mail, das du gleich erhältst.', true);
      if (window.goatcounter && window.goatcounter.count) { try { window.goatcounter.count({ path: 'schaetzer-pdf', title: 'PDF-Bericht', event: true }); } catch (e) { } }
    }).catch(function () { setStatus('Das PDF konnte nicht erstellt werden. Bitte lade die Seite neu und versuche es nochmals.'); });
  }

  window.esNach = function () {
    var S = window.ES_LAST;
    vgRender(S);
    var b = $('es-bericht');
    if (b) b.hidden = false;
    var nl = $('es-nl');
    if (nl && b) nl.hidden = true;
  };
  document.addEventListener('DOMContentLoaded', function () {
    var f = $('es-bf');
    if (f) f.addEventListener('submit', berichtSenden);
    var sv = $('es-b-sv'), cnt = $('es-b-svn');
    if (sv && cnt) sv.addEventListener('input', function () { cnt.textContent = sv.value.length; });
  });
  window.esBericht = { vgCalc: vgCalc, baueDoc: baueDoc };
})();
