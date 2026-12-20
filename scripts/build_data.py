#!/usr/bin/env python3
"""PickByGenRank data builder.

Reads the curated category list (config/categories.json), calls the GenRank.com
API v2 (cached on disk), computes the consensus verdicts and writes the static
JSON files the website reads:

    docs/data/meta.json
    docs/data/index.json
    docs/data/categories/<key>.json

Usage:
    GENRANK_API_KEY=... python3 scripts/build_data.py            # fetch + build
    GENRANK_API_KEY=... python3 scripts/build_data.py --fetch-only --max-fetch 120
    python3 scripts/build_data.py --offline                      # build from cache

The API key is read from the environment only and is never written anywhere.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from genrank_api import BudgetExceeded, GenRankClient, GenRankError  # noqa: E402
from metrics import analyse_history, analyse_matrix, surface_group  # noqa: E402


# ---------------------------------------------------------------- surfaces
# How the six GenRank.com surfaces are named on screen. The API gives model
# names that change over time; the label is chosen by model_id prefix so the
# screen keeps a stable name (ChatGPT, Claude, ...) next to the current model.
SURFACE_RULES = [
    ("openai/", {"label": "ChatGPT", "short": "GPT", "color": "#10A37F"}),
    ("anthropic/", {"label": "Claude", "short": "Claude", "color": "#D97757"}),
    ("google/", {"label": "Gemini", "short": "Gemini", "color": "#4285F4"}),
    ("serpapi/google-ai-overview", {"label": "구글 AI 개요", "short": "구글 AI", "color": "#EA4335"}),
    ("serpapi/naver-ai-overview", {"label": "네이버 AI 브리핑", "short": "네이버 브리핑", "color": "#03C75A"}),
    ("serpapi/naver-ai-mode", {"label": "네이버 AI탭", "short": "네이버 AI탭", "color": "#7C3AED"}),
]
FALLBACK_COLOR = "#6B7280"

TYPE_LABELS = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "디렉터리",
    "shopping": "쇼핑", "media": "미디어", "reference": "참고자료", "public": "공공", "other": "기타",
}
INTENT_LABELS = {"best": "추천", "compare": "비교", "choose": "선택", "transactional": "예약·구매"}


def describe_surface(model_id: str, api_name: str, weight: float | int | None) -> dict:
    rule = next((r for p, r in SURFACE_RULES if model_id.startswith(p)), None)
    label = rule["label"] if rule else api_name
    short = rule["short"] if rule else api_name
    color = rule["color"] if rule else FALLBACK_COLOR
    return {
        "model_id": model_id,
        "label": label,
        "short": short,
        "model": api_name,
        "weight": weight,
        "group": surface_group(model_id),
        "color": color,
    }


def now_kst() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+09:00", time.gmtime(time.time() + 9 * 3600))


def major(version: str | None) -> str:
    return (version or "").split(".")[0]


def genrank_category_url(key: str) -> str:
    return f"https://www.genrank.com/ko-kr/c/{quote(key)}"


def genrank_entity_url(slug: str | None) -> str | None:
    return f"https://www.genrank.com/ko-kr/e/{quote(slug)}" if slug else None


# ---------------------------------------------------------------- build one
def build_category(client: GenRankClient, key: str, domain: str, meta: dict, budget_left=None) -> dict:
    rankings = client.get(f"/categories/{key}/rankings", limit=30).data
    matrix = client.get(f"/categories/{key}/matrix", limit=15).data
    history = client.get(f"/categories/{key}/history", weeks=8, top=10).data
    questions = client.get(f"/categories/{key}/questions", limit=12).data
    citations = client.get(f"/categories/{key}/citations", limit=8, urls=2).data

    cat = rankings.get("category", {})
    week = rankings.get("week_start")
    surfaces = [describe_surface(s["model_id"], s["name"], s.get("weight")) for s in matrix.get("surfaces", [])]
    surfaces.sort(key=lambda s: (s["group"] != "global", -(s["weight"] or 0)))
    label_of = {s["model_id"]: s for s in surfaces}

    analysis = analyse_matrix(matrix)
    hist = analyse_history(history, current_week=week)

    prev_of = {r["id"]: r.get("previous_rank") for r in rankings.get("rankings", [])}
    rank_of = {r["id"]: r.get("rank") for r in rankings.get("rankings", [])}

    # continuous run of weeks under the latest methodology major version
    hw = history.get("weeks", [])
    trend_weeks: list[str] = []
    if hw:
        latest_major = major(hw[-1].get("methodology_version"))
        for w in reversed(hw):
            if major(w.get("methodology_version")) != latest_major:
                break
            trend_weeks.insert(0, w["week_start"])
    pt: dict[str, dict[str, int]] = {}
    for point in history.get("points", []):
        pt.setdefault(point["entity_id"], {})[point["week_start"]] = point["rank"]
    series = pt

    entities = []
    for e in analysis["entities"]:
        prev = prev_of.get(e["id"])
        rank = e["rank"] if e["rank"] is not None else rank_of.get(e["id"])
        delta = (prev - rank) if (prev is not None and rank is not None) else None
        ent = {
            **e,
            "rank": rank,
            "previousRank": prev,
            "delta": delta,
            "isNew": prev is None,
            "genrankUrl": genrank_entity_url(e.get("slug")),
            "trend": [series.get(e["id"], {}).get(w) for w in trend_weeks],
        }
        entities.append(ent)

    by_id = {e["id"]: e for e in entities}
    for v in analysis["aiViews"]:
        s = label_of.get(v["model_id"], {})
        v["label"] = s.get("label")
        v["short"] = s.get("short")
        v["model"] = s.get("model")
        v["color"] = s.get("color")
        v["weight"] = s.get("weight")
        for item in v["top3"]:
            ent = by_id.get(item["id"])
            item["badge"] = ent["badge"] if ent else None
    ordered_ai = sorted(analysis["aiViews"], key=lambda v: (v["group"] != "global", -(v["weight"] or 0)))

    top1 = min(entities, key=lambda e: (e["rank"] is None, e["rank"] or 10**9)) if entities else None

    # week-over-week story
    risers = [r for r in hist["risers"] if r["id"] in by_id][:4]
    fallers = [r for r in hist["fallers"] if r["id"] in by_id][:3]
    new_entries = [r for r in hist["newEntries"] if r["rank"] <= 10][:4]
    steady = hist.get("steadyLeader")
    top1_change = None
    if top1 and top1.get("previousRank") is not None and top1.get("delta"):
        top1_change = {"name": top1["name"], "from": top1["previousRank"], "to": top1["rank"], "delta": top1["delta"]}

    # questions (active, most asked first)
    qlist = []
    for q in (questions.get("questions") or [])[:8]:
        if q.get("status") not in (None, "active"):
            continue
        gate = q.get("gate") or {}
        qlist.append({
            "text": q.get("text"),
            "intent": q.get("intent"),
            "intentLabel": INTENT_LABELS.get(q.get("intent")),
            "weeksMeasured": q.get("weeks_measured"),
            "firstWeek": q.get("first_measured_week"),
            "modelsAgreeing": gate.get("models_agreeing"),
        })

    # citations
    cit = {"weekStart": citations.get("week_start"), "domains": [], "answers": []}
    for d in (citations.get("domains") or [])[:6]:
        urls = d.get("urls") or []
        cit["domains"].append({
            "domain": d.get("domain"),
            "type": d.get("type"),
            "typeLabel": TYPE_LABELS.get(d.get("type"), d.get("type")),
            "responses": d.get("responses"),
            "questions": d.get("questions"),
            "models": d.get("models"),
            "exampleTitle": urls[0].get("title") if urls else None,
        })
    for a in citations.get("answers") or []:
        s = label_of.get(a.get("model_id"), {})
        cit["answers"].append({
            "model_id": a.get("model_id"),
            "label": s.get("label") or a.get("model_id"),
            "asked": a.get("asked"),
            "answers": a.get("answers"),
            "citedAnswers": a.get("cited_answers"),
        })

    detail = {
        "meta": meta,
        "category": {
            "key": cat.get("key", key),
            "name": cat.get("name_ko"),
            "nameEn": cat.get("name_en"),
            "domain": domain,
            "domainName": meta["_domainNames"].get(domain),
            "url": genrank_category_url(key),
            "brands": None,
        },
        "surfaces": surfaces,
        "verdict": {
            "consensus": analysis["consensus"],
            "verdict": analysis["verdict"],
            "verdictLabel": analysis["verdictLabel"],
            "distinctLeaders": analysis["distinctLeaders"],
            "trials": analysis["trials"],
            "lowSample": analysis["lowSample"],
            "window": analysis.get("window"),
            "weekStart": week,
            "previousWeek": rankings.get("previous_week"),
        },
        "top1": top1,
        "entities": entities,
        "aiViews": ordered_ai,
        "rankings": [
            {
                "rank": r.get("rank"), "name": r.get("name"), "slug": r.get("slug"),
                "score": r.get("score"), "previousRank": r.get("previous_rank"),
            }
            for r in rankings.get("rankings", [])
        ],
        "history": {
            "weeks": hist["weeks"],
            "trendWeeks": trend_weeks,
            "series": {
                eid: [series.get(eid, {}).get(w) for w in trend_weeks]
                for eid in sorted(set(series) | set(by_id))
                if any(series.get(eid, {}).get(w) is not None for w in trend_weeks)
            },
        },
        "movers": {
            "risers": risers,
            "fallers": fallers,
            "newEntries": new_entries,
            "steadyLeader": steady,
            "top1Change": top1_change,
        },
        "questions": qlist,
        "citations": cit,
    }
    return detail


def index_entry(detail: dict) -> dict:
    v = detail["verdict"]
    t1 = detail["top1"] or {}
    ents = sorted(detail["entities"], key=lambda e: (e["rank"] is None, e["rank"] or 10**9))
    movers = detail["movers"]
    riser = movers["risers"][0] if movers["risers"] else None
    new_entry = movers["newEntries"][0] if movers["newEntries"] else None
    search_bits = [detail["category"]["name"] or "", detail["category"].get("nameEn") or ""]
    search_bits += [e["name"] for e in ents[:15]]
    return {
        "key": detail["category"]["key"],
        "name": detail["category"]["name"],
        "nameEn": detail["category"].get("nameEn"),
        "domain": detail["category"]["domain"],
        "url": detail["category"]["url"],
        "weekStart": v["weekStart"],
        "consensus": v["consensus"],
        "verdict": v["verdict"],
        "verdictLabel": v["verdictLabel"],
        "distinctLeaders": v["distinctLeaders"],
        "trials": v["trials"],
        "lowSample": v["lowSample"],
        "top1": {
            "name": t1.get("name"), "rank": t1.get("rank"), "previousRank": t1.get("previousRank"),
            "delta": t1.get("delta"), "isNew": t1.get("isNew"),
            "badge": t1.get("badge"), "badgeLabel": t1.get("badgeLabel"), "top3By": t1.get("top3By"),
            "lean": t1.get("lean"), "leanLabel": t1.get("leanLabel"), "gap": t1.get("gap"),
        } if t1 else None,
        "top3": [{"rank": e["rank"], "name": e["name"]} for e in ents[:3]],
        "aiFirst": [
            {"label": v2["label"], "short": v2["short"], "color": v2["color"], "group": v2["group"],
             "name": v2["top3"][0]["name"] if v2["top3"] else None}
            for v2 in detail["aiViews"]
        ],
        "riser": {"name": riser["name"], "rank": riser["rank"], "prev": riser["prev"], "delta": riser["delta"]} if riser else None,
        "newEntry": {"name": new_entry["name"], "rank": new_entry["rank"]} if new_entry else None,
        "top1Changed": bool(t1.get("delta")),
        "search": " ".join(search_bits).lower(),
    }


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "data"))
    ap.add_argument("--cache", default=str(ROOT / ".cache" / "api"))
    ap.add_argument("--config", default=str(ROOT / "config" / "categories.json"))
    ap.add_argument("--refresh", action="store_true", help="재검증(ETag)하며 최신 응답 확인")
    ap.add_argument("--offline", action="store_true", help="캐시만 읽어서 빌드 (API 호출 없음)")
    ap.add_argument("--fetch-only", action="store_true", help="캐시만 채우고 파일은 쓰지 않음")
    ap.add_argument("--max-fetch", type=int, default=0, help="이번 실행에서 허용할 최대 API 호출 수")
    ap.add_argument("--only", default="", help="쉼표로 구분한 카테고리 key만 처리")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    domain_names = {d["id"]: d["name"] for d in cfg["domains"]}
    cats = cfg["categories"]
    if args.only:
        keep = set(args.only.split(","))
        cats = [c for c in cats if c["key"] in keep]

    import os
    key = "" if args.offline else os.environ.get("GENRANK_API_KEY", "")
    if not args.offline and not key:
        message = "GENRANK_API_KEY 환경변수가 없습니다."
        if os.environ.get("GITHUB_ACTIONS") == "true":
            # GitHub Actions에서 저장소 비밀값이 아직 없을 때: 빨간 실패 대신 건너뜀으로 남깁니다.
            print(message + " 저장소 비밀값(Settings > Secrets and variables > Actions)이 설정되지 않아 이번 갱신을 건너뜁니다.")
            return 0
        raise GenRankError(message + " https://www.genrank.com/api-key 에서 발급받아 환경변수로 넣어 주세요.")

    client = GenRankClient(
        key=key, cache_dir=Path(args.cache), language="ko", refresh=args.refresh,
        budget=args.max_fetch or None, offline=args.offline,
    )

    runs = client.get("/runs").data
    completed = [r for r in runs.get("runs", []) if r.get("status") == "completed"]
    completed.sort(key=lambda r: r["week_start"], reverse=True)
    if not completed:
        raise GenRankError("완료된 측정 주가 없습니다.")
    latest = completed[0]
    week_start = latest["week_start"]
    previous_week = completed[1]["week_start"] if len(completed) > 1 else None

    models = client.get("/models").data
    all_categories = client.get("/categories", limit=1000).data

    meta_public = {
        "service": "PickByGenRank",
        "source": "GenRank.com",
        "sourceUrl": "https://www.genrank.com/ko-kr",
        "language": "ko",
        "weekStart": week_start,
        "previousWeek": previous_week,
        "methodologyVersion": latest.get("methodology_version") or runs.get("meta", {}).get("methodology_version"),
        "runCompletedAt": latest.get("completed_at"),
        "generatedAt": now_kst(),
        "categoriesTotal": len(all_categories.get("categories", [])),
        "categoriesCovered": len(cats),
        "surfaces": [
            describe_surface(m["model_id"], m["name"], m.get("weight")) for m in models.get("models", [])
        ],
    }

    details: list[dict] = []
    try:
        for c in cats:
            meta = dict(meta_public, _domainNames=domain_names)
            detail = build_category(client, c["key"], c["domain"], meta)
            details.append(detail)
            print(f"  ✓ {c['key']} ({detail['category']['name']}) 합의 {detail['verdict']['consensus']}%", flush=True)
    except BudgetExceeded:
        print(f"  … 이번 실행 예산({args.max_fetch}회) 소진: {len(details)}/{len(cats)} 완료. 다시 실행하면 이어서 받습니다.", flush=True)
        return 2

    if args.fetch_only:
        print("캐시만 채웠습니다.")
        return 0

    # ---- write outputs (strip private helper key)
    def clean(obj):
        if isinstance(obj, dict):
            return {k: clean(v) for k, v in obj.items() if not k.startswith("_")}
        if isinstance(obj, list):
            return [clean(v) for v in obj]
        return obj

    (out_dir / "categories").mkdir(parents=True, exist_ok=True)
    # remove category files that are no longer curated
    keep_keys = {d["category"]["key"] for d in details}
    for old in (out_dir / "categories").glob("*.json"):
        if old.stem not in keep_keys:
            old.unlink()

    details.sort(key=lambda d: next(i for i, c in enumerate(cfg["categories"]) if c["key"] == d["category"]["key"]))
    for d in details:
        # brand count / question count on GenRank from the category list
        row = next((x for x in all_categories.get("categories", []) if x["key"] == d["category"]["key"]), None)
        if row:
            d["category"]["brands"] = row.get("brands")
            d["category"]["questionsTotal"] = row.get("questions")
            d["category"]["parentName"] = None
        path = out_dir / "categories" / f"{d['category']['key']}.json"
        path.write_text(json.dumps(clean(d), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    dom_counts = {d["id"]: 0 for d in cfg["domains"]}
    for d in details:
        dom_counts[d["category"]["domain"]] += 1
    index = {
        "meta": meta_public,
        "domains": [{"id": d["id"], "name": d["name"], "emoji": d["emoji"], "count": dom_counts[d["id"]]} for d in cfg["domains"]],
        "categories": [index_entry(d) for d in details],
    }
    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out_dir / "meta.json").write_text(json.dumps(meta_public, ensure_ascii=False, indent=1), encoding="utf-8")

    total_bytes = sum(p.stat().st_size for p in out_dir.rglob("*.json"))
    print(f"완료: {len(details)}개 카테고리 · {total_bytes/1024:.0f} KB · API 호출 {client.requests_made}회 · 캐시 {client.cache_hits}회")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except GenRankError as e:
        print(f"오류: {e}", file=sys.stderr)
        sys.exit(1)
