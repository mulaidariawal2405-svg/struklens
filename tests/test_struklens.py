import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from struklens import parse_model_json, run, validate  # noqa: E402

TODAY = date(2026, 12, 26)


class Parse(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_model_json('{"a": 1}'), {"a": 1})

    def test_fenced_with_prose(self):
        text = 'Here is the result:\n```json\n{"items": []}\n```\nDone.'
        self.assertEqual(parse_model_json(text), {"items": []})

    def test_no_json(self):
        with self.assertRaises(ValueError):
            parse_model_json("I cannot read this image.")


class Validate(unittest.TestCase):
    def test_total_corrected_from_items(self):
        rec = {"store": "Toko", "currency": "IDR", "total": 999,
               "items": [{"name": "Beras", "qty": 1, "price": 65000},
                         {"name": "Telur", "qty": 2, "price": 28000}]}
        clean, corr, warn = validate(rec, today=TODAY)
        self.assertEqual(clean["total"], 121000)
        self.assertTrue(any("corrected" in c for c in corr))

    def test_missing_total_filled(self):
        rec = {"items": [{"name": "Susu", "qty": 1, "price": 18500}],
               "total": None}
        clean, corr, _ = validate(rec, today=TODAY)
        self.assertEqual(clean["total"], 18500)

    def test_unreadable_price_flagged_not_invented(self):
        rec = {"total": 45000, "items": [
            {"name": "Nasi", "qty": 2, "price": 15000},
            {"name": "Kerupuk", "qty": 1, "price": None}]}
        clean, corr, warn = validate(rec, today=TODAY)
        self.assertEqual(clean["total"], 45000)  # printed total kept
        self.assertEqual(clean["needs_human_check"], ["Kerupuk"])
        self.assertTrue(any("does not match" in w for w in warn))

    def test_expiry_ranking_and_expired_warning(self):
        rec = {"items": [
            {"name": "Yogurt", "qty": 1, "price": 32000,
             "expiry": "2027-01-03"},
            {"name": "Old milk", "qty": 1, "price": 10000,
             "expiry": "2026-12-20"},
            {"name": "Rice", "qty": 1, "price": 65000}]}
        clean, _, warn = validate(rec, today=TODAY)
        self.assertEqual(clean["use_first"], ["Old milk", "Yogurt"])
        self.assertTrue(any("expired" in w for w in warn))

    def test_bad_expiry_marked_uncertain(self):
        rec = {"items": [{"name": "X", "qty": 1, "price": 1,
                          "expiry": "next week"}]}
        clean, _, _ = validate(rec, today=TODAY)
        self.assertEqual(clean["needs_human_check"], ["X"])
        self.assertIsNone(clean["items"][0]["expiry"])

    def test_weight_misread_as_qty_not_corrected(self):
        # Real VisionPsy2 output on the yogurt label: 500g read as qty 500.
        rec = {"total": 32000, "items": [
            {"name": "YOGURT PLAIN", "qty": 500, "price": 32000,
             "expiry": "2027-01-03"}]}
        clean, corr, warn = validate(rec, today=TODAY)
        self.assertEqual(clean["total"], 32000)
        self.assertEqual(clean["needs_human_check"], ["YOGURT PLAIN"])
        self.assertTrue(any("misread quantity" in w for w in warn))

    def test_nameless_item_dropped_with_warning(self):
        rec = {"items": [{"qty": 1, "price": 5},
                         {"name": "Tea", "qty": 1, "price": 5000}]}
        clean, _, warn = validate(rec, today=TODAY)
        self.assertEqual([i["name"] for i in clean["items"]], ["Tea"])
        self.assertTrue(warn)


class RunOffline(unittest.TestCase):
    def test_run_with_recorded_answer(self):
        raw = json.dumps({"store": "Toko Makmur", "currency": "IDR",
                          "total": 139500, "items": [
                              {"name": "Beras 5kg", "qty": 1, "price": 65000},
                              {"name": "Telur 1kg", "qty": 2, "price": 28000},
                              {"name": "Susu UHT 1L", "qty": 1,
                               "price": 18500}]})
        out = run("samples/01-clean-receipt.png", raw_answer=raw, today=TODAY)
        self.assertEqual(out["result"]["total"], 139500)
        self.assertEqual(out["corrections"], [])
        self.assertEqual(out["raw_model_answer"], raw)


if __name__ == "__main__":
    unittest.main()
