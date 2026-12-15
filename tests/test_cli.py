import csv
import dataclasses
import datetime
import json
import os
from decimal import Decimal

import pytest

from haushaltsbuch import cli
from haushaltsbuch.cli import main
from haushaltsbuch.models import Transaction
from haushaltsbuch.storage import JsonStorage


def test_new_transaction_appears_in_list(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "new", "-12.50", "groceries", "--date", "2026-12-01"]) == 0
    capsys.readouterr()

    assert main(["--file", file, "list"]) == 0
    output = capsys.readouterr().out
    assert "2026-12-01" in output and "-12,50 €" in output and "groceries" in output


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

Income      2.500,00 €
Expenses   -1.250,00 €
Balance     1.250,00 €
"""

YEARLY_BOOKINGS = [
    ("2026-01-05", "2500.00", "salary"),
    ("2026-01-06", "-900.00", "rent"),
]

EXAMPLE_YEARLY_REPORT = """Report 2026
Month             Income      Expenses       Balance
2026-01       2.500,00 €     -900,00 €    1.600,00 €
2026-02           0,00 €        0,00 €        0,00 €
2026-03       2.500,00 €   -1.250,00 €    1.250,00 €
2026-04           0,00 €        0,00 €        0,00 €
2026-05           0,00 €        0,00 €        0,00 €
2026-06           0,00 €        0,00 €        0,00 €
2026-07           0,00 €        0,00 €        0,00 €
2026-08           0,00 €        0,00 €        0,00 €
2026-09           0,00 €        0,00 €        0,00 €
2026-10           0,00 €        0,00 €        0,00 €
2026-11           0,00 €        0,00 €        0,00 €
2026-12           0,00 €        0,00 €        0,00 €
Total         5.000,00 €   -2.150,00 €    2.850,00 €
"""


def add_bookings(file, bookings, date="2026-03-10"):
    for amount, category in bookings:
        assert main(["--file", file, "new", amount, category, "--date", date]) == 0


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
    lines = capsys.readouterr().out.splitlines()
    table_lines = lines[1 : lines.index("")]
    assert len({len(line) for line in table_lines}) == 1


def test_report_empty_month_prints_no_transactions(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("-10.00", "rent")], date="2026-04-10")
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == "No transactions in 2026-03.\n"


def test_report_month_with_only_income_prints_no_expenses_and_balance(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("2500.00", "salary")])
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == (
        "Report 2026-03\n"
        "No expenses.\n"
        "\n"
        "Income      2.500,00 €\n"
        "Expenses        0,00 €\n"
        "Balance     2.500,00 €\n"
    )


def test_report_missing_file_prints_no_transactions(tmp_path, capsys):
    file = str(tmp_path / "missing.json")
    assert main(["--file", file, "report", "2026-03"]) == 0
    assert capsys.readouterr().out == "No transactions in 2026-03.\n"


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


def test_new_with_unknown_category_prints_message(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    main(["--file", file, "new", "-5", "hobby"])
    assert capsys.readouterr().err == "Error: unknown category 'hobby'\n"


CSV_HEADER_LINE = "date,amount,category,description\n"
HEADER_MESSAGE = "Error: Invalid header, expected date,amount,category,description\n"

EXAMPLE_CSV = (
    CSV_HEADER_LINE
    + "2026-03-01,-900.00,rent,March rent\n"
    + '2026-03-03,-45.90,groceries,"Market, weekly shopping"\n'
    + "2026-03-05,abc,groceries,Bakery\n"
    + "2026-03-07,-12.00,hobby,Cinema\n"
    + "2026-03-31,2500.00,salary,\n"
)

EXAMPLE_TRANSACTIONS = [
    Transaction(datetime.date(2026, 3, 1), Decimal("-900.00"), "rent", "March rent"),
    Transaction(
        datetime.date(2026, 3, 3), Decimal("-45.90"), "groceries", "Market, weekly shopping"
    ),
    Transaction(datetime.date(2026, 3, 31), Decimal("2500.00"), "salary", ""),
]


def _run_import(tmp_path, content, name="march.csv"):
    csv_file = tmp_path / name
    if isinstance(content, bytes):
        csv_file.write_bytes(content)
    else:
        csv_file.write_text(content, encoding="utf-8")
    book = str(tmp_path / "book.json")
    return main(["--file", book, "import", str(csv_file)]), csv_file


def test_import_example_prints_errors_to_stderr(tmp_path, capsys):
    _run_import(tmp_path, EXAMPLE_CSV)
    assert capsys.readouterr().err == (
        "Error: line 4: invalid amount 'abc'\nError: line 5: unknown category 'hobby'\n"
    )


def test_import_example_prints_summary_to_stdout(tmp_path, capsys):
    _run_import(tmp_path, EXAMPLE_CSV)
    assert capsys.readouterr().out == "Imported 3 transactions, skipped 2 lines.\n"


def test_import_example_returns_exit_code_1(tmp_path):
    exit_code, _ = _run_import(tmp_path, EXAMPLE_CSV)
    assert exit_code == 1


def test_import_example_saves_valid_transactions_in_order(tmp_path):
    _run_import(tmp_path, EXAMPLE_CSV)
    expected = [
        dataclasses.replace(t, id=number) for number, t in enumerate(EXAMPLE_TRANSACTIONS, 1)
    ]
    assert JsonStorage(tmp_path / "book.json").all() == expected


def test_import_all_valid_returns_exit_code_0(tmp_path, capsys):
    content = CSV_HEADER_LINE + "2026-03-01,-900.00,rent,March rent\n"
    exit_code, _ = _run_import(tmp_path, content)
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == "Imported 1 transaction, skipped 0 lines.\n"
    assert captured.err == ""


def test_import_appends_to_existing_transactions(tmp_path, capsys):
    book = str(tmp_path / "book.json")
    assert main(["--file", book, "new", "-5.00", "groceries", "--date", "2026-02-01"]) == 0
    capsys.readouterr()
    _run_import(tmp_path, CSV_HEADER_LINE + "2026-03-01,-900.00,rent,March rent\n")
    assert JsonStorage(book).all() == [
        Transaction(datetime.date(2026, 2, 1), Decimal("-5.00"), "groceries", "", id=1),
        Transaction(datetime.date(2026, 3, 1), Decimal("-900.00"), "rent", "March rent", id=2),
    ]


def test_import_file_with_utf8_bom_succeeds(tmp_path):
    content = b"\xef\xbb\xbf" + (CSV_HEADER_LINE + "2026-03-01,-900.00,rent,March rent\n").encode()
    exit_code, _ = _run_import(tmp_path, content)
    assert exit_code == 0
    assert len(JsonStorage(tmp_path / "book.json").all()) == 1


def test_import_missing_file_returns_exit_code_1(tmp_path, capsys):
    missing = str(tmp_path / "missing.csv")
    book = tmp_path / "book.json"
    assert main(["--file", str(book), "import", missing]) == 1
    assert capsys.readouterr().err == f"Error: Cannot read file '{missing}'\n"
    assert not book.exists()


def test_import_non_utf8_file_reports_cannot_read(tmp_path, capsys):
    content = CSV_HEADER_LINE.encode() + "2026-03-01,-3.00,groceries,Bäcker\n".encode("latin-1")
    exit_code, csv_file = _run_import(tmp_path, content)
    assert exit_code == 1
    assert capsys.readouterr().err == f"Error: Cannot read file '{csv_file}'\n"
    assert not (tmp_path / "book.json").exists()


def test_import_csv_reader_error_reports_cannot_read_and_imports_nothing(tmp_path, capsys):
    oversized = "x" * (csv.field_size_limit() + 1)
    content = (
        CSV_HEADER_LINE
        + "2026-03-01,-900.00,rent,March rent\n"
        + f"2026-03-02,-9.00,rent,{oversized}\n"
    )
    exit_code, csv_file = _run_import(tmp_path, content)
    assert exit_code == 1
    assert capsys.readouterr().err == f"Error: Cannot read file '{csv_file}'\n"
    assert not (tmp_path / "book.json").exists()


def test_import_wrong_header_returns_exit_code_1(tmp_path, capsys):
    exit_code, _ = _run_import(tmp_path, "amount,date,category,description\n")
    assert exit_code == 1
    assert capsys.readouterr().err == HEADER_MESSAGE
    assert not (tmp_path / "book.json").exists()


def test_import_empty_file_reports_invalid_header(tmp_path, capsys):
    exit_code, _ = _run_import(tmp_path, "")
    assert exit_code == 1
    assert capsys.readouterr().err == HEADER_MESSAGE


def test_import_only_header_imports_nothing(tmp_path, capsys):
    exit_code, _ = _run_import(tmp_path, CSV_HEADER_LINE)
    assert exit_code == 0
    assert capsys.readouterr().out == "Imported 0 transactions, skipped 0 lines.\n"


def test_import_without_file_argument_exits_with_code_2(tmp_path):
    file = str(tmp_path / "book.json")
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", file, "import"])
    assert exit_info.value.code == 2


def test_new_does_not_catch_storage_error(tmp_path, monkeypatch):
    def failing_replace(source, destination):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", failing_replace)
    with pytest.raises(OSError, match="disk full"):
        main(["--file", str(tmp_path / "book.json"), "new", "-12.50", "groceries"])


def _prepare_book(tmp_path, capsys, records):
    path = tmp_path / "book.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    capsys.readouterr()
    return path


def _stored(id, date="2026-03-05", amount="-12.50", category="groceries", description="shopping"):
    return {
        "id": id,
        "date": date,
        "amount": amount,
        "category": category,
        "description": description,
    }


def _example_book(tmp_path, capsys):
    return _prepare_book(tmp_path, capsys, [_stored(5, date="2026-03-01"), _stored(6)])


def test_new_prints_saved_id(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "new", "-12.50", "groceries"]) == 0
    assert capsys.readouterr().out == "Transaction 1 saved.\n"


def test_example_edit_prints_updated(tmp_path, capsys):
    path = _example_book(tmp_path, capsys)
    argv = ["--file", str(path), "edit", "6", "--amount", "-14.20"]
    argv += ["--description", "weekly shopping"]
    assert main(argv) == 0
    assert capsys.readouterr().out == "Transaction 6 updated.\n"


def test_example_edited_record_in_file(tmp_path, capsys):
    path = _example_book(tmp_path, capsys)
    argv = ["--file", str(path), "edit", "6", "--amount", "-14.20"]
    argv += ["--description", "weekly shopping"]
    main(argv)
    assert json.loads(path.read_text(encoding="utf-8"))[1] == {
        "id": 6,
        "date": "2026-03-05",
        "amount": "-14.20",
        "category": "groceries",
        "description": "weekly shopping",
    }


def test_example_delete_prints_deleted(tmp_path, capsys):
    path = _example_book(tmp_path, capsys)
    assert main(["--file", str(path), "delete", "6"]) == 0
    assert capsys.readouterr().out == "Transaction 6 deleted.\n"


def test_example_second_delete_reports_unknown_id(tmp_path, capsys):
    path = _example_book(tmp_path, capsys)
    main(["--file", str(path), "delete", "6"])
    capsys.readouterr()
    assert main(["--file", str(path), "delete", "6"]) == 1
    assert capsys.readouterr().err == "Error: Unknown transaction id 6\n"


@pytest.mark.parametrize(
    ("option", "value", "field", "expected"),
    [
        ("--amount", "-20.00", "amount", "-20.00"),
        ("--category", "rent", "category", "rent"),
        ("--description", "other text", "description", "other text"),
        ("--date", "2026-04-01", "date", "2026-04-01"),
    ],
)
def test_edit_changes_only_given_field(tmp_path, capsys, option, value, field, expected):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    assert main(["--file", str(path), "edit", "1", option, value]) == 0
    record = json.loads(path.read_text(encoding="utf-8"))[0]
    assert record == {**_stored(1), field: expected}


def test_edit_empty_description_clears_description(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    assert main(["--file", str(path), "edit", "1", "--description", ""]) == 0
    assert json.loads(path.read_text(encoding="utf-8"))[0]["description"] == ""


@pytest.mark.parametrize(
    "option",
    [
        ["--amount", "abc"],
        ["--amount", "0"],
        ["--date", "2026-13-01"],
        ["--category", "hobby"],
    ],
)
def test_edit_invalid_input_returns_exit_code_1_and_keeps_file(tmp_path, capsys, option):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    before = path.read_bytes()
    assert main(["--file", str(path), "edit", "1", *option]) == 1
    error = capsys.readouterr().err
    assert error.startswith("Error:")
    assert "Traceback" not in error
    assert path.read_bytes() == before


def test_edit_unknown_category_prints_same_message_as_new(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    main(["--file", str(path), "edit", "1", "--category", "hobby"])
    assert capsys.readouterr().err == "Error: unknown category 'hobby'\n"


def test_edit_without_option_reports_nothing_to_change(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    assert main(["--file", str(path), "edit", "1"]) == 1
    assert capsys.readouterr().err == (
        "Error: Nothing to change, use --amount, --category, --description or --date\n"
    )


def test_edit_unknown_id_returns_exit_code_1(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    assert main(["--file", str(path), "edit", "99", "--amount", "-1.00"]) == 1
    assert capsys.readouterr().err == "Error: Unknown transaction id 99\n"


@pytest.mark.parametrize("transaction_id", ["99", "0", "-1"])
def test_delete_unknown_id_keeps_file(tmp_path, capsys, transaction_id):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    before = path.read_bytes()
    assert main(["--file", str(path), "delete", transaction_id]) == 1
    assert capsys.readouterr().err == f"Error: Unknown transaction id {transaction_id}\n"
    assert path.read_bytes() == before


def test_delete_on_missing_file_reports_unknown_id(tmp_path, capsys):
    path = tmp_path / "book.json"
    assert main(["--file", str(path), "delete", "1"]) == 1
    assert capsys.readouterr().err == "Error: Unknown transaction id 1\n"
    assert not path.exists()


def test_delete_with_non_numeric_id_exits_with_code_2(tmp_path):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "delete", "abc"])
    assert exit_info.value.code == 2


def test_delete_without_id_exits_with_code_2(tmp_path):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "delete"])
    assert exit_info.value.code == 2


def test_edit_with_non_numeric_id_exits_with_code_2(tmp_path):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "edit", "abc", "--amount", "-1.00"])
    assert exit_info.value.code == 2


def test_list_shows_id_as_first_column(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1, date="2026-12-01")])
    assert main(["--file", str(path), "list"]) == 0
    assert capsys.readouterr().out.splitlines()[1].startswith("   1  2026-12-01")


def test_edit_does_not_catch_corrupt_file_error(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1), _stored(1)])
    with pytest.raises(ValueError):
        main(["--file", str(path), "edit", "1", "--amount", "-1.00"])


LIST_HEADER = "  ID  Date        Category        Amount  Description"


def _list_example_book(tmp_path, capsys):
    def stored(id, date, amount, category, description):
        return _stored(id, date, amount, category, description)

    return _prepare_book(
        tmp_path,
        capsys,
        [
            stored(1, "2026-03-01", "-900.00", "rent", "March rent"),
            stored(2, "2026-03-03", "-45.90", "groceries", "Market, weekly shopping"),
            stored(3, "2026-03-31", "2500.00", "salary", ""),
            stored(4, "2026-04-01", "-900.00", "rent", "April rent"),
            stored(5, "2026-02-28", "-12.50", "groceries", "Bakery"),
        ],
    )


def test_list_prints_example_output(tmp_path, capsys):
    path = _list_example_book(tmp_path, capsys)
    assert main(["--file", str(path), "list"]) == 0
    assert capsys.readouterr().out == (
        f"{LIST_HEADER}\n"
        "   5  2026-02-28  groceries     -12,50 €  Bakery\n"
        "   1  2026-03-01  rent         -900,00 €  March rent\n"
        "   2  2026-03-03  groceries     -45,90 €  Market, weekly shopping\n"
        "   3  2026-03-31  salary      2.500,00 €\n"
        "   4  2026-04-01  rent         -900,00 €  April rent\n"
    )


def test_list_filtered_by_month_and_category_prints_example_output(tmp_path, capsys):
    path = _list_example_book(tmp_path, capsys)
    argv = ["--file", str(path), "list", "--month", "2026-03", "--category", "groceries"]
    assert main(argv) == 0
    assert capsys.readouterr().out == (
        f"{LIST_HEADER}\n   2  2026-03-03  groceries     -45,90 €  Market, weekly shopping\n"
    )


def test_list_unknown_match_prints_no_transactions_found(tmp_path, capsys):
    path = _list_example_book(tmp_path, capsys)
    assert main(["--file", str(path), "list", "--category", "leisure"]) == 0
    assert capsys.readouterr().out == "No transactions found.\n"


def test_list_month_excludes_same_month_of_other_year(tmp_path, capsys):
    path = _prepare_book(
        tmp_path,
        capsys,
        [_stored(1, date="2025-03-05", description="old"), _stored(2, description="current")],
    )
    assert main(["--file", str(path), "list", "--month", "2026-03"]) == 0
    output = capsys.readouterr().out
    assert "current" in output
    assert "2025-03-05" not in output


def test_list_large_amount_is_aligned(tmp_path, capsys):
    path = _prepare_book(
        tmp_path,
        capsys,
        [
            _stored(1, amount="-10000.00", description="Big"),
            _stored(2, amount="-1.00", description="Small"),
        ],
    )
    assert main(["--file", str(path), "list"]) == 0
    lines = capsys.readouterr().out.splitlines()
    starts = {
        lines[0].index("Description"),
        lines[1].index("Big"),
        lines[2].index("Small"),
    }
    assert len(starts) == 1


def test_list_has_no_trailing_whitespace(tmp_path, capsys):
    path = _prepare_book(
        tmp_path, capsys, [_stored(1, description=""), _stored(2, description="shopping")]
    )
    assert main(["--file", str(path), "list"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    assert all(line == line.rstrip() for line in lines)


def test_list_shows_full_long_description(tmp_path, capsys):
    description = "x" * 80
    path = _prepare_book(tmp_path, capsys, [_stored(1, description=description)])
    assert main(["--file", str(path), "list"]) == 0
    assert capsys.readouterr().out.splitlines()[1].endswith(description)


def test_list_missing_file_prints_no_transactions_found(tmp_path, capsys):
    path = tmp_path / "book.json"
    assert main(["--file", str(path), "list"]) == 0
    assert capsys.readouterr().out == "No transactions found.\n"
    assert not path.exists()


def test_list_empty_book_prints_no_transactions_found(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [])
    assert main(["--file", str(path), "list"]) == 0
    assert capsys.readouterr().out == "No transactions found.\n"


@pytest.mark.parametrize("month", ["2026-3", "2026-13", "march", "0000-01"])
def test_list_invalid_month_returns_exit_code_1(tmp_path, capsys, month):
    path = _list_example_book(tmp_path, capsys)
    assert main(["--file", str(path), "list", "--month", month]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"Error: Invalid month '{month}', expected YYYY-MM\n"
    assert captured.out == ""


def test_list_unknown_category_returns_exit_code_1(tmp_path, capsys):
    path = _list_example_book(tmp_path, capsys)
    assert main(["--file", str(path), "list", "--category", "hobby"]) == 1
    captured = capsys.readouterr()
    assert captured.err == "Error: unknown category 'hobby'\n"
    assert captured.out == ""


@pytest.mark.parametrize("option", ["--month", "--category"])
def test_list_option_without_value_exits_with_code_2(tmp_path, option):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "list", option])
    assert exit_info.value.code == 2


def test_list_does_not_catch_corrupt_file_error(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1), _stored(1)])
    with pytest.raises(ValueError):
        main(["--file", str(path), "list", "--category", "groceries"])


def test_report_zero_balance_is_not_negative(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("100.00", "salary"), ("-100.00", "rent")])
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    output = capsys.readouterr().out
    assert "Balance         0,00 €\n" in output
    assert "-0,00" not in output


def test_report_month_with_only_expenses_shows_zero_income(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("-900.00", "rent")])
    capsys.readouterr()

    assert main(["--file", file, "report", "2026-03"]) == 0
    assert "Income          0,00 €\n" in capsys.readouterr().out


def _add_yearly_example(file, capsys):
    for date, amount, category in YEARLY_BOOKINGS:
        add_bookings(file, [(amount, category)], date=date)
    add_bookings(file, EXAMPLE_BOOKINGS)
    capsys.readouterr()


def test_report_year_prints_example_output(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    _add_yearly_example(file, capsys)

    assert main(["--file", file, "report", "2026"]) == 0
    assert capsys.readouterr().out == EXAMPLE_YEARLY_REPORT


def test_report_year_without_transactions_prints_no_transactions(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("-10.00", "rent")], date="2025-04-10")
    capsys.readouterr()

    assert main(["--file", file, "report", "2026"]) == 0
    assert capsys.readouterr().out == "No transactions in 2026.\n"


def test_report_year_missing_file_prints_no_transactions(tmp_path, capsys):
    path = tmp_path / "missing.json"
    assert main(["--file", str(path), "report", "2026"]) == 0
    assert capsys.readouterr().out == "No transactions in 2026.\n"
    assert not path.exists()


def test_report_invalid_year_returns_exit_code_1(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "report", "0000"]) == 1
    captured = capsys.readouterr()
    assert captured.err == "Error: Invalid year '0000', expected YYYY\n"
    assert captured.out == ""


@pytest.mark.parametrize("text", ["202", "20265", "2026-"])
def test_report_invalid_period_shows_month_message(tmp_path, capsys, text):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "report", text]) == 1
    assert capsys.readouterr().err == f"Error: Invalid month '{text}', expected YYYY-MM\n"


def test_report_year_large_amounts_are_aligned(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    add_bookings(file, [("999999.99", "salary")], date="2026-01-10")
    add_bookings(file, [("-999999.99", "rent")], date="2026-02-10")
    capsys.readouterr()

    assert main(["--file", file, "report", "2026"]) == 0
    lines = capsys.readouterr().out.splitlines()[1:]
    assert {len(line) for line in lines} == {52}


def test_report_help_mentions_month_and_year(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["report", "--help"])
    assert exit_info.value.code == 0
    assert "YYYY-MM or YYYY" in capsys.readouterr().out


def test_report_year_does_not_catch_corrupt_file_error(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1), _stored(1)])
    with pytest.raises(ValueError):
        main(["--file", str(path), "report", "2026"])


def test_cli_uses_format_amount_from_formatting():
    from haushaltsbuch import formatting

    assert cli.format_amount is formatting.format_amount


class FakeServer:
    def __init__(self, host, port, app):
        self.host = host
        self.port = port
        self.app = app
        self.closed = False

    def serve_forever(self):
        raise KeyboardInterrupt

    def server_close(self):
        self.closed = True


@pytest.fixture
def servers(monkeypatch):
    created = []

    def fake_make_server(host, port, app):
        server = FakeServer(host, port, app)
        created.append(server)
        return server

    monkeypatch.setattr(cli, "make_server", fake_make_server)
    return created


def test_serve_binds_to_localhost_with_given_port(tmp_path, servers):
    file = str(tmp_path / "book.json")
    main(["--file", file, "serve", "--port", "8123"])
    assert [(server.host, server.port) for server in servers] == [("127.0.0.1", 8123)]


def test_serve_uses_default_port_8000(tmp_path, servers):
    main(["--file", str(tmp_path / "book.json"), "serve"])
    assert [server.port for server in servers] == [8000]


def test_serve_passes_wsgi_app_to_server(tmp_path, servers):
    main(["--file", str(tmp_path / "book.json"), "serve"])
    assert callable(servers[0].app)


def test_serve_has_no_host_option(tmp_path, servers):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "serve", "--host", "0.0.0.0"])
    assert exit_info.value.code == 2


def test_serve_prints_start_and_stop_messages(tmp_path, servers, capsys):
    main(["--file", str(tmp_path / "book.json"), "serve", "--port", "8123"])
    assert capsys.readouterr().out == (
        "Serving on http://127.0.0.1:8123/ (press Ctrl+C to stop)\nServer stopped.\n"
    )


def test_serve_returns_exit_code_0_after_ctrl_c(tmp_path, servers):
    assert main(["--file", str(tmp_path / "book.json"), "serve"]) == 0


def test_serve_closes_server_after_ctrl_c(tmp_path, servers):
    main(["--file", str(tmp_path / "book.json"), "serve"])
    assert servers[0].closed is True


def test_serve_port_in_use_returns_exit_code_1(tmp_path, monkeypatch, capsys):
    def failing_make_server(host, port, app):
        raise OSError("Address already in use")

    monkeypatch.setattr(cli, "make_server", failing_make_server)
    assert main(["--file", str(tmp_path / "book.json"), "serve", "--port", "8123"]) == 1
    captured = capsys.readouterr()
    assert captured.err == "Error: Cannot start server on port 8123\n"
    assert captured.out == ""


@pytest.mark.parametrize("port", ["0", "65536"])
def test_serve_invalid_port_returns_exit_code_1(tmp_path, servers, capsys, port):
    assert main(["--file", str(tmp_path / "book.json"), "serve", "--port", port]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"Error: Invalid port '{port}', expected 1-65535\n"
    assert captured.out == ""
    assert servers == []


def test_serve_non_numeric_port_exits_with_code_2(tmp_path, servers):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "serve", "--port", "abc"])
    assert exit_info.value.code == 2


def test_cli_uses_shared_functions_from_formatting():
    from haushaltsbuch import formatting

    assert cli.parse_transaction is formatting.parse_transaction
    assert cli.format_import_summary is formatting.format_import_summary


def test_new_invalid_amount_prints_invalid_amount_message(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "new", "--", "-12,50", "groceries"]) == 1
    assert capsys.readouterr().err == "Error: Invalid amount '-12,50'\n"


def test_edit_invalid_amount_prints_invalid_amount_message(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    before = path.read_bytes()
    assert main(["--file", str(path), "edit", "1", "--amount", "abc"]) == 1
    assert capsys.readouterr().err == "Error: Invalid amount 'abc'\n"
    assert path.read_bytes() == before


EXPORT_EXAMPLE_CSV = (
    "date,amount,category,description\n"
    "2026-03-01,-900.00,rent,March rent\n"
    '2026-03-03,-45.90,groceries,"Market, weekly shopping"\n'
    "2026-03-31,2500.00,salary,\n"
)


def _export_example(tmp_path, capsys, *extra):
    book = _list_example_book(tmp_path, capsys)
    target = tmp_path / "march.csv"
    code = main(["--file", str(book), "export", str(target), "--month", "2026-03", *extra])
    return code, target


def test_export_example_prints_summary(tmp_path, capsys):
    code, target = _export_example(tmp_path, capsys)
    assert code == 0
    assert capsys.readouterr().out == f"Exported 3 transactions to '{target}'.\n"


def test_export_example_writes_expected_bytes(tmp_path, capsys):
    _, target = _export_example(tmp_path, capsys)
    assert target.read_bytes() == EXPORT_EXAMPLE_CSV.encode("utf-8")


def test_export_without_month_writes_all_sorted_by_date_then_id(tmp_path, capsys):
    path = _list_example_book(tmp_path, capsys)
    target = tmp_path / "all.csv"
    assert main(["--file", str(path), "export", str(target)]) == 0
    assert target.read_text(encoding="utf-8") == (
        "date,amount,category,description\n"
        "2026-02-28,-12.50,groceries,Bakery\n"
        + EXPORT_EXAMPLE_CSV.split("\n", 1)[1]
        + "2026-04-01,-900.00,rent,April rent\n"
    )

    path = _prepare_book(
        tmp_path,
        capsys,
        [
            _stored(9, date="2026-05-01", description="second"),
            _stored(2, date="2026-05-01", description="first"),
        ],
    )
    target = tmp_path / "same_day.csv"
    assert main(["--file", str(path), "export", str(target)]) == 0
    assert target.read_text(encoding="utf-8") == (
        "date,amount,category,description\n"
        "2026-05-01,-12.50,groceries,first\n"
        "2026-05-01,-12.50,groceries,second\n"
    )


def test_export_single_transaction_uses_singular(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1)])
    target = tmp_path / "one.csv"
    assert main(["--file", str(path), "export", str(target)]) == 0
    assert capsys.readouterr().out == f"Exported 1 transaction to '{target}'.\n"


@pytest.mark.parametrize("month_args", [[], ["--month", "2030-01"]], ids=["no-file", "no-match"])
def test_export_without_matches_writes_only_header(tmp_path, capsys, month_args):
    book = tmp_path / "book.json"
    if month_args:
        _prepare_book(tmp_path, capsys, [_stored(1)])
    target = tmp_path / "empty.csv"
    assert main(["--file", str(book), "export", str(target), *month_args]) == 0
    assert capsys.readouterr().out == f"Exported 0 transactions to '{target}'.\n"
    assert target.read_text(encoding="utf-8") == "date,amount,category,description\n"


@pytest.mark.parametrize("month", ["2026-13", "0000-01", "2026-3"])
def test_export_invalid_month_returns_exit_code_1(tmp_path, capsys, month):
    path = _list_example_book(tmp_path, capsys)
    target = tmp_path / "out.csv"
    assert main(["--file", str(path), "export", str(target), "--month", month]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"Error: Invalid month '{month}', expected YYYY-MM\n"
    assert captured.out == ""
    assert not target.exists()


def test_export_existing_file_returns_exit_code_1_and_keeps_file(tmp_path, capsys):
    path = _list_example_book(tmp_path, capsys)
    target = tmp_path / "out.csv"
    target.write_text("keep me", encoding="utf-8")
    assert main(["--file", str(path), "export", str(target)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"Error: File '{target}' already exists, use --force to overwrite\n"
    assert captured.out == ""
    assert target.read_text(encoding="utf-8") == "keep me"


def test_export_existing_file_with_force_overwrites(tmp_path, capsys):
    path = _list_example_book(tmp_path, capsys)
    target = tmp_path / "out.csv"
    target.write_text("old", encoding="utf-8")
    assert main(["--file", str(path), "export", str(target), "--month", "2026-03", "--force"]) == 0
    assert target.read_text(encoding="utf-8") == EXPORT_EXAMPLE_CSV


@pytest.mark.parametrize("kind", ["missing-directory", "is-directory"])
def test_export_unwritable_target_reports_cannot_write(tmp_path, capsys, kind):
    path = _list_example_book(tmp_path, capsys)
    if kind == "missing-directory":
        target = tmp_path / "missing" / "out.csv"
    else:
        target = tmp_path / "folder"
        target.mkdir()
    assert main(["--file", str(path), "export", str(target)]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"Error: Cannot write file '{target}'\n"
    assert captured.out == ""


def test_export_failed_replace_leaves_no_temporary_file(tmp_path, capsys, monkeypatch):
    path = _list_example_book(tmp_path, capsys)
    target = tmp_path / "out.csv"

    def failing_replace(source, destination):
        raise PermissionError("denied")

    monkeypatch.setattr(os, "replace", failing_replace)
    assert main(["--file", str(path), "export", str(target)]) == 1
    assert "Cannot write" in capsys.readouterr().err
    assert not target.exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["book.json"]


@pytest.mark.parametrize("force_args", [[], ["--force"]], ids=["without-force", "with-force"])
def test_export_to_transaction_file_is_rejected(tmp_path, capsys, force_args):
    path = _list_example_book(tmp_path, capsys)
    (tmp_path / "sub").mkdir()
    original = path.read_bytes()
    indirect = tmp_path / "sub" / ".." / "book.json"
    assert main(["--file", str(path), "export", str(indirect), *force_args]) == 1
    captured = capsys.readouterr()
    assert captured.err == "Error: Cannot export to the transaction file itself\n"
    assert captured.out == ""
    assert path.read_bytes() == original


def test_export_roundtrip_via_import_recreates_transactions(tmp_path, capsys):
    descriptions = ["Miete, März", 'say "hi"', "two\nlines", "Bäckerei Müller", ""]
    records = [
        _stored(i, date=f"2026-03-0{i}", description=text)
        for i, text in enumerate(descriptions, start=1)
    ]
    source = _prepare_book(tmp_path, capsys, records)
    exported = tmp_path / "out.csv"
    copy = tmp_path / "copy.json"
    assert main(["--file", str(source), "export", str(exported)]) == 0
    assert main(["--file", str(copy), "import", str(exported)]) == 0

    def fields(path):
        return [
            (t.date, t.amount, t.category, t.description) for t in JsonStorage(path).all()
        ]

    assert fields(copy) == fields(source)


def test_export_without_file_argument_exits_with_code_2(tmp_path):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(tmp_path / "book.json"), "export"])
    assert exit_info.value.code == 2


def test_export_does_not_catch_corrupt_file_error(tmp_path, capsys):
    path = _prepare_book(tmp_path, capsys, [_stored(1), _stored(1)])
    with pytest.raises(ValueError):
        main(["--file", str(path), "export", str(tmp_path / "out.csv")])
