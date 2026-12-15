# Haushaltsbuch

A command line tool to record household transactions, correct or delete them, list them and report income, expenses and balance per month or per year, and show, add, edit, delete and import transactions in a browser, next to the reports. Data is stored in a JSON file.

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

Every saved transaction has an ID. The ID is shown by `list` and is used by `edit` and `delete`. IDs are never reused for other transactions while they exist and are not renumbered after a deletion. Files written before IDs existed get IDs when they are read.

### new

Adds a transaction and prints its ID. `--date` defaults to today (`YYYY-MM-DD`), `--description` is optional.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli new -12.50 groceries --description "shopping" --date 2026-03-05
Transaction 2 saved.
```

An invalid amount gives exit code 1 and the file stays unchanged. An amount that starts with `-` but is not a valid number needs `--` before it, otherwise the parser reads it as an option:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli new -- -12,50 groceries
Error: Invalid amount '-12,50'
```

### list

Shows the transactions in the JSON file, sorted by date and then by ID, with the ID as first column. Options: `--month YYYY-MM` shows only one month, `--category <name>` shows only one category. Both options can be combined. Without a match, the output is `No transactions found.`

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list
  ID  Date        Category        Amount  Description
   1  2026-03-01  rent         -900,00 €  March rent
   2  2026-03-05  groceries     -12,50 €  shopping
```

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list --month 2026-03 --category groceries
  ID  Date        Category        Amount  Description
   2  2026-03-05  groceries     -12,50 €  shopping
```

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list --category leisure
No transactions found.
```

An invalid month or an unknown category gives exit code 1:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list --month 2026-13
Error: Invalid month '2026-13', expected YYYY-MM
```

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list --category hobby
Error: unknown category 'hobby'
```

### edit

Changes one or more fields of the transaction with the given ID. Options: `--amount`, `--category`, `--description` and `--date` (same formats as `new`). Fields without an option stay unchanged. `--description ""` clears the description.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli edit 2 --amount -14.20 --description "weekly shopping"
Transaction 2 updated.
```

Without any option, or with an invalid value, the command fails with exit code 1 and the file stays unchanged:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli edit 2
Error: Nothing to change, use --amount, --category, --description or --date
```

### delete

Deletes the transaction with the given ID.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli delete 2
Transaction 2 deleted.
```

An unknown ID gives exit code 1 and the file stays unchanged:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli delete 2
Error: Unknown transaction id 2
```

### report

`report <YYYY-MM>` shows the expenses of one month per category, with their share of all expenses of that month. Categories are sorted by amount, largest expense first. Below the table, `Income` is the sum of the positive amounts, `Expenses` the sum of the negative amounts, and `Balance` is income plus expenses.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026-03
Report 2026-03
rent         -900,00 €   72,0 %
groceries    -300,00 €   24,0 %
transport     -50,00 €    4,0 %
Total      -1.250,00 €  100,0 %

Income      2.500,00 €
Expenses   -1.250,00 €
Balance     1.250,00 €
```

If the month has income but no expenses, the table is replaced by `No expenses.`:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026-04
Report 2026-04
No expenses.

Income      2.500,00 €
Expenses        0,00 €
Balance     2.500,00 €
```

If the month has no transactions (or the JSON file does not exist):

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026-05
No transactions in 2026-05.
```

An invalid month gives exit code 1:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026-13
Error: Invalid month '2026-13', expected YYYY-MM
```

`report <YYYY>` (exactly four digits) shows the income, expenses and balance of each of the twelve months, followed by a `Total` line for the year:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 2026
Report 2026
Month             Income      Expenses       Balance
2026-01       2.500,00 €     -900,00 €    1.600,00 €
2026-02           0,00 €        0,00 €        0,00 €
2026-03       2.500,00 €   -1.250,00 €    1.250,00 €
2026-04           0,00 €        0,00 €        0,00 €
2026-05           0,00 €        0,00 €        0,00 €
2026-06           0,00 €        0,00 €        0,00 €
2026-07           0,00 €        0,00 €        0,00 €
2026-08           0,00 €        0,00 €        0,00 €
2026-09           0,00 €        0,00 €        0,00 €
2026-10           0,00 €        0,00 €        0,00 €
2026-11           0,00 €        0,00 €        0,00 €
2026-12           0,00 €        0,00 €        0,00 €
Total         5.000,00 €   -2.150,00 €    2.850,00 €
```

If the year has no transactions (or the JSON file does not exist), the output is `No transactions in 2026.`. An invalid year gives exit code 1:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli report 0000
Error: Invalid year '0000', expected YYYY
```

### import

Imports transactions from a CSV file (UTF-8, comma-separated) and appends them to the JSON file. The first line must be the header `date,amount,category,description`. Dates use `YYYY-MM-DD`, amounts use a dot as decimal separator, and `description` may be empty. Empty lines are skipped silently.

Example file `march.csv`:

```
date,amount,category,description
2026-03-01,-900.00,rent,March rent
2026-03-03,-45.90,groceries,"Market, weekly shopping"
2026-03-05,abc,groceries,Bakery
2026-03-07,-12.00,hobby,Cinema
2026-03-31,2500.00,salary,
```

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli import march.csv
Error: line 4: invalid amount 'abc'
Error: line 5: unknown category 'hobby'
Imported 3 transactions, skipped 2 lines.
```

Each invalid line is reported on stderr with its line number (the header is line 1) and does not stop the import. The summary goes to stdout. The exit code is 1 if any line was skipped; the valid transactions are saved anyway.

Errors that affect the whole import:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli import missing.csv
Error: Cannot read file 'missing.csv'
```

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli import wrong.csv
Error: Invalid header, expected date,amount,category,description
```

Both exit with code 1 and nothing is imported. A file with only the header imports 0 transactions and exits with code 0.

### export

Writes the transactions to a CSV file in the format that `import` reads (header `date,amount,category,description`, UTF-8, `\n` line endings). Transactions are sorted by date and then by ID. The ID is not exported, so a re-import creates new IDs. `--month YYYY-MM` exports only one month. Without transactions, the file contains only the header. `--force` overwrites an existing file.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli export march.csv --month 2026-03
Exported 3 transactions to 'march.csv'.
```

Content of `march.csv`:

```
date,amount,category,description
2026-03-01,-900.00,rent,March rent
2026-03-03,-45.90,groceries,"Market, weekly shopping"
2026-03-31,2500.00,salary,
```

An existing file is not overwritten without `--force`, and the file stays unchanged:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli export march.csv
Error: File 'march.csv' already exists, use --force to overwrite
```

A file that cannot be written (missing directory, a directory path, no permission) gives exit code 1 and no partial file:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli export missing-dir/march.csv
Error: Cannot write file 'missing-dir/march.csv'
```

The file given to `--file` (the JSON file) cannot be the export target, not even with `--force`:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli export haushaltsbuch.json --force
Error: Cannot export to the transaction file itself
```

An invalid month gives exit code 1, as with `list`:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli export march.csv --month 2026-13
Error: Invalid month '2026-13', expected YYYY-MM
```

### serve

Starts a web server that shows the transactions and reports in a browser and lets you add, edit, delete and import transactions there. The server listens only on `127.0.0.1` and has no login; it is meant for the local user only. `--port` defaults to `8000` and must be between 1 and 65535. Each page request reads the JSON file again, so changes made with other commands appear after a reload. Stop the server with Ctrl+C.

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli serve --port 8000
Serving on http://127.0.0.1:8000/ (press Ctrl+C to stop)
^C
Server stopped.
```

An invalid port or a port that is already in use gives exit code 1:

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli serve --port 0
Error: Invalid port '0', expected 1-65535
```

```
$ PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli serve --port 8000
Error: Cannot start server on port 8000
```

The pages:

- `http://127.0.0.1:8000/` shows all transactions as a table with a filter form and an Edit and Delete link per row. `month` takes `YYYY-MM`, `category` takes a category or `all`. Example: `http://127.0.0.1:8000/?month=2026-03&category=groceries`. After a change, the list shows a message such as `Transaction 7 saved.`
- `http://127.0.0.1:8000/transactions/new` shows a form (`date`, `amount`, `category`, `description`). Sending it saves the transaction and redirects to `/?saved=<id>`.
- `http://127.0.0.1:8000/transactions/7/edit` shows the same form filled with the values of transaction 7. Sending it redirects to `/?updated=7`.
- `http://127.0.0.1:8000/transactions/7/delete` shows transaction 7 and a Delete button. Only sending the button deletes it, and it redirects to `/?deleted=7`. Opening the page changes nothing.
- `http://127.0.0.1:8000/import` takes a CSV file (same format as `import`, at most 1 MB). If all lines are valid, it redirects to `/?imported=<n>`. If lines were skipped, the result page shows the line errors and the summary, with a link back to the list. Reloading that result page sends the upload again and can import the valid lines a second time.
- `http://127.0.0.1:8000/report?period=2026-03` shows the monthly report, `http://127.0.0.1:8000/report?period=2026` the yearly report. Each month in the yearly report links to its monthly report.
- Invalid input gives HTTP status `400`, the form again with the entered values and the same message as the command line, for example `Error: Invalid amount '-12,50'`. An invalid filter or period gives `400` with the message as well, for example `Invalid month '2026-13', expected YYYY-MM`. A missing `period` gives `Missing period, expected YYYY-MM or YYYY`.
- An unknown transaction ID gives status `404` with `Unknown transaction id <id>`. A `POST` whose `Origin` header names another site gives `403`. A request larger than 1 MB gives `413`.

Other paths give status `404`, other methods than `GET` and `POST` give status `405` with an `Allow` header.

## Data file

The JSON file is written atomically: the new content goes to a temporary file in the same directory, which then replaces the JSON file. If saving is interrupted, the file keeps its previous content. Files written by the program get the permissions `0600`, so only the owner can read or write them.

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
- `src/haushaltsbuch/formatting.py`: formatting of amounts and percentages, reading months and years
- `src/haushaltsbuch/cli.py`: command line interface
- `src/haushaltsbuch/web.py`: browser view (WSGI application)
- `docs/architektur.md`: architecture rules (German)
