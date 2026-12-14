"""Persistence of transactions in a JSON file and parsing of CSV text."""

import csv
import datetime
import io
import json
import os
import tempfile
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from haushaltsbuch.models import InvalidTransaction, Transaction

CSV_HEADER = ("date", "amount", "category", "description")


@dataclass(frozen=True)
class CsvLineError:
    """A CSV record that could not be turned into a transaction."""

    line_number: int
    reason: str


@dataclass(frozen=True)
class CsvParseResult:
    """Valid transactions and per-line errors found in a CSV text."""

    transactions: list[Transaction]
    errors: list[CsvLineError]


def parse_csv_transactions(text: str) -> CsvParseResult:
    """Parse CSV text into transactions, collecting invalid records as errors.

    Raises ValueError if the header is wrong. A csv.Error from the reader concerns
    the whole file and is passed on unchanged.
    """
    reader = csv.reader(io.StringIO(text, newline=""))
    if tuple(next(reader, [])) != CSV_HEADER:
        raise ValueError(f"Invalid header, expected {','.join(CSV_HEADER)}")
    transactions: list[Transaction] = []
    errors: list[CsvLineError] = []
    while True:
        start_line = reader.line_num + 1
        row = next(reader, None)
        if row is None:
            break
        if not row:
            continue
        try:
            transactions.append(_transaction_from_csv_row(row))
        except _InvalidCsvRow as error:
            errors.append(CsvLineError(start_line, str(error)))
    return CsvParseResult(transactions, errors)


class _InvalidCsvRow(Exception):
    pass


def _transaction_from_csv_row(row: list[str]) -> Transaction:
    if len(row) != len(CSV_HEADER):
        raise _InvalidCsvRow(f"expected {len(CSV_HEADER)} fields, got {len(row)}")
    date_text, amount_text, category, description = row
    try:
        date = datetime.date.fromisoformat(date_text)
    except ValueError:
        raise _InvalidCsvRow(f"invalid date '{date_text}'") from None
    try:
        amount = Decimal(amount_text)
    except InvalidOperation:
        raise _InvalidCsvRow(f"invalid amount '{amount_text}'") from None
    try:
        return Transaction(date, amount, category, description)
    except InvalidTransaction as error:
        raise _InvalidCsvRow(str(error)) from error


class JsonStorage:
    """Stores transactions as a list of objects in a JSON file.

    Amounts are written as strings so they are never read back as floats.
    """

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)

    def all(self) -> list[Transaction]:
        if not self.path.exists():
            return []
        records = json.loads(self.path.read_text(encoding="utf-8"))
        return [_from_record(record) for record in records]

    def add(self, transaction: Transaction) -> None:
        self.add_all([transaction])

    def add_all(self, transactions: list[Transaction]) -> None:
        """Append all transactions with a single write; write nothing if empty."""
        if not transactions:
            return
        records = [_to_record(t) for t in self.all() + transactions]
        write_text_atomically(self.path, json.dumps(records, ensure_ascii=False, indent=2))


def write_text_atomically(path: Path, text: str) -> None:
    """Write text as UTF-8 so that path is afterwards either fully old or fully new."""
    file_descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    temporary_path = Path(temporary_name)
    try:
        with open(file_descriptor, "w", encoding="utf-8") as temporary_file:
            temporary_file.write(text)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def _to_record(transaction: Transaction) -> dict[str, str]:
    return {
        "date": transaction.date.isoformat(),
        "amount": str(transaction.amount),
        "category": transaction.category,
        "description": transaction.description,
    }


def _from_record(record: dict[str, str]) -> Transaction:
    return Transaction(
        date=datetime.date.fromisoformat(record["date"]),
        amount=Decimal(record["amount"]),
        category=record["category"],
        description=record.get("description", ""),
    )
