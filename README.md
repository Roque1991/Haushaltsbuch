# Haushaltsbuch

A command line tool to record household transactions, list them and report the monthly expenses per category. Data is stored in a JSON file.

## Requirements

- Python 3.11 or newer
- No runtime dependencies (standard library only)
- Development: `pytest` and `ruff` (dependency group `dev` in `pyproject.toml`)

## Start

Run the CLI from the project root:

```
PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli <command>
```

Use `--file <path>` before the command to choose another JSON file (default: `haushaltsbuch.json`).

```
PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli --file budget.json list
```

## Commands

Amounts: positive values are income, negative values are expenses. Categories: `groceries`, `rent`, `transport`, `leisure`, `salary`, `other`.

### new

Adds a transaction. `--date` defaults to today (`YYYY-MM-DD`), `--description` is optional.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli new -12.50 groceries --description "shopping" --date 2026-03-05
Transaction saved.
```

### list

Shows all transactions in the JSON file.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list
2026-03-01     -900.00  rent          March rent
2026-03-05      -12.50  groceries     shopping
```

### report

Shows the expenses of one month per category, with their share of all expenses of that month. Income is ignored. Categories are sorted by amount, largest expense first.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026-03
Report 2026-03
rent         -900,00 €   72,0 %
groceries    -300,00 €   24,0 %
transport     -50,00 €    4,0 %
Total      -1.250,00 €  100,0 %
```

If the month has no expenses (or the JSON file does not exist):

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026-04
No expenses in 2026-04.
```

An invalid month gives exit code 1:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026-13
Error: Invalid month '2026-13', expected YYYY-MM
```

## Tests

```
.venv/bin/python -m pytest
```

Lint:

```
.venv/bin/ruff check
```

## Project layout

- `src/haushaltsbuch/models.py`: transactions and validation
- `src/haushaltsbuch/storage.py`: reading and writing the JSON file
- `src/haushaltsbuch/reports.py`: calculations for reports
- `src/haushaltsbuch/cli.py`: command line interface
- `docs/architektur.md`: architecture rules (German)
