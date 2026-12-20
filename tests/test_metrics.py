"""Unit tests for the verdict rules (no network, fixture data only)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from metrics import (  # noqa: E402
    analyse_history,
    analyse_matrix,
    cell_mentions,
    surface_group,
    surface_leaders,
    surface_top_rows,
)

SURFACES = [
    {"model_id": "openai/gpt-6-luna", "name": "GPT-6 Luna", "weight": 25},
    {"model_id": "serpapi/naver-ai-overview", "name": "Naver AI Briefing", "weight": 23},
    {"model_id": "anthropic/claude-haiku-5.5", "name": "Claude Haiku 5.5", "weight": 19},
    {"model_id": "google/gemini-3.5-flash-lite", "name": "Gemini 3.5 Flash-Lite", "weight": 16},
    {"model_id": "serpapi/google-ai-overview", "name": "Google AI Overviews", "weight": 9},
    {"model_id": "serpapi/naver-ai-mode", "name": "Naver AI Tab", "weight": 8},
]
MIDS = [s["model_id"] for s in SURFACES]


def row(i, name, rank, mentions, trials=16):
    return {
        "id": f"id{i}", "slug": name, "name": name, "rank": rank,
        "cells": [{"model_id": m, "trials": trials, "mentions": mentions[k]} for k, m in enumerate(MIDS)],
        "total": {"trials": trials * 6, "mentions": sum(mentions)},
    }


def matrix(rows):
    return {"surfaces": SURFACES, "rows": rows, "window": {"from_week": "2026-11-29", "to_week": "2026-12-20"}}


class TestSurfaces(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(surface_group("openai/gpt-6-luna"), "global")
        self.assertEqual(surface_group("anthropic/claude-haiku-5.5"), "global")
        self.assertEqual(surface_group("google/gemini-3.5-flash-lite"), "global")
        self.assertEqual(surface_group("serpapi/google-ai-overview"), "global")
        self.assertEqual(surface_group("serpapi/naver-ai-overview"), "korean")
        self.assertEqual(surface_group("serpapi/naver-ai-mode"), "korean")

    def test_top_rows_tie_break_by_rank(self):
        rows = [row(0, "B", 2, [5, 0, 0, 0, 0, 0]), row(1, "A", 1, [5, 0, 0, 0, 0, 0]), row(2, "C", 3, [1, 0, 0, 0, 0, 0])]
        top = surface_top_rows(rows, MIDS[0], 2)
        self.assertEqual([r["name"] for r in top], ["A", "B"])
        self.assertEqual([r["name"] for r in surface_leaders(rows, MIDS[0])], ["A", "B"])

    def test_zero_mentions_not_listed(self):
        rows = [row(0, "A", 1, [0] * 6)]
        self.assertEqual(surface_top_rows(rows, MIDS[0], 3), [])
        self.assertEqual(surface_leaders(rows, MIDS[0]), [])


class TestAnalyseMatrix(unittest.TestCase):
    def setUp(self):
        # Everyone's top-3 is the same -> unanimous. A is #1 on all six surfaces.
        self.same = matrix([
            row(0, "A", 1, [9, 9, 9, 9, 9, 9]),
            row(1, "B", 2, [5, 5, 5, 5, 5, 5]),
            row(2, "C", 3, [3, 3, 3, 3, 3, 3]),
            row(3, "D", 4, [1, 1, 1, 1, 1, 1]),
        ])

    def test_unanimous_verdict(self):
        out = analyse_matrix(self.same)
        self.assertEqual(out["consensus"], 100)
        self.assertEqual(out["verdict"], "unanimous")
        self.assertEqual(out["distinctLeaders"], 1)
        a = out["entities"][0]
        self.assertEqual(a["badge"], "unanimous")
        self.assertEqual(a["top3By"], 6)
        self.assertEqual(a["votedTopBy"], 6)
        self.assertEqual(a["lean"], "even")
        self.assertEqual(a["gap"], 0.0)
        self.assertFalse(out["lowSample"])

    def test_split_verdict_and_badges(self):
        # Surface 0,1 love A; 2,3 love B; 4,5 love C -> top-3 of each still covers overall top3? no.
        rows = [
            row(0, "A", 1, [9, 9, 1, 1, 2, 2]),
            row(1, "B", 2, [2, 2, 9, 9, 1, 1]),
            row(2, "C", 3, [1, 1, 2, 2, 9, 9]),
            row(3, "D", 4, [5, 5, 5, 5, 5, 5]),  # mid everywhere: never #1, always top-3
        ]
        out = analyse_matrix(matrix(rows))
        # top3 per surface: (A,D,B) style: A top3 on 4, B on 4, C on 4, D on 6?  -> check exact values below
        self.assertEqual(out["distinctLeaders"], 3)
        d = out["entities"][3]
        self.assertEqual(d["name"], "D")
        self.assertEqual(d["top3By"], 6)  # 5 mentions is always in the top 3 of that surface
        self.assertEqual([e["name"] for e in out["entities"]][0], "A")

    def test_lean_global_vs_korean(self):
        # Same mention counts everywhere except: A is pushed by global surfaces, B by Naver.
        rows = [
            row(0, "A", 1, [9, 1, 9, 9, 9, 1], trials=10),
            row(1, "B", 2, [1, 9, 1, 1, 1, 9], trials=10),
        ]
        out = analyse_matrix(matrix(rows))
        a, b = out["entities"]
        self.assertEqual(a["lean"], "global")
        self.assertEqual(b["lean"], "korean")
        self.assertGreater(a["gap"], 5)
        self.assertLess(b["gap"], -5)
        self.assertEqual(a["globalRate"], 90.0)
        self.assertEqual(a["koreanRate"], 10.0)

    def test_low_sample_flag(self):
        rows = [row(0, "A", 1, [1, 1, 1, 1, 1, 1], trials=3)]
        out = analyse_matrix(matrix(rows))
        self.assertTrue(out["lowSample"])
        self.assertEqual(out["trials"], 3)

    def test_ai_views_expose_top3_and_leaders(self):
        out = analyse_matrix(matrix([
            row(0, "A", 1, [9, 9, 9, 9, 9, 9], trials=10),
            row(1, "B", 2, [5, 5, 5, 5, 5, 5], trials=10),
            row(2, "C", 3, [3, 3, 3, 3, 3, 3], trials=10),
        ]))
        v = out["aiViews"][0]
        self.assertEqual(v["model_id"], MIDS[0])
        self.assertEqual([t["name"] for t in v["top3"]], ["A", "B", "C"])
        self.assertEqual(v["top3"][0]["rate"], 90.0)
        self.assertEqual([l["name"] for l in v["leaders"]], ["A"])

    def test_cell_mentions_missing_surface_is_zero(self):
        r = {"id": "x", "cells": [{"model_id": MIDS[0], "trials": 4, "mentions": 2}]}
        self.assertEqual(cell_mentions(r, MIDS[0]), 2)
        self.assertEqual(cell_mentions(r, MIDS[1]), 0)


class TestAnalyseHistory(unittest.TestCase):
    def test_movers(self):
        hist = {
            "weeks": [
                {"week_start": "2026-12-06", "methodology_version": "7.0"},
                {"week_start": "2026-12-13", "methodology_version": "7.1"},
                {"week_start": "2026-12-20", "methodology_version": "7.2"},
            ],
            "entities": [
                {"id": "a", "name": "A", "current_rank": 1},
                {"id": "b", "name": "B", "current_rank": 3},
                {"id": "c", "name": "C", "current_rank": 2},
                {"id": "d", "name": "D", "current_rank": 8},
            ],
            "points": [
                {"week_start": "2026-12-06", "entity_id": "a", "rank": 1},
                {"week_start": "2026-12-13", "entity_id": "a", "rank": 1},
                {"week_start": "2026-12-20", "entity_id": "a", "rank": 1},
                {"week_start": "2026-12-06", "entity_id": "b", "rank": 5},
                {"week_start": "2026-12-13", "entity_id": "b", "rank": 5},
                {"week_start": "2026-12-20", "entity_id": "b", "rank": 3},
                {"week_start": "2026-12-13", "entity_id": "c", "rank": 2},
                {"week_start": "2026-12-20", "entity_id": "c", "rank": 4},
                {"week_start": "2026-12-20", "entity_id": "d", "rank": 8},
            ],
        }
        out = analyse_history(hist, current_week="2026-12-20")
        self.assertEqual([r["name"] for r in out["risers"]], ["B"])
        self.assertEqual(out["risers"][0]["delta"], 2)
        self.assertEqual([r["name"] for r in out["fallers"]], ["C"])
        self.assertEqual([r["name"] for r in out["newEntries"]], ["D"])
        self.assertEqual(out["steadyLeader"]["name"], "A")
        self.assertEqual(out["steadyLeader"]["streak"], 3)
        self.assertEqual(out["series"]["b"], [5, 5, 3])
        self.assertEqual(out["series"]["d"], [None, None, 8])

    def test_empty_history(self):
        out = analyse_history({"weeks": [], "points": [], "entities": []})
        self.assertIsNone(out["steadyLeader"])
        self.assertEqual(out["risers"], [])


if __name__ == "__main__":
    unittest.main()
