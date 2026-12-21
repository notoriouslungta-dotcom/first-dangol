# 첫 단골 — 이사 온 동네, AI 6곳이 불러 준 첫 단골 후보 4주

> 이사 온 첫 주말, 냉장고엔 물만 있고 동네 아는 가게가 하나도 없을 때.
> **GenRank.com** 지역 지수에서 AI 6곳이 실제로 이름을 불러 준 업체를 4주 미션 카드로 하나씩 만나 보며 ‘첫 단골’을 만들어 주는 모바일 웹앱입니다.

## 한눈에: 실행과 GenRank API 호출

- **한 줄 설명**: 이사 온 동네에서 AI 6곳이 이름을 부른 가게를 4주 동안 매주 한 곳씩 만나 ‘첫 단골’을 만드는 모바일 웹앱
- **심사용 소스 브랜치**: `source` (생성된 정적 페이지 `r/ q/ e/ sitemap.xml` 제외, 약 56개 파일에 코드·데이터·문서를 모두 담은 트리) · **배포 브랜치**: `main` (같은 소스 + 정적 페이지 1,458개 → GitHub Pages)
- **배포 주소(로그인 불필요)**: https://notoriouslungta-dotcom.github.io/first-dangol/ · 정적 예: `r/seoul-mapo/` · `q/places-cafes--seoul-mapo/` · `e/프릳츠-도화점-seoul-mapo/`
- **로컬 실행**: `python3 -m http.server 8000` → http://localhost:8000/
- **GenRank.com API v2 호출 코드**: 루트 **`build_data.py`** — `API_BASE = "https://www.genrank.com/api/v2"`, `GenRankClient.get()`가 `GET {API_BASE}{path}?language=ko`를 `Authorization: Bearer $GENRANK_API_KEY`로 호출(`urllib.request.urlopen`). 호출 경로: `/regions`, `/models`, `/methodology`, `/runs?scope=regional&weeks=4`, `/categories?limit=1000`, `/questions/{leaf}--{region}/results`(359쌍), `/questions/{leaf}--{region}/history?weeks=2`(359쌍). 상세: [`API_USAGE.md`](API_USAGE.md)
- **빌드·검증 명령**: `GENRANK_API_KEY=... python3 build_data.py` → `python3 scripts/build_static.py` → `python3 scripts/check.py` · 앱 QA `python3 scripts/qa_mobile.py` · 정적 QA `python3 scripts/qa_static.py` · 주간 자동 갱신 `scripts/weekly_refresh.sh` (워크플로 정의 `docs/ci/weekly-snapshot.yml`)
- **빈 결과·느린 응답·오류 처리**: `app.js`의 `fetchJson`(12초 타임아웃)·`describeError`·`renderError`(이유·다시 시도·GenRank 링크), 빈 후보·빈 동네·빈 리포트 상태 블록
- **표시 원칙**: `data/` 저장 스냅샷만 사용(앱 실행 중 API 호출 0회), 점수 재계산·‘1위’ 표현 없이 API counts만 표시, 측정 주 2026-12-20 ~ 12-26 · 방법론 v7.2 · 출처: GenRank.com

- **데이터 출처**: GenRank.com API v2 · 측정 주 **2026-12-20 (일) ~ 12-26** · 방법론 **v7.2**
- **실행 환경**: 바닐라 HTML / CSS / JavaScript (외부 라이브러리 0) · 정적 데이터 스냅샷(런타임 API 호출 0)
- **정적 페이지**: `index.html` 첫 HTML에 마포구 예시 4주 미션·실제 후보·GenRank.com 링크를 정적으로 포함 + 서울 25개구 `r/{region}/` · 지역 질문 359개 `q/{leaf}--{region}/` · 미션 후보 업체 1,073개 `e/{slug}/` · `sitemap.xml`(1,458 URLs) · `robots.txt`
- **자동 갱신**: 매주 월요일 09:00(KST) 새 측정 주 스냅샷과 정적 페이지를 다시 빌드하는 `scripts/weekly_refresh.sh` + GitHub Actions 워크플로 정의(`docs/ci/weekly-snapshot.yml`)


## 왜 만들었나

| 항목 | 내용 |
|---|---|
| 쓰는 사람 | 새 동네(서울 25개구)로 이사 온 20~30대 1인 가구·사회초년생 (오래 살았어도 동네 단골이 없는 사람도 같은 흐름) |
| 여는 순간 | 이삿짐을 푼 **첫 주말 저녁**. 냉장고엔 물만 있고 동네 아는 가게가 하나도 없을 때 |
| 지금은 | 카페 하나 찾으려고 지도 별점·광고·블로그 후기를 30분 뒤지고, 미용실·치과는 아파야 찾음 |
| 나아지는 점 | AI 6곳이 이 동네에서 실제로 많이 불러 준 업체를 **4주 미션**으로 하나씩 가 보며 후보 → 단골로 바꿈. 4주 뒤 방문 기록·메모로 ‘내 첫 단골’ 카드가 남음 |

**먼저 나온 작품들과 다른 점**: 순위표·대시보드·지도·브랜드 진단·AI 서비스 비교가 아니라, **이사 날짜와 생활 유형에 맞춘 4주 미션 덱 + 방문 수첩 + 공유용 카드**라는 새 형식입니다. GenRank 지역 질문의 **원시 counts(답변 수·언급 수)** 와 인용 출처, 주간 history를 다른 데이터(이사 날짜·생활 유형·방문 기록)와 엮어 “내 일정·내 선택·내 기록”으로 바꿉니다.

## 화면 흐름

<p>
  <img src="docs/screenshots/01-onboarding.png" width="230" alt="온보딩 화면">
  <img src="docs/screenshots/02-deck.png" width="230" alt="4주 미션 덱">
  <img src="docs/screenshots/03-mission.png" width="230" alt="미션 카드 상세">
</p>
<p>
  <img src="docs/screenshots/04-visit-note.png" width="230" alt="방문 기록 시트">
  <img src="docs/screenshots/05-report.png" width="230" alt="내 첫 단골 리포트">
  <img src="docs/screenshots/06-first-dangol-card.png" width="230" alt="내 첫 단골 카드 PNG">
</p>

1. **온보딩 (30초)** — 동네(서울 25개구 검색·선택) · 이사 온 날(오늘/이번 주/이번 달/한 달 전/오래됨 또는 날짜 직접 선택) · 생활 유형(기본: 카페·미용실·운동·건강 / 청소·정리 / 반려동물 / 결혼 준비 / 피부·관리 / 공부 / 마음 건강 / 부모님 돌봄 / 출산 준비)
2. **내 4주 미션 덱** — 이사 날짜 기준 1주차(월~일)부터 4장. 카드마다 그 주에 할 일 한 줄, 후보 수, 상태(예정 / 이번 주 갈 곳 / 방문 완료 / 건너뜀). 상단에 `측정 주 2026-12-20 (일) ~ 12-26 · 방법론 v7.2 · 출처: GenRank.com` 상시 표시
3. **미션 카드 상세** — 질문 원문(예: “마포 카페 추천해 줘”), 후보 3곳 카드:
   - `최근 4주 24개 AI 답변 중 18번 언급` · `AI 6곳 중 5곳이 꼽음`
   - 모델별 점 표시(AI 6곳 이름 중 언급한 곳 채움)
   - 배지: **가장 많이 불린 후보** / **가장 여러 AI가 꼽은 후보** / **이번 주 새로 꼽힌 후보**(없으면 **한 AI만 꼽은 숨은 후보**, 없으면 **N번째로 많이 불린 후보**)
   - `AI가 이 질문을 답할 때 참고한 출처: map.naver.com(10) · blog.naver.com(8) …`
   - `GenRank.com에서 이 업체 보기 →` (공개 엔티티 페이지)
   - `이번 주 이 곳으로 정하기` / `다른 후보 보기` / `이번 주는 건너뛰기` / `화면 수치의 API 원시값 보기`
4. **방문 기록** — `다녀왔어요!` + 한 줄 메모(선택) + `또 갈래요 / 한 번은 됐어요`. **localStorage에만 저장** (로그인·서버 전송 없음)
5. **내 첫 단골 리포트** — 방문한 곳과 메모를 모아 **1080×1350 Canvas PNG 카드** 생성·저장(`카드 PNG 저장`), 지원 기기에서는 공유 시트. 새 측정 주 스냅샷이 배포되면 `새 측정 주` 배지로 갱신

## 정적 페이지와 검색 노출 (JavaScript 없이도 읽히는 첫 HTML)

검색엔진과 AI 심사 크롤러는 JavaScript를 실행하지 않고 첫 HTML만 읽습니다. 그래서 `scripts/build_static.py`가 저장된 스냅샷(`data/`)만으로 정적 HTML을 생성합니다(API 호출 0회).

| 파일 / 주소 | 내용 |
|---|---|
| `index.html` | 앱 셸 + **정적 미리보기**(`#staticPreview`): 서비스 한 줄 설명, 마포구 예시 4주 미션 4장, 실제 후보·수치(예: 프릳츠 도화점 — 최근 4주 24개 AI 답변 중 18번 언급 · AI 6곳 중 5곳이 꼽음), 질문 원문, GenRank.com 지역·업종×지역·업체 링크, 측정 주·방법론. JavaScript가 로드되면 같은 데이터로 만든 인터랙티브 미션 덱으로 자연스럽게 바뀝니다. 첫 HTML에는 ‘불러오는 중’ 문구가 없습니다. |
| `r/{region}/index.html` × 25 | 서울 25개구별 정적 랜딩 페이지. 기본 생활 유형 4주 미션 예시(후보 5곳 중 배지 3곳), 23개 업종 질문 목록, GenRank.com 지역/업종×지역/업체 링크, 다른 구 링크 |
| `q/{leaf}--{region}/index.html` × 359 | 지역 질문별 정적 페이지. 질문 원문, 최근 4주 창, 답변 수, 후보 5곳의 언급 횟수·모델별 점(6곳)·인용 출처, GenRank.com 질문·지역·업체 링크 |
| `e/{slug}/index.html` × 1,073 | 미션 후보 업체별 정적 페이지(질문마다 배지 3곳, 슬러그로 묶음). 그 업체가 오른 지역 질문·언급 횟수·모델별 점·배지, GenRank.com 업체·지역·업종 페이지 링크 |
| `sitemap.xml` | 위 1,458개 공개 주소(홈 + 25개구 + 359개 질문 + 1,073개 업체) |
| `robots.txt` | `Allow: /` + sitemap 주소 (noindex 없음) |
| `404.html` | 없는 주소 안내 + 서울 25개구 링크 |
| `assets/og-image.png` | 1200×630 공유 그림 (`scripts/make_og.py`로 생성) |
| `favicon.svg` | 인라인 SVG 파비콘 (외부 이미지 없음) |

- 모든 페이지에 **페이지별 `<title>`, `<meta name="description">`, `canonical`, `og:title`, `og:description`, `og:image`, `og:url`, `twitter:card`**, JSON-LD(`WebApplication` / `CollectionPage`+`ItemList` / `ItemList`)를 넣습니다.
- 배포 주소 기준 canonical: `https://notoriouslungta-dotcom.github.io/first-dangol/` · `.../r/{region}/` · `.../q/{slug}/` · `.../e/{업체슬러그}/`.
- 정적 페이지에서 앱으로 들어오는 링크는 `index.html?region={region}#/onboarding` — 앱이 `?region=`을 읽어 해당 구를 미리 골라 줍니다.
- 다시 생성: `python3 scripts/build_static.py` (스냅샷만 읽음, 네트워크 불필요). 공유 그림: `python3 scripts/make_og.py`.

## GenRank.com 연결

데이터를 보여 주는 곳마다 그 값이 나온 GenRank.com 페이지로 가는 링크를 둡니다. 링크는 앱 화면과 첫 HTML·정적 페이지 모두에 들어 있습니다.

| 대상 | 화면 위치 | 링크 |
|---|---|---|
| 지역 | 미션 덱 상단·리포트 상단, 모든 정적 페이지 | `https://www.genrank.com/ko-kr/r/{region}` (예: `/ko-kr/r/seoul-mapo`) |
| 업종 × 지역 (질문) | 미션 덱의 모든 미션 카드, 미션 상세 상단 링크 블록·하단, 질문 정적 페이지 | `https://www.genrank.com/ko-kr/c/{leaf}/r/{region}` (예: `/ko-kr/c/places-cafes/r/seoul-mapo`) |
| 업체 | 후보 카드마다 `GenRank.com에서 이 업체 보기 ↗` | `https://www.genrank.com/ko-kr/e/{entity.slug}` |
| 전체 | 머리말 `출처: GenRank.com`, 하단 고지 | `https://www.genrank.com/ko-kr` |

- 미션 상세에는 `GenRank.com에서 “마포 카페 추천해 줘” 질문·카페 및 베이커리 지역 페이지 보기 ↗`, `GenRank.com에서 마포구 지역 페이지 보기 ↗`, `마포구 정적 페이지 보기` 세 가지 바로가기를 링크 블록으로 노출합니다.
- 앱 화면에는 검색·공유용 정적 페이지(`r/{region}/`)로 가는 링크도 함께 둡니다.

### 미션 구성 규칙
- 생활 유형에 따라 미션 풀을 만들고 **이사 직후 급한 순서**(정리·청소 → 카페 → 미용실 → 생활 유형별 → 운동 → 건강)로 4장을 고릅니다.
- 그 동네에 그 업종이 아직 측정되지 않았으면(`published:false` 또는 스냅샷 없음) **다음 후보 업종으로 자동 대체**하고 화면에 “이 동네는 아직 ‘○○’ 업종을 측정하지 않아 다음 미션으로 바꿨어요”를 표시합니다. 측정된 업종이 4개보다 적은 구(예: 도봉구 2개·성북구 3개)는 그만큼만 카드가 나오고 안내 문구를 함께 보여 줍니다.

### 후보 산정 규칙 (정직한 counts만)
- `/models?language=ko`의 **현재 패널 6곳만** 골라 `cells_4w.cells`의 `trials`·`mentions`를 합산합니다(퇴역 모델 `serpapi/bing-copilot`, `serpapi/google-ai-mode` 등은 제외).
- `mentions > 0`인 업체 중 **언급 많은 순 상위 5곳**을 후보 풀로 두고, 카드에는 그중 3곳을 서로 다른 배지로 보여 줍니다.
- GenRank 공개 사이트의 자체 점수(예: 62.9)는 API에 없으므로 **점수를 재계산하거나 ‘순위’라고 부르지 않습니다.** API `trials`·`mentions`·`models_mentioning`만 그대로 표시합니다.
- `이번 주 새로 꼽힌 후보`는 `/questions/{slug}/history`의 지난주(2026-12-13)에 없던 곳이 이번 주(2026-12-20)에 등장한 경우입니다(history 상위 10곳 밖이면 판단 불가 → `null`로 두고 다음 배지 규칙 사용).

## GenRank API 사용 표

| 용도 | 엔드포인트 (모두 `language=ko`) | 화면에서 쓰는 곳 |
|---|---|---|
| 서울 25개구·게시 쌍 | `GET /regions?language=ko` | 온보딩 동네 목록, `published:true` 쌍만 대상, 커버리지 안내 |
| 현재 AI 패널 6곳 | `GET /models?language=ko` | `cells_4w.cells` 필터(퇴역 제외), 모델별 점 6칸 |
| 방법론 버전 | `GET /methodology?language=ko` | 모든 화면 머리말·카드·PNG의 `방법론 v7.2` |
| 이번 주 상태 | `GET /runs?language=ko&scope=regional&weeks=4` | 측정 주(`week_start`) 결정 |
| 업종 이름 | `GET /categories?language=ko&limit=1000` | 미션·업종 표시 이름 |
| **지역 질문 결과** | `GET /questions/{leaf}--{region}/results?language=ko` | 후보 5곳의 `trials`·`mentions`·`models_mentioning`, 모델별 칸, 인용 출처 도메인·유형·횟수, 질문 원문 |
| 질문 주간 기록 | `GET /questions/{leaf}--{region}/history?language=ko&weeks=2` | 지난주 대비 `이번 주 새로 꼽힌 후보` 배지 |

- **빌드 타임 1회 스냅샷**: 메타 5콜 + 결과 359콜 + history 359콜 = **723콜** (하루 한도 1,000건 이내, 2026-12-21 실행). 앱 런타임에는 API 호출 0회(정적 JSON).
- `build_data.py`(루트, `scripts/build_data.py`는 호환 래퍼)는 표준 라이브러리만 사용합니다. **28콜/분 자체 속도 제한**, `429`/`503`의 `Retry-After` 대기 후 재시도, `QUOTA_EXCEEDED` 시 중단 후 캐시로 재개(`--max-seconds`), `X-Quota-*` 헤더 로그(키 값은 절대 출력하지 않음).
- API 키는 **vault 시크릿 `GENRANK_API_KEY`** 로 주입되는 환경변수로만 읽습니다. 저장소·데이터·화면·커밋·로그 어디에도 키 값이 없습니다.

## 데이터 스냅샷

```
data/
  index.json                 # 지역 목록·커버리지·최신 week_start·methodology·패널 6곳·고지 문구
  regions/seoul-*.json (25)  # 지역별 정규화 스냅샷 (목차: meta, region, categories, missing)
```

- **서울 25개구 × 핵심 23개 업종 = 게시된 쌍 359개 전부** 빌드 (측정 주 2026-12-20, 방법론 v7.2)
- 각 지역 파일의 카테고리 항목: 질문 원문, 최근 4주 창(`2026-11-29 ~ 2026-12-20`), `trials_total`, `entity_count`, 후보 5곳(`mentions`·`trials`·`models_mentioning`·`new_this_week`·`by_model` 6곳), `cited_sources` 도메인 상위 8개, `history_available`
- 공개 사이트 전체 순위·전체 DB를 옮긴 것이 아니라 **업종별 상위 후보 5곳만** 생활 서비스 화면에 쓰는 축약 스냅샷입니다(이용약관 3조·API 규칙 준수).
- 참고: `sample-snapshot-seoul-mapo.json`(마포 카페·미용실)과 같은 수치·구조를 따르며, history는 실제 응답으로 계산했습니다.

## 로컬에서 실행하기

```bash
# 저장소 루트에서
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000/ (모바일 360px 폭 권장)
```

```bash
# 스냅샷 · 정적 페이지 검증 (네트워크 불필요)
python3 scripts/check.py

# 스냅샷에서 정적 HTML 1,458개 재생성 (index, r/, q/, e/, sitemap, robots, 404)
python3 scripts/build_static.py

# 공유 그림 1200×630 재생성 (Playwright 필요)
python3 scripts/make_og.py

# 주간 스냅샷 갱신 (새 측정 주 수신 → 정적 페이지 재생성 → 검증 → 커밋·푸시)
GENRANK_API_KEY=... scripts/weekly_refresh.sh

# 스냅샷 다시 빌드 (키는 환경변수로만 주입; 저장소 밖 cache/ 사용)
GENRANK_API_KEY=... python3 build_data.py
#   이어서 실행: 같은 명령을 다시 실행하면 캐시된 응답은 건너뛰고 나머지만 받습니다 (--max-seconds 240 등)
#   샘플 스냅샷으로 오프라인 QA 데이터 만들기:
python3 build_data.py --from-snapshot ../sample-snapshot-seoul-mapo.json
```

### 모바일 QA

`scripts/qa_mobile.py`는 로컬 HTTP 서버를 띄우고 headless Chromium(**360×780 모바일 뷰포트**, DPR 2)으로 온보딩 → 미션 덱 → 상세(후보 3곳·다른 후보 보기·인용 출처·원시값) → 선택 → `다녀왔어요!` 방문 기록 → 리포트 **PNG 다운로드(1080×1350)** → 새 측정 주 배지 → 오류 상태·다시 시도 → 저커버리지 구 자동 대체까지 자동 검증합니다.

```bash
pip install playwright && python3 -m playwright install chromium
python3 scripts/qa_mobile.py          # 앱 360px 전체 흐름 QA (스크린샷 qa-output/shots/)
python3 scripts/qa_static.py          # 정적 페이지 1,460여 개 URL + JS 꺼짐/켜짐 + 링크/오류/느린 응답 QA
```

검증 결과 요약은 이 저장소의 `docs/screenshots/` 스크린샷과 함께 남겼습니다. 배포 후에는 `docs/qa/mobile-360.html`(360×780 iframe 하네스)로 어떤 브라우저에서든 360px 화면을 그대로 확인할 수 있습니다.

## 새 측정 주 자동 갱신

- **스케줄 스크립트**: `scripts/weekly_refresh.sh` — `GENRANK_API_KEY` 환경변수만 읽어(파일에 쓰지 않음) ① `build_data.py --refresh-meta`로 새 측정 주 스냅샷을 받아 `data/`에 저장(분당 28콜 자체 제한, 429/503 `Retry-After` 재시도, 시간이 모자라면 캐시에서 이어 받기) → ② `scripts/build_static.py`로 1,458개 정적 페이지 재생성 → ③ `scripts/check.py` 검증 → ④ `data/ r/ q/ e/ index.html 404.html sitemap.xml robots.txt`에 변경이 있으면 커밋·푸시.
- **GitHub Actions 워크플로**: `docs/ci/weekly-snapshot.yml`에 준비된 정의를 두었습니다(`cron: "0 0 * * 1"` = 매주 월요일 09:00 KST, 수동 `workflow_dispatch` 포함, `GENRANK_API_KEY` 시크릿이 없으면 기존 스냅샷을 유지하고 초록불로 종료).※ 이 저장소의 GitHub 연결 앱에 workflows 쓰기 권한이 없어 `.github/workflows/`에 바로 푸시할 수 없었습니다. 저장소에 직접 `.github/workflows/weekly-snapshot.yml`로 복사하고 Settings → Secrets and variables → Actions에 `GENRANK_API_KEY`를 등록하면 매주 월요일 자동 실행됩니다. 대신 로컬 cron·스케줄러에서 `scripts/weekly_refresh.sh`를 주 1회 실행해도 같은 결과가 됩니다.
- **앱 쪽 감지**: 프로필에 저장된 마지막 확인 측정 주(`profile.lastSeenWeek`)와 `data/index.json`의 `meta.week_start`가 다르면 미션 덱·리포트 상단에 **`새 측정 주 2026-12-20 스냅샷으로 카드가 갱신됐어요. (지난 측정 주 2026-12-13 → 2026-12-20)`** 배너가 뜨고, 덱에는 `측정 주 · 지난 측정 주 → 이번 주 · 매주 월요일 새 측정 주로 자동 갱신` 안내가 상시 표시됩니다.
- **응답 저장**: 앱 실행 중에는 API 호출 0회(정적 JSON만 읽음). 스냅샷 JSON에 `week_start`·`previous_week`·`methodology_version`·`generated_at`·패널 6곳이 들어 있어 오프라인에서도 갱신 여부를 비교할 수 있습니다.
- 14일 이상 지난 스냅샷이면 화면에 `오래된 측정 주` 배지가 뜹니다.

## 빈 결과 · 느린 응답 · API 오류 안내

| 상태 | 화면 동작 |
|---|---|
| 느린 응답 | 2.5초 넘게 걸리면 머리말 측정 주 줄에 `· 데이터 확인 중…`이 붙고, 그동안 정적 미리보기(마포구 예시)가 계속 보입니다 |
| 응답 시간 초과 | 12초에 `AbortController`로 끊고 “응답이 제때 오지 않았어요 (12초 초과). 네트워크가 느리거나 잠시 끊긴 것 같아요.” 안내 |
| 인터넷 연결 끊김 | “인터넷 연결이 끊겼거나 데이터를 읽지 못했어요.” + `다시 시도` + `GenRank.com에서 원본 보기 ↗` |
| HTTP 404 (스냅샷 없음) | “이 동네·업종의 스냅샷 파일을 찾지 못했어요 (HTTP 404).” + `다시 시도` |
| HTTP 5xx · 기타 HTTP | “데이터 서버가 잠시 문제가 있어요 (HTTP 500).” / “데이터를 받지 못했어요.” + `다시 시도` |
| JSON 형식 오류 | “데이터 파일을 읽지 못했어요 (JSON 형식 오류).” + `다시 시도` |
| 빈 후보 | 미션 상세에 “이 업종은 아직 후보가 없어요” + GenRank.com 업종·지역 페이지 링크 + 미션 덱으로 돌아가기 |
| 빈 동네(미션 없음) | “이 동네는 아직 측정된 미션이 없어요” + 다른 동네 고르기 + GenRank.com 지역 페이지 링크 |
| 다녀온 곳 없음(리포트) | “아직 다녀온 곳이 없어요” 빈 상태 + 미션 덱 열기 |
| 없는 주차·업종 | “이번 주차 미션을 찾을 수 없어요” / “이 업종 데이터를 찾을 수 없어요” + 미션 덱으로 |
| 오류 화면 공통 | `role="alert"` 상태 블록에 이유·저장된 스냅샷 주(가능하면)·`다시 시도` 버튼·GenRank.com 원본 링크를 함께 표시 (`renderError`, `describeError`, `fetchJson` in `app.js`) |

`scripts/qa_static.py`가 느린 응답 힌트·오류 화면·정적 미리보기 유지·`?region=` 프리필·GenRank.com 링크를 자동 검증합니다.

## 디자인 스타일 근거

| 결정 | 값 | 이유 |
|---|---|---|
| 바탕 | 종이 크림 `--bg #FBF6EE`, 카드 흰색 `--surface #FFFFFF`, 메모지 `--surface-2 #F5EFE4`, 선 `--line #E5DCCE` | 이사 온 첫 주말의 ‘이삿짐 상자·단골 수첩’을 연상시키는 종이 질감. AI 앱에 흔한 보라/파랑 그라데이션과 빛나는 유리 상자를 피하고, 콘텐츠 영역에 그라데이션을 쓰지 않습니다 |
| 잉크 | 딥그린 `--accent #1F5E47` / `--accent-ink #164434`, 강조 테라코타 `--terracotta #A8461A` | 동네 가게 간판·도장의 잉크 느낌. 색은 두 계열만 쓰고 상태색(호박 `#7A5411`, 경고 `#A03324`)은 뜻이 있을 때만 사용합니다 |
| 폰트 | Pretendard → Apple SD Gothic Neo → Noto Sans KR → Malgun Gothic (시스템 폰트) | 외부 웹폰트·이미지 없이 오프라인에서도 즉시 뜨고, 한글 가독성과 로딩 속도를 지킵니다. 본문 15px / 보조 11.5~13px, 제목 25~27px(800) |
| 여백·형태 | 8·12·16px 리듬, 카드 반경 12~18px, 1px 종이 테두리, 옅은 그림자 1겹 | 정보가 많은 대시보드가 아니라 손에 드는 ‘미션 카드 한 장’으로 보이게 합니다. 격자형 숫자 상자·이모지 아이콘을 쓰지 않고, 텍스트 라벨과 점으로 상태를 표현합니다 |
| 모바일 | 최대 폭 480px(모바일 퍼스트), 360px QA, 하단 고정 고지·탭바, 모든 버튼 44~48px 이상 | 한 손으로 이사 첫 주말에 쓰는 화면. 320px에서도 가로 넘침 없음 |
| 접근성 | 본문 대비 13.82:1, 보조 5.36:1, 강조 7.10:1, 버튼 흰 글자 7.64:1, 배지 4.79:1 (모두 WCAG AA 4.5:1 이상), `:focus-visible` 3px 테두리, `prefers-reduced-motion` 존중, `lang="ko"`, 건너뛰기 링크, 대화상자 `aria-modal` | 읽기·누르기 어려운 화면을 만들지 않습니다 |
| 정적 페이지 | 앱과 같은 토큰·타이포·카드 형태를 재사용 | JavaScript 없이 열어도 같은 서비스로 보이고, 앱과 정적 페이지 사이 이동이 자연스럽습니다 |

세부 색·간격·타이포 규칙은 `style.css` 상단 주석과 `:root` 토큰에 정리되어 있습니다.

## 개인정보 · 접근성 · 고지

- **로그인 없음, 서버 전송 없음**. 동네·이사 날짜·생활 유형·한 줄 메모는 브라우저 `localStorage`(`firstdangol:v1:*`)에만 저장됩니다. 메모 입력란에 개인정보를 적지 말라는 안내를 붙였습니다.
- 모든 화면 하단에 고지 상시 표시: “**AI 6곳의 답변에서 이름이 나온 횟수입니다. 업체 품질이나 판매 순위가 아닙니다. 방문 전 영업시간·가격을 확인하세요.**”
- “1위” 표현을 쓰지 않고 “가장 많이 불린 후보”로 표현합니다.
- 측정 주·방법론 버전·`출처: GenRank.com`을 머리말·카드·PNG에 표시합니다. 스냅샷이 2주 이상 지나면 “오래된 측정 주” 안내를 띄웁니다.
- AI 답변 원문의 주소·영업시간을 사실인 것처럼 재출력하지 않습니다.
- 빈 결과·느린 응답·API 오류(정적 데이터 로드 실패) 시 “데이터를 불러오지 못했어요 — 다시 시도” 화면을 보여 줍니다.
- 접근성: 버튼 최소 44px, 명도 대비 확보, `lang="ko"`, 키보드 포커스 표시, 건너뛰기 링크, 대화상자 `aria-modal`.

## 저장소 구조

```
.
├── index.html                 # 앱 셸 + 정적 미리보기 (build_static.py가 생성)
├── build_data.py              # GenRank API v2 호출·스냅샷 빌더 (루트)
├── API_USAGE.md               # 호출 경로·코드 위치·실행 순서 요약
├── style.css                  # 모바일 퍼스트 스타일 + 디자인 토큰 주석
├── app.js                     # 바닐라 JS: 라우팅·미션 플랜·방문 기록·Canvas PNG
├── 404.html / robots.txt / sitemap.xml / favicon.svg
├── assets/og-image.png        # 1200×630 공유 그림
├── r/<region>/index.html      # 서울 25개구 정적 랜딩 페이지
├── q/<slug>/index.html        # 지역 질문 359개 정적 페이지
├── e/<slug>/index.html        # 미션 후보 업체 1,073개 정적 페이지
├── data/
│   ├── index.json
│   └── regions/seoul-*.json   # 25개구 스냅샷
├── scripts/
│   ├── build_data.py          # 호환용 래퍼 (실제 코드는 루트 build_data.py)
│   ├── build_static.py        # data/ → index.html·r/·q/·e/·sitemap·robots·404
│   ├── publish_source_branch.sh # 심사용 source 브랜치(정적 페이지 제외) 갱신
│   ├── make_og.py             # 1200×630 공유 그림 생성
│   ├── check.py               # 데이터·정적 페이지·문구·시크릿 검증
│   ├── qa_mobile.py           # 360px 모바일 뷰포트 Playwright QA
│   ├── qa_static.py           # 정적/SEO/링크/오류/느린 응답 QA
│   └── weekly_refresh.sh      # 주간 스냅샷 갱신 스크립트 (cron 등에서 실행)
├── docs/ci/weekly-snapshot.yml # GitHub Actions에 복사해 쓰는 주간 갱신 워크플로 정의
├── docs/screenshots/          # QA 스크린샷 (+ 내 첫 단골 카드 PNG)
├── README.md
├── LICENSE (MIT)
└── .gitignore
```

## AI 도구 사용과 남의 자료

- 구현·문서·영상: Pickle(AI 비서, Anthropic Claude 기반)와 함께 작성했고, 실제 브라우저(모바일 360px 뷰포트)에서 온보딩부터 PNG 저장까지 실행해 검증했습니다.
- 정적 페이지(1,458개)·공유 그림·QA 스크립트도 같은 도구로 생성·검증했습니다.
- 외부 라이브러리·프레임워크·이미지·폰트 없음: HTML/CSS/JS와 Canvas 2D만 사용했습니다.
- 데이터: GenRank.com 공개 API v2 응답. 모든 화면·카드에 `출처: GenRank.com`과 해당 페이지 링크를 표시하며, 전체 지수를 재배포하지 않고 업종별 후보 몇 곳만 사용합니다.
