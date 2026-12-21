#!/usr/bin/env bash
# Weekly snapshot refresh for 「첫 단골」.
#
# Reads GENRANK_API_KEY from the environment only (never writes it to disk).
# 1) fetch the newest measurement week from GenRank API v2 (resumes from cache
#    when one run hits the time budget), 2) rebuild the static pages,
#    3) verify, 4) commit + push if the snapshot changed.
#
# Usage:
#   GENRANK_API_KEY=... scripts/weekly_refresh.sh
#   # dry run without commit/push:
#   WEEKLY_REFRESH_NO_COMMIT=1 GENRANK_API_KEY=... scripts/weekly_refresh.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -z "${GENRANK_API_KEY:-}" ]; then
  echo "GENRANK_API_KEY is not set in the environment." >&2
  exit 2
fi

CACHE_DIR="${GENRANK_CACHE_DIR:-$HOME/.cache/first-dangol-genrank}"
ok=0
for attempt in 1 2 3; do
  set +e
  python3 scripts/build_data.py \
    --cache "$CACHE_DIR" \
    --per-minute 28 \
    --max-seconds 1500 \
    --refresh-meta
  code=$?
  set -e
  if [ "$code" -eq 0 ]; then
    ok=1
    break
  fi
  if [ "$code" -ne 3 ]; then
    echo "build_data.py failed with exit code $code" >&2
    exit "$code"
  fi
  echo "Partial snapshot (attempt $attempt); resuming from cache..."
done
if [ "$ok" -ne 1 ]; then
  echo "Snapshot did not complete after 3 attempts." >&2
  exit 3
fi

python3 scripts/build_static.py
python3 scripts/check.py

if [ "${WEEKLY_REFRESH_NO_COMMIT:-0}" = "1" ]; then
  echo "WEEKLY_REFRESH_NO_COMMIT=1: skipping commit/push."
  exit 0
fi

git add data r q e index.html 404.html sitemap.xml robots.txt
if git diff --cached --quiet; then
  echo "No snapshot changes for this run."
  exit 0
fi
WEEK=$(python3 -c "import json;print(json.load(open('data/index.json'))['meta']['week_start'])")
git commit -m "data: weekly GenRank snapshot ($WEEK)"
git push origin main
