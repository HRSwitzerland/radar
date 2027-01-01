"""Seiten-Bausteine für «Das ändert sich», Wochenrückblicke und HR-Rechner. Wird von build.py importiert."""
from datetime import date, datetime, timedelta

RECHNER = [
    ("entschaedigung", "Kündigungscheck", "Was kostet eine Kündigung vor Gericht? Entschädigung bei missbräuchlicher, fristloser oder diskriminierender Kündigung und Genugtuung bei Persönlichkeitsverletzung, geschätzt anhand ähnlicher Schweizer Urteile.", "arbeitsrecht"),
    ("brutto-netto", "Brutto-Netto-Lohnrechner", "Vom Bruttolohn zum Nettolohn und zu den Arbeitgeberkosten: AHV/IV/EO, ALV, Unfall, Krankentaggeld, FAK und BVG, mit den Werten 2026 und 2027.", "lohn"),
    ("kuendigung", "Kündigungsfrist & Sperrfrist", "Wann endet das Arbeitsverhältnis? Mit Probezeit, Dienstjahren und Sperrfristen bei Krankheit, Unfall, Schwangerschaft und Militärdienst (Art. 335b, 335c, 336c OR).", "arbeitsrecht"),
    ("lohnfortzahlung", "Lohnfortzahlung bei Krankheit", "Wie lange muss der Lohn weiterbezahlt werden? Nach Berner, Zürcher oder Basler Skala (Art. 324a OR).", "lohn"),
    ("ferien", "Ferienanspruch pro rata", "Ferientage bei Ein- oder Austritt unter dem Jahr und bei Teilzeit (Art. 329a OR).", "gesundheit"),
    ("bvg", "BVG-Check", "Ist der Lohn BVG-pflichtig, wie hoch ist der koordinierte Lohn und die minimale Altersgutschrift? Werte 2026 und 2027.", "praxis"),
]


def iso_week(iso):
    y, w, _ = datetime.strptime(iso, "%Y-%m-%d").isocalendar()
    return f"{y}-{w:02d}"


def week_range(wid):
    y, w = (int(x) for x in wid.split("-"))
    mon = date.fromisocalendar(y, w, 1)
    return mon, mon + timedelta(days=6)


# ---------------- Rechner: gemeinsame JS-Helfer ----------------
JS_HELPERS = r"""
function $(id){return document.getElementById(id);}
function parseD(v){if(!v)return null;var p=v.split('-');return new Date(Date.UTC(+p[0],+p[1]-1,+p[2]));}
function fmt(d){return ('0'+d.getUTCDate()).slice(-2)+'.'+('0'+(d.getUTCMonth()+1)).slice(-2)+'.'+d.getUTCFullYear();}
function addDays(d,n){return new Date(d.getTime()+n*86400000);}
function diffDays(a,b){return Math.round((b.getTime()-a.getTime())/86400000);}
function addMonths(d,n){var y=d.getUTCFullYear(),m=d.getUTCMonth()+n,day=d.getUTCDate();var t=new Date(Date.UTC(y,m+1,0));return new Date(Date.UTC(t.getUTCFullYear(),t.getUTCMonth(),Math.min(day,t.getUTCDate())));}
function endOfMonth(d){return new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0));}
function dienstjahr(start,d){var n=0;while(addMonths(start,12*(n+1))<=d)n++;return n+1;}
function anniversary(start,n){return addMonths(start,12*n);}
function out(id,html){var el=$(id);el.innerHTML=html;el.hidden=false;var f=$('f');if(!f)return;f.querySelectorAll('[aria-invalid]').forEach(function(x){x.removeAttribute('aria-invalid');});if(html.indexOf('class="warn"')<0)return;var bad=[].filter.call(f.querySelectorAll('input:invalid,select:invalid'),function(x){return x.offsetParent!==null;});bad.forEach(function(x){x.setAttribute('aria-invalid','true');});if(bad.length)bad[0].focus();}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function chf(n){return 'CHF '+Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g,"'");}
"""

LOHNF_FORM = """
<form class="calc" id="f" novalidate>
  <div class="calc-grid">
    <div class="field"><label for="start">Eintrittsdatum</label><input type="date" id="start" required></div>
    <div class="field"><label for="au">Beginn der Arbeitsunfähigkeit</label><input type="date" id="au" required></div>
    <div class="field"><label for="skala">Skala</label><select id="skala"><option value="bern">Berner Skala (die meisten Kantone)</option><option value="zuerich">Zürcher Skala (u.a. ZH, SH, TG)</option><option value="basel">Basler Skala (BS, BL)</option></select><small>Welche Skala gilt, richtet sich nach der Praxis der Gerichte am Arbeitsort bzw. Gerichtsstand.</small></div>
  </div>
  <button class="btn red" type="submit">Berechnen</button>
</form>
<div class="calc-result" id="res" hidden aria-live="polite"></div>
"""

LOHNF_JS = r"""
var ZH=function(n){return n===1?'3 Wochen':(n+6)+' Wochen';};
var BE=[0,'3 Wochen','1 Monat','2 Monate','2 Monate','3 Monate','3 Monate','3 Monate','3 Monate','3 Monate','4 Monate','4 Monate','4 Monate','4 Monate','4 Monate','5 Monate','5 Monate','5 Monate','5 Monate','5 Monate','6 Monate','6 Monate','6 Monate','6 Monate','6 Monate','6 Monate'];
var BS=[0,'3 Wochen','2 Monate','2 Monate','3 Monate','3 Monate','3 Monate','3 Monate','3 Monate','4 Monate','4 Monate','4 Monate','4 Monate','4 Monate','5 Monate','5 Monate','5 Monate','5 Monate','5 Monate','6 Monate','6 Monate','6 Monate','6 Monate','6 Monate','6 Monate','6 Monate'];
$('f').addEventListener('submit',function(ev){ev.preventDefault();
  var start=parseD($('start').value),au=parseD($('au').value),sk=$('skala').value;
  if(!start||!au||au<start){out('res','<p class="warn">Bitte ein gültiges Eintrittsdatum und einen Beginn der Arbeitsunfähigkeit nach dem Eintritt eingeben.</p>');return;}
  var n=dienstjahr(start,au),capped=Math.min(n,25);
  var val=sk==='zuerich'?ZH(capped):(sk==='bern'?BE[capped]:BS[capped]);
  var name={bern:'Berner',zuerich:'Zürcher',basel:'Basler'}[sk];
  var djEnd=addDays(anniversary(start,n),-1);
  var notes=['Die Dauer gilt <b>pro Dienstjahr</b>: Alle Absenzen wegen Krankheit, Unfall usw. im selben Dienstjahr werden zusammengezählt. Mit dem neuen Dienstjahr ab '+fmt(addDays(djEnd,1))+' entsteht der Anspruch neu.'];
  var threeM=addMonths(start,3);
  if(n===1&&au<threeM)notes.unshift('<b>Achtung:</b> Die Arbeitsunfähigkeit beginnt in den ersten drei Monaten. Ein Anspruch besteht nur, wenn das Arbeitsverhältnis für mehr als drei Monate eingegangen wurde (Art. 324a Abs. 1 OR); bei unbefristeten Verträgen ist das umstritten.');
  if(n>25)notes.push('Die Gerichtstabelle reicht bis zum 25. Dienstjahr. Für längere Dienstdauer bitte im Einzelfall prüfen.');
  notes.push('Besteht eine Krankentaggeldversicherung, die mindestens gleichwertig ist (z.B. 80 % Lohn während 720 Tagen, Prämie mindestens hälftig vom Arbeitgeber), ersetzt sie diese Skala, wenn das schriftlich vereinbart ist (Art. 324a Abs. 4 OR).');
  out('res','<p class="big">Anspruch im '+n+'. Dienstjahr: <b>'+val+'</b> Lohnfortzahlung</p><p>Nach '+name+' Skala. Das laufende Dienstjahr dauert bis '+fmt(djEnd)+'.</p><ul>'+notes.map(function(s){return '<li>'+s+'</li>';}).join('')+'</ul>');
});
"""

FERIEN_FORM = """
<form class="calc" id="f" novalidate>
  <div class="calc-grid">
    <div class="field"><label for="wochen">Ferienanspruch pro Jahr (Wochen)</label><select id="wochen"><option value="4">4 Wochen (gesetzliches Minimum)</option><option value="5">5 Wochen (bis 20. Altersjahr gesetzlich)</option><option value="6">6 Wochen</option><option value="4.4">22 Tage (4,4 Wochen)</option><option value="5.2">26 Tage (5,2 Wochen)</option></select></div>
    <div class="field"><label for="pensum">Pensum in %</label><input type="number" id="pensum" min="1" max="100" step="1" value="100"></div>
    <div class="field"><label for="von">Beschäftigt ab</label><input type="date" id="von" required></div>
    <div class="field"><label for="bis">bis und mit</label><input type="date" id="bis" required><small>Beide Daten im selben Kalenderjahr bzw. Ferienjahr.</small></div>
  </div>
  <button class="btn red" type="submit">Berechnen</button>
</form>
<div class="calc-result" id="res" hidden aria-live="polite"></div>
"""

FERIEN_JS = r"""
$('f').addEventListener('submit',function(ev){ev.preventDefault();
  var w=+$('wochen').value,p=+$('pensum').value,von=parseD($('von').value),bis=parseD($('bis').value);
  if(!von||!bis||bis<von||!(p>0&&p<=100)){out('res','<p class="warn">Bitte einen gültigen Zeitraum und ein Pensum zwischen 1 und 100 % eingeben.</p>');return;}
  if(von.getUTCFullYear()!==bis.getUTCFullYear()){out('res','<p class="warn">Bitte einen Zeitraum innerhalb desselben Jahres eingeben.</p>');return;}
  var y=von.getUTCFullYear(),daysYear=diffDays(new Date(Date.UTC(y,0,1)),new Date(Date.UTC(y+1,0,1))),days=diffDays(von,bis)+1;
  var full=w*5,pr=full*days/daysYear,tage=pr*p/100,rounded=Math.round(tage*2)/2;
  out('res','<p class="big">Ferienanspruch: <b>'+rounded.toString().replace('.',',')+' Arbeitstage</b></p><ul><li>Voller Jahresanspruch: '+full.toString().replace('.',',')+' Arbeitstage bei 100 %.</li><li>Pro rata für '+days+' von '+daysYear+' Tagen: '+pr.toFixed(2).replace('.',',')+' Tage bei 100 %.</li><li>Bei '+p+' % Pensum: '+tage.toFixed(2).replace('.',',')+' Tage, gerundet auf halbe Tage.</li><li>Bei Teilzeit kann der Anspruch auch in Wochen ausgedrückt werden: '+(w*days/daysYear).toFixed(2).replace('.',',')+' Wochen, jeweils zu den üblichen Arbeitstagen.</li></ul><p class="hint">Nicht berücksichtigt: Kürzungen wegen längerer Absenzen (Art. 329b OR) und abweichende Regelungen in Vertrag, Reglement oder GAV.</p>');
});
"""

BVG_FORM = """
<form class="calc" id="f" novalidate>
  <div class="calc-grid">
    <div class="field"><label for="lohn">AHV-pflichtiger Jahreslohn (CHF)</label><input type="number" id="lohn" min="0" step="100" value="60000"></div>
    <div class="field"><label for="jahr">Jahr</label><select id="jahr"><option value="2027" selected>2027</option><option value="2026">2026</option></select></div>
    <div class="field"><label for="alter">Alter im betreffenden Jahr (optional)</label><input type="number" id="alter" min="15" max="70" step="1" placeholder="z.B. 42"><small>Massgebend ist das Alter, das im Kalenderjahr erreicht wird.</small></div>
  </div>
  <button class="btn red" type="submit">Berechnen</button>
</form>
<div class="calc-result" id="res" hidden aria-live="polite"></div>
"""

BVG_JS = r"""
var V={2026:{e:22680,k:26460,o:90720,m:3780},2027:{e:23040,k:26880,o:92160,m:3840}};
$('f').addEventListener('submit',function(ev){ev.preventDefault();
  var l=+$('lohn').value,j=$('jahr').value,v=V[j],a=$('alter').value?+$('alter').value:null;
  if(!(l>=0)){out('res','<p class="warn">Bitte einen gültigen Jahreslohn eingeben.</p>');return;}
  var items=['Eintrittsschwelle '+j+': '+chf(v.e)+', Koordinationsabzug: '+chf(v.k)+', oberer Grenzbetrag: '+chf(v.o)+'.'];
  if(l<=v.e){out('res','<p class="big">Nicht BVG-pflichtig</p><p>Der Jahreslohn liegt nicht über der Eintrittsschwelle von '+chf(v.e)+'. Eine obligatorische Versicherung besteht nicht, die Pensionskasse kann aber eine tiefere Schwelle vorsehen.</p><ul><li>'+items.join('</li><li>')+'</li></ul>');return;}
  var k=Math.min(l,v.o)-v.k;if(k<v.m)k=v.m;
  var res='<p class="big">BVG-pflichtig, koordinierter Lohn: <b>'+chf(k)+'</b></p>';
  if(a!==null){
    if(a<18){res+='<p>Unter 18 Jahren besteht noch keine BVG-Pflicht. Versichert wird ab dem 1. Januar nach dem 17. Geburtstag.</p>';}
    else if(a<25){res+='<p>Im Alter von '+a+' Jahren ist nur das Risiko Tod und Invalidität versichert. Altersgutschriften beginnen am 1. Januar nach dem 24. Geburtstag.</p>';}
    else{var r=a<=34?7:(a<=44?10:(a<=54?15:18));res+='<p>Minimale Altersgutschrift bei '+a+' Jahren: <b>'+r+' %</b> des koordinierten Lohnes, also <b>'+chf(k*r/100)+'</b> pro Jahr (gesetzliches Minimum, Art. 16 BVG).</p>';}
  }
  items.push('Koordinierter Lohn = AHV-Lohn (höchstens '+chf(v.o)+') minus Koordinationsabzug, mindestens '+chf(v.m)+'.');
  items.push('Viele Pensionskassen versichern mehr als das Minimum oder passen den Koordinationsabzug bei Teilzeit an. Massgebend ist das Reglement.');
  out('res',res+'<ul><li>'+items.join('</li><li>')+'</li></ul>');
});
"""

# ---------- Brutto-Netto- und Arbeitgeberkosten-Rechner ----------
import json as _json, os as _os
import i18n as _i18n
_FZ = _json.load(open(_i18n.data_path("familienzulagen.json"), encoding="utf-8"))
_KT_OPTS = "".join(
    f'<option value="{r["fak"].replace(",", ".")}"{" selected" if r["k"] == "ZH" else ""}>{r["name"]} ({r["fak"]} %)</option>'
    for r in sorted(_FZ["rows"], key=lambda r: r["name"]))

LOHN_FORM = f"""
<form class="calc" id="f" novalidate>
  <div class="calc-grid">
    <div class="field"><label for="brutto">Bruttolohn (CHF)</label><input type="number" id="brutto" min="0" step="50" value="6500" required></div>
    <div class="field"><label for="per">Betrag ist</label><select id="per"><option value="m" selected>Monatslohn</option><option value="j">Jahreslohn</option></select></div>
    <div class="field"><label for="anz">Anzahl Monatslöhne</label><select id="anz"><option value="12">12</option><option value="13" selected>13</option></select><small>Nur relevant, wenn ein Monatslohn eingegeben wird.</small></div>
    <div class="field"><label for="alter">Alter im Kalenderjahr</label><input type="number" id="alter" min="15" max="75" step="1" value="40" required><small>Wichtig für BVG-Altersgutschrift und AHV-Rentnerfreibetrag.</small></div>
    <div class="field"><label for="kt">Kanton (Familienausgleichskasse)</label><select id="kt">{_KT_OPTS}</select><small>Satz der kantonalen Kasse 2026. Verbandskassen haben eigene Sätze.</small></div>
    <div class="field"><label for="jahr">Jahr</label><select id="jahr"><option value="2027" selected>2027</option><option value="2026">2026</option></select></div>
  </div>
  <details class="calc-opt calc-more"><summary>Sätze anpassen (Unfall, Krankentaggeld, Pensionskasse)</summary>
    <p class="hint">Die Werte sind Beispielsätze. Für ein genaues Ergebnis die Sätze aus deinen Policen und dem Pensionskassenreglement eintragen.</p>
    <div class="calc-grid">
      <div class="field"><label for="nbu">NBU in % (Arbeitnehmer)</label><input type="number" id="nbu" min="0" max="5" step="0.01" value="1.00"><small>Nichtberufsunfall, je nach Versicherer und Branche sehr unterschiedlich.</small></div>
      <div class="field"><label for="bu">BU in % (Arbeitgeber)</label><input type="number" id="bu" min="0" max="10" step="0.01" value="0.30"><small>Berufsunfall, je nach Risiko des Betriebs.</small></div>
      <div class="field"><label for="ktg">Krankentaggeld in % (total)</label><input type="number" id="ktg" min="0" max="5" step="0.01" value="1.00"><small>Freiwillig. Im Rechner hälftig aufgeteilt; 0 eingeben, wenn keine Versicherung besteht.</small></div>
      <div class="field"><label for="fak">FAK in % (Arbeitgeber)</label><input type="number" id="fak" min="0" max="5" step="0.001" value="1.025"><small>Wird mit dem Kanton gesetzt und lässt sich überschreiben.</small></div>
      <div class="field"><label for="bvgmode">Pensionskasse</label><select id="bvgmode"><option value="min" selected>gesetzliches Minimum (Altersgutschrift)</option><option value="own">eigene Sätze gemäss Reglement</option></select></div>
      <div class="field bvg-own" hidden><label for="bvgan">PK-Beitrag Arbeitnehmer in % vom koordinierten Lohn</label><input type="number" id="bvgan" min="0" max="30" step="0.1" value="6"></div>
      <div class="field bvg-own" hidden><label for="bvgag">PK-Beitrag Arbeitgeber in % vom koordinierten Lohn</label><input type="number" id="bvgag" min="0" max="30" step="0.1" value="7"></div>
    </div>
  </details>
  <button class="btn red" type="submit">Berechnen</button>
</form>
<div class="calc-result" id="res" hidden aria-live="polite"></div>
"""

LOHN_JS = r"""
var BV={2026:{e:22680,k:26460,o:90720,m:3780},2027:{e:23040,k:26880,o:92160,m:3840}};
var UVGMAX=148200,FREI=16800;
$('kt').addEventListener('change',function(){$('fak').value=$('kt').value;});
$('bvgmode').addEventListener('change',function(){var own=$('bvgmode').value==='own';document.querySelectorAll('.bvg-own').forEach(function(x){x.hidden=!own;});});
function pc(n){return n.toFixed(2).replace('.',',')+' %';}
$('f').addEventListener('submit',function(ev){ev.preventDefault();
  var b=+$('brutto').value,per=$('per').value,n=+$('anz').value,a=+$('alter').value,j=$('jahr').value,v=BV[j];
  if(!(b>0)||!(a>=15&&a<=75)){out('res','<p class="warn">Bitte einen Bruttolohn und ein Alter zwischen 15 und 75 eingeben.</p>');return;}
  var G=per==='m'?b*n:b, rent=a>=65, jung=a<18;
  var ahvBase=jung?0:Math.max(0,G-(rent?FREI:0)), alvBase=(rent||jung)?0:Math.min(G,UVGMAX), uvBase=Math.min(G,UVGMAX);
  var rows=[],notes=[];
  function row(l,an,ag,info){rows.push([l,an,ag,info||'']);}
  row('AHV/IV/EO',ahvBase*0.053,ahvBase*0.053,'je 5,3 %');
  row('ALV',alvBase*0.011,alvBase*0.011,'je 1,1 % bis '+chf(UVGMAX));
  row('Nichtberufsunfall (NBU)',uvBase*(+$('nbu').value)/100,0,pc(+$('nbu').value)+' bis '+chf(UVGMAX));
  row('Berufsunfall (BU)',0,uvBase*(+$('bu').value)/100,pc(+$('bu').value));
  var ktg=+$('ktg').value; if(ktg>0)row('Krankentaggeld',uvBase*ktg/200,uvBase*ktg/200,'je '+pc(ktg/2));
  row('Familienausgleichskasse (FAK)',0,G*(+$('fak').value)/100,String(+$('fak').value).replace('.',',')+' %');
  var k=0,bvan=0,bvag=0,bvinfo='';
  if(G>v.e&&a>=18){k=Math.min(G,v.o)-v.k;if(k<v.m)k=v.m;}
  if(k>0){
    if($('bvgmode').value==='own'){bvan=k*(+$('bvgan').value)/100;bvag=k*(+$('bvgag').value)/100;bvinfo='gemäss deinen Sätzen';}
    else if(a>=25&&!rent){var r=a<=34?7:(a<=44?10:(a<=54?15:18));bvan=k*r/200;bvag=k*r/200;bvinfo='Altersgutschrift '+r+' %, hälftig';}
    else{bvinfo=a<25?'nur Risiko (unter 25)':'nach Referenzalter keine Altersgutschrift';}
  }
  row('Pensionskasse (BVG)',bvan,bvag,k>0?'koord. Lohn '+chf(k)+(bvinfo?', '+bvinfo:''):'nicht BVG-pflichtig');
  var san=0,sag=0;rows.forEach(function(r){san+=r[1];sag+=r[2];});
  var net=G-san, cost=G+sag;
  var tr=rows.map(function(r){return '<tr><th scope="row">'+r[0]+'<small>'+r[3]+'</small></th><td>'+(r[1]?'– '+chf(r[1]):'–')+'</td><td>'+(r[2]?chf(r[2]):'–')+'</td></tr>';}).join('');
  if(rent)notes.push('Ab Referenzalter: AHV nur auf dem Lohn über dem Freibetrag von '+chf(FREI)+' pro Jahr, keine ALV. Das Referenzalter der Frauen steigt bis 2028 schrittweise auf 65; bei Jahrgängen mit tieferem Referenzalter bitte selbst prüfen.');
  if(jung)notes.push('AHV-Beiträge beginnen am 1. Januar nach dem 17. Geburtstag. Vorher sind Lohnbeiträge nur in Ausnahmefällen geschuldet; hier sind keine AHV- und ALV-Beiträge gerechnet.');
  if(a>=18&&a<25&&k>0&&$('bvgmode').value==='min')notes.push('Unter 25 Jahren ist nur das Risiko Tod und Invalidität versichert. Den Risikobeitrag legt die Pensionskasse fest; er ist hier nicht enthalten.');
  notes.push('Nicht enthalten: Quellensteuer, Verwaltungskosten der AHV-Ausgleichskasse (Arbeitgeber), Risiko- und Verwaltungsbeiträge der Pensionskasse, Lohnzulagen und Spesen.');
  if(per==='m'&&n===13)notes.push('Pro Monat gerechnet als Jahreswert geteilt durch '+n+'. In der Praxis wird der PK-Beitrag oft auf 12 Monate verteilt, deshalb kann der Nettolohn einzelner Monate abweichen.');
  out('res','<p class="big">Nettolohn: <b>'+chf(net/(per==='m'?n:12))+'</b> pro '+(per==='m'?'Monatslohn':'Monat')+'</p>'+
   '<p>Jahr: Brutto '+chf(G)+', Abzüge '+chf(san)+' ('+pc(san/G*100)+'), Netto <b>'+chf(net)+'</b>.<br>Arbeitgeberkosten: <b>'+chf(cost)+'</b> pro Jahr, also '+pc(sag/G*100)+' Lohnnebenkosten auf dem Bruttolohn.</p>'+
   '<div class="calc-table-wrap"><table class="calc-table"><thead><tr><th scope="col">Pro Jahr</th><th scope="col">Arbeitnehmer</th><th scope="col">Arbeitgeber</th></tr></thead><tbody>'+tr+
   '<tr class="sum"><th scope="row">Total</th><td>– '+chf(san)+'</td><td>'+chf(sag)+'</td></tr></tbody></table></div>'+
   '<ul>'+notes.map(function(s){return '<li>'+s+'</li>';}).join('')+'</ul>');
});
"""

import tools_kuendigung as _tk  # noqa: E402

CALCS = {
    "brutto-netto": (LOHN_FORM, LOHN_JS, ["Art. 5 AHVG", "Art. 6quater AHVV", "Art. 3 AVIG", "Art. 91 UVG", "Art. 8 und 16 BVG", "kant. Familienzulagengesetze"]),
    "kuendigung": (_tk.FORM, _tk.JS, ["Art. 335b OR", "Art. 335c OR", "Art. 336c OR", "BGE 134 III 354", "BGE 143 III 21", "BGE 148 III 126"]),
    "lohnfortzahlung": (LOHNF_FORM, LOHNF_JS, ["Art. 324a OR", "Art. 324b OR"]),
    "ferien": (FERIEN_FORM, FERIEN_JS, ["Art. 329a OR", "Art. 329b OR"]),
    "bvg": (BVG_FORM, BVG_JS, ["Art. 2 BVG", "Art. 7–8 BVG", "Art. 16 BVG"]),
}
