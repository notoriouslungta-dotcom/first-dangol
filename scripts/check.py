#!/usr/bin/env python3
"""Sanity checks for the 「첫 단골」 static site and its GenRank snapshot.

Run:  python3 scripts/check.py

Exit code 0 when every check passes. No network calls.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
KST = timezone(timedelta(hours=9))

FORBIDDEN_TEXT = ["1위"]
SECRET_PATTERNS = [re.compile(r"grk_[A-Za-z0-9]{8,}"), re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}")]
PANEL_SIZE = 6


def main() -> int:
    errors = []
    warnings = []

    index_path = DATA / "index.json"
    if not index_path.exists():
        print("data/index.json missing — run scripts/build_data.py first")
        return 1
    index = json.loads(index_path.read_text(encoding="utf-8"))
    meta = index["meta"]

    if len(meta.get("panel") or []) != PANEL_SIZE:
        errors.append("meta.panel must list the current %d models" % PANEL_SIZE)
    for key in ("week_start", "methodology_version", "attribution", "guardrail"):
        if not meta.get(key):
            errors.append("meta.%s missing" % key)
    if meta.get("attribution") != "출처: GenRank.com":
        errors.append("attribution must read 출처: GenRank.com")

    regions = index.get("regions") or []
    if len(regions) != 25:
        errors.append("expected 25 Seoul districts, found %d" % len(regions))
    if len({r["slug"] for r in regions}) != len(regions):
        errors.append("duplicate region slugs in index")

    try:
        ws = date.fromisoformat(meta["week_start"])
        today = datetime.now(KST).date()
        age_days = (today - ws).days
        if age_days > 14:
            warnings.append("snapshot week_start %s is %d days old" % (meta["week_start"], age_days))
    except Exception as exc:
        errors.append("bad week_start: %s" % exc)

    total_pairs = 0
    total_candidates = 0
    with_history = 0
    for reg in regions:
        slug = reg["slug"]
        if not slug.startswith("seoul-"):
            errors.append("non-Seoul region in index: %s" % slug)
        path = ROOT / reg["file"]
        if not path.exists():
            errors.append("region file missing: %s" % reg["file"])
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        cats = payload.get("categories") or {}
        if not cats:
            errors.append("%s has no categories" % slug)
        if set(reg.get("available") or []) != set(cats.keys()):
            errors.append("%s: index.available differs from region file categories" % slug)
        for key, cat in cats.items():
            total_pairs += 1
            q = cat.get("question") or {}
            if not q.get("slug", "").endswith("--" + slug) or not q.get("text"):
                errors.append("%s/%s: question slug/text missing" % (slug, key))
            cands = cat.get("candidates") or []
            if not cands:
                errors.append("%s/%s: no candidates" % (slug, key))
            if len(cands) > 5:
                errors.append("%s/%s: more than 5 candidates" % (slug, key))
            if cat.get("history_available"):
                with_history += 1
            for i, cand in enumerate(cands):
                total_candidates += 1
                if not cand.get("public_url", "").startswith("https://www.genrank.com/ko-kr/e/"):
                    errors.append("%s/%s: bad public_url for %s" % (slug, key, cand.get("name")))
                by_model = cand.get("by_model") or []
                if len(by_model) != PANEL_SIZE:
                    errors.append("%s/%s/%s: by_model must have %d entries" % (slug, key, cand.get("name"), PANEL_SIZE))
                if cand.get("mentions") != sum(int(m.get("mentions") or 0) for m in by_model):
                    errors.append("%s/%s/%s: mentions != sum(by_model.mentions)" % (slug, key, cand.get("name")))
                if cand.get("trials") != sum(int(m.get("trials") or 0) for m in by_model):
                    errors.append("%s/%s/%s: trials != sum(by_model.trials)" % (slug, key, cand.get("name")))
                if cand.get("models_mentioning") != sum(1 for m in by_model if (m.get("mentions") or 0) > 0):
                    errors.append("%s/%s/%s: models_mentioning mismatch" % (slug, key, cand.get("name")))
                if i > 0 and cand["mentions"] > cands[i - 1]["mentions"]:
                    errors.append("%s/%s: candidates not sorted by mentions" % (slug, key))
                if not (0 <= int(cand.get("models_mentioning") or 0) <= PANEL_SIZE):
                    errors.append("%s/%s: models_mentioning out of range" % (slug, key))
            for src in cat.get("cited_sources") or []:
                if not src.get("domain") or int(src.get("answers") or 0) <= 0:
                    errors.append("%s/%s: malformed cited source" % (slug, key))

    # Text guardrails: no "1위" and no secret-looking strings anywhere in shipped files.
    for path in [ROOT / "index.html", ROOT / "app.js", ROOT / "style.css", *DATA.rglob("*.json")]:
        text = path.read_text(encoding="utf-8")
        for word in FORBIDDEN_TEXT:
            if word in text:
                errors.append("%s contains forbidden text: %s" % (path.relative_to(ROOT), word))
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                errors.append("%s looks like it contains a secret" % path.relative_to(ROOT))

    # App essentials present in shipped JS/HTML.
    app_js = (ROOT / "app.js").read_text(encoding="utf-8")
    for needle in ("출처: GenRank.com", "업체 품질이나 판매 순위가 아닙니다", "방문 전 영업시간·가격을 확인하세요", "localStorage", "toDataURL"):
        if needle not in app_js and needle not in (ROOT / "index.html").read_text(encoding="utf-8"):
            errors.append("app is missing required text/feature: %s" % needle)

    summary = {
        "week_start": meta.get("week_start"),
        "methodology_version": meta.get("methodology_version"),
        "regions": len(regions),
        "pairs": total_pairs,
        "candidates": total_candidates,
        "pairs_with_history": with_history,
        "warnings": warnings,
        "errors": errors,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
