"""Persistence of transactions in a JSON file and parsing of CSV text."""

import csv
import dataclasses
import datetime
import io
import json
import os
import tempfile
from collections.abc import Iterable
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


def format_csv_transactions(transactions: Iterable[Transaction]) -> str:
    """Format transactions as CSV text that parse_csv_transactions reads back."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADER)
    for transaction in transactions:
        writer.writerow(
            (
                transaction.date.isoformat(),
                f"{transaction.amount:.2f}",
                transaction.category,
                transaction.description,
            )
        )
    return buffer.getvalue()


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


class UnknownTransactionId(LookupError):
    """Raised when no stored transaction has the requested id."""

    def __init__(self, transaction_id: int | None) -> None:
        super().__init__(f"Unknown transaction id {transaction_id}")


class JsonStorage:
    """Stores transactions as a list of objects in a JSON file.

    Amounts are written as strings so they are never read back as floats.
    """

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)

    def all(self) -> list[Transaction]:
        """Return all transactions; those stored without an id get one assigned in memory."""
        if not self.path.exists():
            return []
        records = json.loads(self.path.read_text(encoding="utf-8"))
        return _with_ids([_from_record(record) for record in records])

    def get(self, transaction_id: int) -> Transaction:
        """Return the transaction with the given id."""
        for transaction in self.all():
            if transaction.id == transaction_id:
                return transaction
        raise UnknownTransactionId(transaction_id)

    def add(self, transaction: Transaction) -> Transaction:
        """Store a transaction without id and return it with its new id."""
        return self.add_all([transaction])[0]

    def add_all(self, transactions: list[Transaction]) -> list[Transaction]:
        """Append transactions with consecutive new ids using a single write."""
        if any(transaction.id is not None for transaction in transactions):
            raise ValueError("New transactions must not have an id")
        if not transactions:
            return []
        existing = self.all()
        next_id = _highest_id(existing) + 1
        added = [
            dataclasses.replace(transaction, id=next_id + offset)
            for offset, transaction in enumerate(transactions)
        ]
        self._write(existing + added)
        return added

    def update(self, transaction: Transaction) -> None:
        """Replace the stored transaction with the same id, keeping its position."""
        existing = self.all()
        position = _position_of(existing, transaction.id)
        existing[position] = transaction
        self._write(existing)

    def delete(self, transaction_id: int) -> Transaction:
        """Remove the transaction with the given id and return it."""
        existing = self.all()
        removed = existing.pop(_position_of(existing, transaction_id))
        self._write(existing)
        return removed

    def _write(self, transactions: list[Transaction]) -> None:
        records = [_to_record(transaction) for transaction in transactions]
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


def _highest_id(transactions: list[Transaction]) -> int:
    return max((t.id for t in transactions if t.id is not None), default=0)


def _position_of(transactions: list[Transaction], transaction_id: int | None) -> int:
    for position, transaction in enumerate(transactions):
        if transaction.id == transaction_id:
            return position
    raise UnknownTransactionId(transaction_id)


def _with_ids(transactions: list[Transaction]) -> list[Transaction]:
    present = [t.id for t in transactions if t.id is not None]
    if len(present) != len(set(present)):
        raise ValueError("Duplicate transaction ids in file")
    next_id = _highest_id(transactions) + 1
    result = []
    for transaction in transactions:
        if transaction.id is None:
            transaction = dataclasses.replace(transaction, id=next_id)
            next_id += 1
        result.append(transaction)
    return result


def _to_record(transaction: Transaction) -> dict[str, str | int | None]:
    return {
        "id": transaction.id,
        "date": transaction.date.isoformat(),
        "amount": str(transaction.amount),
        "category": transaction.category,
        "description": transaction.description,
    }


def _from_record(record: dict[str, str | int]) -> Transaction:
    return Transaction(
        date=datetime.date.fromisoformat(record["date"]),
        amount=Decimal(record["amount"]),
        category=record["category"],
        description=record.get("description", ""),
        id=record.get("id"),
    )
