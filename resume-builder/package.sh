#!/bin/sh
# Rebuild dist/resume-builder.zip: the skill folder at the root of the archive,
# which is the layout the Claude apps expect for an uploaded skill.
set -e
cd "$(dirname "$0")"
mkdir -p dist
rm -f dist/resume-builder.zip
cd skills
zip -r -q ../dist/resume-builder.zip resume-builder -x "*/__pycache__/*" "*.pyc" "*.DS_Store"
cd ..
echo "Wrote dist/resume-builder.zip"
unzip -l dist/resume-builder.zip
