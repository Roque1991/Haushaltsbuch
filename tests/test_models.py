import dataclasses
import datetime
from decimal import Decimal

import pytest

from haushaltsbuch.models import InvalidTransaction, Transaction


def test_valid_transaction_is_immutable():
    transaction = Transaction(
        datetime.date(2026, 12, 1), Decimal("-12.50"), "groceries", "weekly shopping"
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        transaction.amount = Decimal("1")  # type: ignore[misc]


@pytest.mark.parametrize(
    "amount, category",
    [
        (Decimal("0"), "groceries"),
        (Decimal("1.234"), "groceries"),
        (12.5, "groceries"),
        (Decimal("10"), "unknown"),
    ],
)
def test_invalid_values_raise_invalid_transaction(amount, category):
    with pytest.raises(InvalidTransaction):
        Transaction(datetime.date(2026, 12, 1), amount, category)


def test_unknown_category_message_names_only_the_category():
    with pytest.raises(InvalidTransaction) as error:
        Transaction(datetime.date(2026, 12, 1), Decimal("-5.00"), "hobby")
    assert str(error.value) == "unknown category 'hobby'"
