#!/usr/bin/env bash
set -euo pipefail
RUN_ID="${1:-}"
OUT_DIR="tools/asset-foundry/out/visual_qa"
mkdir -p "$OUT_DIR"
if [ -z "$RUN_ID" ]; then
  RUN_ID=$(gh run list --workflow=hotel3d-visual-qa.yml --limit 1 --json databaseId --jq '.[0].databaseId')
fi
echo "Downloading hotel3d-visual-qa artifact from run $RUN_ID -> $OUT_DIR"
gh run download "$RUN_ID" -n hotel3d-visual-qa -D "$OUT_DIR"
ls -la "$OUT_DIR" "$OUT_DIR/screenshots"
