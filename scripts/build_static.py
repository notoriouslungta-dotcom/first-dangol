#!/usr/bin/env python3
"""Generate the static (pre-JavaScript) HTML for 「첫 단골」.

Search engines and AI reviewers read the first HTML of a page without running
JavaScript. This script writes, from the saved GenRank API v2 snapshot in
``data/`` (no API calls):

  * ``index.html``                 — app shell + static Mapo-gu 4-week preview
  * ``r/<region>/index.html``      — 25 Seoul district landing pages
  * ``q/<question-slug>/index.html`` — 359 region-question pages (5 candidates each)
  * ``404.html``, ``sitemap.xml``, ``robots.txt``

Every generated page links back to the matching GenRank.com pages
(region / category×region / entity) and carries its own title, description,
canonical URL and Open Graph / Twitter card tags.

Run:  python3 scripts/build_static.py
"""
from __future__ import annotations

import html
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BASE = "https://notoriouslungta-dotcom.github.io/first-dangol"
GENRANK = "https://www.genrank.com/ko-kr"
OG_IMAGE = BASE + "/assets/og-image.png"
BUILD_DATE = date.today().isoformat()

CORE_ORDER = [
    "places-cafes", "services-beauty-hair", "services-fitness-gyms", "services-fitness-yoga",
    "services-health-dental", "services-health-oriental", "services-pets-vets",
    "services-events-wedding", "services-events-photography", "services-events-florists",
    "services-home-cleaning", "services-home-remodeling", "services-realestate-agents",
    "services-health-dermatology", "services-beauty-skincare", "services-beauty-spa",
    "services-education-english", "services-education-math", "services-health-mental",
    "services-care-senior", "services-care-postpartum", "services-health-obgyn",
    "services-health-pediatrics",
]

MISSION_LABELS = {
    "places-cafes": "카페",
    "services-beauty-hair": "미용실",
    "services-fitness-gyms": "헬스장",
    "services-fitness-yoga": "요가·필라테스",
    "services-health-dental": "치과",
    "services-health-oriental": "한의원",
    "services-pets-vets": "동물병원",
    "services-events-wedding": "웨딩홀",
    "services-events-photography": "사진관",
    "services-events-florists": "꽃집",
    "services-home-cleaning": "청소",
    "services-home-remodeling": "인테리어",
    "services-realestate-agents": "부동산",
    "services-health-dermatology": "피부과",
    "services-beauty-skincare": "에스테틱",
    "services-beauty-spa": "스파·마사지",
    "services-education-english": "영어학원",
    "services-education-math": "수학학원",
    "services-health-mental": "마음 상담",
    "services-care-senior": "요양원",
    "services-care-postpartum": "산후조리원",
    "services-health-obgyn": "산부인과",
    "services-health-pediatrics": "소아과",
}

MISSION_TASKS = {
    "places-cafes": "후보 중 한 곳에 가서 음료 한 잔 마셔 보기",
    "services-beauty-hair": "후보 중 한 곳에 들러 상담만 받아 봐도 좋아요",
    "services-fitness-gyms": "후보 중 한 곳에 하루 체험권이나 상담을 문의해 보기",
    "services-fitness-yoga": "후보 중 한 곳의 체험 수업에 들어가 보기",
    "services-health-dental": "후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기",
    "services-health-oriental": "후보 중 한 곳에 들러 상담을 받아 보기",
    "services-pets-vets": "후보 중 한 곳에 아이 건강검진 문의하고 들러 보기",
    "services-events-wedding": "후보 중 한 곳에 상담 예약을 잡아 보기",
    "services-events-photography": "후보 중 한 곳의 촬영 상담을 문의해 보기",
    "services-events-florists": "후보 중 한 곳에 가서 꽃 한 다발 사 보기",
    "services-home-cleaning": "후보 중 한 곳에 견적을 문의해 보기",
    "services-home-remodeling": "후보 중 한 곳에 상담을 신청해 보기",
    "services-realestate-agents": "후보 중 한 곳에 동네 시세를 물어봐도 좋아요",
    "services-health-dermatology": "후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기",
    "services-beauty-skincare": "후보 중 한 곳에 피부 상담을 받아 보기",
    "services-beauty-spa": "후보 중 한 곳에 가서 마사지 한 번 받아 보기",
    "services-education-english": "후보 중 한 곳에 레벨 테스트를 문의해 보기",
    "services-education-math": "후보 중 한 곳에 상담을 문의해 보기",
    "services-health-mental": "후보 중 한 곳에 상담 일정을 문의해 보기",
    "services-care-senior": "후보 중 한 곳에 방문 상담을 문의해 보기",
    "services-care-postpartum": "후보 중 한 곳에 이용 요금을 문의해 보기",
    "services-health-obgyn": "후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기",
    "services-health-pediatrics": "후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기",
}

MODEL_SHORT = {
    "openai/gpt-6-luna": "GPT",
    "serpapi/naver-ai-overview": "Naver 브리핑",
    "anthropic/claude-haiku-5.5": "Claude",
    "google/gemini-3.5-flash-lite": "Gemini",
    "serpapi/google-ai-overview": "Google AIO",
    "serpapi/naver-ai-mode": "Naver 탭",
}

SOURCE_TYPE_KO = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "지도·디렉터리",
    "shopping": "쇼핑", "media": "미디어", "reference": "자료", "public": "공공", "other": "기타",
}

ORDINAL = {2: "두", 3: "세", 4: "네", 5: "다섯"}

TYPE_CATS = {
    "cleaning": ["services-home-cleaning", "services-home-remodeling", "services-realestate-agents"],
    "pets": ["services-pets-vets"],
    "wedding": ["services-events-wedding", "services-events-photography", "services-events-florists"],
    "skin": ["services-health-dermatology", "services-beauty-skincare", "services-beauty-spa"],
    "study": ["services-education-english", "services-education-math"],
    "mind": ["services-health-mental"],
    "parents": ["services-care-senior"],
    "baby": ["services-care-postpartum", "services-health-obgyn", "services-health-pediatrics"],
}


def e(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def week_range_text(week_start: str) -> str:
    d = date.fromisoformat(week_start)
    weekday = ["월", "화", "수", "목", "금", "토", "일"][d.weekday()]
    end = d + timedelta(days=6)
    return f"{week_start} ({weekday}) ~ {end.month:02d}-{end.day:02d}"


def genrank_region_url(slug: str) -> str:
    return f"{GENRANK}/r/{quote(slug)}"


def genrank_category_region_url(leaf: str, slug: str) -> str:
    return f"{GENRANK}/c/{quote(leaf)}/r/{quote(slug)}"


def showcase(candidates):
    """Mirror app.js showcaseCandidates(): top 3 with distinct badges."""
    pool = sorted(candidates or [], key=lambda c: c.get("order_by_mentions") or 0)
    if not pool:
        return []
    used = set()
    top = []

    def add(c, badge, cls):
        top.append({"cand": c, "badge": badge, "cls": cls})
        used.add(c["slug"])

    add(pool[0], "가장 많이 불린 후보", "badge-1")
    rest = [c for c in pool if c["slug"] not in used]
    if rest:
        second = sorted(
            rest,
            key=lambda c: (-(c.get("models_mentioning") or 0), -(c.get("mentions") or 0), c.get("order_by_mentions") or 0),
        )[0]
        add(second, "가장 여러 AI가 꼽은 후보", "badge-2")
    rest = [c for c in pool if c["slug"] not in used]
    if rest:
        fresh = next((c for c in rest if c.get("new_this_week") is True), None)
        hidden = next((c for c in rest if c.get("models_mentioning") == 1), None)
        if fresh:
            add(fresh, "이번 주 새로 꼽힌 후보", "badge-3")
        elif hidden:
            add(hidden, "한 AI만 꼽은 숨은 후보", "badge-3")
        else:
            n = rest[0].get("order_by_mentions") or 0
            add(rest[0], f"{ORDINAL.get(n, n)} 번째로 많이 불린 후보", "badge-3")
    return top


def rest_labels(pool, top):
    used = {t["cand"]["slug"] for t in top}
    out = []
    for c in pool:
        if c["slug"] in used:
            continue
        if c.get("new_this_week") is True:
            label = "이번 주 새로 꼽힘"
        elif c.get("models_mentioning") == 1:
            label = "한 AI만 꼽음"
        else:
            n = c.get("order_by_mentions") or 0
            label = f"{ORDINAL.get(n, n)} 번째로 많이 불림"
        out.append({"cand": c, "badge": label, "cls": "badge-plain"})
    return out


def plan_missions(cats, cat_names, types=("basic",)):
    """Mirror app.js planMissions() for the default 'basic' life type."""
    available = {k for k, v in cats.items() if (v.get("candidates") or [])}
    steps = []
    if "cleaning" in types:
        steps.append(TYPE_CATS["cleaning"])
    steps.append(["places-cafes"])
    steps.append(["services-beauty-hair"])
    for t in ["pets", "wedding", "skin", "study", "mind", "parents", "baby"]:
        if t in types:
            steps.append(TYPE_CATS[t])
    steps.append(["services-fitness-gyms", "services-fitness-yoga"])
    steps.append(["services-health-dental", "services-health-oriental"])

    used = set()
    plan = []
    pending = None

    def push(key, sub):
        used.add(key)
        plan.append({"week": len(plan) + 1, "key": key, "sub": sub})

    for step in steps:
        if len(plan) >= 4:
            break
        primary = step[0]
        primary_name = cat_names.get(primary) or MISSION_LABELS.get(primary, primary)
        found = next((k for k in step if k in available and k not in used), None)
        if found:
            sub = pending or (primary_name if found != primary else None)
            push(found, sub)
            pending = None
        else:
            pending = primary_name
    fallback = [k for k in CORE_ORDER if k in available and k not in used]
    while len(plan) < 4 and fallback:
        push(fallback.pop(0), pending)
        pending = None
    return plan


def model_dots_html(cand, panel):
    items = []
    by_id = {m.get("model_id"): m for m in (cand.get("by_model") or [])}
    for p in panel:
        m = by_id.get(p["model_id"]) or {}
        on = (m.get("mentions") or 0) > 0
        label = f"{p['name']}: {m.get('trials', 0)}번 중 {m.get('mentions', 0)}번 언급"
        short = MODEL_SHORT.get(p["model_id"], str(p.get("name", "")).split(" ")[0])
        items.append(
            f'<li class="{"on" if on else ""}" title="{e(label)}" aria-label="{e(label)}">'
            f'<span class="dot" aria-hidden="true"></span>{e(short)}</li>'
        )
    return '<ul class="model-dots" aria-label="AI 서비스별 언급">' + "".join(items) + "</ul>"


def meta_head(title, desc, canonical_path, depth=0, og_type="website", jsonld=None, extra=None):
    prefix = "../" * depth
    canonical = BASE + canonical_path
    tags = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(desc)}">',
        '<meta name="robots" content="index,follow">',
        f'<link rel="canonical" href="{e(canonical)}">',
        f'<link rel="icon" type="image/svg+xml" href="{prefix}favicon.svg">',
        f'<meta property="og:type" content="{e(og_type)}">',
        '<meta property="og:site_name" content="첫 단골">',
        '<meta property="og:locale" content="ko_KR">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:image" content="{e(OG_IMAGE)}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:alt" content="첫 단골 — 이사 온 동네, AI 6곳이 불러 준 첫 단골 후보 4주">',
        f'<meta property="og:url" content="{e(canonical)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
        f'<meta name="twitter:image" content="{e(OG_IMAGE)}">',
        '<meta name="theme-color" content="#FBF6EE">',
        f'<link rel="stylesheet" href="{prefix}style.css">',
    ]
    if extra:
        tags.extend(extra)
    if jsonld is not None:
        payload = json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/")
        tags.append(f'<script type="application/ld+json">{payload}</script>')
    return "\n  ".join(tags)


def static_appbar(meta, depth, brand_href):
    prefix = "../" * depth
    return (
        '<header class="appbar">'
        '<div class="appbar-top">'
        f'<a class="brand" href="{e(brand_href)}">첫 단골</a>'
        '<span class="brand-sub">4주 동네 정착 미션</span>'
        '</div>'
        f'<p class="meta-line">측정 주 {e(week_range_text(meta["week_start"]))} · 방법론 v{e(meta["methodology_version"])}'
        f' · 출처: <a href="{GENRANK}" target="_blank" rel="noopener">GenRank.com</a></p>'
        '</header>'
    )


def static_footer(meta, depth):
    return (
        '<footer class="static-footer">'
        f'<p class="footnote">{e(meta["guardrail"])} '
        f'<span class="footnote-src">출처: <a href="{GENRANK}" target="_blank" rel="noopener">GenRank.com</a></span></p>'
        f'<p class="tiny">측정 주 {e(week_range_text(meta["week_start"]))} · 방법론 v{e(meta["methodology_version"])}'
        f' · 지난 측정 주 {e(meta.get("previous_week", ""))} → 이번 측정 주 {e(meta["week_start"])}'
        f' · 스냅샷 생성 {e(meta.get("generated_at", ""))}</p>'
        f'<p class="tiny"><a href="{("../" * depth)}index.html">첫 단골 앱 열기</a>'
        f' · <a href="{("../" * depth)}sitemap.xml">sitemap</a></p>'
        '</footer>'
    )


def one_liner():
    return (
        "<strong>이사 온 첫 달, AI 6곳이 동네에서 이름을 부른 가게를 4주 동안 매주 한 곳씩 만나 "
        "‘첫 단골’을 만드는 모바일 웹앱</strong>입니다. 동네·이사 날짜·생활 유형을 고르면 GenRank.com 지역 질문의 "
        "‘AI 6곳이 이름을 부른 횟수’로 4주 미션 카드가 만들어지고, 다녀온 곳과 한 줄 메모로 ‘내 첫 단골’ 카드를 남깁니다."
    )


def entity_link_path(slug: str) -> str:
    return f"e/{quote(slug, safe='')}/"


def candidate_card_static(cand, badge, badge_cls, panel, entity_prefix="../../"):
    by_model = {m.get("model_id"): m for m in (cand.get("by_model") or [])}
    model_bits = []
    for p in panel:
        m = by_model.get(p["model_id"]) or {}
        model_bits.append(f"{p['name']} {m.get('mentions', 0)}/{m.get('trials', 0)}")
    href = cand.get("public_url") or ""
    return (
        f'<article class="cand static-cand">'
        f'<div class="cand-head"><span class="badge {badge_cls}">{e(badge)}</span></div>'
        f'<h3 class="cand-name">{e(cand["name"])}</h3>'
        f'<p class="count-main">최근 4주 {e(cand.get("trials"))}개 AI 답변 중 <strong>{e(cand.get("mentions"))}번 언급</strong></p>'
        f'<p class="count-sub">AI {len(panel)}곳 중 <strong>{e(cand.get("models_mentioning"))}곳</strong>이 꼽음</p>'
        + model_dots_html(cand, panel)
        + f'<p class="tiny">모델별 언급/답변: {e(" · ".join(model_bits))}</p>'
        f'<p class="static-cand-links">'
        f'<a class="g-link" href="{e(href)}" target="_blank" rel="noopener">GenRank.com에서 이 업체 보기 ↗</a>'
        f'<a class="question-link" href="{entity_prefix}{e(entity_link_path(cand["slug"]))}">{e(cand["name"])} 페이지 보기 →</a>'
        f'</p>'
        f'</article>'
    )


def question_link_path(leaf, region_slug):
    return f"q/{leaf}--{region_slug}/"


def region_link_path(slug):
    return f"r/{slug}/"


def build_question_page(index, region, cat, leaf):
    meta = index["meta"]
    panel = meta["panel"]
    region_slug = region["slug"]
    q = cat["question"]
    pool = cat.get("candidates") or []
    top = showcase(pool)
    rest = rest_labels(pool, top)
    all_cands = top + rest
    wtext = week_range_text(cat.get("week_start") or meta["week_start"])

    title = f"“{q['text']}” — {region['name_ko']} AI 6곳 답변 후보 {len(pool)}곳과 언급 횟수 | 첫 단골"
    top3_desc = ", ".join(
        f"{c['name']}({c['trials']}개 답변 중 {c['mentions']}번 언급)" for c in pool[:3]
    )
    desc = (
        f"GenRank.com 지역 질문 “{q['text']}”에 AI 6곳이 최근 4주 {cat.get('trials_total')}개 답변에서 이름을 부른 "
        f"{region['name_ko']} 후보: {top3_desc}. 측정 주 {wtext} · 방법론 v{meta['methodology_version']} · 출처: GenRank.com"
    )
    canonical = f"/{question_link_path(leaf, region_slug)}"
    gr_cat = genrank_category_region_url(leaf, region_slug)
    gr_region = genrank_region_url(region_slug)

    jsonld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{q['text']} — {region['name_ko']} AI 답변 후보",
        "numberOfItems": len(pool),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": c["name"],
                "description": f"최근 4주 {c['trials']}개 AI 답변 중 {c['mentions']}번 언급 · AI {len(panel)}곳 중 {c['models_mentioning']}곳이 꼽음",
                "url": c.get("public_url"),
            }
            for i, c in enumerate(pool)
        ],
    }

    sources = cat.get("cited_sources") or []
    sources_html = "".join(
        f'<li><span class="src-domain">{e(s["domain"])}</span>'
        f'<span class="src-count">{e(s["answers"])}회 인용</span>'
        f'<span class="src-type">{e(SOURCE_TYPE_KO.get(s.get("type"), s.get("type") or "기타"))}</span>'
        f'<span class="src-title">{e(s.get("title") or "")}</span></li>'
        for s in sources
    ) or '<li><span class="src-domain">이번 주 기록된 인용 출처가 없어요</span></li>'

    cands_html = "".join(candidate_card_static(c["cand"], c["badge"], c["cls"], panel) for c in all_cands)
    if not cands_html:
        cands_html = (
            '<div class="empty-state"><p class="empty-title">아직 이 질문에서 이름이 나온 후보가 없어요</p>'
            f'<p>다른 업종을 골라 보거나 <a href="{gr_region}" target="_blank" rel="noopener">GenRank.com {e(region["name_ko"])} 지역 페이지</a>에서 직접 확인해 보세요.</p></div>'
        )

    other_cats = "".join(
        f'<li><a href="../../{e(question_link_path(k, region_slug))}">{e(c["question"]["text"])}</a>'
        f' <span class="nav-sub">{e(c.get("name_ko") or k)}</span></li>'
        for k, c in (region.get("_categories") or {}).items()
        if k != leaf
    )

    body = (
        '<div class="app static-page">'
        + static_appbar(meta, 2, "../../index.html")
        + '<main class="main">'
        '<nav class="breadcrumb" aria-label="위치"><a href="../../index.html">첫 단골</a>'
        f' <span>›</span> <a href="../../{e(region_link_path(region_slug))}">{e(region["full_name"])}</a>'
        f' <span>›</span> <span>{e(q["text"])}</span></nav>'
        '<header class="static-hero compact">'
        f'<p class="eyebrow">GenRank 지역 질문 · {e(region["full_name"])} · {e(cat.get("name_ko") or leaf)}</p>'
        f'<h1>“{e(q["text"])}”</h1>'
        f'<p class="lede">AI {e(len(panel))}곳이 최근 4주 {e(cat.get("trials_total"))}개 답변에서 이름을 부른 {e(region["name_ko"])} 후보 {e(len(pool))}곳입니다. '
        '언급 횟수는 업체 품질이나 판매 순위가 아닙니다. 방문 전 영업시간·가격을 확인하세요.</p>'
        f'<p class="static-meta">측정 주 {e(wtext)} · 최근 4주 {e((cat.get("window") or {}).get("from_week", ""))} ~ '
        f'{e((cat.get("window") or {}).get("to_week", ""))} · 방법론 v{e(meta["methodology_version"])} · '
        '출처: <a href="' + GENRANK + '" target="_blank" rel="noopener">GenRank.com</a></p>'
        '<div class="genrank-links">'
        f'<a class="genrank-link" href="{e(gr_cat)}" target="_blank" rel="noopener">GenRank.com에서 이 질문·지역 페이지 보기 ↗</a>'
        f'<a class="genrank-link subtle" href="{e(gr_region)}" target="_blank" rel="noopener">GenRank.com에서 {e(region["name_ko"])} 지역 페이지 보기 ↗</a>'
        '</div>'
        '<div class="static-cta">'
        f'<a class="btn primary" href="../../index.html?region={e(region_slug)}#/onboarding">이 동네로 내 4주 미션 만들기</a>'
        f'<a class="btn secondary" href="../../{e(region_link_path(region_slug))}">{e(region["name_ko"])} 4주 미션 미리보기</a>'
        '</div>'
        '</header>'
        '<section aria-labelledby="cands-title">'
        f'<h2 id="cands-title" class="section-label">후보 {len(pool)}곳 · 언급 많은 순</h2>'
        '<div class="cand-list">' + cands_html + '</div>'
        '</section>'
        '<section class="static-section">'
        '<h2 class="section-label">AI가 이 질문을 답할 때 참고한 출처</h2>'
        '<ul class="source-list">' + sources_html + '</ul>'
        '<p class="tiny">이번 주 AI ' + e(len(panel)) + '곳 답변에 인용된 URL을 도메인별로 센 횟수입니다. 점수 재계산 없이 API counts만 그대로 보여 줍니다.</p>'
        '</section>'
        '<section class="static-section">'
        f'<h2 class="section-label">{e(region["name_ko"])}의 다른 업종 질문</h2>'
        '<ul class="static-link-list">' + other_cats + '</ul>'
        '</section>'
        '</main>'
        + static_footer(meta, 2)
        + '</div>'
    )
    html_doc = (
        '<!doctype html>\n<html lang="ko">\n<head>\n  '
        + meta_head(title, desc, canonical, depth=2, og_type="article", jsonld=jsonld)
        + '\n</head>\n<body>\n  <a class="skip-link" href="#mainContent">본문으로 바로가기</a>\n  '
        + body.replace('<main class="main">', '<main class="main" id="mainContent">', 1)
        + '\n  <noscript><p class="tiny" style="padding:12px 16px">이 페이지는 정적 HTML입니다. 미션을 직접 고르고 방문 기록을 남기려면 <a href="../../index.html">첫 단골 앱</a>에서 JavaScript를 켜 주세요.</p></noscript>\n</body>\n</html>\n'
    )
    return html_doc


def build_region_page(index, region, region_data):
    meta = index["meta"]
    panel = meta["panel"]
    slug = region["slug"]
    cats = region_data["categories"]
    cat_names = {k: (v.get("name_ko") or k) for k, v in cats.items()}
    plan = plan_missions(cats, cat_names, ("basic",))
    wtext = week_range_text(meta["week_start"])
    gr_region = genrank_region_url(slug)
    available_count = len(cats)

    # description uses the first (cafe, else first available) question's top 3
    first_key = plan[0]["key"] if plan else next(iter(cats), None)
    first_cat = cats.get(first_key) if first_key else None
    first_top = (first_cat or {}).get("candidates") or []
    top_desc = ", ".join(f"{c['name']}({c['mentions']}번)" for c in first_top[:3])
    title = f"{region['name_ko']} 첫 단골 — AI 6곳이 불러 준 {region['name_ko']} 카페·미용실·치과 후보 4주 | 첫 단골"
    desc = (
        f"서울특별시 {region['name_ko']}로 이사 온 첫 달, AI 6곳이 이름을 부른 동네 가게를 4주 미션으로 만나는 ‘첫 단골’ 미리보기. "
        f"{'“' + first_cat['question']['text'] + '” 후보: ' + top_desc + '. ' if first_cat else ''}"
        f"{region['name_ko']}의 {available_count}개 업종 질문·후보와 GenRank.com 원문 링크. 측정 주 {wtext} · 방법론 v{meta['methodology_version']} · 출처: GenRank.com"
    )
    canonical = f"/{region_link_path(slug)}"

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": title,
        "url": BASE + canonical,
        "inLanguage": "ko",
        "isBasedOn": gr_region,
        "about": {"@type": "Place", "name": region["full_name"]},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": available_count,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": cats[k]["question"]["text"],
                    "url": BASE + "/" + question_link_path(k, slug),
                }
                for i, k in enumerate(cats.keys())
            ],
        },
    }

    mission_cards = []
    for m in plan:
        key = m["key"]
        cat = cats.get(key) or {}
        q = cat.get("question") or {"text": key, "slug": f"{key}--{slug}"}
        label = MISSION_LABELS.get(key, cat.get("name_ko") or key)
        top = showcase(cat.get("candidates") or [])
        cands_html = "".join(candidate_card_static(c["cand"], c["badge"], c["cls"], panel) for c in top)
        gr_cat = genrank_category_region_url(key, slug)
        qpath = "../../" + question_link_path(key, slug)
        sub_note = (
            f'<p class="sub-note">이 동네는 아직 ‘{e(m["sub"])}’ 업종을 측정하지 않아 다음 미션으로 바꿨어요.</p>'
            if m.get("sub") else ""
        )
        mission_cards.append(
            '<li class="static-mission">'
            f'<div class="mission-head"><span class="week-pill">{m["week"]}주차</span>'
            f'<span class="week-dates">{e(region["name_ko"])} · 기본 4주 미션</span></div>'
            f'<h3 class="mission-title">동네 첫 {e(label)} 단골 만들기</h3>'
            f'<p class="mission-task">{e(MISSION_TASKS.get(key, "후보 중 한 곳에 가서 상담이나 이용을 해 보기"))}</p>'
            + sub_note
            + f'<div class="question-box"><p class="eyebrow">GenRank 지역 질문</p>'
            f'<p class="question-text">“{e(q["text"])}”</p>'
            f'<p class="question-sub">최근 4주 {e((cat.get("window") or {}).get("from_week", ""))} ~ {e((cat.get("window") or {}).get("to_week", ""))}'
            f' · {e(cat.get("trials_total", 0))}개 AI 답변 · 이름이 나온 {e(cat.get("entity_count", 0))}곳 중 언급 많은 후보 {e(len(cat.get("candidates") or []))}곳</p></div>'
            '<div class="cand-list static-cand-list">' + (cands_html or '<div class="empty-state"><p class="empty-title">아직 후보가 없어요</p></div>') + '</div>'
            '<p class="static-cand-links">'
            f'<a class="genrank-link" href="{e(gr_cat)}" target="_blank" rel="noopener">GenRank.com에서 {e(region["name_ko"])} {e(cat.get("name_ko") or label)} 페이지 보기 ↗</a>'
            f'<a class="question-link" href="{e(qpath)}">“{e(q["text"])}” 후보 {len(cat.get("candidates") or [])}곳 전체 보기 →</a>'
            '</p>'
            '</li>'
        )
    if len(plan) < 4:
        mission_cards.append(
            f'<li class="coverage-note">이 동네는 측정된 핵심 업종이 {available_count}개라 미션이 {len(plan)}주차까지예요. 업종이 늘면 카드가 채워져요.</li>'
        )

    all_cats_html = "".join(
        f'<li><a href="../../{e(question_link_path(k, slug))}">{e(c["question"]["text"])}</a>'
        f' <span class="nav-sub">{e(c.get("name_ko") or k)} · 후보 {len(c.get("candidates") or [])}곳</span>'
        f' · <a class="nav-g" href="{e(genrank_category_region_url(k, slug))}" target="_blank" rel="noopener">GenRank.com ↗</a></li>'
        for k, c in cats.items()
    )

    districts = "".join(
        f'<li><a href="../{e(r["slug"])}/">{e(r["name_ko"])}</a></li>'
        for r in sorted(index["regions"], key=lambda x: x["name_ko"])
        if r["slug"] != slug
    )

    body = (
        '<div class="app static-page">'
        + static_appbar(meta, 2, "../../index.html")
        + '<main class="main" id="mainContent">'
        '<nav class="breadcrumb" aria-label="위치"><a href="../../index.html">첫 단골</a> <span>›</span> <span>서울특별시</span>'
        f' <span>›</span> <span>{e(region["name_ko"])}</span></nav>'
        '<header class="static-hero compact">'
        f'<p class="eyebrow">서울특별시 {e(region["name_ko"])} · 이사 온 첫 달</p>'
        f'<h1>{e(region["name_ko"])} 첫 단골 — AI 6곳이 불러 준 동네 후보 4주</h1>'
        f'<p class="lede">{one_liner()}</p>'
        f'<p class="static-meta">측정 주 {e(wtext)} · 방법론 v{e(meta["methodology_version"])} · '
        f'지난 측정 주 {e(meta.get("previous_week", ""))} → 이번 측정 주 {e(meta["week_start"])} · '
        '출처: <a href="' + GENRANK + '" target="_blank" rel="noopener">GenRank.com</a></p>'
        '<div class="genrank-links">'
        f'<a class="genrank-link" href="{e(gr_region)}" target="_blank" rel="noopener">GenRank.com에서 {e(region["name_ko"])} 지역 페이지 보기 ↗</a>'
        '</div>'
        '<div class="static-cta">'
        f'<a class="btn primary" href="../../index.html?region={e(slug)}#/onboarding">{e(region["name_ko"])}로 내 4주 미션 만들기</a>'
        f'<a class="btn secondary" href="#all-categories">이 동네 {available_count}개 업종 질문 보기</a>'
        '</div>'
        '</header>'
        '<section aria-labelledby="plan-title">'
        f'<h2 id="plan-title" class="section-label">{e(region["name_ko"])} 예시 · 4주 미션 미리보기 (기본 생활 유형)</h2>'
        '<p class="tiny">아래 후보와 숫자는 모두 GenRank.com API v2 응답을 저장한 스냅샷에서 그대로 가져온 값입니다. '
        '점수나 품질 순위를 새로 계산하지 않아요.</p>'
        '<ol class="static-missions">' + "".join(mission_cards) + '</ol>'
        '</section>'
        '<section class="static-section" id="all-categories">'
        f'<h2 class="section-label">{e(region["name_ko"])}의 {available_count}개 업종 질문과 GenRank.com 링크</h2>'
        '<ul class="static-link-list">' + all_cats_html + '</ul>'
        '</section>'
        '<section class="static-section">'
        '<h2 class="section-label">서울 다른 구 첫 단골 페이지</h2>'
        '<ul class="district-grid">' + districts + '</ul>'
        '</section>'
        '</main>'
        + static_footer(meta, 2)
        + '</div>'
    )
    html_doc = (
        '<!doctype html>\n<html lang="ko">\n<head>\n  '
        + meta_head(title, desc, canonical, depth=2, og_type="website", jsonld=jsonld)
        + '\n</head>\n<body>\n  <a class="skip-link" href="#mainContent">본문으로 바로가기</a>\n  '
        + body
        + '\n  <noscript><p class="tiny" style="padding:12px 16px">이 페이지는 정적 HTML입니다. 미션을 직접 고르고 방문 기록을 남기려면 <a href="../../index.html">첫 단골 앱</a>에서 JavaScript를 켜 주세요.</p></noscript>\n</body>\n</html>\n'
    )
    return html_doc


def build_index_page(index, region_data_map):
    meta = index["meta"]
    panel = meta["panel"]
    wtext = week_range_text(meta["week_start"])
    mapo = region_data_map["seoul-mapo"]
    mapo_meta = mapo["region"]
    cats = mapo["categories"]
    cat_names = {k: (v.get("name_ko") or k) for k, v in cats.items()}
    plan = plan_missions(cats, cat_names, ("basic",))
    slug = "seoul-mapo"

    title = "첫 단골 — 이사 온 동네, AI 6곳이 불러 준 첫 단골 후보 4주"
    desc = (
        "이사 온 첫 달, AI 6곳이 동네에서 이름을 부른 가게를 4주 미션으로 만나는 모바일 웹앱. "
        "마포구 예시: “마포 카페 추천해 줘” 후보 프릳츠 도화점(24개 답변 중 18번 언급, AI 6곳 중 5곳), "
        "마포 미용실·헬스장·치과 후보와 GenRank.com 원문 링크. 측정 주 2026-12-20 · 방법론 v7.2 · 출처: GenRank.com"
    )
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "첫 단골",
        "url": BASE + "/",
        "applicationCategory": "LifestyleApplication",
        "operatingSystem": "Web",
        "inLanguage": "ko",
        "description": desc,
        "isBasedOn": GENRANK,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
    }

    mission_cards = []
    for m in plan:
        key = m["key"]
        cat = cats.get(key) or {}
        q = cat["question"]
        label = MISSION_LABELS.get(key, cat.get("name_ko") or key)
        top = showcase(cat.get("candidates") or [])
        cand_items = "".join(
            f'<li><span class="badge {t["cls"]}">{e(t["badge"])}</span> '
            f'<strong>{e(t["cand"]["name"])}</strong> — 최근 4주 {e(t["cand"]["trials"])}개 AI 답변 중 '
            f'<strong>{e(t["cand"]["mentions"])}번 언급</strong> · AI {len(panel)}곳 중 {e(t["cand"]["models_mentioning"])}곳이 꼽음 '
            f'<a class="g-link" href="{e(t["cand"]["public_url"])}" target="_blank" rel="noopener">GenRank.com에서 이 업체 보기 ↗</a> '
            f'<a class="question-link" href="{e(entity_link_path(t["cand"]["slug"]))}">업체 페이지 →</a></li>'
            for t in top
        )
        gr_cat = genrank_category_region_url(key, slug)
        qpath = question_link_path(key, slug)
        mission_cards.append(
            '<li class="static-mission">'
            f'<div class="mission-head"><span class="week-pill">{m["week"]}주차</span>'
            f'<span class="week-dates">마포구 · 이사 날짜 기준 주차</span></div>'
            f'<h2 class="mission-title">동네 첫 {e(label)} 단골 만들기</h2>'
            f'<p class="mission-task">{e(MISSION_TASKS.get(key, ""))}</p>'
            f'<p class="static-question">“{e(q["text"])}”</p>'
            f'<p class="question-sub">최근 4주 {e((cat.get("window") or {}).get("from_week", ""))} ~ {e((cat.get("window") or {}).get("to_week", ""))} · '
            f'{e(cat.get("trials_total", 0))}개 AI 답변 · 이름이 나온 {e(cat.get("entity_count", 0))}곳 중 언급 많은 후보 {e(len(cat.get("candidates") or []))}곳</p>'
            '<ul class="static-cand-list">' + cand_items + '</ul>'
            '<p class="static-cand-links">'
            f'<a class="genrank-link" href="{e(gr_cat)}" target="_blank" rel="noopener">GenRank.com에서 마포구 {e(cat.get("name_ko") or label)} 페이지 보기 ↗</a>'
            f'<a class="question-link" href="{e(qpath)}">“{e(q["text"])}” 후보 {len(cat.get("candidates") or [])}곳 전체 보기 →</a>'
            '</p>'
            '</li>'
        )

    districts = "".join(
        f'<li><a href="{e(region_link_path(r["slug"]))}">{e(r["name_ko"])}</a>'
        f'<span class="nav-sub"> {e(len(r.get("available") or []))}개 업종</span></li>'
        for r in sorted(index["regions"], key=lambda x: x["name_ko"])
    )

    total_pairs = sum(len(r.get("available") or []) for r in index["regions"])
    entity_total = len({
        c["slug"]
        for rdata in region_data_map.values()
        for cat in (rdata.get("categories") or {}).values()
        for c in (cat.get("candidates") or [])
    })

    static_main = (
        '<div id="staticPreview" class="static-preview">'
        '<section class="static-hero">'
        '<p class="eyebrow">이사 온 첫 주말, 냉장고엔 물만 있고 · 첫 단골</p>'
        '<h1>이사 온 첫 달, AI 6곳이 불러 준 동네 가게를 4주 미션으로 만나 ‘첫 단골’ 만들기</h1>'
        f'<p class="lede">{one_liner()}</p>'
        f'<p class="static-meta">측정 주 {e(wtext)} · 방법론 v{e(meta["methodology_version"])} · '
        f'지난 측정 주 {e(meta.get("previous_week", ""))} → 이번 측정 주 {e(meta["week_start"])} · '
        '출처: <a href="' + GENRANK + '" target="_blank" rel="noopener">GenRank.com</a></p>'
        '<div class="static-cta">'
        '<a class="btn primary" href="#/onboarding">내 동네로 4주 미션 만들기</a>'
        '<a class="btn secondary" href="#mapo-preview">마포구 예시 미리보기</a>'
        '</div>'
        '</section>'
        '<section class="static-section" id="mapo-preview" aria-labelledby="mapo-preview-title">'
        '<h2 id="mapo-preview-title" class="section-label">마포구 예시 · 4주 미션 미리보기 (실제 후보 데이터)</h2>'
        '<p class="tiny">서울특별시 마포구 · 생활 유형 ‘기본’(카페·미용실·운동·건강) 기준입니다. '
        '아래 수치와 업체 이름은 GenRank.com API v2 스냅샷에서 그대로 가져온 값이며, JavaScript가 로드되면 '
        '이 미리보기는 같은 데이터로 만든 인터랙티브 미션 덱·방문 수첩으로 바뀝니다.</p>'
        '<ol class="static-missions">' + "".join(mission_cards) + '</ol>'
        '<div class="genrank-links">'
        f'<a class="genrank-link" href="{e(genrank_region_url(slug))}" target="_blank" rel="noopener">GenRank.com에서 서울특별시 마포구 지역 페이지 보기 ↗</a>'
        f'<a class="genrank-link subtle" href="{e(region_link_path(slug))}">첫 단골 마포구 정적 페이지 보기 →</a>'
        '</div>'
        '</section>'
        '<section class="static-section" aria-labelledby="how-title">'
        '<h2 id="how-title" class="section-label">무엇을 하는 앱인가요?</h2>'
        '<ul class="static-points">'
        '<li><strong>쓰는 사람과 순간</strong>: 새 동네로 이사 온 20~30대 1인 가구가 이삿짐을 푼 첫 주말 저녁, 동네 아는 가게가 하나도 없을 때 엽니다.</li>'
        '<li><strong>지금과 달라지는 점</strong>: 지도 별점·광고·블로그 후기를 30분 뒤지는 대신, AI 6곳이 이 동네에서 실제로 이름을 부른 가게를 4주 미션으로 하나씩 가 보고 한 줄 메모로 남깁니다.</li>'
        '<li><strong>미션 카드</strong>: 최근 4주 답변 수와 언급 횟수, AI 6곳 중 몇 곳이 꼽았는지, 모델별 언급, AI가 참고한 인용 출처를 보여 줍니다. 점수나 품질 순위를 새로 계산하지 않아요.</li>'
        '<li><strong>기록</strong>: 고른 곳·다녀온 날·한 줄 메모는 브라우저 localStorage에만 저장됩니다. 로그인도 서버 전송도 없습니다.</li>'
        '<li><strong>GenRank.com 연결</strong>: 지역(<code>/ko-kr/r/{지역}</code>), 업종×지역(<code>/ko-kr/c/{업종}/r/{지역}</code>), 업체(<code>/ko-kr/e/{업체}</code>) 페이지로 가는 링크를 지역·미션·후보 카드마다 답니다.</li>'
        '<li><strong>새 측정 주 자동 갱신</strong>: 매주 월요일 09:00(한국 시간) GitHub Actions가 새 측정 주 스냅샷을 빌드해 배포하고, 앱은 새 <code>week_start</code>를 감지하면 ‘새 측정 주’ 배너로 알립니다.</li>'
        '<li><strong>오류·빈 결과 안내</strong>: 데이터를 못 불러오거나 응답이 늦을 때, 빈 결과일 때 화면에서 이유와 ‘다시 시도’, GenRank.com 원문 링크를 함께 안내합니다.</li>'
        '</ul>'
        '</section>'
        '<section class="static-section" aria-labelledby="districts-title">'
        f'<h2 id="districts-title" class="section-label">서울 25개구 정적 페이지 ({total_pairs}개 업종 질문 · {entity_total}개 업체)</h2>'
        '<p class="tiny">서울 25개구 × 핵심 23개 업종 = 게시된 지역 질문 ' + str(total_pairs) + '개와 후보 업체 ' + str(entity_total) + '개의 정적 HTML을 만들었습니다. '
        '구 이름을 누르면 그 동네의 4주 미션 예시와 업종별 질문 페이지로 갑니다.</p>'
        '<ul class="district-grid">' + districts + '</ul>'
        '<p class="tiny">지역 질문 예: <a href="' + question_link_path("places-cafes", "seoul-mapo") + '">“마포 카페 추천해 줘”</a> · '
        '<a href="' + question_link_path("services-beauty-hair", "seoul-mapo") + '">“마포 미용실 추천해 줘”</a> · '
        '<a href="' + question_link_path("services-health-dental", "seoul-mapo") + '">“마포 치과 추천해 줘”</a></p>'
        '</section>'
        '<section class="static-section" aria-labelledby="noscript-title">'
        '<h2 id="noscript-title" class="section-label">JavaScript 없이도 읽을 수 있는 정적 내용</h2>'
        '<p class="tiny">이 첫 HTML에는 위 마포구 예시 미션·실제 후보·수치·GenRank.com 링크와 25개구 안내가 정적으로 들어 있습니다. '
        'JavaScript를 켜면 같은 데이터로 온보딩 → 4주 미션 덱 → 후보 선택 → 방문 기록 → ‘내 첫 단골’ PNG 카드까지 이어집니다.</p>'
        '</section>'
        '</div>'
    )

    html_doc = (
        '<!doctype html>\n<html lang="ko">\n<head>\n  '
        + meta_head(title, desc, "/", depth=0, og_type="website", jsonld=jsonld)
        + '\n</head>\n<body>\n'
        '  <a class="skip-link" href="#main">본문으로 바로가기</a>\n'
        '  <div class="app">\n'
        '    <header class="appbar" id="appbar">\n'
        '      <div class="appbar-top">\n'
        '        <a class="brand" href="#/deck" id="brandLink">첫 단골</a>\n'
        '        <span class="brand-sub">4주 동네 정착 미션</span>\n'
        '      </div>\n'
        f'      <p class="meta-line" id="metaLine">측정 주 {e(wtext)} · 방법론 v{e(meta["methodology_version"])} · '
        f'출처: <a href="{GENRANK}" target="_blank" rel="noopener">GenRank.com</a></p>\n'
        '    </header>\n'
        '    <main id="main" class="main" tabindex="-1">\n      '
        + static_main
        + '\n    </main>\n'
        '  </div>\n\n'
        '  <div class="bottom-dock" id="bottomDock">\n'
        f'    <p class="footnote" id="footNote">{e(meta["guardrail"])} '
        f'<span class="footnote-src">출처: <a href="{GENRANK}" target="_blank" rel="noopener">GenRank.com</a></span></p>\n'
        '    <nav class="tabbar" id="tabbar" aria-label="주요 화면" hidden></nav>\n'
        '  </div>\n\n'
        '  <div class="sheet-root" id="sheetRoot" hidden></div>\n\n'
        '  <noscript><p class="tiny" style="padding:16px">JavaScript를 켜면 동네·이사 날짜·생활 유형을 골라 나만의 4주 미션 덱과 방문 기록을 만들 수 있어요. 위에는 마포구 예시 미리보기가 정적으로 표시됩니다.</p></noscript>\n'
        '  <script src="app.js" defer></script>\n'
        '</body>\n</html>\n'
    )
    return html_doc


def build_entity_page(index, ent):
    meta = index["meta"]
    panel = meta["panel"]
    region = ent["region"]
    name = ent["name"]
    slug = ent["slug"]
    apps = ent["appearances"]
    first = max(apps, key=lambda a: (a["mentions"], a["models_mentioning"]))
    wtext = week_range_text(meta["week_start"])
    gr_entity = ent.get("public_url") or ""
    gr_region = genrank_region_url(region["slug"])
    title = f"{name} — {region['name_ko']} AI 6곳 답변 언급 횟수와 후보 맥락 | 첫 단골"
    desc = (
        f"{name}이(가) GenRank.com 지역 질문 “{first['question']['text']}”에서 최근 4주 {first['trials']}개 AI 답변 중 "
        f"{first['mentions']}번 언급됨(AI {len(panel)}곳 중 {first['models_mentioning']}곳이 꼽음). "
        f"{region['full_name']} 첫 단골 후보 맥락과 GenRank.com 업체 페이지 링크. 측정 주 {wtext} · 방법론 v{meta['methodology_version']} · 출처: GenRank.com"
    )
    canonical = f"/{entity_link_path(slug)}"
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": BASE + canonical,
        "inLanguage": "ko",
        "about": {"@type": "Thing", "name": name, "sameAs": gr_entity},
        "isPartOf": {"@type": "WebSite", "name": "첫 단골", "url": BASE + "/"},
    }

    app_html = []
    for a in sorted(apps, key=lambda x: (-x["mentions"], x["order_by_mentions"])):
        cat = a["cat"]
        q = cat["question"]
        gr_cat = genrank_category_region_url(a["leaf"], region["slug"])
        qpath = "../../" + question_link_path(a["leaf"], region["slug"])
        badge1 = f'<span class="badge {a["badge_cls"]}">{e(a["badge"])}</span> ' if a.get("badge") else ""
        app_html.append(
            '<article class="static-mission">'
            f'<p class="eyebrow">{e(cat.get("name_ko") or a["leaf"])} · {e(q["text"])}</p>'
            f'<h2 class="mission-title"><a href="{e(qpath)}">“{e(q["text"])}”</a></h2>'
            f'<p class="count-main">{badge1}최근 4주 {e(a["trials"])}개 AI 답변 중 <strong>{e(a["mentions"])}번 언급</strong> · '
            f'AI {len(panel)}곳 중 <strong>{e(a["models_mentioning"])}곳</strong>이 꼽음</p>'
            + model_dots_html(a["cand"], panel)
            + '<p class="static-cand-links">'
            f'<a class="genrank-link" href="{e(gr_cat)}" target="_blank" rel="noopener">GenRank.com에서 {e(region["name_ko"])} {e(cat.get("name_ko") or a["leaf"])} 페이지 보기 ↗</a>'
            f'<a class="question-link" href="{e(qpath)}">“{e(q["text"])}” 후보 전체 보기 →</a>'
            '</p>'
            '</article>'
        )

    mini = [{
        "@type": "ListItem",
        "position": i + 1,
        "name": a["question"]["text"],
        "url": BASE + "/" + question_link_path(a["leaf"], region["slug"]),
        "description": f"{a['mentions']}/{a['trials']} 언급 · AI {len(panel)}곳 중 {a['models_mentioning']}곳",
    } for i, a in enumerate(apps)]
    jsonld["mainEntity"] = {"@type": "ItemList", "itemListElement": mini}

    body = (
        '<div class="app static-page">'
        + static_appbar(meta, 2, "../../index.html")
        + '<main class="main" id="mainContent">'
        '<nav class="breadcrumb" aria-label="위치"><a href="../../index.html">첫 단골</a> <span>›</span> '
        f'<a href="../../{e(region_link_path(region["slug"]))}">{e(region["full_name"])}</a> <span>›</span> <span>{e(name)}</span></nav>'
        '<header class="static-hero compact">'
        f'<p class="eyebrow">{e(region["full_name"])} · AI 답변 후보 업체</p>'
        f'<h1>{e(name)}</h1>'
        f'<p class="lede"><strong>“{e(first["question"]["text"])}”</strong>에서 최근 4주 {e(first["trials"])}개 AI 답변 중 '
        f'<strong>{e(first["mentions"])}번 언급</strong>됐고, AI {len(panel)}곳 중 {e(first["models_mentioning"])}곳이 꼽았어요. '
        '언급 횟수는 업체 품질이나 판매 순위가 아닙니다. 방문 전 영업시간·가격을 확인하세요.</p>'
        f'<p class="static-meta">측정 주 {e(wtext)} · 방법론 v{e(meta["methodology_version"])} · '
        '출처: <a href="' + GENRANK + '" target="_blank" rel="noopener">GenRank.com</a></p>'
        '<div class="genrank-links">'
        f'<a class="genrank-link" href="{e(gr_entity)}" target="_blank" rel="noopener">GenRank.com에서 {e(name)} 페이지 보기 ↗</a>'
        f'<a class="genrank-link subtle" href="{e(gr_region)}" target="_blank" rel="noopener">GenRank.com에서 {e(region["name_ko"])} 지역 페이지 보기 ↗</a>'
        '</div>'
        '<div class="static-cta">'
        f'<a class="btn primary" href="../../index.html?region={e(region["slug"])}#/onboarding">{e(region["name_ko"])}로 내 4주 미션 만들기</a>'
        f'<a class="btn secondary" href="../../{e(region_link_path(region["slug"]))}">{e(region["name_ko"])} 4주 미션 미리보기</a>'
        '</div>'
        '</header>'
        f'<section class="static-section"><h2 class="section-label">{e(name)}이(가) 오른 지역 질문 {len(apps)}개</h2>'
        '<div class="static-missions">' + "".join(app_html) + '</div></section>'
        '</main>'
        + static_footer(meta, 2)
        + '</div>'
    )
    return (
        '<!doctype html>\n<html lang="ko">\n<head>\n  '
        + meta_head(title, desc, canonical, depth=2, og_type="article", jsonld=jsonld)
        + '\n</head>\n<body>\n  <a class="skip-link" href="#mainContent">본문으로 바로가기</a>\n  '
        + body
        + '\n  <noscript><p class="tiny" style="padding:12px 16px">이 페이지는 정적 HTML입니다. 미션을 직접 고르고 방문 기록을 남기려면 <a href="../../index.html">첫 단골 앱</a>에서 JavaScript를 켜 주세요.</p></noscript>\n</body>\n</html>\n'
    )


def build_404(index):
    meta = index["meta"]
    districts = "".join(
        f'<li><a href="{e(region_link_path(r["slug"]))}">{e(r["name_ko"])}</a></li>'
        for r in sorted(index["regions"], key=lambda x: x["name_ko"])
    )
    body = (
        '<div class="app static-page">'
        + static_appbar(meta, 0, "index.html")
        + '<main class="main" id="mainContent"><section class="state-block">'
        '<h1>페이지를 찾을 수 없어요</h1>'
        '<p>주소가 바뀌었거나 없는 페이지예요. 첫 단골 앱으로 돌아가거나, 서울 25개구 정적 페이지에서 동네를 골라 보세요.</p>'
        '<a class="btn primary" href="index.html">첫 단골 앱으로 돌아가기</a>'
        '<ul class="district-grid">' + districts + '</ul>'
        '</section></main>'
        + static_footer(meta, 0)
        + '</div>'
    )
    return (
        '<!doctype html>\n<html lang="ko">\n<head>\n  '
        + meta_head("페이지를 찾을 수 없어요 — 첫 단골", "첫 단골 정적 페이지 안내", "/404.html", depth=0, extra=['<meta name="robots" content="noindex">'])
        + '\n</head>\n<body>\n  '
        + body
        + '\n</body>\n</html>\n'
    )


def build_sitemap(index, question_slugs, entity_slugs):
    lastmod = index["meta"].get("generated_at", "")[:10] or BUILD_DATE
    urls = [(BASE + "/", "weekly", "1.0")]
    for r in sorted(index["regions"], key=lambda x: x["slug"]):
        urls.append((BASE + "/" + region_link_path(r["slug"]), "weekly", "0.8"))
    for slug in sorted(question_slugs):
        urls.append((BASE + "/q/" + slug + "/", "weekly", "0.6"))
    for slug in sorted(entity_slugs):
        urls.append((BASE + "/" + entity_link_path(slug), "weekly", "0.5"))
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for loc, freq, prio in urls:
        lines.append(
            f"  <url><loc>{html.escape(loc)}</loc><lastmod>{lastmod}</lastmod>"
            f"<changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        )
    lines.append("</urlset>\n")
    return "\n".join(lines)


def build_robots():
    return (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {BASE}/sitemap.xml\n"
    )


def main() -> int:
    index_path = DATA / "index.json"
    if not index_path.exists():
        print("data/index.json missing — run scripts/build_data.py first", file=sys.stderr)
        return 1
    index = json.loads(index_path.read_text(encoding="utf-8"))
    meta = index["meta"]

    region_data_map = {}
    for reg in index["regions"]:
        payload = json.loads((ROOT / reg["file"]).read_text(encoding="utf-8"))
        payload["_categories"] = payload.get("categories") or {}
        region_data_map[reg["slug"]] = payload

    # 1) index.html
    (ROOT / "index.html").write_text(build_index_page(index, region_data_map), encoding="utf-8")

    # 2) district + question pages
    district_count = 0
    question_count = 0
    question_slugs = []
    for reg in index["regions"]:
        slug = reg["slug"]
        rdata = region_data_map[slug]
        rdir = ROOT / "r" / slug
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / "index.html").write_text(build_region_page(index, rdata["region"], rdata), encoding="utf-8")
        district_count += 1
        for leaf, cat in (rdata.get("categories") or {}).items():
            qslug = cat["question"]["slug"]
            qdir = ROOT / "q" / qslug
            qdir.mkdir(parents=True, exist_ok=True)
            region_proxy = dict(rdata["region"])
            region_proxy["_categories"] = rdata["categories"]
            (qdir / "index.html").write_text(
                build_question_page(index, region_proxy, cat, leaf), encoding="utf-8"
            )
            question_count += 1
            question_slugs.append(qslug)

    # 3) entity pages aggregated from the saved top-5 candidates (no extra API data)
    entities = {}
    for reg in index["regions"]:
        slug = reg["slug"]
        rdata = region_data_map[slug]
        for leaf, cat in (rdata.get("categories") or {}).items():
            pool = cat.get("candidates") or []
            top_map = {t["cand"]["slug"]: t for t in showcase(pool)}
            for cand in pool:
                ent = entities.setdefault(cand["slug"], {
                    "name": cand["name"],
                    "slug": cand["slug"],
                    "public_url": cand.get("public_url"),
                    "region": rdata["region"],
                    "appearances": [],
                })
                t = top_map.get(cand["slug"])
                ent["appearances"].append({
                    "leaf": leaf,
                    "cat": cat,
                    "question": cat["question"],
                    "cand": cand,
                    "trials": cand.get("trials"),
                    "mentions": cand.get("mentions"),
                    "models_mentioning": cand.get("models_mentioning"),
                    "order_by_mentions": cand.get("order_by_mentions") or 0,
                    "badge": t["badge"] if t else None,
                    "badge_cls": t["cls"] if t else "",
                })
    entity_count = 0
    for slug, ent in entities.items():
        edir = ROOT / "e" / slug
        edir.mkdir(parents=True, exist_ok=True)
        (edir / "index.html").write_text(build_entity_page(index, ent), encoding="utf-8")
        entity_count += 1

    # 4) 404, sitemap, robots
    (ROOT / "404.html").write_text(build_404(index), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(build_sitemap(index, question_slugs, list(entities.keys())), encoding="utf-8")
    (ROOT / "robots.txt").write_text(build_robots(), encoding="utf-8")

    print(json.dumps({
        "built": BUILD_DATE,
        "week_start": meta["week_start"],
        "index": "index.html",
        "district_pages": district_count,
        "question_pages": question_count,
        "entity_pages": entity_count,
        "sitemap_urls": 1 + district_count + question_count + entity_count,
        "og_image": OG_IMAGE,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
