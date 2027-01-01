#!/bin/sh
# Vorlagen neu erzeugen: Sprachdateien aus scripts/vorlagen_i18n, Word aus data/(<lang>/)vorlagen.json, danach PDF per LibreOffice.
set -e
cd "$(dirname "$0")/.."
python3 scripts/vorlagen_i18n/gen.py
node scripts/vorlagen_docs.js
cd assets/downloads/vorlagen
for f in *.docx; do zip -d "$f" '*/' >/dev/null 2>&1 || true; done
soffice --headless --convert-to pdf *.docx >/dev/null 2>&1
ls -la
