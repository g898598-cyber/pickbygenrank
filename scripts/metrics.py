"""Pure functions that turn GenRank.com API responses into PickByGenRank verdicts.

No network or file access here so the rules can be unit-tested with fixtures.
Every number that appears on the screen is either taken straight from an API
response or computed by one of these functions.
"""
from __future__ import annotations

from statistics import mean

# Surfaces measured by GenRank.com are grouped into two camps the service
# compares: global AI services and Korean local Naver AI surfaces.
def surface_group(model_id: str) -> str:
    return "korean" if model_id.startswith("serpapi/naver-") else "global"


def _row_sort_key(row: dict) -> tuple:
    # Stable tie-break: GenRank weekly rank, then name.
    return (row.get("rank") is None, row.get("rank") or 10**9, row.get("name") or "")


def _surface_totals(rows: list[dict], model_ids: list[str]) -> dict[str, int]:
    return {m: sum(cell_mentions(row, m) for row in rows) for m in model_ids}


def cell_mentions(row: dict, model_id: str) -> int:
    for c in row.get("cells", []):
        if c.get("model_id") == model_id:
            return int(c.get("mentions") or 0)
    return 0


def cell_trials(row: dict, model_id: str) -> int:
    for c in row.get("cells", []):
        if c.get("model_id") == model_id:
            return int(c.get("trials") or 0)
    return 0


def surface_top_rows(rows: list[dict], model_id: str, k: int = 3) -> list[dict]:
    """The k brands a surface mentions most often (ties broken by weekly rank)."""
    ordered = sorted(
        rows,
        key=lambda r: (-cell_mentions(r, model_id), _row_sort_key(r)),
    )
    return [r for r in ordered[:k] if cell_mentions(r, model_id) > 0]


def surface_leaders(rows: list[dict], model_id: str) -> list[dict]:
    """Brands tied for the highest mention count on a surface."""
    if not rows:
        return []
    top = max(cell_mentions(r, model_id) for r in rows)
    if top <= 0:
        return []
    tied = [r for r in rows if cell_mentions(r, model_id) == top]
    return sorted(tied, key=_row_sort_key)


def analyse_matrix(matrix: dict) -> dict:
    """Consensus, per-surface leaders, global-vs-Korean lean for one category."""
    surfaces = matrix.get("surfaces", [])
    rows = matrix.get("rows", [])
    model_ids = [s["model_id"] for s in surfaces]
    totals = _surface_totals(rows, model_ids)
    trials = cell_trials(rows[0], model_ids[0]) if rows and model_ids else 0

    # top-3 per surface by mentions
    top3_ids: dict[str, list[str]] = {}
    leaders: dict[str, list[dict]] = {}
    for s in surfaces:
        m = s["model_id"]
        top3_ids[m] = [r["id"] for r in surface_top_rows(rows, m, 3)]
        leaders[m] = surface_leaders(rows, m)

    overall_top3 = [r["id"] for r in sorted(rows, key=_row_sort_key)[:3]]
    hits = sum(len(set(top3_ids[m]) & set(overall_top3)) for m in model_ids)
    slots = 3 * len(model_ids)
    consensus = round(100 * hits / slots) if slots else 0

    entities = []
    for row in rows:
        rates, shares = {}, {}
        for s in surfaces:
            m = s["model_id"]
            men = cell_mentions(row, m)
            tr = cell_trials(row, m)
            rates[m] = (men / tr) if tr else 0.0
            shares[m] = (men / totals[m]) if totals[m] else 0.0
        g_ids = [m for m in model_ids if surface_group(m) == "global"]
        k_ids = [m for m in model_ids if surface_group(m) == "korean"]
        global_rate = mean(rates[m] for m in g_ids) if g_ids else 0.0
        korean_rate = mean(rates[m] for m in k_ids) if k_ids else 0.0
        global_share = mean(shares[m] for m in g_ids) if g_ids else 0.0
        korean_share = mean(shares[m] for m in k_ids) if k_ids else 0.0
        gap = round((global_share - korean_share) * 100, 1)

        top3_by = sum(1 for m in model_ids if row["id"] in top3_ids[m])
        voted_top = sum(1 for m in model_ids if any(l["id"] == row["id"] for l in leaders[m]))
        mentioned_by = sum(1 for m in model_ids if cell_mentions(row, m) > 0)

        if top3_by == len(model_ids) and len(model_ids) > 0:
            badge, badge_label = "unanimous", "만장일치"
        elif top3_by >= len(model_ids) - 1 and top3_by > 0:
            badge, badge_label = "strong", "강한 합의"
        elif top3_by >= 3:
            badge, badge_label = "mixed", "엇갈림"
        else:
            badge, badge_label = "minor", "소수 추천"

        if gap >= 5:
            lean, lean_label = "global", "글로벌 AI 쏠림"
        elif gap <= -5:
            lean, lean_label = "korean", "한국 AI 쏠림"
        else:
            lean, lean_label = "even", "글로벌·한국 비슷"

        entities.append({
            "id": row["id"],
            "slug": row.get("slug"),
            "name": row["name"],
            "rank": row.get("rank"),
            "mentions": {m: cell_mentions(row, m) for m in model_ids},
            "trials": {m: cell_trials(row, m) for m in model_ids},
            "rate": {m: round(rates[m] * 100, 1) for m in model_ids},
            "share": {m: round(shares[m] * 100, 1) for m in model_ids},
            "totalMentions": int(row.get("total", {}).get("mentions", sum(cell_mentions(row, m) for m in model_ids))),
            "totalTrials": int(row.get("total", {}).get("trials", sum(cell_trials(row, m) for m in model_ids))),
            "mentionedBy": mentioned_by,
            "top3By": top3_by,
            "votedTopBy": voted_top,
            "globalRate": round(global_rate * 100, 1),
            "koreanRate": round(korean_rate * 100, 1),
            "globalShare": round(global_share * 100, 1),
            "koreanShare": round(korean_share * 100, 1),
            "gap": gap,
            "badge": badge,
            "badgeLabel": badge_label,
            "lean": lean,
            "leanLabel": lean_label,
        })

    if consensus >= 75:
        verdict, verdict_label = "unanimous", "6개 AI가 사실상 같은 선택"
    elif consensus >= 50:
        verdict, verdict_label = "leaning", "큰 후보는 같고 순서가 갈림"
    else:
        verdict, verdict_label = "split", "AI마다 미는 브랜드가 다름"

    ai_views = []
    for s in surfaces:
        m = s["model_id"]
        lds = leaders[m]
        top3 = surface_top_rows(rows, m, 3)
        ai_views.append({
            "model_id": m,
            "label": None,  # filled by the caller from config/surfaces.json
            "group": surface_group(m),
            "totalMentions": totals[m],
            "trials": trials,
            "leaders": [{"id": r["id"], "name": r["name"], "mentions": cell_mentions(r, m)} for r in lds],
            "top3": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "mentions": cell_mentions(r, m),
                    "rate": round(cell_mentions(r, m) / trials * 100, 1) if trials else 0,
                }
                for r in top3
            ],
        })

    # how many different #1 brands the six AIs name (strict tie-break)
    firsts = {v["top3"][0]["id"] for v in ai_views if v["top3"]}
    distinct_leaders = len(firsts)

    return {
        "consensus": consensus,
        "verdict": verdict,
        "verdictLabel": verdict_label,
        "distinctLeaders": distinct_leaders,
        "trials": trials,
        "lowSample": trials < 12,
        "window": matrix.get("window"),
        "entities": entities,
        "aiViews": ai_views,
    }


def analyse_history(history: dict, current_week: str | None = None) -> dict:
    """Week-over-week rank moves for a category's top brands."""
    weeks = [w["week_start"] for w in history.get("weeks", [])]
    if not weeks:
        return {"weeks": [], "points": {}, "risers": [], "fallers": [], "newEntries": [], "steadyLeader": None}
    cur = current_week or weeks[-1]
    prev = weeks[-2] if len(weeks) > 1 else None

    by_entity: dict[str, dict[str, int]] = {}
    for p in history.get("points", []):
        by_entity.setdefault(p["entity_id"], {})[p["week_start"]] = p["rank"]

    names = {e["id"]: e["name"] for e in history.get("entities", [])}
    risers, fallers, new_entries = [], [], []
    for e in history.get("entities", []):
        series = by_entity.get(e["id"], {})
        c0 = series.get(cur)
        if c0 is None:
            continue
        p0 = series.get(prev) if prev else None
        if p0 is None:
            if c0 <= 10:
                new_entries.append({"id": e["id"], "name": names[e["id"]], "rank": c0})
            continue
        delta = p0 - c0
        if delta >= 2:
            risers.append({"id": e["id"], "name": names[e["id"]], "rank": c0, "prev": p0, "delta": delta})
        elif delta <= -2:
            fallers.append({"id": e["id"], "name": names[e["id"]], "rank": c0, "prev": p0, "delta": delta})
    risers.sort(key=lambda x: (-x["delta"], x["rank"]))
    fallers.sort(key=lambda x: (x["delta"], x["rank"]))
    new_entries.sort(key=lambda x: x["rank"])

    # steady leader: how many consecutive latest weeks the #1 brand held rank 1
    steady = None
    top_now = min(((series.get(cur), eid) for eid, series in by_entity.items() if series.get(cur)), default=None)
    if top_now and top_now[0] == 1:
        eid = top_now[1]
        series = by_entity[eid]
        streak = 0
        for w in reversed(weeks):
            if series.get(w) == 1:
                streak += 1
            else:
                break
        steady = {"id": eid, "name": names.get(eid), "streak": streak, "weeks": weeks[-streak:]}

    # compressed series for sparklines: {entity_id: [rank or null per week]}
    series_out = {
        e["id"]: [by_entity.get(e["id"], {}).get(w) for w in weeks]
        for e in history.get("entities", [])
    }
    return {
        "weeks": weeks,
        "entities": [{"id": e["id"], "name": names[e["id"]], "currentRank": e.get("current_rank")} for e in history.get("entities", [])],
        "series": series_out,
        "risers": risers,
        "fallers": fallers,
        "newEntries": new_entries,
        "steadyLeader": steady,
    }
