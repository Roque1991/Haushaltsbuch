# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Add the `import` command, which reads transactions from a CSV file and reports invalid lines without stopping the import.
- Add the `report` command, which shows the expenses of a month per category with their share of the total.
- Add the `new` command, which records a transaction with amount, category, optional description and date.
- Add the `list` command, which shows all stored transactions.

### Changed

- Change the error for an unknown category to `unknown category '<name>'`, for `new` and `import` alike.
- Change saving to write a temporary file first and then replace the JSON file, so an interrupted save no longer corrupts it.

### Security

- Restrict newly written JSON files to owner read and write (`0600`).
