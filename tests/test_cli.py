from decimal import Decimal

import pytest

from haushaltsbuch import cli
from haushaltsbuch.cli import main


def test_new_transaction_appears_in_list(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "new", "-12.50", "groceries", "--date", "2026-12-01"]) == 0
    capsys.readouterr()

    assert main(["--file", file, "list"]) == 0
    output = capsys.readouterr().out
    assert "2026-12-01" in output and "-12.50" in output and "groceries" in output


def test_new_with_unknown_category_returns_exit_code_1(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "new", "5", "unknown"]) == 1
    assert "Error" in capsys.readouterr().err


EXAMPLE_BOOKINGS = [
    ("-900.00", "rent"),
    ("-200.00", "groceries"),
    ("-100.00", "groceries"),
    ("-50.00", "transport"),
    ("2500.00", "salary"),
]

EXAMPLE_REPORT = """Report 2026-03
rent         -900,00 €   72,0 %
groceries    -300,00 €   24,0 %
transport     -50,00 €    4,0 %
Total      -1.250,00 €  100,0 %
"""


def add_bookings(file, bookings, date="2026-03-10"):
    for amount, category in bookings:
        assert main(["--file", file, "new", amount, category, "--date", date]) == 0


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("-1234567.89", "-1.234.567,89 €"),
        ("1500.00", "1.500,00 €"),
        ("-0.05", "-0,05 €"),
    ],
)
def test_format_amount_edge_cases(amount, expected):
    assert cli.format_amount(Decimal(amount)) == expected


def test_format_amount_uses_german_separators_and_euro_sign():
    assert cli.format_amount(Decimal("-1250.00")) == "-1.250,00 €"
    assert cli.format_amount(Decimal("12.5")) == "12,50 €"


def test_format_percentage_uses_comma_and_space():
    assert cli.format_percentage(Decimal("72.0")) == "72,0 %"


def test_report_prints_example_output(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, EXAMPLE_BOOKINGS)
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == EXAMPLE_REPORT


def test_report_large_amount_is_aligned(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("-10000.00", "rent"), ("-50.00", "transport")])
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    lines = capsys.readouterr().out.splitlines()[1:]
    assert len({len(line) for line in lines}) == 1


def test_report_empty_month_prints_no_expenses(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("-10.00", "rent")], date="2026-04-10")
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == "No expenses in 2026-03.\n"


def test_report_month_with_only_income_prints_no_expenses(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("2500.00", "salary")])
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == "No expenses in 2026-03.\n"


def test_report_missing_file_prints_no_expenses(tmp_path, capsys):
    file = str(tmp_path / "missing.json")
    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == "No expenses in 2026-03.\n"


@pytest.mark.parametrize("text", ["2026-3", "2026-13", "03-2026", "march", "0000-05"])
def test_report_invalid_month_returns_exit_code_1(tmp_path, capsys, text):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "report", text]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"Error: Invalid month '{text}', expected YYYY-MM\n"
    assert "Traceback" not in captured.err


def test_report_without_month_exits_with_code_2(tmp_path):
    file = str(tmp_path / "book.json")
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", file, "report"])
    assert exit_info.value.code == 2
