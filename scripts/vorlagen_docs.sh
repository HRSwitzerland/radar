#!/bin/sh
# Vorlagen neu erzeugen: Word aus data/vorlagen.json, danach PDF per LibreOffice.
set -e
cd "$(dirname "$0")/.."
node scripts/vorlagen_docs.js
cd assets/downloads/vorlagen
for f in *.docx; do zip -d "$f" '*/' >/dev/null 2>&1 || true; done
soffice --headless --convert-to pdf *.docx >/dev/null 2>&1
ls -la
