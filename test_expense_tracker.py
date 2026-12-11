import csv
import tempfile
import unittest
from pathlib import Path

import expense_tracker as et


class ExpenseTrackerTests(unittest.TestCase):
    def test_add_and_ids(self):
        data = []
        a = et.add_expense(data, 10, "Food", "lunch", "2026-12-01")
        b = et.add_expense(data, 5.5, "Transport", on="2026-12-02")
        self.assertEqual((a["id"], b["id"]), (1, 2))
        self.assertEqual(a["category"], "food")

    def test_rejects_bad_amount_and_date(self):
        with self.assertRaises(ValueError):
            et.add_expense([], 0, "food")
        with self.assertRaises(ValueError):
            et.add_expense([], 5, "food", on="12/01/2026")

    def test_edit_and_delete(self):
        data = []
        et.add_expense(data, 10, "food", on="2026-12-01")
        et.edit_expense(data, 1, amount=12, category="Snacks")
        self.assertEqual(data[0]["amount"], 12.0)
        self.assertEqual(data[0]["category"], "snacks")
        et.delete_expense(data, 1)
        self.assertEqual(data, [])
        with self.assertRaises(KeyError):
            et.delete_expense(data, 1)

    def test_month_filter_and_totals(self):
        data = []
        et.add_expense(data, 10, "food", on="2026-12-01")
        et.add_expense(data, 20, "food", on="2026-12-05")
        et.add_expense(data, 7, "fun", on="2026-11-30")
        dec = et.filter_month(data, "2026-12")
        self.assertEqual(len(dec), 2)
        self.assertEqual(et.totals_by_category(dec), {"food": 30.0})

    def test_budgets(self):
        data, budgets = [], {}
        et.set_budget(budgets, "Food", 50)
        with self.assertRaises(ValueError):
            et.set_budget(budgets, "food", 0)
        e = et.add_expense(data, 30, "food", on="2026-12-01")
        self.assertIsNone(et.budget_warning(data, budgets, e))
        e = et.add_expense(data, 15, "food", on="2026-12-02")  # 45/50 = 90%
        self.assertIn("Heads up", et.budget_warning(data, budgets, e))
        e = et.add_expense(data, 10, "food", on="2026-12-03")  # 55/50
        self.assertIn("WARNING", et.budget_warning(data, budgets, e))
        self.assertEqual(et.budget_status(data, budgets, "2026-12"),
                         [("food", 50.0, 55.0, -5.0)])
        # other months are unaffected
        self.assertEqual(et.budget_status(data, budgets, "2026-11"),
                         [("food", 50.0, 0.0, 50.0)])
        et.remove_budget(budgets, "FOOD")
        with self.assertRaises(KeyError):
            et.remove_budget(budgets, "food")

    def test_budget_file_path(self):
        self.assertEqual(et.budget_path("data/expenses.json"),
                         Path("data/expenses.budgets.json"))

    def test_save_load_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "e.json"
            data = []
            et.add_expense(data, 3, "tea", on="2026-12-01")
            et.save_expenses(data, f)
            self.assertEqual(et.load_expenses(f), data)
            out = Path(tmp) / "out.csv"
            et.export_csv(data, out)
            with out.open() as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(rows[0]["category"], "tea")


if __name__ == "__main__":
    unittest.main()
