#!/usr/bin/env python3
"""Expense Tracker - a simple command-line app to track personal expenses.

Data is stored in a JSON file (default: expenses.json).
Only the standard library is required. matplotlib is optional (for PNG charts).
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

DEFAULT_FILE = "expenses.json"


# ---------- Storage ----------

def load_expenses(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_expenses(expenses, path):
    with Path(path).open("w", encoding="utf-8") as f:
        json.dump(expenses, f, indent=2)


def budget_path(data_file):
    """Budgets live next to the data file: expenses.json -> expenses.budgets.json"""
    p = Path(data_file)
    return p.with_name(p.stem + ".budgets.json")


def load_budgets(path):
    path = Path(path)
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_budgets(budgets, path):
    with Path(path).open("w", encoding="utf-8") as f:
        json.dump(budgets, f, indent=2)


# ---------- Core logic ----------

def parse_date(value):
    """Parse YYYY-MM-DD and return it as a normalized string."""
    return datetime.strptime(value, "%Y-%m-%d").date().isoformat()


def next_id(expenses):
    return max((e["id"] for e in expenses), default=0) + 1


def add_expense(expenses, amount, category, description="", on=None):
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    expense = {
        "id": next_id(expenses),
        "date": parse_date(on) if on else date.today().isoformat(),
        "amount": round(float(amount), 2),
        "category": category.strip().lower(),
        "description": description.strip(),
    }
    expenses.append(expense)
    return expense


def find_expense(expenses, expense_id):
    for e in expenses:
        if e["id"] == expense_id:
            return e
    raise KeyError(f"No expense with id {expense_id}.")


def edit_expense(expenses, expense_id, amount=None, category=None,
                 description=None, on=None):
    e = find_expense(expenses, expense_id)
    if amount is not None:
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        e["amount"] = round(float(amount), 2)
    if category is not None:
        e["category"] = category.strip().lower()
    if description is not None:
        e["description"] = description.strip()
    if on is not None:
        e["date"] = parse_date(on)
    return e


def delete_expense(expenses, expense_id):
    e = find_expense(expenses, expense_id)
    expenses.remove(e)
    return e


def filter_month(expenses, month=None):
    """Return expenses for a month given as YYYY-MM (None = all)."""
    if month is None:
        return list(expenses)
    datetime.strptime(month, "%Y-%m")  # validate format
    return [e for e in expenses if e["date"].startswith(month)]


def totals_by_category(expenses):
    totals = defaultdict(float)
    for e in expenses:
        totals[e["category"]] += e["amount"]
    return dict(sorted(totals.items(), key=lambda kv: kv[1], reverse=True))


# ---------- Budgets ----------

def set_budget(budgets, category, amount):
    if amount <= 0:
        raise ValueError("Budget must be greater than zero.")
    budgets[category.strip().lower()] = round(float(amount), 2)


def remove_budget(budgets, category):
    key = category.strip().lower()
    if key not in budgets:
        raise KeyError(f"No budget set for '{key}'.")
    del budgets[key]


def budget_status(expenses, budgets, month):
    """Return [(category, budget, spent, remaining)] for a YYYY-MM month."""
    spent = totals_by_category(filter_month(expenses, month))
    rows = []
    for cat, limit in sorted(budgets.items()):
        s = round(spent.get(cat, 0.0), 2)
        rows.append((cat, limit, s, round(limit - s, 2)))
    return rows


def budget_warning(expenses, budgets, expense):
    """Return a warning string if this expense pushes its category near/over budget."""
    limit = budgets.get(expense["category"])
    if limit is None:
        return None
    month = expense["date"][:7]
    spent = totals_by_category(filter_month(expenses, month)).get(expense["category"], 0.0)
    if spent > limit:
        return (f"WARNING: over '{expense['category']}' budget for {month} "
                f"({spent:.2f} / {limit:.2f}).")
    if spent >= 0.8 * limit:
        return (f"Heads up: {spent / limit * 100:.0f}% of '{expense['category']}' "
                f"budget used for {month} ({spent:.2f} / {limit:.2f}).")
    return None


# ---------- Output helpers ----------

def print_table(expenses):
    if not expenses:
        print("No expenses found.")
        return
    print(f"{'ID':<4} {'Date':<11} {'Amount':>10}  {'Category':<14} Description")
    print("-" * 60)
    for e in sorted(expenses, key=lambda x: (x["date"], x["id"])):
        print(f"{e['id']:<4} {e['date']:<11} {e['amount']:>10.2f}  "
              f"{e['category']:<14} {e['description']}")


def print_summary(expenses, month=None):
    label = month or "all time"
    if not expenses:
        print(f"No expenses for {label}.")
        return
    totals = totals_by_category(expenses)
    grand = sum(totals.values())
    print(f"Summary ({label})")
    print("-" * 40)
    for cat, amt in totals.items():
        print(f"{cat:<16} {amt:>10.2f}  {amt / grand * 100:>5.1f}%")
    print("-" * 40)
    print(f"{'TOTAL':<16} {grand:>10.2f}")


def print_budget_status(rows, month):
    if not rows:
        print("No budgets set. Use: budget set <category> <amount>")
        return
    print(f"Budget status ({month})")
    print(f"{'Category':<14} {'Budget':>9} {'Spent':>9} {'Left':>9}  Status")
    print("-" * 56)
    for cat, limit, spent, left in rows:
        status = "OVER" if left < 0 else ("close" if spent >= 0.8 * limit else "ok")
        print(f"{cat:<14} {limit:>9.2f} {spent:>9.2f} {left:>9.2f}  {status}")


def text_chart(totals, width=30):
    biggest = max(totals.values())
    for cat, amt in totals.items():
        bar = "#" * max(1, int(amt / biggest * width))
        print(f"{cat:<14} {bar} {amt:.2f}")


def show_chart(expenses, month=None, save_to=None):
    if not expenses:
        print("No expenses to chart.")
        return
    totals = totals_by_category(expenses)
    try:
        import matplotlib
        if save_to:
            matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("(matplotlib not installed - showing a text chart instead)\n")
        text_chart(totals)
        return
    plt.figure(figsize=(7, 4))
    plt.bar(list(totals.keys()), list(totals.values()), color="#4C78A8")
    plt.title(f"Spending by category ({month or 'all time'})")
    plt.ylabel("Amount")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    if save_to:
        plt.savefig(save_to)
        print(f"Chart saved to {save_to}")
    else:
        plt.show()


def export_csv(expenses, out_path):
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["id", "date", "amount", "category", "description"])
        writer.writeheader()
        writer.writerows(expenses)


# ---------- CLI ----------

def build_parser():
    p = argparse.ArgumentParser(description="Personal expense tracker")
    p.add_argument("--file", default=DEFAULT_FILE,
                   help=f"data file (default: {DEFAULT_FILE})")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="add an expense")
    a.add_argument("amount", type=float)
    a.add_argument("category")
    a.add_argument("-d", "--description", default="")
    a.add_argument("--date", help="YYYY-MM-DD (default: today)")

    ls = sub.add_parser("list", help="list expenses")
    ls.add_argument("--month", help="filter by month, YYYY-MM")
    ls.add_argument("--category", help="filter by category")

    e = sub.add_parser("edit", help="edit an expense")
    e.add_argument("id", type=int)
    e.add_argument("--amount", type=float)
    e.add_argument("--category")
    e.add_argument("-d", "--description")
    e.add_argument("--date", help="YYYY-MM-DD")

    d = sub.add_parser("delete", help="delete an expense")
    d.add_argument("id", type=int)

    s = sub.add_parser("summary", help="totals by category")
    s.add_argument("--month", help="YYYY-MM")

    c = sub.add_parser("chart", help="spending chart by category")
    c.add_argument("--month", help="YYYY-MM")
    c.add_argument("--save", help="save chart to this PNG file")

    x = sub.add_parser("export", help="export to CSV")
    x.add_argument("output", help="output CSV path")

    b = sub.add_parser("budget", help="manage monthly budgets per category")
    bsub = b.add_subparsers(dest="budget_command", required=True)
    bs = bsub.add_parser("set", help="set a monthly budget")
    bs.add_argument("category")
    bs.add_argument("amount", type=float)
    br = bsub.add_parser("remove", help="remove a budget")
    br.add_argument("category")
    bsub.add_parser("list", help="list budgets")
    bt = bsub.add_parser("status", help="spent vs budget for a month")
    bt.add_argument("--month", help="YYYY-MM (default: current month)")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    expenses = load_expenses(args.file)

    try:
        if args.command == "add":
            e = add_expense(expenses, args.amount, args.category,
                            args.description, args.date)
            save_expenses(expenses, args.file)
            print(f"Added #{e['id']}: {e['amount']:.2f} on {e['category']} ({e['date']})")
            warning = budget_warning(expenses, load_budgets(budget_path(args.file)), e)
            if warning:
                print(warning)

        elif args.command == "list":
            rows = filter_month(expenses, args.month)
            if args.category:
                rows = [r for r in rows if r["category"] == args.category.lower()]
            print_table(rows)

        elif args.command == "edit":
            e = edit_expense(expenses, args.id, args.amount, args.category,
                             args.description, args.date)
            save_expenses(expenses, args.file)
            print(f"Updated #{e['id']}.")

        elif args.command == "delete":
            e = delete_expense(expenses, args.id)
            save_expenses(expenses, args.file)
            print(f"Deleted #{e['id']} ({e['category']}, {e['amount']:.2f}).")

        elif args.command == "summary":
            print_summary(filter_month(expenses, args.month), args.month)

        elif args.command == "chart":
            show_chart(filter_month(expenses, args.month), args.month, args.save)

        elif args.command == "export":
            export_csv(expenses, args.output)
            print(f"Exported {len(expenses)} expenses to {args.output}")

        elif args.command == "budget":
            bfile = budget_path(args.file)
            budgets = load_budgets(bfile)
            if args.budget_command == "set":
                set_budget(budgets, args.category, args.amount)
                save_budgets(budgets, bfile)
                print(f"Budget for '{args.category.lower()}' set to {args.amount:.2f}/month.")
            elif args.budget_command == "remove":
                remove_budget(budgets, args.category)
                save_budgets(budgets, bfile)
                print(f"Removed budget for '{args.category.lower()}'.")
            elif args.budget_command == "list":
                if not budgets:
                    print("No budgets set.")
                for cat, limit in sorted(budgets.items()):
                    print(f"{cat:<16} {limit:>10.2f}/month")
            elif args.budget_command == "status":
                month = args.month or date.today().strftime("%Y-%m")
                datetime.strptime(month, "%Y-%m")
                print_budget_status(budget_status(expenses, budgets, month), month)

    except (ValueError, KeyError) as err:
        print(f"Error: {err.args[0] if err.args else err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
