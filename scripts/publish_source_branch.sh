#!/usr/bin/env bash
# Publish the lean review source branch (`source`) from the current `main` tree.
#
# `main` also carries ~1,450 generated static HTML pages (r/, q/, e/, sitemap.xml)
# for GitHub Pages. Code reviewers only need the source tree, so `source`
# mirrors main without those generated files (about 56 files: code, data,
# scripts, README/API_USAGE, screenshots).
#
# Usage:  scripts/publish_source_branch.sh
set -euo pipefail
cd "$(dirname "$0")/.."

MAIN_SHA=$(git rev-parse main)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

export GIT_INDEX_FILE="$TMP/index"
git read-tree main
git rm -r --cached -q --ignore-unmatch r q e sitemap.xml
TREE=$(git write-tree)

PARENT=$(git rev-parse -q --verify refs/heads/source || true)
if [ -n "$PARENT" ]; then
  COMMIT=$(git commit-tree "$TREE" -p "$PARENT" -m "source: sync from main $(git rev-parse --short main)")
else
  COMMIT=$(git commit-tree "$TREE" -m "source: 첫 단골 source tree (generated static pages excluded)")
fi

git branch -f source "$COMMIT"
git push -q -f origin source
echo "source branch -> $COMMIT"
