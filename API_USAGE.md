# GenRank.com API v2 사용 안내 (「첫 단골」)

이 저장소에서 GenRank.com API를 실제로 호출하는 코드는 **루트 `build_data.py`** 입니다.
(같은 파일을 감싼 호환용 실행 파일: `scripts/build_data.py` → `build_data.py`)

## 호출 위치

- 파일: **`build_data.py`**
- 베이스 URL: `https://www.genrank.com/api/v2`
- 인증: `Authorization: Bearer $GENRANK_API_KEY` (환경변수만 읽음, 저장소·화면·로그에 키 값 없음)
- 실제 요청 함수: `GenRankClient.get()` → `urllib.request.Request(url, headers={"Authorization": "Bearer " + key})` → `urllib.request.urlopen(req, timeout=45)` (429/503은 `Retry-After` 대기 후 재시도)

```python
# build_data.py (요지)
API_BASE = "https://www.genrank.com/api/v2"
url = API_BASE + path + ("?" + query if query else "")   # path 예: /questions/places-cafes--seoul-mapo/results
req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key, "Accept": "application/json"})
with urllib.request.urlopen(req, timeout=45) as resp:
    payload = json.loads(resp.read().decode("utf-8"))
```

## 호출하는 엔드포인트 (모두 `language=ko`)

| 엔드포인트 | 쓰는 곳 |
|---|---|
| `GET /regions` | 서울 25개구 목록·`published:true` 쌍 판별 |
| `GET /models` | 현재 AI 패널 6곳 필터(퇴역 모델 제외) |
| `GET /methodology` | 방법론 버전(`v7.2`) 표시 |
| `GET /runs?scope=regional&weeks=4` | 측정 주(`week_start`, `previous_week`) 결정 |
| `GET /categories?limit=1000` | 업종 표시 이름 |
| `GET /questions/{leaf}--{region}/results` | 질문 원문, 후보 `trials`·`mentions`·`models_mentioning`, 모델별 `by_model`, `citations`, 업체 슬러그 (359쌍) |
| `GET /questions/{leaf}--{region}/history?weeks=2` | 지난주 대비 `이번 주 새로 꼽힌 후보` (359쌍) |

## 실행 순서

```bash
# 1) GenRank API v2 → data/index.json, data/regions/*.json  (키는 환경변수로만)
GENRANK_API_KEY=... python3 build_data.py

# 2) 저장된 스냅샷 → 정적 HTML 1,458개 (index, r/ 25, q/ 359, e/ 1,073, sitemap, robots, 404)
python3 scripts/build_static.py

# 3) 검증 (스냅샷·정적 페이지·금지 문구·시크릿)
python3 scripts/check.py

# 주간 자동 갱신 스크립트 (위 1~3을 한 번에)
GENRANK_API_KEY=... scripts/weekly_refresh.sh
```

## 원칙

- 앱 실행 중에는 API 호출 0회 — `data/`의 저장 스냅샷 JSON만 읽습니다.
- 빌드 타임 1회: 메타 5콜 + results 359 + history 359 = 723콜 (하루 한도 1,000 이내, 분당 28콜 자체 제한).
- 점수·순위를 새로 계산하지 않고 API `trials`·`mentions`만 표시하며, 모든 화면·카드·정적 페이지에 `출처: GenRank.com`과 `측정 주 2026-12-20 ~ 12-26 · 방법론 v7.2`를 표시합니다.
