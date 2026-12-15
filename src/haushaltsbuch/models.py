"""Domain models of the household budget book."""

import datetime
from dataclasses import dataclass
from decimal import Decimal

CATEGORIES = frozenset({"groceries", "rent", "transport", "leisure", "salary", "other"})
MAX_DECIMAL_PLACES = 2


class InvalidTransaction(ValueError):
    """Raised when a transaction contains invalid values."""


def validate_category(category: str) -> None:
    """Raise InvalidTransaction if the category is not one of CATEGORIES."""
    if category not in CATEGORIES:
        raise InvalidTransaction(f"unknown category {category!r}")


@dataclass(frozen=True)
class Transaction:
    """A single transaction. Positive amounts are income, negative amounts are expenses."""

    date: datetime.date
    amount: Decimal
    category: str
    description: str = ""
    id: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite():
            raise InvalidTransaction(f"Amount must be a finite Decimal: {self.amount!r}")
        if self.amount == 0:
            raise InvalidTransaction("Amount must not be 0")
        if self.amount.as_tuple().exponent < -MAX_DECIMAL_PLACES:
            raise InvalidTransaction(
                f"Amount has more than {MAX_DECIMAL_PLACES} decimal places: {self.amount}"
            )
        validate_category(self.category)
        if self.id is not None and (
            not isinstance(self.id, int) or isinstance(self.id, bool) or self.id < 1
        ):
            raise InvalidTransaction(f"Id must be None or an integer >= 1: {self.id!r}")
