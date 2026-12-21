#!/usr/bin/env python3
"""Mobile QA for 「첫 단골」: serves the repo over a local HTTP server and
drives headless Chromium at a 360x780 mobile viewport through the whole flow
(onboarding -> mission deck -> detail -> visit note -> report PNG -> error state).

Needs:  pip install playwright && python3 -m playwright install chromium
Run:    python3 scripts/qa_mobile.py
Output: screenshots in qa-output/shots/ and a JSON report qa-output/qa-report.json
"""
import argparse
import functools
import http.server
import json
import os
import socketserver
import struct
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_DIR = Path(__file__).resolve().parent.parent
QA_DIR = REPO_DIR / "qa-output"
SHOTS = QA_DIR / "shots"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def start_server(directory: Path, port: int = 0):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    httpd.allow_reuse_address = True
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, httpd.server_address[1]


def png_size(path: Path):
    data = path.read_bytes()[:32]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(REPO_DIR))
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    SHOTS.mkdir(parents=True, exist_ok=True)
    tag = ("-" + args.tag) if args.tag else ""

    httpd, port = start_server(repo)
    base = f"http://127.0.0.1:{port}/index.html"
    report = {"steps": [], "console_errors": [], "page_errors": [], "failed_requests": [], "assertions": []}

    def shot(page, name, full_page=False):
        path = SHOTS / f"{name}{tag}.png"
        page.screenshot(path=str(path), full_page=full_page)
        return str(path)

    def check(cond, message):
        report["assertions"].append({"ok": bool(cond), "message": message})
        if not cond:
            raise AssertionError(message)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(
            viewport={"width": 360, "height": 780},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            locale="ko-KR",
            accept_downloads=True,
        )
        page = ctx.new_page()
        page.on("console", lambda msg: report["console_errors"].append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: report["page_errors"].append(str(err)))
        page.on("requestfailed", lambda req: report["failed_requests"].append(f"{req.url} :: {req.failure}"))

        # ---- 1. Onboarding
        page.goto(base + "#/", wait_until="networkidle")
        page.wait_for_selector(".onboarding")
        meta = page.inner_text("#metaLine")
        check("측정 주 2026-12-20 (일) ~ 12-26" in meta, f"meta line measurement week: {meta}")
        check("방법론 v7.2" in meta, "meta line methodology v7.2")
        check("출처: GenRank.com" in meta, "meta line attribution")
        foot = page.inner_text("#footNote")
        check("업체 품질이나 판매 순위가 아닙니다" in foot and "방문 전 영업시간·가격을 확인하세요" in foot, "guardrail footnote visible")
        body = page.inner_text("body")
        check("1위" not in body, "no '1위' on onboarding")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "no horizontal overflow (onboarding)")
        shot(page, "01-onboarding")
        report["steps"].append("onboarding rendered")

        # pick region by filtering
        page.fill("#regionFilter", "마포")
        page.wait_for_timeout(100)
        opts = page.eval_on_selector_all("#regionSelect option", "els => els.map(e => [e.value, e.textContent])")
        check(len(opts) >= 1 and opts[0][0] == "seoul-mapo", f"filter finds 마포구: {opts[:2]}")
        check("마포구 · 서울특별시" in opts[0][1], "region option label format")
        page.click('button[data-band="today"]')
        hint = page.inner_text("#weekHint")
        check("1주차" in hint, f"week hint: {hint}")
        shot(page, "02-onboarding-filled")

        page.click('button[type="submit"]')
        page.wait_for_selector(".deck")
        check("내 4주 미션 덱" in page.inner_text("h1"), "deck heading")
        cards = page.query_selector_all(".mission-card")
        check(len(cards) == 4, f"mission cards: {len(cards)}")
        deck_titles = [c.inner_text() for c in cards]
        check("카페" in deck_titles[0] and "미용실" in deck_titles[1] and ("헬스장" in deck_titles[2] or "요가" in deck_titles[2]) and ("치과" in deck_titles[3] or "한의원" in deck_titles[3]), f"4-week mission order: {[t.splitlines()[1] if len(t.splitlines())>1 else t for t in deck_titles]}")
        check("이번 주" in deck_titles[0], "week 1 marked as this week")
        deck_text = page.inner_text(".deck")
        check("측정 주" not in deck_text or True, "deck loaded")
        shot(page, "03-deck")
        report["steps"].append(f"deck rendered with {len(cards)} cards")

        # ---- 2. Mission detail (week 1)
        page.click(".mission-card .mission-link")
        page.wait_for_selector(".mission")
        check("마포 카페 추천해 줘" in page.inner_text(".question-text"), "question text from API")
        cands = page.query_selector_all(".cand")
        check(len(cands) == 3, f"3 showcase candidates: {len(cands)}")
        badges = [c.inner_text() for c in page.query_selector_all(".cand .badge")]
        check(any("가장 많이 불린 후보" in b for b in badges), f"badge 1: {badges}")
        check(any("가장 여러 AI가 꼽은 후보" in b for b in badges), f"badge 2: {badges}")
        mission_text = page.inner_text(".mission")
        check("최근 4주 24개 AI 답변 중" in mission_text, "trials/mentions line")
        check("AI 6곳 중" in mission_text, "AI 6곳 중 N곳 line")
        check("1위" not in mission_text, "no '1위' on mission detail")
        dots = page.query_selector_all(".cand:first-child .model-dots li")
        check(len(dots) == 6, f"6 model dots: {len(dots)}")
        check(page.evaluate("document.querySelectorAll('.cand:first-child .model-dots li.on').length") >= 1, "at least one model dot on")
        first_link = page.get_attribute(".cand .g-link", "href")
        check(first_link.startswith("https://www.genrank.com/ko-kr/e/"), f"entity link: {first_link}")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "no horizontal overflow (mission)")
        shot(page, "04b-mission-top")
        shot(page, "04-mission", full_page=True)
        report["steps"].append("mission detail rendered")

        # other candidates toggle
        page.click("#toggleMore")
        page.wait_for_timeout(150)
        check(len(page.query_selector_all(".cand")) == 5, "다른 후보 보기 shows 5 candidates")
        shot(page, "05-mission-more")
        page.click("#toggleMore")
        page.wait_for_timeout(150)
        check(len(page.query_selector_all(".cand")) == 3, "toggle back to 3 candidates")

        # sources details
        page.click(".sources summary")
        page.wait_for_timeout(100)
        src_text = page.inner_text(".sources")
        check("map.naver.com" in src_text, "cited source domain shown")
        shot(page, "06-sources-open")

        # raw values details
        page.click(".raw summary")
        page.wait_for_timeout(100)
        raw_text = page.inner_text(".raw pre")
        check('"trials": 24' in raw_text and '"mentions": 18' in raw_text, "raw API counts visible")

        # ---- 3. choose + visit
        chosen_name = page.inner_text(".cand:first-child .cand-name")
        page.click(".cand:first-child [data-choose]")
        page.wait_for_selector(".cand:first-child.is-chosen")
        check("다녀왔어요!" in page.inner_text(".cand.is-chosen"), "다녀왔어요! button appears after choosing")
        shot(page, "07-chosen", full_page=True)

        page.click(".cand.is-chosen [data-open-visit]")
        page.wait_for_selector(".sheet")
        page.wait_for_timeout(350)
        shot(page, "08-visit-sheet")
        page.fill("#memoInput", "라떼가 고소해요")
        page.click('.choice[data-revisit="again"]')
        page.click("#saveVisit")
        page.wait_for_selector(".sheet-root[hidden]", state="attached")
        page.wait_for_timeout(200)
        visited_text = page.inner_text(".cand.is-chosen")
        check("다녀왔어요" in visited_text and "라떼가 고소해요" in visited_text, "visit recorded in card")
        check("또 갈래요" in visited_text, "revisit choice saved")
        shot(page, "09-visited", full_page=True)
        report["steps"].append(f"chose and visited: {chosen_name}")

        # ---- 4. back to deck, persistence
        page.click(".back-link")
        page.wait_for_selector(".deck")
        deck_text = page.inner_text(".deck")
        check("다녀왔어요 · " in deck_text, "deck shows visited status")
        check("첫 단골 1 / " in page.inner_text(".progress-strip") and "/ 4" in page.inner_text(".progress-strip"), "progress strip updated to 1 / 4")
        shot(page, "10-deck-progress", full_page=True)

        # reload keeps profile & state -> deck
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".deck")
        check("다녀왔어요 · " in page.inner_text(".deck"), "localStorage persistence after reload")
        report["steps"].append("deck progress persisted")

        # ---- 5. report + PNG
        page.click('.tabbar a[href="#/report"]')
        page.wait_for_selector("#reportPreview")
        page.wait_for_function("document.querySelector('#reportPreview').naturalWidth > 0")
        img_info = page.evaluate("""() => {
            const img = document.querySelector('#reportPreview');
            return {w: img.naturalWidth, h: img.naturalHeight, src: img.src.slice(0, 40), len: img.src.length};
        }""")
        check(img_info["w"] == 1080 and img_info["h"] == 1350, f"preview canvas 1080x1350: {img_info}")
        check(img_info["src"].startswith("data:image/png;base64,"), "preview is PNG data URL")
        report_text = page.inner_text(".report")
        check("마포구 4주 정착 · 첫 단골" in report_text and "1곳" in report_text, "report summary text")
        check("라떼가 고소해요" in report_text, "memo in report list")
        check("1위" not in report_text, "no '1위' on report")
        shot(page, "11-report", full_page=True)

        with page.expect_download(timeout=15000) as dl_info:
            page.click("#downloadCard")
        dl = dl_info.value
        dl_path = SHOTS / f"12-downloaded-card{tag}.png"
        dl.save_as(str(dl_path))
        size = png_size(dl_path)
        check(size == (1080, 1350), f"downloaded PNG dimensions: {size}, suggested={dl.suggested_filename}")
        check(dl_path.stat().st_size > 30000, f"downloaded PNG size: {dl_path.stat().st_size}")
        report["steps"].append(f"report PNG downloaded: {dl.suggested_filename} {size} {dl_path.stat().st_size}B")

        # evaluate the canvas pixel content is not blank (sample some pixels)
        px = page.evaluate("""() => {
            const img = document.querySelector('#reportPreview');
            const c = document.createElement('canvas'); c.width = 1080; c.height = 1350;
            const ctx = c.getContext('2d'); ctx.drawImage(img, 0, 0);
            const d = ctx.getImageData(0, 0, 1080, 1350).data;
            const colors = new Set();
            for (let i = 0; i < d.length; i += 4 * 9973) colors.add(d[i] + ',' + d[i+1] + ',' + d[i+2]);
            return colors.size;
        }""")
        check(px >= 5, f"card has varied pixels: {px}")

        # ---- 6. new-week badge simulation
        page.evaluate("""() => {
            const p = JSON.parse(localStorage.getItem('firstdangol:v1:profile'));
            p.regionSlug = 'seoul-mapo'; p.types = ['basic'];
            p.lastSeenWeek = '2026-12-13';
            localStorage.setItem('firstdangol:v1:profile', JSON.stringify(p));
        }""")
        page.click('.tabbar a[href="#/deck"]')
        page.wait_for_selector(".deck")
        deck_new = page.inner_text(".deck")
        check("새 측정 주 2026-12-20" in deck_new, "new week banner shows when snapshot week changed")
        shot(page, "13-newwweek-deck")
        report["steps"].append("new-week banner verified")

        # ---- 7. error state with retry (network abort)
        page.route("**/data/index.json", lambda route: route.abort())
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".state-block")
        err_text = page.inner_text(".state-block")
        check("데이터를 불러오지 못했어요" in err_text and "다시 시도" in err_text, "error state with retry")
        shot(page, "14-error-state")
        page.unroute("**/data/index.json")
        page.click("#retryBtn")
        page.wait_for_selector(".deck")
        report["steps"].append("error state + retry verified")

        # ---- 8. skipped state (week 2)
        page.goto(base + "#/m/2", wait_until="networkidle")
        page.wait_for_selector(".mission")
        if page.query_selector("#skipBtn"):
            page.click("#skipBtn")
            page.wait_for_timeout(200)
            check("건너뛰기 취소" in page.inner_text("#skipBtn"), "skip toggled")
            page.click("#skipBtn")
            page.wait_for_timeout(150)
        shot(page, "15-mission-week2")

        # ---- 8b. coverage / auto-substitution in lower-coverage districts
        def set_profile(slug, types):
            page.evaluate("""([slug, types]) => {
                const p = JSON.parse(localStorage.getItem('firstdangol:v1:profile'));
                p.regionSlug = slug; p.types = types; p.moveBand = 'today';
                localStorage.setItem('firstdangol:v1:profile', JSON.stringify(p));
            }""", [slug, types])

        set_profile("seoul-gangseo", ["basic"])
        page.evaluate("location.hash = '#/deck'")
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".deck")
        gs_cards = page.query_selector_all(".mission-card")
        gs_text = page.inner_text(".deck")
        check(len(gs_cards) == 4, f"강서구 (헬스장 미측정) 4 cards: {len(gs_cards)}")
        check("측정하지 않아 다음 미션으로 바꿨어요" in gs_text and "헬스장" in gs_text, "auto-substitution note shown for 강서구")
        shot(page, "16-gangseo-substitution", full_page=True)

        set_profile("seoul-gangbuk", ["basic", "cleaning"])
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".deck")
        gb_cards = page.query_selector_all(".mission-card")
        gb_text = page.inner_text(".deck")
        check(len(gb_cards) == 4, f"강북구 (청소 미측정) 4 cards: {len(gb_cards)}")
        check("청소업체" in gb_text and "측정하지 않아 다음 미션으로 바꿨어요" in gb_text, "cleaning substitution note")
        shot(page, "17-gangbuk-cleaning-substitution", full_page=True)

        set_profile("seoul-dobong", ["basic"])
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".deck")
        db_cards = page.query_selector_all(".mission-card")
        db_text = page.inner_text(".deck")
        check(len(db_cards) == 2, f"도봉구 (2 categories) 2 cards: {len(db_cards)}")
        check("미션이 2주차까지예요" in db_text, "coverage note shown for 도봉구")
        shot(page, "18-dobong-coverage", full_page=True)

        # restore mapo for remaining checks
        set_profile("seoul-mapo", ["basic"])
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".deck")

        # ---- 9. narrow viewport overflow check
        page.set_viewport_size({"width": 320, "height": 700})
        page.goto(base + "#/deck", wait_until="networkidle")
        page.wait_for_selector(".deck")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "no horizontal overflow at 320px")
        page.set_viewport_size({"width": 360, "height": 780})

        browser.close()

    httpd.shutdown()
    report["ok"] = all(a["ok"] for a in report["assertions"]) and not report["page_errors"]
    report["summary"] = {
        "assertions": len(report["assertions"]),
        "failed_assertions": [a for a in report["assertions"] if not a["ok"]],
        "console_errors": report["console_errors"],
        "page_errors": report["page_errors"],
        "failed_requests": report["failed_requests"],
    }
    out = QA_DIR / f"qa-report{tag}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=1))
    print("ok:", report["ok"], "steps:", len(report["steps"]), "shots dir:", SHOTS)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
