from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import expected_event_followup as ef  # noqa: E402

SEED = ROOT / "examples" / "fixtures" / "event-followup.seed.json"
CORE_COLUMNS = ["Company", "Domain", "Fit", "Fit reason", "Stakeholder role", "Angle",
                "Draft opener", "Review status"]


def load() -> dict:
    return json.loads(SEED.read_text(encoding="utf-8"))


class EventFollowupTest(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load()
        self.got = [ef.score_row(r, self.cfg) for r in self.cfg["rows"]]

    def test_seed_is_fictional(self) -> None:
        for i, row in enumerate(self.cfg["rows"], 1):
            self.assertTrue(row["Domain"].endswith(".example"))
            self.assertIn(f"(placeholder {i:02d})", row["Company"])
            self.assertIn(f"(placeholder {i:02d})", row["Registrant name"])

    def test_fit_gate(self) -> None:
        self.assertEqual([g["Fit"] for g in self.got],
                         ["Pass", "Pass", "Pass", "Fail", "Fail", "Fail", "Pass", "Pass", "Fail", "Pass"])
        self.assertEqual([g["Fit reason"] for g in self.got if g["Fit"] == "Fail"],
                         ["Existing client", "Sector", "Too small", "Opted out"])

    def test_engagement_tiers(self) -> None:
        self.assertEqual([g["Engagement tier"] for g in self.got],
                         ["Hot", "Warm", "Recording follow-up", "Outside target", "Outside target",
                          "Outside target", "Hot", "Warm", "Outside target", "Recording follow-up"])

    def test_main_session_uses_agenda_order_and_falls_back_to_registered(self) -> None:
        self.assertEqual(self.got[0]["Main session"], "Brand defence on Google")
        self.assertEqual(self.got[7]["Main session"], "Brand defence on Google")  # listed second, earlier on agenda
        self.assertEqual(self.got[2]["Main session"], "AI and the changing results page")  # no-show: registered
        self.assertTrue(all(g["Angle"] for g in self.got))

    def test_stakeholder_and_review_note(self) -> None:
        self.assertEqual([g["Stakeholder role"] for g in self.got],
                         ["Founder or owner", "Owner or marketing manager", "Head of marketing", "", "", "",
                          "Owner or marketing manager", "Owner or marketing manager", "", "Founder or owner"])
        self.assertEqual([bool(g["Review note"]) for g in self.got],
                         [False] * 6 + [True] + [False] * 3)

    def test_rev1_money_proof_offer(self) -> None:
        self.assertEqual([g["Money outcome"] for g in self.got][:3],
                         ["new patient bookings", "sales", "direct bookings"])
        self.assertTrue(all(g["Proof point"] == "none" for g in self.got))  # never blank: Clay skips blank AI inputs
        hot = self.cfg["smallOffer"]["Hot"]
        self.assertEqual(self.got[0]["Small offer"], hot["Brand defence on Google"])
        self.assertEqual(self.got[6]["Small offer"], hot["Measuring paid search properly"])  # offer follows the session
        self.assertEqual(self.got[2]["Small offer"], self.cfg["smallOffer"]["Recording follow-up"])
        self.assertEqual(self.got[3]["Small offer"], "")  # Outside target gets no offer
        self.assertIn("{{Sector}}", ef.formulas(self.cfg)["Proof point"])  # never an input-less formula

    def test_views(self) -> None:
        self.assertEqual(ef.views(self.cfg), {"Hot": [1, 7], "Warm": [2, 8],
                                              "Recording follow-up": [3, 10], "Excluded": [4, 5, 6, 9]})

    def test_formulas_have_no_arrow_functions(self) -> None:
        for name, text in ef.formulas(self.cfg).items():
            self.assertNotIn("=>", text, name)
            self.assertEqual(text.count("{{") , text.count("}}"), name)

    def test_csv_export(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "registrants.csv"
            ef.write_csv(self.cfg, out)
            with open(out, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]["Attended"], "true")
        self.assertEqual(rows[2]["Sessions attended"], "")
        self.assertEqual({r["Source"] for r in rows}, {"Event registration"})

    def test_core_columns_match_signal_radar_v2(self) -> None:
        plan = next((ROOT / "plans").glob("*-event-followup.md")).read_text(encoding="utf-8")
        for col in CORE_COLUMNS:
            self.assertIn(f"| {col} |", plan, col)


if __name__ == "__main__":
    unittest.main()
