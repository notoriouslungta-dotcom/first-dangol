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
    static_files = [p for p in [ROOT / "index.html", ROOT / "404.html", ROOT / "app.js", ROOT / "style.css",
                                ROOT / "robots.txt", ROOT / "sitemap.xml", ROOT / "favicon.svg"] if p.exists()]
    static_files += sorted((ROOT / "r").glob("*/index.html"))
    static_files += sorted((ROOT / "q").glob("*/index.html"))
    static_files += sorted((ROOT / "e").glob("*/index.html"))
    for path in [*static_files, *DATA.rglob("*.json")]:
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

    # ---- static SEO build checks (scripts/build_static.py)
    index_html = (ROOT / "index.html").read_text(encoding="utf-8")
    for needle in ('<meta name="description"', 'property="og:title"', 'property="og:description"',
                   'property="og:image"', 'property="og:url"', 'rel="canonical"', 'twitter:card',
                   'id="staticPreview"', '프릳츠 도화점', '마포 카페 추천해 줘', '24개 AI 답변 중',
                   '18번 언급', '서울특별시 마포구', 'https://www.genrank.com/ko-kr/r/seoul-mapo',
                   'https://www.genrank.com/ko-kr/c/places-cafes/r/seoul-mapo',
                   'https://www.genrank.com/ko-kr/e/', '이사 온 첫 달', '매주 월요일'):
        if needle not in index_html:
            errors.append("index.html missing static SEO/preview item: %s" % needle)
    if "불러오는 중" in index_html:
        errors.append("index.html still contains '불러오는 중' before JS")

    og_path = ROOT / "assets" / "og-image.png"
    if not og_path.exists():
        errors.append("assets/og-image.png missing")
    else:
        head = og_path.read_bytes()[:24]
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append("assets/og-image.png is not a PNG")
        else:
            import struct
            w, h = struct.unpack(">II", head[16:24])
            if (w, h) != (1200, 630):
                errors.append("assets/og-image.png must be 1200x630, got %dx%d" % (w, h))
    if not (ROOT / "favicon.svg").exists():
        errors.append("favicon.svg missing")

    sitemap_text = (ROOT / "sitemap.xml").read_text(encoding="utf-8") if (ROOT / "sitemap.xml").exists() else ""
    robots_text = (ROOT / "robots.txt").read_text(encoding="utf-8") if (ROOT / "robots.txt").exists() else ""
    base = "https://notoriouslungta-dotcom.github.io/first-dangol"
    if "Allow: /" not in robots_text or (base + "/sitemap.xml") not in robots_text:
        errors.append("robots.txt must allow crawling and point to sitemap.xml")
    if (base + "/") not in sitemap_text:
        errors.append("sitemap.xml missing home URL")

    def check_meta(path, canonical_path):
        t = path.read_text(encoding="utf-8")
        for needle in ('<meta name="description"', 'property="og:title"', 'property="og:description"',
                       'property="og:image"', 'property="og:url"', 'rel="canonical"',
                       base + canonical_path + '"'):
            if needle not in t:
                errors.append("%s missing meta: %s" % (path.relative_to(ROOT), needle))
        return t

    region_pages = sorted((ROOT / "r").glob("*/index.html"))
    if len(region_pages) != 25:
        errors.append("expected 25 region static pages, found %d" % len(region_pages))
    question_pages = sorted((ROOT / "q").glob("*/index.html"))
    if len(question_pages) != total_pairs:
        errors.append("expected %d question static pages, found %d" % (total_pairs, len(question_pages)))
    for reg in regions:
        slug = reg["slug"]
        path = ROOT / "r" / slug / "index.html"
        if not path.exists():
            errors.append("missing region page: r/%s/index.html" % slug)
            continue
        t = check_meta(path, "/r/%s/" % slug)
        if "%s/r/%s" % (base.replace("https://notoriouslungta-dotcom.github.io/first-dangol", "https://www.genrank.com/ko-kr"), slug) not in t:
            errors.append("r/%s missing GenRank region link" % slug)
        if "https://www.genrank.com/ko-kr/c/" not in t:
            errors.append("r/%s missing GenRank category×region link" % slug)
        if "https://www.genrank.com/ko-kr/e/" not in t:
            errors.append("r/%s missing GenRank entity link" % slug)
        if "%s/r/%s/" % (base, slug) not in sitemap_text:
            errors.append("sitemap missing region page: %s" % slug)
        if not (ROOT / "q" / ("%s--%s" % ("places-cafes", slug)) / "index.html").exists():
            errors.append("missing question page for places-cafes--%s" % slug)
    for path in question_pages:
        qslug = path.parent.name
        leaf, _, slug = qslug.partition("--")
        t = check_meta(path, "/q/%s/" % qslug)
        if ("https://www.genrank.com/ko-kr/c/%s/r/%s" % (leaf, slug)) not in t and ("https://www.genrank.com/ko-kr/c/%s/r/%s" % (leaf, slug)) not in t.replace("%2F", "/"):
            errors.append("q/%s missing GenRank category×region link" % qslug)
        if ("https://www.genrank.com/ko-kr/r/%s" % slug) not in t:
            errors.append("q/%s missing GenRank region link" % qslug)
        if "https://www.genrank.com/ko-kr/e/" not in t:
            errors.append("q/%s missing GenRank entity link" % qslug)
        if "%s/q/%s/" % (base, qslug) not in sitemap_text:
            errors.append("sitemap missing question page: %s" % qslug)

    from urllib.parse import quote as url_quote
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_static  # noqa: E402
    entity_payloads = {
        reg["slug"]: json.loads((ROOT / reg["file"]).read_text(encoding="utf-8"))
        for reg in regions
    }
    entity_slugs = build_static.collect_entity_slugs(entity_payloads)
    entity_pages = sorted((ROOT / "e").glob("*/index.html"))
    if len(entity_pages) != len(entity_slugs):
        errors.append("expected %d entity static pages, found %d" % (len(entity_slugs), len(entity_pages)))
    for path in entity_pages:
        eslug = path.parent.name
        t = check_meta(path, "/e/%s/" % url_quote(eslug, safe=""))
        if "https://www.genrank.com/ko-kr/e/" not in t:
            errors.append("e/%s missing GenRank entity link" % eslug)
        if ("%s/e/%s/" % (base, url_quote(eslug, safe=""))) not in sitemap_text:
            errors.append("sitemap missing entity page: %s" % eslug)
    expected_sitemap = 1 + len(regions) + total_pairs + len(entity_slugs)
    if sitemap_text.count("<loc>") != expected_sitemap:
        errors.append("sitemap has %d URLs, expected %d" % (sitemap_text.count("<loc>"), expected_sitemap))

    # API-calling code must live at the repository root so reviewers find it first.
    root_build = ROOT / "build_data.py"
    if not root_build.exists():
        errors.append("build_data.py missing at repository root")
    else:
        bt = root_build.read_text(encoding="utf-8")
        for needle in ("https://www.genrank.com/api/v2", "urllib.request", "GENRANK_API_KEY", "/questions/%s--%s/results"):
            if needle not in bt:
                errors.append("build_data.py missing API usage marker: %s" % needle)
    if not (ROOT / "API_USAGE.md").exists():
        errors.append("API_USAGE.md missing at repository root")
    if not (ROOT / "scripts" / "weekly_refresh.sh").exists():
        errors.append("scripts/weekly_refresh.sh missing")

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
