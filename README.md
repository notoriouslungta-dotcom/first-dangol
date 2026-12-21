# 첫 단골 — 이사 온 동네, AI 6곳이 불러 준 첫 단골 후보 4주

> 이사 온 첫 주말, 냉장고엔 물만 있고 동네 아는 가게가 하나도 없을 때.
> **GenRank.com** 지역 지수에서 AI 6곳이 실제로 이름을 불러 준 업체를 4주 미션 카드로 하나씩 만나 보며 ‘첫 단골’을 만들어 주는 모바일 웹앱입니다.

- **배포 주소**: https://notoriouslungta-dotcom.github.io/first-dangol/
- **데이터 출처**: GenRank.com API v2 · 측정 주 **2026-12-20 (일) ~ 12-26** · 방법론 **v7.2**
- **실행 환경**: 바닐라 HTML / CSS / JavaScript (외부 라이브러리 0) · 정적 데이터 스냅샷(런타임 API 호출 0)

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
- `scripts/build_data.py`는 표준 라이브러리만 사용합니다. **28콜/분 자체 속도 제한**, `429`/`503`의 `Retry-After` 대기 후 재시도, `QUOTA_EXCEEDED` 시 중단 후 캐시로 재개(`--max-seconds`), `X-Quota-*` 헤더 로그(키 값은 절대 출력하지 않음).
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
# 스냅샷 검증 (네트워크 불필요)
python3 scripts/check.py

# 스냅샷 다시 빌드 (키는 환경변수로만 주입; 저장소 밖 cache/ 사용)
GENRANK_API_KEY=... python3 scripts/build_data.py
#   이어서 실행: 같은 명령을 다시 실행하면 캐시된 응답은 건너뛰고 나머지만 받습니다 (--max-seconds 240 등)
#   샘플 스냅샷으로 오프라인 QA 데이터 만들기:
python3 scripts/build_data.py --from-snapshot ../sample-snapshot-seoul-mapo.json
```

### 모바일 QA

`scripts/qa_mobile.py`는 로컬 HTTP 서버를 띄우고 headless Chromium(**360×780 모바일 뷰포트**, DPR 2)으로 온보딩 → 미션 덱 → 상세(후보 3곳·다른 후보 보기·인용 출처·원시값) → 선택 → `다녀왔어요!` 방문 기록 → 리포트 **PNG 다운로드(1080×1350)** → 새 측정 주 배지 → 오류 상태·다시 시도 → 저커버리지 구 자동 대체까지 자동 검증합니다.

```bash
pip install playwright && python3 -m playwright install chromium
python3 scripts/qa_mobile.py          # 스크린샷은 qa-output/ 에 저장
```

검증 결과 요약은 이 저장소의 `docs/screenshots/` 스크린샷과 함께 남겼습니다. 배포 후에는 `docs/qa/mobile-360.html`(360×780 iframe 하네스)로 어떤 브라우저에서든 360px 화면을 그대로 확인할 수 있습니다.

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
├── index.html                 # 앱 셸 (정적)
├── style.css                  # 모바일 퍼스트 스타일
├── app.js                     # 바닐라 JS: 라우팅·미션 플랜·방문 기록·Canvas PNG
├── data/
│   ├── index.json
│   └── regions/seoul-*.json   # 25개구 스냅샷
├── scripts/
│   ├── build_data.py          # GenRank API v2 → data/ (표준 라이브러리만)
│   ├── check.py               # 데이터·문구·시크릿 검증
│   └── qa_mobile.py           # 360px 모바일 뷰포트 Playwright QA
├── docs/screenshots/          # QA 스크린샷 (+ 내 첫 단골 카드 PNG)
├── README.md
├── LICENSE (MIT)
└── .gitignore
```

## AI 도구 사용과 남의 자료

- 구현·문서 초안: Pickle(AI 비서, Anthropic Claude 기반)와 함께 작성했고, 실제 브라우저(모바일 360px 뷰포트)에서 온보딩부터 PNG 저장까지 실행해 검증했습니다.
- 외부 라이브러리·프레임워크·이미지·폰트 없음: HTML/CSS/JS와 Canvas 2D만 사용했습니다.
- 데이터: GenRank.com 공개 API v2 응답. 모든 화면·카드에 `출처: GenRank.com`과 해당 페이지 링크를 표시하며, 전체 지수를 재배포하지 않고 업종별 후보 몇 곳만 사용합니다.
