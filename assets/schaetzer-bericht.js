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
  function modus() { var r = document.querySelector('input[name=es-modus]:checked'); return r ? r.value : 'nach'; }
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

  /* ---------- Vor der Kündigung: Risikoanalyse ---------- */
  function vorRender(S) {
    var box = $('es-vg'); if (box) box.remove();
    var out = $('es-out'); if (!out || !S) return;
    var res = out.querySelector('.es-result');
    box = document.createElement('section'); box.id = 'es-vg'; box.className = 'es-vg es-vor';
    var h = '<h3>Soll gekündigt werden? Risikoanalyse</h3>';
    if (S.art === 'gt') {
      h += '<p class="es-vg-note">Bei einer Persönlichkeitsverletzung geht es um die Genugtuung oben. Kläre die Vorwürfe ab und nimm die Fürsorgepflicht wahr, bevor du über eine Kündigung entscheidest.</p>';
    } else {
      h += '<div id="es-vg-res"></div>';
      if (S.lohn) h += '<details class="es-vg-ann"><summary>Annahmen zu den Kosten anpassen</summary><div class="calc-grid es-vg-grid">' +
        (S.art === '337c' ? '<div class="field"><label for="vg-frist">Kündigungsfrist, die bei fristloser Kündigung wegfällt (Monate)</label><input id="vg-frist" type="number" min="0" max="12" step="0.5" value="' + fristDefault(S.dj) + '"></div>' : '') +
        '<div class="field"><label for="vg-anwalt">Eigene Anwaltskosten bis zum Urteil (CHF)</label><input id="vg-anwalt" type="number" min="0" step="500" value="8000"></div>' +
        '<div class="field"><label for="vg-partei">Parteientschädigung, falls verloren (CHF)</label><input id="vg-partei" type="number" min="0" step="500" value="5000"></div>' +
        '<div class="field"><label for="vg-gk">Gerichtskosten, falls verloren (CHF)</label><input id="vg-gk" type="number" min="0" step="500" value="' + (vgCalc(S, { frist: null, anwalt: null, partei: null, gk: null, angebot: null }) || { gk: 0 }).gk + '"></div></div></details>';
    }
    box.innerHTML = h;
    if (res && res.nextSibling) out.insertBefore(box, res.nextSibling); else out.appendChild(box);
    if (S.art !== 'gt') {
      [].forEach.call(box.querySelectorAll('input'), function (i) { i.addEventListener('input', function () { vorShow(S); }); });
      vorShow(S);
    }
  }
  function vorShow(S) {
    var el = $('es-vg-res'); if (!el) return;
    var V = S.lohn ? vgCalc(S, vgInputs()) : null, A = ampel(S, V, true);
    var h = '<p class="es-ampel" style="color:' + A.c + ';background:' + A.b + '">' + A.t + '</p>';
    if (V) h += '<div class="es-vg-kpis"><div><span>Falls angefochten und verloren: Kosten total</span><b>' + chfR(V.verl.lo, V.verl.hi) + '</b></div>' +
      '<div><span>Davon Entschädigung</span><b>' + chfR(V.komp.lo, V.komp.hi) + '</b></div>' +
      '<div><span>Gericht spricht nichts zu</span><b>' + (V.nichts ? 'in rund ' + V.nichts + ' %' : '–') + '</b></div></div>';
    else h += '<p class="es-vg-note">Mit dem Monatslohn oben siehst du das Kostenrisiko auch in Franken.</p>';
    if ((S.fac || []).indexOf('schwanger') >= 0) h += '<p class="es-vg-urteil"><b>Achtung Sperrfrist:</b> Während der Schwangerschaft und 16 Wochen nach der Geburt ist eine Kündigung durch die Arbeitgeberin nichtig (Art. 336c OR).</p>';
    h += '<p class="es-vg-txt"><b>Vor der Kündigung prüfen:</b></p><ul class="es-check">' + tipps(S, true).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>';
    h += '<p class="es-vg-note">Die Einstufung beruht auf der geschätzten Entschädigung, gewichtet mit der Chance, dass ein Gericht nichts zuspricht' + (S.art === '337c' ? ', und dem Lohn für die Kündigungsfrist' : '') + '. Sie ist eine Orientierung, keine rechtliche Beurteilung.</p>';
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

  function merkmale(c) {
    var p = [];
    if (c.d !== null && c.d !== undefined) p.push(fm(c.d) + (r2(c.d) === 1 ? ' Dienstjahr' : ' Dienstjahre'));
    if (c.al) p.push(c.al + ' Jahre');
    (c.f || []).forEach(function (k) { if (k !== 'mitverschulden') p.push(FK[k] || k); });
    return p.join(', ') || '–';
  }

  // Prüfliste bzw. Tipps aus Arbeitgebersicht, passend zu den Angaben (höchstens 5)
  function tipps(S, vor) {
    var t = [], fac = S.fac || [];
    if (vor) t.push('Kündigungsgrund sachlich und schriftlich dokumentiert, Ablauf und Zeitpunkt nachvollziehbar?');
    if (fac.indexOf('krankheit') >= 0 || vor) t.push('Sperrfristen geprüft: Krankheit, Unfall, Schwangerschaft, Militärdienst (Art. 336c OR)? Eine Kündigung während einer Sperrfrist ist nichtig.');
    if (S.art === '337c') t.push('Fristlos nur bei schwerer Verfehlung oder nach Verwarnung, innert weniger Arbeitstage nach Kenntnis des Grundes. Im Zweifel ordentlich kündigen und freistellen.');
    if (fac.indexOf('anhoerung') >= 0 || vor) t.push('Person vorher angehört und bei Leistungs- oder Verhaltensmängeln schriftlich verwarnt?');
    if (fac.indexOf('verdacht') >= 0) t.push('Vorwürfe abgeklärt und Beweise gesichert? Ein unbewiesener Verdacht erhöht die Entschädigung deutlich.');
    if (fac.indexOf('rache') >= 0) t.push('Keine zeitliche Nähe zu einer berechtigten Forderung oder Beschwerde der Person (Rachekündigung, Art. 336 Abs. 1 lit. d OR)?');
    if (fac.indexOf('schwanger') >= 0 || S.art === 'glg') t.push('Kein Bezug zu Geschlecht, Schwangerschaft oder Familiensituation (Art. 3 GlG)? Während der Schwangerschaft gilt eine Sperrfrist.');
    if (fac.indexOf('gewerkschaft') >= 0) t.push('Gewerkschaftliche Tätigkeit oder Personalvertretung? Nur mit klar dokumentiertem, davon unabhängigem Grund kündigen (Art. 336 Abs. 2 OR).');
    if (fac.indexOf('persoenlichkeit') >= 0 || S.art === 'gt') t.push('Konflikt- oder Mobbingvorwürfe abgeklärt, etwa mit einer internen Untersuchung (Art. 328 OR)?');
    if (S.al !== null && S.al >= 55 && S.dj !== null && S.dj >= 10) t.push('Ältere Person mit langer Dienstzeit: erhöhte Fürsorgepflicht, frühzeitig informieren und mildere Lösungen prüfen.');
    if (S.al !== null && S.dj !== null && S.al >= 50 && S.dj >= 20) t.push('Abgangsentschädigung nach Art. 339b OR geprüft (ab 50 Jahren und 20 Dienstjahren)?');
    if (!vor) t.push('Ein Vergleich vor der Schlichtungsbehörde ist oft günstiger als ein Urteil.');
    return t.slice(0, 5);
  }

  // Ampel: erwartete Kosten in Monatslöhnen (gewichtet mit der Erfolgschance), Sperrfrist übersteuert
  function ampel(S, V, vor) {
    if (S.art === 'gt') return null;
    var ch = chanceP(S), fr = S.art === '337c' ? (V ? V.frist : fristDefault(S.dj)) : 0;
    var x = ch.p * (S.med + fr);
    var st = x < 1 ? 0 : (x <= 2 ? 1 : 2);
    if (vor && (S.fac || []).indexOf('schwanger') >= 0) st = 2;
    return [{ t: 'Geringes Kostenrisiko', c: '#1f8a62', b: '#e3f6ec' }, { t: 'Mittleres Kostenrisiko', c: '#b9780a', b: '#fff3d6' }, { t: 'Hohes Kostenrisiko', c: '#d9452f', b: '#ffece6' }][st];
  }

  // Gesetzestexte (Fedlex, OR Stand 1.10.2026, GlG Stand 1.7.2020); Auslassungen mit […]
  var GESETZ = {
    'OR 335': ['Art. 335 OR', '1 Ein unbefristetes Arbeitsverhältnis kann von jeder Vertragspartei gekündigt werden.\n2 Der Kündigende muss die Kündigung schriftlich begründen, wenn die andere Partei dies verlangt.'],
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
  function gesetze(S, vor) {
    var k = [];
    if (S.art === '336a') k = ['OR 336', 'OR 336a', 'OR 336b'];
    else if (S.art === '337c') k = ['OR 337', 'OR 337c', 'OR 335c'];
    else if (S.art === 'glg') k = ['GlG 3', 'GlG 5', 'OR 336b'];
    else k = ['OR 328', 'OR 49'];
    if (S.art !== 'gt' && (vor || (S.fac || []).indexOf('krankheit') >= 0 || (S.fac || []).indexOf('schwanger') >= 0)) k.push('OR 336c');
    if (vor && S.art !== 'gt') k.unshift('OR 335');
    if (S.al !== null && S.dj !== null && S.al >= 50 && S.dj >= 20) k.push('OR 339b', 'OR 339c');
    return k;
  }

  function h2(t) { return { text: t, style: 'h2', margin: [0, 8, 0, 3], headlineLevel: 1 }; }
  var LAY = { hLineWidth: function () { return 0.5; }, vLineWidth: function () { return 0; }, hLineColor: function () { return C.line; }, paddingTop: function () { return 3; }, paddingBottom: function () { return 3; } };
  function kv4(rows) { // zweispaltige Angaben: Label, Wert, Label, Wert
    var body = [];
    for (var i = 0; i < rows.length; i += 2) {
      var a = rows[i], b = rows[i + 1] || ['', ''];
      body.push([{ text: a[0], style: 'k' }, { text: a[1] || '–', style: 'v' }, { text: b[0], style: 'k' }, { text: b[1] || (b[0] ? '–' : ''), style: 'v' }]);
    }
    return { table: { widths: [78, '*', 78, '*'], body: body }, layout: LAY };
  }
  function kpi(label, value, sub, fill) {
    return { table: { dontBreakRows: true, widths: ['*'], body: [[{ stack: [{ text: label, style: 'kpil' }, { text: value, style: 'kpiv' }, sub ? { text: sub, style: 'kpis' } : ''], fillColor: fill || C.lilab, margin: [8, 5, 8, 5] }]] }, layout: 'noBorders' };
  }
  function row3(a, b, c) { return { columns: [a, { width: 8, text: '' }, b].concat(c ? [{ width: 8, text: '' }, c] : []) }; }

  function baueDoc(S, V, M) {
    var vor = M.modus === 'vor', gt = S.art === 'gt';
    var jetzt = new Date();
    var ref = 'HRR-' + jetzt.getFullYear() + ('0' + (jetzt.getMonth() + 1)).slice(-2) + ('0' + jetzt.getDate()).slice(-2) + '-' + Math.random().toString(16).slice(2, 6).toUpperCase();
    var zeit = dstr(jetzt) + ', ' + ('0' + jetzt.getHours()).slice(-2) + ':' + ('0' + jetzt.getMinutes()).slice(-2) + ' Uhr';
    var m = S.lohn ? S.lohn * (S.fak13 || 1) : 0;
    var A = ampel(S, V, vor);
    var c = [], nr = 0;
    function sec(t) { nr += 1; return h2(nr + '. ' + t); }

    c.push({ columns: [
      { width: 30, svg: window.ES_LOGO || '<svg viewBox="0 0 40 40"></svg>', fit: [30, 30] },
      { width: '*', stack: [{ text: 'HR Radar', style: 'brand' }, { text: 'Kündigungskosten-Schätzer · hr-radar.ch', style: 'brandsub' }], margin: [7, 1, 0, 0] },
      { width: 'auto', stack: [{ text: 'Abfrage vom ' + zeit, style: 'meta', alignment: 'right' }, { text: 'Referenz ' + ref, style: 'meta', alignment: 'right' }].concat(M.von ? [{ text: 'Erstellt von ' + M.von, style: 'meta', alignment: 'right' }] : []), margin: [0, 1, 0, 0] }
    ] });
    c.push({ canvas: [{ type: 'rect', x: 0, y: 0, w: 495, h: 3, color: C.lila }], margin: [0, 8, 0, 10] });
    c.push({ columns: [
      { width: '*', stack: [
        { text: gt ? 'Risikoeinschätzung Genugtuung' : (vor ? 'Risikoeinschätzung vor einer Kündigung' : 'Risikoeinschätzung nach einer Kündigung'), style: 'h1' },
        { text: [M.name, M.fkt].filter(Boolean).join(', ') + (M.firma ? ' · ' + M.firma : ''), style: 'sub', margin: [0, 1, 0, 0] }] },
      A ? { width: 'auto', table: { body: [[{ text: A.t, color: A.c, bold: true, fontSize: 10, fillColor: A.b, margin: [10, 6, 10, 6] }]] }, layout: 'noBorders', margin: [8, 4, 0, 0] } : { width: 0, text: '' }
    ] });
    c.push({ table: { widths: ['*'], body: [[{ text: [{ text: 'Statistische Schätzung, keine Rechtsberatung. ', bold: true }, 'Grundlage sind veröffentlichte Schweizer Gerichtsurteile. Gerichte entscheiden nach Ermessen; im Einzelfall kann das Ergebnis deutlich abweichen.'], fillColor: C.sun, margin: [9, 6, 9, 6], style: 'small' }]] }, layout: 'noBorders', margin: [0, 8, 0, 0] });

    // 1. Angaben und Sachverhalt
    c.push(sec('Fall'));
    var rows = [['Person', M.name], ['Funktion', M.fkt], ['Arbeitgeber', M.firma], [vor ? 'Geplante Kündigung' : 'Kündigung vom', iso2ch(M.datum)]];
    if (!gt) {
      rows.push(['Dienstjahre', S.dj !== null ? fm(S.dj) : '']); rows.push(['Alter', S.al !== null ? S.al + ' Jahre' : '']);
      rows.push(['Monatslohn', S.lohn ? chf(S.lohn) + (S.fak13 > 1 ? ' (13×)' : '') : '']); rows.push(['Mitverschulden', MV[mvKey(S.mv)] || 'keines']);
      rows.push(['Art', ARTK[S.art] || '']); rows.push(['Umstände', (S.fac || []).map(function (k) { return FK[k] || k; }).join(', ') || 'keine']);
    } else {
      rows.push(['Art', 'Genugtuung']); rows.push(['Verletzung', GK[S.k] || '']); rows.push(['Mitverschulden', MV[mvKey(S.mv)] || 'keines']);
    }
    rows = rows.filter(function (r) { return r[1] || ['Person', 'Dienstjahre', 'Alter', 'Art', 'Umstände', 'Mitverschulden', 'Monatslohn', 'Verletzung'].indexOf(r[0]) >= 0; });
    c.push(kv4(rows));
    c.push({ text: [{ text: 'Sachverhalt: ', bold: true }, M.sv], style: 'body', margin: [0, 6, 0, 0] });

    // 2. Ergebnis
    c.push(sec(vor ? 'Kostenrisiko, falls die Kündigung angefochten wird' : 'Ergebnis'));
    if (gt) {
      c.push(row3(kpi('Übliche Genugtuung', chfR(S.lo, S.hi), 'mittlere Hälfte der Urteile'), kpi('Am häufigsten', 'rund ' + chf5(S.med), 'in Franken')));
    } else {
      c.push(row3(
        kpi('Übliche Entschädigung', fm(S.lo) + '–' + fm(S.hi) + ' ' + ml(S.hi), m ? chf(S.lo * m) + ' – ' + chf(S.hi * m) : 'mittlere Hälfte der ähnlichsten Urteile'),
        kpi('Am häufigsten', 'rund ' + fm(S.med) + ' ' + ml(S.med), m ? '≈ ' + chf(S.med * m) : ''),
        S.au ? kpi('Gericht spricht nichts zu', 'in rund ' + S.au.nichts + ' %', S.art === '336a' ? 'Kündigung nicht missbräuchlich' : 'Fristlose gerechtfertigt', C.mint) : kpi('Maximum nach Gesetz', '6 Monatslöhne', '')
      ));
    }

    // 3. Vergleich
    if (!gt && vor && V) {
      c.push({ text: 'Falls die Kündigung angefochten wird und das Gericht der Person recht gibt, kostet das die Arbeitgeberin insgesamt rund ' + chfR(V.verl.lo, V.verl.hi) + ', inklusive ' + (S.art === '337c' ? 'Lohn für die Kündigungsfrist, ' : '') + 'Anwalts- und Gerichtskosten (Annahmen: eigene Anwaltskosten ' + chf(V.anwalt) + ', Parteientschädigung ' + chf(V.partei) + ', Gerichtskosten ' + (V.gk ? chf(V.gk) : 'keine') + ').', style: 'body', margin: [0, 6, 0, 0] });
    }
    if (!gt && !vor) {
      c.push(sec('Vergleich oder Prozess?'));
      if (!V) {
        c.push({ text: 'Für die Rechnung in Franken im Schätzer den Monatslohn eingeben.', style: 'body' });
      } else {
        c.push(row3(
          kpi('Wirtschaftlich sinnvoller Vergleich', chfR(V.unten, V.oben), 'Einstieg im unteren Bereich', C.mint),
          kpi('Erwartete Kosten eines Prozesses', chf5(V.oben), 'gewichtet mit der Erfolgschance'),
          kpi('Falls der Prozess verloren geht', chfR(V.verl.lo, V.verl.hi), 'inkl. Anwalts- und Gerichtskosten', C.sun)));
        var ann = 'Annahmen: ' + (S.art === '337c' ? 'Lohn für ' + fm(V.frist) + ' Monate Kündigungsfrist ' + chf(V.rest) + '; ' : '') + 'Gerichtskosten ' + (V.gk ? chf(V.gk) : 'keine (bis CHF 30’000)') + '; Parteientschädigung ' + chf(V.partei) + '; eigene Anwaltskosten ' + chf(V.anwalt) + (V.nichts ? '; Gericht spricht in rund ' + V.nichts + ' % nichts zu' : '') + '.';
        c.push({ text: 'Ein Vergleich bis rund ' + chf5(V.oben) + ' ist für die Arbeitgeberin im Mittel günstiger als ein Prozess. ' + (V.urteil ? V.urteil : ''), style: 'body', margin: [0, 6, 0, 2] });
        c.push({ text: ann + ' Lohn ist sozialversicherungspflichtig, eine gerichtlich festgesetzte Entschädigung nach Art. 336a bzw. 337c Abs. 3 OR nicht.', style: 'small', color: C.muted });
      }
    }

    // 4. Prüfliste / Tipps (vor der Kündigung vor den Urteilen)
    var tp = tipps(S, vor).slice(0, vor ? 5 : 3);
    function tipBlock() { return [sec(vor ? 'Vor der Kündigung prüfen' : 'So senkt die Arbeitgeberin das Risiko'),
      { ul: tp.map(function (t) { return { text: t, style: 'body', margin: [0, 0, 0, 2] }; }), markerColor: C.coral, type: vor ? 'square' : 'disc' }]; }
    if (vor) c.push.apply(c, tipBlock());

    // Begründung und Urteile
    c.push(sec('Begründung und ähnlichste Urteile'));
    var beg = gt
      ? 'Grundlage sind ' + S.n + ' von Hand geprüfte Urteile mit zugesprochener Genugtuung; Urteile zur gleichen Art der Verletzung und neuere Urteile zählen stärker.'
      : 'Der Schätzer vergleicht den Fall mit ' + S.n + ' Urteilen mit bezifferter Entschädigung; am stärksten zählen die rund ' + S.eff + ' ähnlichsten nach Dienstjahren, Alter, Umständen und Aktualität. Dienstjahre und Alter sind umgerechnet.' + (S.tr ? ' Treffsicherheit: ' + S.tr.spanne + ' % der nachgerechneten Urteile lagen in der Spanne.' : '');
    if (S.mv && S.mv.b) beg += ' Mitverschulden: Abzug ' + Math.round(S.mv.a * 100) + '–' + Math.round(S.mv.b * 100) + ' % (Erfahrungswert).';
    c.push({ text: beg, style: 'body', margin: [0, 0, 0, 5] });
    var tb = [[{ text: 'Urteil', style: 'th' }, { text: 'Gericht, Jahr', style: 'th' }, { text: gt ? 'Verletzung' : 'Merkmale', style: 'th' }, { text: 'Zugesprochen', style: 'th', alignment: 'right' }]];
    (S.top || []).slice(0, vor ? 3 : 4).forEach(function (u) {
      tb.push([{ text: u.r, link: u.u, color: C.lila, style: 'td' }, { text: u.g + ', ' + u.y + (u.z ? '' : (u.b ? ' (BGer bestätigt)' : '')), style: 'td' },
        { text: gt ? (GK[u.k] || '–') : merkmale(u), style: 'td' }, { text: gt ? chf(u.b) : fm(u.m) + ' ' + ml(u.m), style: 'td', alignment: 'right', noWrap: true }]);
    });
    c.push({ table: { headerRows: 1, widths: [98, 100, '*', 58], body: tb }, layout: LAY });

    if (gt && !vor) c.push.apply(c, tipBlock());


    // Anhang: Rechtsgrundlagen
    var gs = gesetze(S, vor);
    c.push({ text: 'Anhang: Rechtsgrundlagen', style: 'h2', pageBreak: 'before', margin: [0, 0, 0, 4] });
    c.push({ text: 'Wortlaut nach Fedlex (OR Stand 1. Oktober 2026, GlG Stand 1. Juli 2020). Auslassungen sind mit […] gekennzeichnet.', style: 'small', color: C.muted, margin: [0, 0, 0, 6] });
    var endnote = { text: 'Datengrundlage: veröffentlichte Urteile des Bundesgerichts (seit 2000) und kantonaler Rechtsmittelinstanzen (seit 1996), entscheidsuche.ch und opencaselaw.ch; Beträge, Dienstjahre und Alter von Hand geprüft; Datenstand ' + iso2ch(window.ES_STAND || '') + '. Methode: hr-radar.ch/urteile/statistik.html. Der Bericht wurde im Browser erstellt; die Falldaten wurden nicht an HR Radar übermittelt.', style: 'small', color: C.muted, margin: [0, 12, 0, 0] };
    gs.forEach(function (k) {
      var g = GESETZ[k]; if (!g) return;
      c.push({ stack: [{ text: g[0], bold: true, fontSize: 9.5, margin: [0, 6, 0, 2] }].concat(g[1].split('\n').map(function (p) { return { text: p, style: 'law' }; })), unbreakable: true });
    });
    endnote.margin = [0, 14, 0, 0]; c.push(endnote);

    return {
      pageSize: 'A4', pageMargins: [50, 40, 50, 50],
      pageBreakBefore: function (node) { return node.headlineLevel === 1 && node.startPosition && node.startPosition.top > 841 - 50 - 110; },
      info: { title: 'Risikoeinschätzung ' + (M.name || ''), author: 'HR Radar', subject: 'Kündigungskosten-Schätzer', creator: 'hr-radar.ch' },
      content: c,
      footer: function (cur, tot) {
        return { margin: [50, 16, 50, 0], columns: [
          { text: 'HR Radar · Kündigungskosten-Schätzer · Statistische Schätzung, keine Rechtsberatung', style: 'foot' },
          { text: 'Seite ' + cur + ' von ' + tot, style: 'foot', alignment: 'right', width: 80 }] };
      },
      defaultStyle: { font: 'Roboto', fontSize: 8.7, color: C.ink, lineHeight: 1.18 },
      styles: {
        brand: { fontSize: 14, bold: true }, brandsub: { fontSize: 8, color: C.muted }, meta: { fontSize: 7.8, color: C.muted },
        h1: { fontSize: 16, bold: true }, sub: { fontSize: 9.5, color: C.muted }, h2: { fontSize: 10.8, bold: true, color: C.lila },
        k: { fontSize: 8, color: C.muted }, v: { fontSize: 8.8 }, body: { fontSize: 8.7 }, small: { fontSize: 7.6, lineHeight: 1.2 },
        th: { fontSize: 7.8, color: C.muted, bold: true }, td: { fontSize: 8.2 },
        kpil: { fontSize: 7.5, color: C.muted }, kpiv: { fontSize: 11.5, bold: true, margin: [0, 1, 0, 0] }, kpis: { fontSize: 7.5, color: C.muted },
        law: { fontSize: 8.4, margin: [0, 0, 0, 2] }, foot: { fontSize: 7.2, color: C.muted }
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
      datum: $('es-b-datum').value || '', von: ($('es-b-von').value || '').trim(), sv: ($('es-b-sv').value || '').trim(),
      modus: modus() };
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
    if (modus() === 'vor') vorRender(S); else vgRender(S);
    if (window.esUmschalten) window.esUmschalten();
    var b = $('es-bericht');
    if (b) b.hidden = false;
    var nl = $('es-nl');
    if (nl && b) nl.hidden = true;
  };
  document.addEventListener('DOMContentLoaded', function () {
    var f = $('es-bf');
    if (f) f.addEventListener('submit', berichtSenden);
    var modi = document.querySelectorAll('input[name=es-modus]');
    var umschalten = function () {
      var vor = modus() === 'vor';
      var h = $('es-b-h'); if (h) h.textContent = vor ? 'Risikoanalyse als PDF' : 'Risikoeinschätzung als PDF';
      var l = $('es-b-datum-l'); if (l) l.textContent = vor ? 'Geplantes Kündigungsdatum' : 'Datum der Kündigung';
      var t = $('es-b-sv'); if (t) t.placeholder = vor ? 'Warum soll gekündigt werden, und was ist bisher passiert (Gespräche, Verwarnungen, Absenzen, Forderungen der Person)?' : 'Was ist passiert, warum wurde gekündigt, und wie lief die Kündigung ab (Gespräch, Verwarnungen, Fristen)?';
    };
    [].forEach.call(modi, function (r) { r.addEventListener('change', function () { umschalten(); if (window.ES_LAST) window.esNach(); }); });
    umschalten();
    window.esUmschalten = umschalten;
    var sv = $('es-b-sv'), cnt = $('es-b-svn');
    if (sv && cnt) sv.addEventListener('input', function () { cnt.textContent = sv.value.length; });
  });
  window.esBericht = { vgCalc: vgCalc, baueDoc: baueDoc };
})();
