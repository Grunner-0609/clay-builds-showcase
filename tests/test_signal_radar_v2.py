from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import expected_scores_v2  # noqa: E402

SEED = ROOT / "examples" / "fixtures" / "signal-radar-v2.seed.json"


class SignalRadarV2Test(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = json.loads(SEED.read_text(encoding="utf-8"))
        self.got = [expected_scores_v2.score_row(r, self.cfg) for r in self.cfg["rows"]]

    def test_seed_is_fictional(self) -> None:
        for i, row in enumerate(self.cfg["rows"], 1):
            self.assertTrue(row["Domain"].endswith(".example"))
            self.assertIn(f"(placeholder {i:02d})", row["Company"])

    def test_scores_and_tiers(self) -> None:
        self.assertEqual([g["Score"] for g in self.got], [94, 30, 35, 0, 0, 23, 50, 0, 0, 0])
        self.assertEqual([g["Tier"] for g in self.got][:3], ["Hot", "Warm", "Warm"])

    def test_fit_reasons(self) -> None:
        self.assertEqual([g["Fit reason"] for g in self.got if g["Fit"] == "Fail"],
                         ["Existing client", "Too small", "Not UK", "Opted out"])

    def test_top_signal(self) -> None:
        self.assertEqual(self.got[4]["Top signal"], "No paid search")  # tie goes to the earlier signal
        self.assertEqual(self.got[7]["Top signal"], "")

    def test_stakeholder_and_hook(self) -> None:
        self.assertEqual([g["Stakeholder role"] for g in self.got],
                         ["New marketing leader", "Founder or owner", "Owner or marketing manager", "", "",
                          "Owner or marketing manager", "Founder or owner", "Head of marketing", "", ""])
        self.assertEqual([bool(g["Usable hook"]) for g in self.got],
                         [True, False, True, False, False, False, True, False, False, False])  # row 08 hook is 90 days old


if __name__ == "__main__":
    unittest.main()
