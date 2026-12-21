#!/usr/bin/env python3
"""GenRank API v2 -> 「첫 단골」 static snapshot builder.

Python standard library only (urllib.request, json, time, ...).

What it does
------------
1. Reads /regions?language=ko and keeps the 25 Seoul sigungu (slug starts with
   ``seoul-``). Only (leaf, region) pairs whose publish gate is
   ``published: true`` are used.
2. Reads /models?language=ko and keeps only the current panel model_ids
   (retired surfaces are dropped) when aggregating ``cells_4w.cells``.
3. Calls /questions/{leaf}--{region}/results?language=ko for each core
   category pair and /questions/{leaf}--{region}/history?language=ko&weeks=2
   to compute the "new this week" flag.
4. Writes ``data/index.json`` and ``data/regions/{region}.json``.

Quota and rate limits
---------------------
* The API key is read from the environment variable ``GENRANK_API_KEY`` only.
  It is never written to disk, logs or the generated data.
* Requests are spaced to stay under 28 calls per minute (with a small margin).
  The last-request timestamp is kept in the cache directory so consecutive
  runs of this script also respect the per-minute window.
* 429 / 503 responses honour ``Retry-After``. A monthly/daily QUOTA_EXCEEDED
  stops the run cleanly and keeps everything already fetched.
* Raw API responses are cached *outside* the repository (``--cache``), so an
  interrupted build can be resumed by running the script again. Existing
  cache files make no API calls.

Usage
-----
    # Real build (key injected by the vault):
    GENRANK_API_KEY=... python3 build_data.py

    # Resume / status only (no API calls if cache is complete):
    python3 build_data.py --status

    # One-time local QA fixture from the sample snapshot (no API calls):
    python3 build_data.py --from-snapshot ../sample-snapshot-seoul-mapo.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API_BASE = "https://www.genrank.com/api/v2"
KST = timezone(timedelta(hours=9))

# The 23 core "first dangol" categories from PLAN.md (base + life types).
CORE_CATEGORIES = [
    "places-cafes",
    "services-beauty-hair",
    "services-fitness-gyms",
    "services-fitness-yoga",
    "services-health-dental",
    "services-health-oriental",
    "services-pets-vets",
    "services-events-wedding",
    "services-events-photography",
    "services-events-florists",
    "services-home-cleaning",
    "services-home-remodeling",
    "services-realestate-agents",
    "services-health-dermatology",
    "services-beauty-skincare",
    "services-beauty-spa",
    "services-education-english",
    "services-education-math",
    "services-health-mental",
    "services-care-senior",
    "services-care-postpartum",
    "services-health-obgyn",
    "services-health-pediatrics",
]

NOTICE = "AI 6곳의 답변에서 이름이 나온 횟수를 센 것입니다. 업체 품질·판매 순위가 아닙니다."
GUARDRAIL = (
    "AI 6곳의 답변에서 이름이 나온 횟수입니다. 업체 품질이나 판매 순위가 아닙니다. "
    "방문 전 영업시간·가격을 확인하세요."
)
ATTRIBUTION = "출처: GenRank.com"
TOP_CANDIDATES = 5
TOP_SOURCES = 8


class ApiError(Exception):
    def __init__(self, message, status=None, code=None):
        super().__init__(message)
        self.status = status
        self.code = code


class QuotaExceeded(ApiError):
    pass


class BuildStopped(Exception):
    """Raised when the time budget or the daily quota reserve is reached."""


def now_kst_iso() -> str:
    return datetime.now(KST).replace(microsecond=0).isoformat()


def safe_name(text: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in text)


class RateLimiter:
    """Spaces requests so that at most `per_minute` calls happen in any 60s."""

    def __init__(self, per_minute: int, state_path: Path):
        self.per_minute = per_minute
        self.interval = 60.0 / float(per_minute) + 0.02
        self.state_path = state_path
        self.state_path.parent.mkdir(parents=True, exist_ok=True)

    def _read_last(self) -> float:
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            return float(data.get("last_epoch", 0.0))
        except Exception:
            return 0.0

    def wait(self) -> None:
        last = self._read_last()
        now = time.time()
        delay = last + self.interval - now
        if delay > 0:
            time.sleep(delay)
        self.state_path.write_text(
            json.dumps({"last_epoch": time.time()}), encoding="utf-8"
        )

    def penalty(self, seconds: float) -> None:
        """After a Retry-After, push the next allowed call further out."""
        self.state_path.write_text(
            json.dumps({"last_epoch": time.time() + max(0.0, seconds)}), encoding="utf-8"
        )


class GenRankClient:
    def __init__(self, key: str, cache_dir: Path, per_minute: int = 28):
        self._key = key
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.limiter = RateLimiter(per_minute, cache_dir / "_ratelimit.json")
        self.requests_made = 0
        self.quota_day_remaining = None
        self.quota_day_limit = None
        self.quota_month_remaining = None
        self.quota_month_limit = None

    # -- cache helpers -------------------------------------------------
    def cache_path(self, name: str) -> Path:
        return self.cache_dir / (safe_name(name) + ".json")

    def read_cache(self, name: str):
        path = self.cache_path(name)
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                return None
        return None

    def write_cache(self, name: str, payload) -> None:
        path = self.cache_path(name)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def quota_low(self, reserve: int) -> bool:
        if self.quota_day_remaining is not None and self.quota_day_remaining <= reserve:
            return True
        if self.quota_month_remaining is not None and self.quota_month_remaining <= reserve:
            return True
        return False

    # -- HTTP ----------------------------------------------------------
    def _raw_get(self, url: str):
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": "Bearer " + self._key,
                "Accept": "application/json",
                "User-Agent": "first-dangol-build/1.0 (GenRank API v2; standard-library)",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as err:
            return err.code, dict(err.headers), err.read()

    def _note_headers(self, headers: dict) -> None:
        def as_int(name):
            value = None
            for key, val in headers.items():
                if key.lower() == name.lower():
                    value = val
                    break
            if value is None:
                return None
            try:
                return int(value)
            except Exception:
                return None

        day_rem = as_int("X-Quota-Remaining")
        if day_rem is not None:
            self.quota_day_remaining = day_rem
        day_lim = as_int("X-Quota-Limit")
        if day_lim is not None:
            self.quota_day_limit = day_lim
        month_rem = as_int("X-Quota-Month-Remaining")
        if month_rem is not None:
            self.quota_month_remaining = month_rem
        month_lim = as_int("X-Quota-Month-Limit")
        if month_lim is not None:
            self.quota_month_limit = month_lim

    @staticmethod
    def _header(headers: dict, name: str):
        for key, val in headers.items():
            if key.lower() == name.lower():
                return val
        return None

    def get(self, path: str, params: dict, cache_name: str, use_cache: bool = True):
        if use_cache:
            cached = self.read_cache(cache_name)
            if cached is not None:
                return cached, True

        query = urllib.parse.urlencode(params)
        url = API_BASE + path + ("?" + query if query else "")
        last_error = None
        for attempt in range(4):
            self.limiter.wait()
            self.requests_made += 1
            try:
                status, headers, body = self._raw_get(url)
            except Exception as exc:  # network timeout etc.
                last_error = ApiError("network error: %s" % exc)
                time.sleep(3 + attempt * 3)
                continue

            self._note_headers(headers)
            if status == 200:
                try:
                    payload = json.loads(body.decode("utf-8"))
                except Exception as exc:
                    raise ApiError("invalid JSON from %s: %s" % (path, exc), status)
                self.write_cache(cache_name, payload)
                return payload, False

            text = body.decode("utf-8", errors="replace")
            code = None
            retry_after = self._header(headers, "Retry-After")
            try:
                err = json.loads(text)
                code = err.get("code")
                if err.get("retry_after_seconds") is not None and retry_after is None:
                    retry_after = str(err["retry_after_seconds"])
            except Exception:
                pass

            if status == 429:
                if code == "QUOTA_EXCEEDED":
                    raise QuotaExceeded(
                        "daily/monthly quota exceeded (Retry-After=%s)" % retry_after,
                        status,
                        code,
                    )
                wait_s = float(retry_after) if retry_after else 30.0
                wait_s = max(1.0, min(wait_s, 120.0))
                print(
                    "[rate-limit] 429 %s — waiting %.0fs (Retry-After)" % (code, wait_s),
                    file=sys.stderr,
                )
                self.limiter.penalty(wait_s + 0.5)
                last_error = ApiError("429 rate limited", status, code)
                continue

            if status == 503 or status >= 500:
                wait_s = float(retry_after) if retry_after else 5.0 * (attempt + 1)
                wait_s = max(1.0, min(wait_s, 90.0))
                print(
                    "[transient] %d %s — waiting %.0fs" % (status, code, wait_s),
                    file=sys.stderr,
                )
                self.limiter.penalty(wait_s + 0.5)
                last_error = ApiError("HTTP %d" % status, status, code)
                continue

            # 400/401/403/404 etc — no retry
            raise ApiError("HTTP %d %s: %s" % (status, code, text[:200]), status, code)

        raise last_error or ApiError("request failed: %s" % path)


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

def build_panel(models_payload: dict):
    panel = []
    for m in models_payload.get("models", []):
        panel.append(
            {
                "model_id": m.get("model_id"),
                "name": m.get("name"),
                "provider": m.get("provider"),
                "weight": m.get("weight"),
            }
        )
    return panel


def pick_week(runs_payload: dict):
    runs = runs_payload.get("runs", [])
    completed = [
        r
        for r in runs
        if r.get("status") == "completed" and (r.get("scope") in (None, "regional"))
    ]
    completed.sort(key=lambda r: r.get("week_start") or "", reverse=True)
    if not completed:
        return None, None
    week_start = completed[0]["week_start"]
    try:
        prev = (date.fromisoformat(week_start) - timedelta(days=7)).isoformat()
    except Exception:
        prev = None
    return week_start, prev


def aggregate_candidates(res: dict, panel: list):
    """Filter cells to the current panel model_ids and sum raw counts."""
    panel_ids = [m["model_id"] for m in panel]
    panel_names = {m["model_id"]: m["name"] for m in panel}
    panel_set = set(panel_ids)

    entities = res.get("entities", []) or []
    ent_by_id = {e.get("id"): e for e in entities}

    per_entity = {}
    trials_by_model = {mid: 0 for mid in panel_ids}

    cells = (res.get("cells_4w") or {}).get("cells", []) or []
    for cell in cells:
        mid = cell.get("model_id")
        if mid not in panel_set:
            continue  # retired surface (e.g. serpapi/bing-copilot) — drop it
        try:
            trials = int(cell.get("trials") or 0)
            mentions = int(cell.get("mentions") or 0)
        except Exception:
            continue
        if trials > trials_by_model[mid]:
            trials_by_model[mid] = trials
        eid = cell.get("entity_id")
        row = per_entity.setdefault(eid, {})
        row[mid] = {
            "trials": trials,
            "mentions": mentions,
            "mean_rank": cell.get("mean_rank") if mentions > 0 else None,
        }

    aggregated = []
    for eid, row in per_entity.items():
        entity = ent_by_id.get(eid)
        if not entity:
            continue
        mentions = sum(c.get("mentions", 0) for c in row.values())
        if mentions <= 0:
            continue
        trials = sum(c.get("trials", 0) for c in row.values())
        models_mentioning = sum(1 for c in row.values() if c.get("mentions", 0) > 0)
        aggregated.append(
            {
                "entity_id": eid,
                "name": entity.get("name"),
                "slug": entity.get("slug"),
                "mentions": mentions,
                "trials": trials,
                "models_mentioning": models_mentioning,
                "by_model_raw": row,
            }
        )

    # Stable sort: mentions, then number of models mentioning; ties keep the API's entity order.
    aggregated.sort(key=lambda a: (-a["mentions"], -a["models_mentioning"]))
    return aggregated, trials_by_model, len(entities)


def normalize_sources(res: dict):
    domains = {}
    for response in res.get("responses", []) or []:
        for cite in response.get("citations") or []:
            domain = cite.get("domain")
            if not domain:
                continue
            rec = domains.setdefault(
                domain,
                {
                    "domain": domain,
                    "type": cite.get("type") or "other",
                    "answers": 0,
                    "titles": {},
                },
            )
            rec["answers"] += 1
            title = (cite.get("title") or "").strip()
            if title:
                rec["titles"][title] = rec["titles"].get(title, 0) + 1
            if not rec.get("type") or rec["type"] == "other":
                if cite.get("type") and cite.get("type") != "other":
                    rec["type"] = cite.get("type")

    out = []
    for rec in domains.values():
        title = ""
        if rec["titles"]:
            title = max(rec["titles"].items(), key=lambda kv: kv[1])[0]
        out.append(
            {
                "domain": rec["domain"],
                "title": title,
                "type": rec["type"],
                "answers": rec["answers"],
            }
        )
    out.sort(key=lambda d: (-d["answers"], d["domain"]))
    return out[:TOP_SOURCES]


def history_flags(hist: dict, prev_week: str, panel_ids):
    """Return (entity_ids_with_history, prev_week_mentioned_ids) or None."""
    if not hist:
        return None
    points = hist.get("points", []) or []
    weeks = {p.get("week_start") for p in points}
    if prev_week not in weeks:
        return None  # history for the previous week is not available
    hist_ids = {e.get("id") for e in hist.get("entities", []) or []}
    prev_mentioned = set()
    for p in points:
        if (
            p.get("week_start") == prev_week
            and p.get("mentioned")
            and p.get("model_id") in panel_ids
        ):
            prev_mentioned.add(p.get("entity_id"))
    return hist_ids, prev_mentioned


def normalize_question(
    res: dict,
    hist,
    region: dict,
    leaf: str,
    cat_name: str,
    panel: list,
    prev_week: str,
):
    week_start = res.get("week_start")
    aggregated, trials_by_model, entity_count = aggregate_candidates(res, panel)
    panel_ids = [m["model_id"] for m in panel]

    hist_info = history_flags(hist, prev_week, set(panel_ids))

    candidates = []
    for order_idx, item in enumerate(aggregated[:TOP_CANDIDATES], start=1):
        by_model = []
        for m in panel:
            mid = m["model_id"]
            cell = item["by_model_raw"].get(mid)
            by_model.append(
                {
                    "model_id": mid,
                    "name": m["name"],
                    "trials": cell.get("trials", 0) if cell else 0,
                    "mentions": cell.get("mentions", 0) if cell else 0,
                    "mean_rank": cell.get("mean_rank") if cell else None,
                }
            )
        if hist_info is None:
            new_this_week = None
        else:
            hist_ids, prev_mentioned = hist_info
            eid = item["entity_id"]
            if eid not in hist_ids:
                new_this_week = None
            elif eid in prev_mentioned:
                new_this_week = False
            else:
                new_this_week = True

        trials = item["trials"] or sum(trials_by_model.values())
        candidates.append(
            {
                "order_by_mentions": order_idx,
                "name": item["name"],
                "slug": item["slug"],
                "public_url": "https://www.genrank.com/ko-kr/e/" + urllib.parse.quote(item["slug"] or ""),
                "mentions": item["mentions"],
                "trials": trials,
                "mention_rate": round(item["mentions"] / trials, 4) if trials else None,
                "models_mentioning": item["models_mentioning"],
                "new_this_week": new_this_week,
                "by_model": by_model,
            }
        )

    trials_total = sum(trials_by_model.values())
    if not trials_total and candidates:
        trials_total = candidates[0]["trials"]

    question = res.get("question") or {}
    cell_window = res.get("cells_4w") or {}

    return {
        "name_ko": cat_name,
        "question": {
            "slug": question.get("slug") or "%s--%s" % (leaf, region["slug"]),
            "text": question.get("text") or "",
        },
        "week_start": week_start,
        "window": {
            "from_week": cell_window.get("from_week"),
            "to_week": cell_window.get("to_week"),
        },
        "trials_total": trials_total,
        "entity_count": entity_count,
        "response_models": [m.get("name") for m in (res.get("models") or [])],
        "cited_sources": normalize_sources(res),
        "candidates": candidates,
        "history_available": hist_info is not None,
    }


# ---------------------------------------------------------------------------
# Build orchestration
# ---------------------------------------------------------------------------

def select_seoul_regions(regions_payload: dict):
    all_regions = regions_payload.get("regions", []) or []
    by_id = {r.get("id"): r for r in all_regions}
    seoul = []
    for r in all_regions:
        slug = r.get("slug") or ""
        if slug.startswith("seoul-") and r.get("level") == "sigungu":
            parent = by_id.get(r.get("parent_id")) or {}
            seoul.append(
                {
                    "id": r.get("id"),
                    "slug": slug,
                    "name_ko": r.get("name_ko"),
                    "name_en": r.get("name_en"),
                    "parent_name_ko": parent.get("name_ko") or "서울특별시",
                    "leaves": r.get("leaves") or [],
                }
            )
    seoul.sort(key=lambda r: r["name_ko"] or "")
    return seoul


def region_pairs(region: dict):
    published = {}
    for leaf in region.get("leaves") or []:
        published[leaf.get("key")] = bool(leaf.get("published"))
    pairs = []
    for key in CORE_CATEGORIES:
        if key in published:
            pairs.append((key, published[key]))
    return pairs


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    tmp.replace(path)


def build_outputs(
    out_dir: Path,
    regions: list,
    cat_names: dict,
    panel: list,
    meta_common: dict,
    week_start: str,
    prev_week: str,
    results_cache: dict,
    history_cache: dict,
    missing_notes: dict,
):
    """Write data/regions/*.json and data/index.json from cached API payloads."""
    panel_ids = {m["model_id"] for m in panel}
    regions_dir = out_dir / "regions"
    regions_dir.mkdir(parents=True, exist_ok=True)
    kept_files = set()
    index_regions = []

    for region in regions:
        slug = region["slug"]
        categories = {}
        region_missing = list(missing_notes.get(slug, []))
        available = []
        published_count = 0

        for leaf, published in region_pairs(region):
            if not published:
                continue
            published_count += 1
            res = results_cache.get((slug, leaf))
            if res is None:
                region_missing.append("%s: results not fetched" % leaf)
                continue
            hist = history_cache.get((slug, leaf))
            if hist is None:
                region_missing.append("%s: history not fetched" % leaf)
            cat_name = cat_names.get(leaf, leaf)
            categories[leaf] = normalize_question(
                res, hist, region, leaf, cat_name, panel, prev_week
            )
            available.append(leaf)

        missing_other = [
            "%s: published=false (미공개 쌍)" % leaf
            for leaf, published in region_pairs(region)
            if not published
        ]

        region_payload = {
            "meta": dict(meta_common),
            "region": {
                "id": region["id"],
                "slug": slug,
                "name_ko": region["name_ko"],
                "name_en": region["name_en"],
                "level": "sigungu",
                "parent_name_ko": region["parent_name_ko"],
                "full_name": "%s %s" % (region["parent_name_ko"], region["name_ko"]),
            },
            "categories": categories,
            "missing": region_missing + missing_other,
        }
        write_json(regions_dir / (slug + ".json"), region_payload)
        kept_files.add(slug + ".json")

        index_regions.append(
            {
                "slug": slug,
                "id": region["id"],
                "name_ko": region["name_ko"],
                "name_en": region["name_en"],
                "parent_name_ko": region["parent_name_ko"],
                "full_name": "%s %s" % (region["parent_name_ko"], region["name_ko"]),
                "file": "data/regions/%s.json" % slug,
                "available": available,
                "built_pairs": len(available),
                "published_core_pairs": published_count,
            }
        )

    # Remove stale region files (e.g. from an earlier fixture build).
    for path in regions_dir.glob("*.json"):
        if path.name not in kept_files:
            path.unlink()

    used_cats = set()
    for reg in index_regions:
        used_cats.update(reg["available"])

    index_payload = {
        "meta": dict(
            meta_common,
            region_count=len(index_regions),
            category_count=len(CORE_CATEGORIES),
            built_pairs=sum(r["built_pairs"] for r in index_regions),
            published_core_pairs=sum(r["published_core_pairs"] for r in index_regions),
            core_categories=list(CORE_CATEGORIES),
        ),
        "categories": {k: cat_names.get(k, k) for k in CORE_CATEGORIES},
        "regions": index_regions,
    }
    write_json(out_dir / "index.json", index_payload)

    return {
        "regions": len(index_regions),
        "categories_built": len(used_cats),
        "pairs_built": sum(r["built_pairs"] for r in index_regions),
        "pairs_published": sum(r["published_core_pairs"] for r in index_regions),
        "total_visited": sum(r["published_core_pairs"] for r in index_regions),
    }


def build_from_snapshot(snapshot_path: Path, out_dir: Path):
    """QA fixture: write data/ from work/genrank/sample-snapshot-seoul-mapo.json."""
    snap = json.loads(snapshot_path.read_text(encoding="utf-8"))
    meta = snap["meta"]
    region = snap["region"]
    categories = snap.get("categories", {})
    cat_names = {k: v.get("name_ko", k) for k, v in categories.items()}
    for key in categories:
        if key not in cat_names:
            cat_names[key] = key

    meta_common = {
        "generated_at": meta.get("generated_at") or now_kst_iso(),
        "week_start": meta.get("week_start"),
        "previous_week": None,
        "methodology_version": meta.get("methodology_version"),
        "source": "GenRank.com API v2",
        "attribution": ATTRIBUTION,
        "notice": NOTICE,
        "guardrail": GUARDRAIL,
        "panel": meta.get("panel", []),
        "fixture": True,
    }

    region_payload = {
        "meta": meta_common,
        "region": {
            "id": region.get("id"),
            "slug": region.get("slug"),
            "name_ko": region.get("name_ko"),
            "name_en": None,
            "level": region.get("level", "sigungu"),
            "parent_name_ko": region.get("parent_name_ko"),
            "full_name": "%s %s" % (region.get("parent_name_ko"), region.get("name_ko")),
        },
        "categories": categories,
        "missing": snap.get("missing", []),
    }

    regions_dir = out_dir / "regions"
    regions_dir.mkdir(parents=True, exist_ok=True)
    for path in regions_dir.glob("*.json"):
        path.unlink()
    write_json(regions_dir / (region["slug"] + ".json"), region_payload)

    index_payload = {
        "meta": dict(
            meta_common,
            region_count=1,
            category_count=len(categories),
            built_pairs=len(categories),
            published_core_pairs=len(categories),
            core_categories=CORE_CATEGORIES,
        ),
        "categories": cat_names,
        "regions": [
            {
                "slug": region["slug"],
                "id": region.get("id"),
                "name_ko": region.get("name_ko"),
                "name_en": None,
                "parent_name_ko": region.get("parent_name_ko"),
                "full_name": "%s %s" % (region.get("parent_name_ko"), region.get("name_ko")),
                "file": "data/regions/%s.json" % region["slug"],
                "available": list(categories.keys()),
                "built_pairs": len(categories),
                "published_core_pairs": len(categories),
            }
        ],
    }
    write_json(out_dir / "index.json", index_payload)
    print(
        json.dumps(
            {
                "mode": "fixture",
                "region": region.get("slug"),
                "categories": list(categories.keys()),
                "out": str(out_dir),
            },
            ensure_ascii=False,
        )
    )


def main(argv=None) -> int:
    here = Path(__file__).resolve()
    repo_root = here.parent  # build_data.py lives at the repository root
    default_cache = repo_root.parent / "cache"

    parser = argparse.ArgumentParser(description="Build first-dangol snapshot data from GenRank API v2")
    parser.add_argument("--out", default=str(repo_root / "data"))
    parser.add_argument("--cache", default=str(default_cache))
    parser.add_argument("--per-minute", type=int, default=28)
    parser.add_argument("--max-seconds", type=float, default=240.0,
                        help="stop making new API calls after this many seconds (0 = no limit)")
    parser.add_argument("--reserve", type=int, default=5,
                        help="stop before daily/monthly quota remaining drops to this")
    parser.add_argument("--status", action="store_true", help="report cache state, no API calls")
    parser.add_argument("--refresh-meta", action="store_true", help="refetch /regions /models /runs /methodology /categories")
    parser.add_argument("--no-history", action="store_true", help="skip /history calls")
    parser.add_argument("--from-snapshot", default=None, help="offline QA fixture from a snapshot JSON file")
    args = parser.parse_args(argv)

    out_dir = Path(args.out)
    cache_dir = Path(args.cache)

    if args.from_snapshot:
        build_from_snapshot(Path(args.from_snapshot), out_dir)
        return 0

    key = os.environ.get("GENRANK_API_KEY", "")
    if not key and not args.status:
        print("GENRANK_API_KEY is not set in the environment.", file=sys.stderr)
        return 2

    client = GenRankClient(key, cache_dir, per_minute=args.per_minute)
    started = time.monotonic()
    deadline = started + args.max_seconds if args.max_seconds and args.max_seconds > 0 else None

    def have_time() -> bool:
        return deadline is None or time.monotonic() < deadline

    try:
        # ---- meta (cached across runs) ----
        regions_payload, _ = client.get("/regions", {"language": "ko"}, "meta__regions", use_cache=not args.refresh_meta)
        models_payload, _ = client.get("/models", {"language": "ko"}, "meta__models", use_cache=not args.refresh_meta)
        methodology_payload, _ = client.get("/methodology", {"language": "ko"}, "meta__methodology", use_cache=not args.refresh_meta)
        runs_payload, _ = client.get("/runs", {"language": "ko", "scope": "regional", "weeks": 4}, "meta__runs_regional", use_cache=not args.refresh_meta)
        categories_payload, _ = client.get("/categories", {"language": "ko", "limit": 1000}, "meta__categories", use_cache=not args.refresh_meta)
    except QuotaExceeded as exc:
        print("[quota] %s — writing partial data from cache" % exc, file=sys.stderr)
        return 3
    except ApiError as exc:
        print("[error] metadata fetch failed: %s" % exc, file=sys.stderr)
        return 1

    panel = build_panel(models_payload)
    panel_ids = [m["model_id"] for m in panel]
    week_start, prev_week = pick_week(runs_payload)
    if not week_start:
        # fallback to any completed run in run payload meta-less case
        print("[error] no completed regional run found in /runs", file=sys.stderr)
        return 1
    methodology_version = (methodology_payload.get("current") or {}).get("version") or ""

    cat_names_all = {c.get("key"): c.get("name_ko") for c in categories_payload.get("categories", []) or []}
    cat_names = {k: (cat_names_all.get(k) or k) for k in CORE_CATEGORIES}

    seoul_regions = select_seoul_regions(regions_payload)

    # ---- collect pair list ----
    pairs = []
    for region in seoul_regions:
        for leaf, published in region_pairs(region):
            if published:
                pairs.append((region, leaf))

    results_cache = {}
    history_cache = {}
    missing_pairs = []
    stopped_reason = None

    # Phase A: results (priority)
    for region, leaf in pairs:
        slug = region["slug"]
        name = "res__%s__%s--%s" % (week_start, leaf, slug)
        cached = client.read_cache(name)
        if cached is not None:
            results_cache[(slug, leaf)] = cached
            continue
        if args.status:
            continue
        if not have_time():
            stopped_reason = "time-budget"
            break
        if client.quota_low(args.reserve):
            stopped_reason = "quota-reserve"
            break
        try:
            payload, _ = client.get(
                "/questions/%s--%s/results" % (leaf, slug),
                {"language": "ko"},
                name,
                use_cache=False,
            )
            results_cache[(slug, leaf)] = payload
        except QuotaExceeded as exc:
            print("[quota] %s" % exc, file=sys.stderr)
            stopped_reason = "quota-exceeded"
            break
        except ApiError as exc:
            print("[missing] %s--%s results: %s" % (leaf, slug, exc), file=sys.stderr)
            missing_pairs.append("%s--%s: results (%s)" % (leaf, slug, getattr(exc, "code", "") or exc))

    # Phase B: history (only when results phase has no gaps / or continuing on later runs)
    results_complete = all((r["slug"], leaf) in results_cache for r, leaf in pairs)
    if results_complete and not args.no_history and not args.status and not stopped_reason:
        for region, leaf in pairs:
            slug = region["slug"]
            name = "his__%s__%s--%s" % (week_start, leaf, slug)
            cached = client.read_cache(name)
            if cached is not None:
                history_cache[(slug, leaf)] = cached
                continue
            if not have_time():
                stopped_reason = "time-budget"
                break
            if client.quota_low(args.reserve):
                stopped_reason = "quota-reserve"
                break
            try:
                payload, _ = client.get(
                    "/questions/%s--%s/history" % (leaf, slug),
                    {"language": "ko", "weeks": 2},
                    name,
                    use_cache=False,
                )
                history_cache[(slug, leaf)] = payload
            except QuotaExceeded as exc:
                print("[quota] %s" % exc, file=sys.stderr)
                stopped_reason = "quota-exceeded"
                break
            except ApiError as exc:
                print("[missing] %s--%s history: %s" % (leaf, slug, exc), file=sys.stderr)
                history_cache[(slug, leaf)] = None
    elif results_complete and not args.status and not stopped_reason:
        # results complete but time ran out? fill also from cache for outputs
        for region, leaf in pairs:
            slug = region["slug"]
            cached = client.read_cache("his__%s__%s--%s" % (week_start, leaf, slug))
            if cached is not None:
                history_cache[(slug, leaf)] = cached

    # For outputs, load whatever history is cached (also partial runs)
    for region, leaf in pairs:
        slug = region["slug"]
        if (slug, leaf) in history_cache:
            continue
        cached = client.read_cache("his__%s__%s--%s" % (week_start, leaf, slug))
        if cached is not None:
            history_cache[(slug, leaf)] = cached

    meta_common = {
        "generated_at": now_kst_iso(),
        "week_start": week_start,
        "previous_week": prev_week,
        "methodology_version": methodology_version,
        "source": "GenRank.com API v2",
        "attribution": ATTRIBUTION,
        "notice": NOTICE,
        "guardrail": GUARDRAIL,
        "panel": panel,
    }

    summary = build_outputs(
        out_dir,
        seoul_regions,
        cat_names,
        panel,
        meta_common,
        week_start,
        prev_week,
        results_cache,
        history_cache,
        {},
    )

    # compute what is still missing (cache-wise)
    missing_results = [
        "%s--%s" % (leaf, r["slug"])
        for r, leaf in pairs
        if (r["slug"], leaf) not in results_cache
    ]
    missing_history = [
        "%s--%s" % (leaf, r["slug"])
        for r, leaf in pairs
        if (r["slug"], leaf) not in history_cache
    ]

    done = not missing_results and (args.no_history or not missing_history)
    result = {
        "mode": "api",
        "week_start": week_start,
        "previous_week": prev_week,
        "methodology_version": methodology_version,
        "panel_models": len(panel_ids),
        "seoul_regions": len(seoul_regions),
        "pairs_total": len(pairs),
        "pairs_results_cached": len(results_cache),
        "pairs_history_cached": len(history_cache),
        "missing_results": missing_results[:10],
        "missing_history": missing_history[:10],
        "api_calls_this_run": client.requests_made,
        "elapsed_seconds": round(time.monotonic() - started, 1),
        "quota_day_remaining": client.quota_day_remaining,
        "quota_day_limit": client.quota_day_limit,
        "quota_month_remaining": client.quota_month_remaining,
        "quota_month_limit": client.quota_month_limit,
        "stopped_reason": stopped_reason,
        "complete": done,
        "output": summary,
    }
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if done else 3


if __name__ == "__main__":
    sys.exit(main())
