#!/usr/bin/env bash
set -euo pipefail
OUT_DIR="tools/asset-foundry/out/visual_qa"
mkdir -p "$OUT_DIR"

echo "Fetching Visual QA results from origin/visual-qa-results -> $OUT_DIR"
git fetch origin visual-qa-results
rm -rf "$OUT_DIR/screenshots"
git archive origin/visual-qa-results visual-qa/ | tar -x --strip-components=1 -C "$OUT_DIR"
ls -la "$OUT_DIR" "$OUT_DIR/screenshots" 2>/dev/null || ls -la "$OUT_DIR"
