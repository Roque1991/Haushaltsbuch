import dataclasses
import datetime
from decimal import Decimal

import pytest

from haushaltsbuch.models import InvalidTransaction, Transaction, validate_category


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


def _transaction(**changes):
    return Transaction(datetime.date(2026, 12, 1), Decimal("-5.00"), "groceries", **changes)


def test_id_defaults_to_none():
    assert _transaction().id is None


def test_valid_id_is_accepted():
    assert _transaction(id=6).id == 6


@pytest.mark.parametrize("invalid_id", [0, -1, "1", True])
def test_invalid_id_raises_invalid_transaction(invalid_id):
    with pytest.raises(InvalidTransaction):
        _transaction(id=invalid_id)


def test_replace_keeps_id():
    changed = dataclasses.replace(_transaction(id=6), amount=Decimal("-7.00"))
    assert changed.id == 6


def test_validate_category_rejects_unknown_category_with_message():
    with pytest.raises(InvalidTransaction) as error:
        validate_category("hobby")
    assert str(error.value) == "unknown category 'hobby'"
