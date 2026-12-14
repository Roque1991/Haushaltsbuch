import datetime
from decimal import Decimal

from haushaltsbuch.models import Transaction
from haushaltsbuch.storage import JsonStorage


def test_missing_file_means_no_transactions(tmp_path):
    assert JsonStorage(tmp_path / "missing.json").all() == []


def test_added_transaction_can_be_loaded_again(tmp_path):
    path = tmp_path / "book.json"
    transaction = Transaction(
        datetime.date(2026, 12, 1), Decimal("-0.10"), "leisure", "chewing gum"
    )
    JsonStorage(path).add(transaction)
    assert JsonStorage(path).all() == [transaction]
