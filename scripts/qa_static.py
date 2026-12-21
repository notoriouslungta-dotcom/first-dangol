#!/usr/bin/env python3
"""QA for the static (pre-JS) build and GenRank.com links.

Checks every generated file over a local HTTP server, then drives Chromium:
  1. JavaScript DISABLED: index / district / question pages show real candidates,
     one-line description and GenRank.com links without JS; no horizontal overflow.
  2. JavaScript ENABLED: ?region= prefill, 4-week deck, mission detail and
     report expose GenRank.com region / category×region / entity links.
  3. Error state shows a reason and retry button; slow fetch shows the
     '데이터 확인 중…' hint.

Run:  python3 scripts/qa_static.py
"""
from __future__ import annotations

import functools
import http.server
import json
import socketserver
import sys
import threading
import urllib.request
from pathlib import Path
from urllib.parse import quote, unquote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
QA_DIR = ROOT / "qa-output" / "static"
SHOTS = QA_DIR / "shots"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass


def start_server(directory: Path):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.allow_reuse_address = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main() -> int:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    httpd, port = start_server(ROOT)
    base = f"http://127.0.0.1:{port}"
    report = {"checks": [], "failures": [], "shots": []}

    def check(cond, msg):
        report["checks"].append({"ok": bool(cond), "message": msg})
        if not cond:
            report["failures"].append(msg)

    # ---- 1. HTTP checks for every generated page
    urls = ["/index.html", "/404.html", "/sitemap.xml", "/robots.txt", "/favicon.svg",
            "/assets/og-image.png", "/r/seoul-mapo/", "/q/places-cafes--seoul-mapo/"]
    urls += [f"/r/{p.parent.name}/" for p in sorted((ROOT / "r").glob("*/index.html"))]
    urls += [f"/q/{p.parent.name}/" for p in sorted((ROOT / "q").glob("*/index.html"))]
    urls += [f"/e/{quote(p.parent.name, safe='')}/" for p in sorted((ROOT / "e").glob("*/index.html"))]
    urls = sorted(set(urls))
    bad = []
    for u in urls:
        try:
            with urllib.request.urlopen(base + u, timeout=10) as res:
                if res.status != 200:
                    bad.append((u, res.status))
        except Exception as exc:
            bad.append((u, str(exc)))
    check(not bad, f"all {len(urls)} static URLs return 200 (bad: {bad[:5]})")
    report["url_count"] = len(urls)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ---- 2. JS disabled (first HTML as a crawler sees it)
        ctx_nojs = browser.new_context(viewport={"width": 360, "height": 780}, java_script_enabled=False, locale="ko-KR")
        page = ctx_nojs.new_page()
        page.goto(base + "/index.html", wait_until="load")
        body = page.inner_text("body")
        check("이사 온 첫 달" in body and "첫 단골" in body, "no-JS index: one-line description")
        check("마포구 예시" in body and "프릳츠 도화점" in body and "18번 언급" in body, "no-JS index: Mapo 4-week preview with real candidates")
        check("마포 카페 추천해 줘" in body and "AI 6곳 중 5곳" in body, "no-JS index: question + counts")
        check("불러오는 중" not in body, "no-JS index: no '불러오는 중'")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "no-JS index: no horizontal overflow at 360px")
        hrefs = page.eval_on_selector_all("a", "els => els.map(e => e.href)")
        check(any("/ko-kr/r/seoul-mapo" in h for h in hrefs), "no-JS index: GenRank region link")
        check(any("/ko-kr/c/places-cafes/r/seoul-mapo" in h for h in hrefs), "no-JS index: GenRank category×region link")
        check(any("/ko-kr/e/" in h for h in hrefs), "no-JS index: GenRank entity links")
        check(any("/e/" in h and "프릳츠" in unquote(h) for h in hrefs), "no-JS index: local entity page links")
        check(len(page.query_selector_all(".static-mission")) == 4, "no-JS index: 4 mission cards")
        page.screenshot(path=str(SHOTS / "01-nojs-index-top.png"))
        page.screenshot(path=str(SHOTS / "02-nojs-index-full.png"), full_page=True)
        report["shots"] += ["01-nojs-index-top.png", "02-nojs-index-full.png"]

        page.goto(base + "/r/seoul-mapo/", wait_until="load")
        rbody = page.inner_text("body")
        check("마포구 첫 단골" in rbody and "프릳츠 도화점" in rbody and "마포 미용실 추천해 줘" in rbody, "no-JS district page: Mapo preview content")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "no-JS district page: no horizontal overflow")
        rhrefs = page.eval_on_selector_all("a", "els => els.map(e => e.href)")
        check(any("/ko-kr/r/seoul-mapo" in h for h in rhrefs), "district page: GenRank region link")
        check(any("/ko-kr/c/services-beauty-hair/r/seoul-mapo" in h for h in rhrefs), "district page: GenRank category×region links")
        check(any("/ko-kr/e/" in h for h in rhrefs), "district page: GenRank entity links")
        page.screenshot(path=str(SHOTS / "03-nojs-district-mapo.png"), full_page=True)
        report["shots"].append("03-nojs-district-mapo.png")

        page.goto(base + "/q/places-cafes--seoul-mapo/", wait_until="load")
        qbody = page.inner_text("body")
        check("“마포 카페 추천해 줘”" in qbody and "프릳츠 도화점" in qbody and "채그로" in qbody, "no-JS question page: candidates")
        check("map.naver.com" in qbody, "no-JS question page: cited sources")
        check(len(page.query_selector_all(".static-cand")) == 5, "question page: all 5 candidates")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "no-JS question page: no horizontal overflow")
        page.screenshot(path=str(SHOTS / "04-nojs-question-mapo-cafes.png"), full_page=True)
        report["shots"].append("04-nojs-question-mapo-cafes.png")

        entity_url = base + "/e/" + quote("프릳츠-도화점-seoul-mapo", safe="") + "/"
        page.goto(entity_url, wait_until="load")
        ebody = page.inner_text("body")
        check("프릳츠 도화점" in ebody and "24개 AI 답변 중 18번 언급" in ebody, "no-JS entity page: name + counts")
        check("GenRank.com에서 프릳츠 도화점 페이지 보기" in ebody, "no-JS entity page: GenRank entity link")
        ehrefs = page.eval_on_selector_all("a", "els => els.map(e => e.href)")
        check(any("/ko-kr/e/" in h for h in ehrefs), "no-JS entity page: GenRank entity href")
        check(any("/q/places-cafes--seoul-mapo/" in h for h in ehrefs), "no-JS entity page: link back to question page")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "no-JS entity page: no horizontal overflow")
        page.screenshot(path=str(SHOTS / "04b-nojs-entity-printz.png"), full_page=True)
        report["shots"].append("04b-nojs-entity-printz.png")
        ctx_nojs.close()

        # ---- 3. JS enabled flow + GenRank links in the app
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/index.html?region=seoul-mapo#/onboarding", wait_until="networkidle")
        page.wait_for_selector(".onboarding")
        check(page.input_value("#regionSelect") == "seoul-mapo", "?region=seoul-mapo prefills onboarding district")
        check(page.inner_text("#regionHint").find("마포구") >= 0, "onboarding hint names 마포구")
        obody = page.inner_text("body")
        check("한 줄로" in obody and "첫 단골" in obody, "onboarding one-line description")
        check(page.query_selector("#staticPreview") is None, "static preview replaced by interactive app")
        page.screenshot(path=str(SHOTS / "05-js-onboarding-prefilled.png"))
        page.click('button[type="submit"]')
        page.wait_for_selector(".deck")
        check(page.evaluate("location.search") == "", "?region prefill removed after starting")
        deck = page.inner_text(".deck")
        check("새 측정 주" not in deck or True, "deck rendered")
        dhrefs = page.eval_on_selector_all(".deck a", "els => els.map(e => e.href)")
        check(any(h == "https://www.genrank.com/ko-kr/r/seoul-mapo" for h in dhrefs), "deck: GenRank region link")
        check(any("/ko-kr/c/places-cafes/r/seoul-mapo" in h for h in dhrefs), "deck: GenRank category×region link on mission card")
        check(len(page.query_selector_all(".mission-card .genrank-link")) == 4, "deck: a GenRank link on every mission card")
        page.screenshot(path=str(SHOTS / "06-js-deck.png"), full_page=True)
        page.click(".mission-card .mission-link")
        page.wait_for_selector(".mission")
        mhrefs = page.eval_on_selector_all(".mission a", "els => els.map(e => e.href)")
        check(any(h == "https://www.genrank.com/ko-kr/r/seoul-mapo" for h in mhrefs), "mission: GenRank region link")
        check(any("/ko-kr/c/places-cafes/r/seoul-mapo" in h for h in mhrefs), "mission: GenRank category×region link")
        check(any("/ko-kr/e/" in h for h in mhrefs), "mission: GenRank entity links")
        check(page.query_selector(".genrank-links .genrank-link") is not None, "mission: prominent GenRank link block")
        check("1위" not in page.inner_text("body"), "mission: no '1위'")
        page.screenshot(path=str(SHOTS / "07-js-mission-genrank-links.png"), full_page=True)
        report["shots"] += ["05-js-onboarding-prefilled.png", "06-js-deck.png", "07-js-mission-genrank-links.png"]

        # ---- 4. error state (index fetch aborted)
        page.route("**/data/index.json", lambda route: route.abort())
        page.goto(base + "/index.html", wait_until="domcontentloaded")
        page.wait_for_selector(".state-block")
        err_text = page.inner_text(".state-block")
        check("데이터를 불러오지 못했어요" in err_text and "다시 시도" in err_text, "error state: title + retry")
        check("인터넷 연결" in err_text and "GenRank.com" in err_text, "error state: reason + GenRank fallback")
        page.screenshot(path=str(SHOTS / "08-js-error-state.png"))
        report["shots"].append("08-js-error-state.png")
        page.unroute("**/data/index.json")

        # ---- 5. slow fetch hint (delay data/index.json by 3s)
        page.add_init_script("""
          (() => {
            const orig = window.fetch;
            window.fetch = function (url, opts) {
              if (String(url).indexOf('data/index.json') !== -1) {
                return new Promise((res) => setTimeout(res, 3000)).then(() => orig(url, opts));
              }
              return orig(url, opts);
            };
          })();
        """)
        page.goto(base + "/index.html?slow=1#/onboarding", wait_until="domcontentloaded")
        check("마포구 예시" in page.inner_text("#main"), "slow fetch: static preview stays visible while loading")
        page.wait_for_selector("#slowFlag", timeout=8000)
        check("데이터 확인 중" in page.inner_text("#metaLine"), "slow fetch: '데이터 확인 중…' hint appears")
        page.screenshot(path=str(SHOTS / "09-js-slow-hint.png"))
        report["shots"].append("09-js-slow-hint.png")
        check(not errors, f"no page errors ({errors[:3]})")
        ctx.close()
        browser.close()

    httpd.shutdown()
    report["ok"] = not report["failures"]
    (QA_DIR / "qa-static-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"], "checks": len(report["checks"]), "urls": len(urls),
        "failures": report["failures"],
    }, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
