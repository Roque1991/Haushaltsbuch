# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Add the `export` command, which writes transactions to a CSV file that `import` reads (option `--month`, and `--force` to overwrite an existing file).
- Add the web form `/transactions/new` to record a transaction in the browser.
- Add the web form `/transactions/<id>/edit` to change a transaction in the browser.
- Add the web page `/transactions/<id>/delete`, which deletes a transaction only after a second confirmation click.
- Add the web page `/import`, which uploads a CSV file and imports it like `import`.
- Add Edit and Delete links to each row of the transaction list in the browser.
- Add the `serve` command, which starts a read-only web server on `127.0.0.1` (option `--port`, default 8000) and prints its start and stop messages.
- Add the transaction page `/` with a filter form for month and category.
- Add the report pages `/report?period=<YYYY-MM>` and `/report?period=<YYYY>`, with links from each month of the yearly report to its monthly report.
- Add the yearly report `report <YYYY>`, which shows income, expenses and balance for each month and in total.
- Add income, expenses and balance below the expense table of `report <YYYY-MM>`.
- Add the `--month` and `--category` filters to `list`, which can be combined.
- Add a header line to the `list` output.
- Add IDs to transactions; files without IDs get them when they are read.
- Add the `edit` command, which changes the amount, category, description or date of a transaction by its ID.
- Add the `delete` command, which removes a transaction by its ID.
- Add the `import` command, which reads transactions from a CSV file and reports invalid lines without stopping the import.
- Add the `report` command, which shows the expenses of a month per category with their share of the total.
- Add the `new` command, which records a transaction with amount, category, optional description and date.
- Add the `list` command, which shows all stored transactions.

### Changed

- Change the error for an invalid amount to `Error: Invalid amount '<text>'`, for `new`, `edit` and the web view alike.
- Change `report <YYYY-MM>` to print `No transactions in <YYYY-MM>.` for a month without transactions, and `No expenses.` for a month with only income.
- Change `new` to print the ID of the saved transaction.
- Change `list` to show the ID as first column.
- Change `list` to format amounts like `report` (for example `-1.250,00 €`).
- Add sorting of `list` by date, then by ID.
- Change the error for an unknown category to `unknown category '<name>'`, for `new` and `import` alike.
- Change saving to write a temporary file first and then replace the JSON file, so an interrupted save no longer corrupts it.

### Security

- Reject `POST` requests whose `Origin` header names another site with `403`.
- Reject request bodies larger than 1 MB with `413`.
- Restrict newly written JSON files to owner read and write (`0600`).
