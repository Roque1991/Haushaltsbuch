"""Persistence of transactions in a JSON file."""

import datetime
import json
from decimal import Decimal
from pathlib import Path

from haushaltsbuch.models import Transaction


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
        records = [_to_record(t) for t in self.all() + [transaction]]
        self.path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")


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
