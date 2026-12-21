#!/usr/bin/env python3
"""Render the 1200×630 social preview image (assets/og-image.png).

Uses headless Chromium (Playwright) so Korean text renders with the system CJK
font, and keeps the palette/typography of style.css (warm paper, deep green,
terracotta). Run:  python3 scripts/make_og.py
"""
from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "og-image.png"


def main() -> int:
    index = json.loads((ROOT / "data" / "index.json").read_text(encoding="utf-8"))
    meta = index["meta"]
    mapo = json.loads((ROOT / "data" / "regions" / "seoul-mapo.json").read_text(encoding="utf-8"))
    cafe = mapo["categories"]["places-cafes"]
    top = cafe["candidates"][:3]

    week = f"{meta['week_start']} (일) ~ 12-26"
    cand_rows = "".join(
        f'<li><span class="dot"></span><strong>{c["name"]}</strong>'
        f'<span class="num">{c["trials"]}개 AI 답변 중 <b>{c["mentions"]}번 언급</b> · AI 6곳 중 {c["models_mentioning"]}곳</span></li>'
        for c in top
    )
    html = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: 1200px; height: 630px; overflow: hidden; }}
body {{
  background: #FBF6EE; color: #1E2A24;
  font-family: "Pretendard","Apple SD Gothic Neo","Noto Sans KR","Noto Sans CJK KR","Malgun Gothic",sans-serif;
  padding: 54px 64px 48px; position: relative;
}}
.frame {{ position: absolute; inset: 22px; border: 3px solid rgba(31,94,71,.25); border-radius: 34px; }}
.bg1 {{ position: absolute; right: -120px; top: -150px; width: 430px; height: 430px; border-radius: 50%; background: rgba(31,94,71,.07); }}
.bg2 {{ position: absolute; left: -110px; bottom: -150px; width: 360px; height: 360px; border-radius: 50%; background: rgba(179,77,30,.08); }}
.top {{ display: flex; align-items: center; justify-content: space-between; position: relative; }}
.pill {{ display: inline-block; background: #1F5E47; color: #FFF9F0; font-weight: 800; font-size: 30px; padding: 9px 26px; border-radius: 999px; }}
.week {{ font-size: 24px; font-weight: 600; color: #5B6962; }}
h1 {{ position: relative; margin-top: 30px; font-size: 62px; line-height: 1.18; letter-spacing: -1.8px; font-weight: 800; max-width: 1040px; }}
h1 em {{ font-style: normal; color: #1F5E47; }}
.sub {{ position: relative; margin-top: 16px; font-size: 26px; color: #5B6962; font-weight: 600; }}
.card {{ position: relative; margin-top: 26px; background: #FFFFFF; border: 2px solid #E5DCCE; border-radius: 22px; padding: 18px 26px 16px; box-shadow: 0 10px 26px rgba(30,42,36,.07); }}
.card-head {{ font-size: 20px; font-weight: 800; color: #A8461A; margin-bottom: 8px; }}
.card-head span {{ color: #5B6962; font-weight: 600; }}
ul {{ list-style: none; display: grid; gap: 6px; }}
li {{ display: flex; align-items: center; gap: 12px; font-size: 24px; }}
.dot {{ width: 12px; height: 12px; border-radius: 50%; background: #1F5E47; flex: none; }}
li strong {{ font-size: 26px; font-weight: 800; }}
.num {{ color: #5B6962; font-size: 22px; margin-left: 6px; }}
.num b {{ color: #1F5E47; }}
.foot {{ position: absolute; right: 64px; bottom: 42px; text-align: right; font-size: 19px; color: #5B6962; font-weight: 600; line-height: 1.5; }}
.foot b {{ color: #1F5E47; }}
</style></head><body>
<div class="frame"></div><div class="bg1"></div><div class="bg2"></div>
<div class="top"><span class="pill">첫 단골</span><span class="week">측정 주 {week} · 방법론 v{meta['methodology_version']}</span></div>
<h1>이사 온 첫 달, <em>AI 6곳이 불러 준</em><br>동네 가게를 4주 미션으로</h1>
<p class="sub">이사 온 동네, AI 6곳이 불러 준 첫 단골 후보 4주 · 모바일 웹앱</p>
<div class="card">
  <p class="card-head">마포구 예시 · “{cafe['question']['text']}” <span>최근 4주 {cafe['trials_total']}개 AI 답변 · 언급 많은 후보 {len(cafe['candidates'])}곳</span></p>
  <ul>{cand_rows}</ul>
</div>
<div class="foot"><b>출처: GenRank.com</b> · 측정 주 {week}<br>AI 답변 언급 횟수 기반 후보 · 업체 품질·판매 순위 아님</div>
</body></html>"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(120)
        page.screenshot(path=str(OUT), full_page=False)
        browser.close()
    print(json.dumps({"og_image": str(OUT), "bytes": OUT.stat().st_size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
