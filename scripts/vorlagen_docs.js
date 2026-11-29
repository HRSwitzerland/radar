// Erzeugt aus data/vorlagen.json je eine Word-Datei (assets/downloads/vorlagen/<slug>.docx).
// PDF danach mit LibreOffice: siehe scripts/vorlagen_docs.sh
// Lokal ausführen; build.py hängt nicht davon ab.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Header, Footer, AlignmentType,
  BorderStyle, TabStopType, LevelFormat,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const data = JSON.parse(fs.readFileSync(path.join(ROOT, "data", "vorlagen.json"), "utf8"));
const OUT = path.join(ROOT, "assets", "downloads", "vorlagen");
fs.mkdirSync(OUT, { recursive: true });

const FONT = "Arial";
const INK = "1F1B2E";
const MUTED = "6B6780";

// Text mit [Platzhaltern] in Runs zerlegen; Platzhalter gelb hinterlegt.
function runs(text, opts = {}) {
  const parts = text.split(/(\[[^\]]*\])/g).filter((p) => p !== "");
  return parts.map((p) =>
    p.startsWith("[")
      ? new TextRun({ text: p, font: FONT, size: opts.size || 22, bold: !!opts.bold, color: INK, highlight: "yellow" })
      : new TextRun({ text: p, font: FONT, size: opts.size || 22, bold: !!opts.bold, color: INK })
  );
}

function sigBlock(spec) {
  const [l, r] = spec.split(";");
  const line = "_____________________________";
  const out = [new Paragraph({ keepNext: true, spacing: { before: 480, after: 0 }, children: [] })];
  out.push(new Paragraph({ keepNext: true,
    tabStops: [{ type: TabStopType.LEFT, position: 5000 }],
    spacing: { after: 0 },
    children: [new TextRun({ text: line, font: FONT, size: 22, color: INK }),
               ...(r !== undefined && r !== "" ? [new TextRun({ text: "\t" + line, font: FONT, size: 22, color: INK })] : [])],
  }));
  const label = [...runs(l || "", { size: 20 })];
  if (r) { label.push(new TextRun({ text: "\t", font: FONT, size: 20 })); label.push(...runs(r, { size: 20 })); }
  out.push(new Paragraph({ tabStops: [{ type: TabStopType.LEFT, position: 5000 }], spacing: { after: 240 }, children: label }));
  return out;
}

function build(v) {
  const children = [];
  // Absätze vom letzten Zwischentitel bis zum Unterschriftenblock zusammenhalten
  const keep = new Set();
  v.text.forEach((l, i) => {
    if (!l.startsWith("=SIG:")) return;
    for (let j = i - 1; j >= 0; j--) { keep.add(j); if (v.text[j].startsWith("## ") || v.text[j].startsWith("=SIG:")) break; }
  });
  v.text.forEach((line, idx) => {
    const nextSig = keep.has(idx);
    if (line === "|") { children.push(new Paragraph({ keepNext: nextSig, spacing: { after: 120 }, children: [] })); return; }
    if (line.startsWith("=SIG:")) { children.push(...sigBlock(line.slice(5))); return; }
    if (line.startsWith("## ")) {
      children.push(new Paragraph({ keepNext: true, spacing: { before: 240, after: 80 }, children: runs(line.slice(3), { bold: true }) }));
      return;
    }
    if (line.startsWith("# ")) {
      children.push(new Paragraph({ keepNext: true, spacing: { before: 240, after: 200 }, children: runs(line.slice(2), { bold: true, size: 26 }) }));
      return;
    }
    if (line.startsWith("- ")) {
      children.push(new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 80 }, children: runs(line.slice(2)) }));
      return;
    }
    children.push(new Paragraph({ keepNext: nextSig, spacing: { after: 160, line: 300 }, children: runs(line) }));
  });

  const small = (t) => new TextRun({ text: t, font: FONT, size: 16, color: MUTED });
  const doc = new Document({
    creator: "HR Radar",
    title: v.title,
    description: "Muster von HR Radar (hr-radar.ch). Ohne Gewähr.",
    styles: { default: { document: { run: { font: FONT, size: 22, color: INK } } } },
    numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 360, hanging: 260 } } } }] }] },
    sections: [{
      properties: { page: { margin: { top: 1300, bottom: 1300, left: 1300, right: 1300 } } },
      headers: { default: new Header({ children: [new Paragraph({
        border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "D9D6E3", space: 4 } },
        children: [small("Muster: " + v.title + "  ·  Vorlage von HR Radar, hr-radar.ch  ·  ohne Gewähr")],
      })] }) },
      footers: { default: new Footer({ children: [new Paragraph({
        children: [small("Ohne Gewähr. Diese Vorlage ersetzt keine Rechtsberatung und ist vor der Verwendung an den Einzelfall, den Arbeitsvertrag und einen allfälligen GAV anzupassen. Gelb markierte Stellen ergänzen und Optionen streichen.")],
      })] }) },
      children,
    }],
  });
  return Packer.toBuffer(doc).then((buf) => fs.writeFileSync(path.join(OUT, v.slug + ".docx"), buf));
}

Promise.all(data.vorlagen.map(build)).then(() => console.log("OK:", data.vorlagen.length, "Word-Dateien in", OUT));
