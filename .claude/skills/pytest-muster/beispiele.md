# pytest-Muster: Beispiele

Beispiele zu den Regeln in [SKILL.md](SKILL.md). Alle Beispiele passen zum Code in `src/haushaltsbuch/`.

## 1. Fixtures mit `tmp_path`

`tmp_path` ist eine eingebaute Fixture von pytest: ein leerer, temporärer Ordner, eigener pro Test. Eigene Fixtures bauen darauf auf.

```python
import datetime
from decimal import Decimal

import pytest

from haushaltsbuch.models import Transaction
from haushaltsbuch.storage import JsonStorage


@pytest.fixture
def book_file(tmp_path):
    return tmp_path / "book.json"


@pytest.fixture
def storage(book_file):
    return JsonStorage(book_file)


def test_missing_file_means_no_transactions(storage):
    assert storage.all() == []


def test_added_transaction_can_be_loaded_again(storage, book_file):
    transaction = Transaction(
        datetime.date(2026, 3, 1), Decimal("-0.10"), "leisure", "chewing gum"
    )
    storage.add(transaction)
    assert JsonStorage(book_file).all() == [transaction]
```

Eine Fixture, die mehrere Testdateien brauchen, gehört nach `tests/conftest.py`. pytest findet sie dort ohne Import.

## 2. Testdaten im Speicher (reine Funktionen)

Für `reports` keine Datei, sondern eine kleine Hilfsfunktion, die `Transaction`-Objekte baut:

```python
import datetime
from decimal import Decimal

from haushaltsbuch.models import Transaction
from haushaltsbuch.reports import monthly_expense_report


def expense(amount: str, category: str, day: int = 10) -> Transaction:
    return Transaction(datetime.date(2026, 3, day), Decimal(amount), category)


def test_sums_expenses_per_category():
    report = monthly_expense_report(
        [expense("-200.00", "groceries"), expense("-100.00", "groceries")], 2026, 3
    )
    assert report.rows[0].total == Decimal("-300.00")


def test_empty_transaction_list_gives_empty_report():
    report = monthly_expense_report([], 2026, 3)
    assert report.rows == ()
```

Der Betrag geht als String in die Hilfsfunktion, damit `Decimal` nie aus einem `float` entsteht.

## 3. `parametrize`

Eine Prüfidee, mehrere Eingaben. Jeder Fall erscheint in der Ausgabe von pytest als eigener Test.

```python
import datetime
from decimal import Decimal

import pytest

from haushaltsbuch.cli import format_amount
from haushaltsbuch.models import InvalidTransaction, Transaction


@pytest.mark.parametrize(
    "amount, expected",
    [
        (Decimal("-1250.00"), "-1.250,00 €"),
        (Decimal("12.5"), "12,50 €"),
        (Decimal("-0.05"), "-0,05 €"),
        (Decimal("-1234567.89"), "-1.234.567,89 €"),
    ],
)
def test_format_amount_uses_german_separators(amount, expected):
    assert format_amount(amount) == expected


@pytest.mark.parametrize(
    "amount, category",
    [
        (Decimal("0"), "groceries"),
        (Decimal("1.234"), "groceries"),
        (Decimal("10"), "unknown"),
    ],
)
def test_invalid_values_raise_invalid_transaction(amount, category):
    with pytest.raises(InvalidTransaction):
        Transaction(datetime.date(2026, 3, 1), amount, category)
```

Mit `ids=[...]` lassen sich die Fälle lesbar benennen, z. B. `ids=["zero", "three_decimals", "unknown_category"]`.

## 4. CLI-Ausgabe mit `capsys`

`capsys` fängt `stdout` und `stderr` ab. `readouterr()` liefert beides und leert den Puffer.

### Erfolgsfall mit genauer Ausgabe

```python
from haushaltsbuch.cli import main

EXAMPLE_REPORT = """Report 2026-03
rent         -900,00 €   72,0 %
groceries    -300,00 €   24,0 %
transport     -50,00 €    4,0 %
Total      -1.250,00 €  100,0 %
"""


def test_report_prints_example_output(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    for amount, category in [
        ("-900.00", "rent"),
        ("-200.00", "groceries"),
        ("-100.00", "groceries"),
        ("-50.00", "transport"),
        ("2500.00", "salary"),
    ]:
        main(["--file", file, "new", amount, category, "--date", "2026-03-10"])
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == EXAMPLE_REPORT
```

Das `capsys.readouterr()` nach den `new`-Aufrufen verwirft deren Ausgabe `Transaction saved.`.

### Fehlerpfad: Exit-Code 1 und `stderr`

```python
import pytest

from haushaltsbuch.cli import main


@pytest.mark.parametrize("month", ["2026-3", "2026-13", "03-2026", "march"])
def test_report_invalid_month_returns_exit_code_1(tmp_path, capsys, month):
    assert main(["--file", str(tmp_path / "book.json"), "report", month]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"Error: Invalid month '{month}', expected YYYY-MM\n"
    assert "Traceback" not in captured.err
```

### Fehler von `argparse`: Exit-Code 2

`argparse` ruft selbst `sys.exit(2)` auf. `main` gibt dann nichts zurück, sondern wirft `SystemExit`:

```python
import pytest

from haushaltsbuch.cli import main


def test_report_without_month_exits_with_code_2(tmp_path):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "report"])
    assert exit_info.value.code == 2
```

## 5. Exceptions mit `match`

```python
import pytest

from haushaltsbuch.reports import monthly_expense_report


@pytest.mark.parametrize("month", [0, 13])
def test_invalid_month_raises_value_error(month):
    with pytest.raises(ValueError, match="month"):
        monthly_expense_report([], 2026, month)
```

`match` ist ein regulärer Ausdruck, der in der Fehlermeldung gesucht wird. Nur verwenden, wenn die Meldung selbst Teil der Anforderung ist.
