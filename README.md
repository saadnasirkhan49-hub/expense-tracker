# Expense Tracker

A simple command-line app for tracking personal expenses. Add, edit and delete
expenses, see monthly summaries, draw a spending chart, and export to CSV.
Data is stored in a local JSON file.

## Features

- Add, list, edit and delete expenses (amount, category, date, description)
- Monthly summary with percentage per category
- Spending chart by category (PNG with matplotlib, or text chart without it)
- Export to CSV
- Monthly budgets per category, with warnings when you near or pass a limit
- No dependencies required (matplotlib is optional)

## Setup

```bash
git clone https://github.com/saadnasirkhan49-hub/expense-tracker.git
cd expense-tracker
# optional, for PNG charts:
pip install -r requirements.txt
```

Requires Python 3.8+.

## Usage

```bash
python expense_tracker.py add 12.50 food -d "Lunch"
python expense_tracker.py add 40 transport --date 2026-12-05
python expense_tracker.py list --month 2026-12
python expense_tracker.py edit 1 --amount 13
python expense_tracker.py delete 2
python expense_tracker.py summary --month 2026-12
python expense_tracker.py chart --month 2026-12 --save chart.png
python expense_tracker.py export expenses.csv
```

### Budgets

```bash
python expense_tracker.py budget set food 200
python expense_tracker.py budget list
python expense_tracker.py budget status --month 2026-12
python expense_tracker.py budget remove food
```

When you `add` an expense, you get a heads-up at 80% of that category's monthly
budget and a warning once you go over. Budgets are saved next to your data file
(`expenses.budgets.json`).

Use `--file other.json` before the command to keep a separate data file.

## Run the tests

```bash
python -m unittest -v
```

## Ideas for improvement

- Recurring expenses
- Switch storage to SQLite
- A small web UI (Flask)

## License

MIT
