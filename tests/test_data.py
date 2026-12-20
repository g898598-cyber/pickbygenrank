"""Integrity checks on the built static data (docs/data) and secret hygiene."""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DATA = DOCS / "data"
sys.path.insert(0, str(ROOT / "scripts"))

from metrics import surface_group  # noqa: E402


@unittest.skipUnless((DATA / "index.json").exists(), "빌드된 데이터가 없습니다 (scripts/build_data.py 먼저 실행)")
class TestBuiltData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
        cls.meta = cls.index["meta"]
        cls.categories = {c["key"]: json.loads((DATA / "categories" / f"{c['key']}.json").read_text(encoding="utf-8"))
                          for c in cls.index["categories"]}

    def test_meta(self):
        m = self.meta
        self.assertEqual(m["source"], "GenRank.com")
        self.assertRegex(m["weekStart"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(m["categoriesCovered"], len(self.index["categories"]))
        self.assertEqual(len(self.categories), m["categoriesCovered"])
        self.assertGreater(m["categoriesCovered"], 30)
        # measured week is a Sunday (KST week start)
        import datetime
        d = datetime.date.fromisoformat(m["weekStart"])
        self.assertEqual(d.weekday(), 6, "측정 주 시작은 일요일이어야 합니다")

    def test_index_matches_detail(self):
        for c in self.index["categories"]:
            d = self.categories[c["key"]]
            self.assertEqual(c["name"], d["category"]["name"])
            self.assertEqual(c["consensus"], d["verdict"]["consensus"], c["key"])
            self.assertEqual(c["verdict"], d["verdict"]["verdict"], c["key"])
            self.assertEqual((c["top1"] or {}).get("name"), (d["top1"] or {}).get("name"), c["key"])
            self.assertEqual(d["verdict"]["weekStart"], self.meta["weekStart"], c["key"])
            self.assertIn("출처", "출처: GenRank.com")

    def test_verdict_range_and_thresholds(self):
        for key, d in self.categories.items():
            v = d["verdict"]
            self.assertGreaterEqual(v["consensus"], 0, key)
            self.assertLessEqual(v["consensus"], 100, key)
            if v["consensus"] >= 75:
                self.assertEqual(v["verdict"], "unanimous", key)
            elif v["consensus"] >= 50:
                self.assertEqual(v["verdict"], "leaning", key)
            else:
                self.assertEqual(v["verdict"], "split", key)
            self.assertEqual(len(d["surfaces"]), 6, key)
            self.assertEqual(len(d["aiViews"]), 6, key)

    def test_entities_are_consistent(self):
        for key, d in self.categories.items():
            ents = d["entities"]
            self.assertGreaterEqual(len(ents), 5, key)
            ranks = [e["rank"] for e in ents]
            self.assertEqual(len(ranks), len(set(ranks)), key)
            self.assertEqual(min(ranks), 1, key)
            self.assertEqual(d["top1"]["rank"], 1, key)
            for e in ents:
                self.assertEqual(len(e["mentions"]), 6, key)
                self.assertEqual(len(e["trials"]), 6, key)
                for m in e["rate"]:
                    self.assertGreaterEqual(e["rate"][m], 0.0)
                    self.assertLessEqual(e["rate"][m], 100.0)
                self.assertEqual(e["mentionedBy"], sum(1 for m in e["mentions"] if e["mentions"][m] > 0))
                self.assertIn(e["badge"], ("unanimous", "strong", "mixed", "minor"))
                self.assertIn(e["lean"], ("global", "korean", "even"))
            a = d["entities"][0]
            if a["delta"] is not None:
                self.assertEqual(a["delta"], a["previousRank"] - a["rank"])

    def test_surface_groups(self):
        for key, d in self.categories.items():
            for s in d["surfaces"]:
                self.assertEqual(s["group"], surface_group(s["model_id"]), key)
            for v in d["aiViews"]:
                self.assertTrue(v["label"], key)
                if v["totalMentions"] > 0:
                    self.assertTrue(v["top3"], f"{key}: {v['label']} top3 없음")
                else:
                    self.assertEqual(v["top3"], [], f"{key}: {v['label']} 언급 0인데 top3 있음")
            # global group listed before korean
            groups = [v["group"] for v in d["aiViews"]]
            self.assertEqual(groups, sorted(groups, key=lambda g: g != "global"), key)

    def test_sources_and_citations(self):
        for key, d in self.categories.items():
            self.assertTrue(d["category"]["url"].startswith("https://www.genrank.com/ko-kr/c/"), key)
            for dom in d["citations"]["domains"]:
                self.assertTrue(dom["domain"], key)

    def test_search_text_contains_names(self):
        for c in self.index["categories"]:
            self.assertIn(c["name"].lower(), c["search"], c["key"])
            for t in c["top3"]:
                self.assertIn(t["name"].lower().replace(" ", ""), c["search"].replace(" ", ""), c["key"])

    def test_no_api_key_in_published_files(self):
        # A GenRank key starts with grk_. No file under docs/ may contain one.
        pat = re.compile(r"grk_[A-Za-z0-9]{8,}")
        for p in DOCS.rglob("*"):
            if p.is_file() and p.suffix in (".html", ".js", ".css", ".json", ".md", ".txt"):
                text = p.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(pat.search(text), f"키로 보이는 문자열이 {p}에 있습니다")
                self.assertNotIn("Authorization", text, p)

    def test_no_secret_in_scripts_or_workflows(self):
        pat = re.compile(r"grk_[A-Za-z0-9]{8,}")
        for p in list((ROOT / "scripts").rglob("*.py")) + list((ROOT / ".github").rglob("*.yml")) + [ROOT / "README.md"]:
            if p.exists():
                text = p.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(pat.search(text), p)


class TestBuildGuard(unittest.TestCase):
    def _run(self, env_extra):
        env = {k: v for k, v in os.environ.items() if k not in ("GENRANK_API_KEY", "GITHUB_ACTIONS")}
        env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_data.py"), "--fetch-only"],
            env=env, capture_output=True, text=True, cwd=str(ROOT), timeout=60,
        )

    def test_ci_without_secret_skips_cleanly(self):
        r = self._run({"GITHUB_ACTIONS": "true"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("건너뜁니다", r.stdout)
        self.assertNotIn("grk_", r.stdout + r.stderr)

    def test_local_without_key_explains(self):
        r = self._run({})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("GENRANK_API_KEY", r.stderr)


if __name__ == "__main__":
    unittest.main()
