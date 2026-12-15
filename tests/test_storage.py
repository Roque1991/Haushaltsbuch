import ast
import csv
import dataclasses
import datetime
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

import pytest

import haushaltsbuch
from haushaltsbuch import storage
from haushaltsbuch.models import InvalidTransaction, Transaction
from haushaltsbuch.storage import JsonStorage


def test_missing_file_means_no_transactions(tmp_path):
    assert JsonStorage(tmp_path / "missing.json").all() == []


def test_added_transaction_can_be_loaded_again(tmp_path):
    path = tmp_path / "book.json"
    transaction = Transaction(
        datetime.date(2026, 12, 1), Decimal("-0.10"), "leisure", "chewing gum"
    )
    JsonStorage(path).add(transaction)
    assert JsonStorage(path).all() == [dataclasses.replace(transaction, id=1)]


HEADER = "date,amount,category,description\n"
HEADER_MESSAGE = "Invalid header, expected date,amount,category,description"


def _transaction(day, amount, category="groceries", description=""):
    return Transaction(datetime.date(2026, 3, day), Decimal(amount), category, description)


def test_parse_csv_returns_valid_transactions_in_file_order():
    text = HEADER + "2026-03-01,-900.00,rent,March rent\n2026-03-05,-12.50,groceries,Bakery\n"
    result = storage.parse_csv_transactions(text)
    assert result.transactions == [
        _transaction(1, "-900.00", "rent", "March rent"),
        _transaction(5, "-12.50", "groceries", "Bakery"),
    ]
    assert result.errors == []


def test_parse_csv_reads_quoted_description_with_comma():
    text = HEADER + '2026-03-03,-45.90,groceries,"Market, weekly shopping"\n'
    result = storage.parse_csv_transactions(text)
    expected = _transaction(3, "-45.90", "groceries", "Market, weekly shopping")
    assert result.transactions == [expected]


def test_parse_csv_accepts_empty_description():
    result = storage.parse_csv_transactions(HEADER + "2026-03-31,2500.00,salary,\n")
    assert result.transactions[0].description == ""
    assert result.errors == []


def test_parse_csv_skips_empty_lines_without_error():
    text = HEADER + "\n2026-03-05,-12.50,groceries,Bakery\n\n"
    result = storage.parse_csv_transactions(text)
    assert len(result.transactions) == 1
    assert result.errors == []


def test_parse_csv_line_numbers_count_empty_lines():
    text = HEADER + "\n2026-03-05,abc,groceries,Bakery\n"
    result = storage.parse_csv_transactions(text)
    assert result.errors == [storage.CsvLineError(3, "invalid amount 'abc'")]


def test_parse_csv_reports_start_line_of_multiline_record():
    text = HEADER + '2026-03-05,abc,groceries,"two\nlines"\n'
    result = storage.parse_csv_transactions(text)
    assert result.errors == [storage.CsvLineError(2, "invalid amount 'abc'")]


def test_parse_csv_reports_whitespace_only_line_as_wrong_field_count():
    result = storage.parse_csv_transactions(HEADER + "   \n")
    assert result.errors == [storage.CsvLineError(2, "expected 4 fields, got 1")]


def test_parse_csv_reports_wrong_field_count_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,-9.00,rent\n")
    assert result.errors == [storage.CsvLineError(2, "expected 4 fields, got 3")]


def test_parse_csv_reports_too_many_fields_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,-9.00,rent,a,b\n")
    assert result.errors == [storage.CsvLineError(2, "expected 4 fields, got 5")]


def test_parse_csv_reports_invalid_date_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-13-01,-9.00,rent,x\n")
    assert result.errors == [storage.CsvLineError(2, "invalid date '2026-13-01'")]


def test_parse_csv_reports_invalid_amount_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,abc,rent,x\n")
    assert result.errors == [storage.CsvLineError(2, "invalid amount 'abc'")]


def test_parse_csv_reports_unknown_category_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,-9.00,hobby,x\n")
    assert result.errors == [storage.CsvLineError(2, "unknown category 'hobby'")]


@pytest.mark.parametrize(
    "amount, reason",
    [
        ("0", "Amount must not be 0"),
        ("-1.234", "Amount has more than 2 decimal places: -1.234"),
    ],
)
def test_parse_csv_reports_amount_rejected_by_transaction(amount, reason):
    result = storage.parse_csv_transactions(HEADER + f"2026-03-01,{amount},rent,x\n")
    assert result.errors == [storage.CsvLineError(2, reason)]


def test_parse_csv_keeps_valid_line_after_invalid_line():
    text = HEADER + "2026-03-01,abc,rent,x\n2026-03-02,-5.00,rent,y\n"
    result = storage.parse_csv_transactions(text)
    assert result.transactions == [_transaction(2, "-5.00", "rent", "y")]
    assert len(result.errors) == 1


def test_parse_csv_with_only_header_returns_nothing():
    result = storage.parse_csv_transactions(HEADER)
    assert result.transactions == []
    assert result.errors == []


@pytest.mark.parametrize(
    "text",
    [
        "amount,date,category,description\n",
        "date,amount,category,description,extra\n",
        "2026-03-01,-9.00,rent,x\n",
    ],
)
def test_parse_csv_rejects_wrong_header(text):
    with pytest.raises(ValueError, match=HEADER_MESSAGE):
        storage.parse_csv_transactions(text)


def test_parse_csv_rejects_empty_text():
    with pytest.raises(ValueError, match=HEADER_MESSAGE):
        storage.parse_csv_transactions("")


def test_parse_csv_raises_csv_error_for_oversized_field():
    oversized = "x" * (csv.field_size_limit() + 1)
    with pytest.raises(csv.Error):
        storage.parse_csv_transactions(HEADER + f"2026-03-01,-9.00,rent,{oversized}\n")


def test_add_all_appends_to_existing_transactions_in_order(tmp_path):
    book = JsonStorage(tmp_path / "book.json")
    old = _transaction(1, "-1.00")
    first = _transaction(2, "-2.00")
    second = _transaction(3, "-3.00")
    book.add(old)
    book.add_all([first, second])
    assert book.all() == [
        dataclasses.replace(old, id=1),
        dataclasses.replace(first, id=2),
        dataclasses.replace(second, id=3),
    ]


def test_add_all_writes_file_once(tmp_path, monkeypatch):
    book = JsonStorage(tmp_path / "book.json")
    book.add(_transaction(1, "-1.00"))
    original_replace = os.replace
    calls = []

    def counting_replace(source, destination):
        calls.append(destination)
        return original_replace(source, destination)

    monkeypatch.setattr(os, "replace", counting_replace)
    book.add_all([_transaction(2, "-2.00"), _transaction(3, "-3.00")])
    assert len(calls) == 1


def test_add_all_with_empty_list_does_not_create_file(tmp_path):
    path = tmp_path / "book.json"
    JsonStorage(path).add_all([])
    assert not path.exists()


def test_storage_imports_only_stdlib_and_models():
    source = Path(haushaltsbuch.__file__).parent / "storage.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported_modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported_modules.append("." * node.level + (node.module or ""))
    allowed = sys.stdlib_module_names | {"haushaltsbuch.models"}
    disallowed = [
        module
        for module in imported_modules
        if module.split(".")[0] not in allowed and module != "haushaltsbuch.models"
    ]
    assert disallowed == []


FAILURES = [
    ("fsync", OSError("disk full")),
    ("replace", OSError("cannot replace")),
    ("fsync", KeyboardInterrupt()),
]
FAILURE_IDS = ["fsync-oserror", "replace-oserror", "fsync-keyboardinterrupt"]


def _record_replace(monkeypatch):
    sources = []
    original_replace = os.replace

    def recording_replace(source, destination):
        sources.append(Path(source))
        return original_replace(source, destination)

    monkeypatch.setattr(os, "replace", recording_replace)
    return sources


def _make_failing(monkeypatch, function_name, error):
    def failing(*args, **kwargs):
        raise error

    monkeypatch.setattr(os, function_name, failing)


def test_write_text_atomically_writes_text_as_utf8(tmp_path):
    path = tmp_path / "book.json"
    storage.write_text_atomically(path, "Käse 5 €")
    assert path.read_bytes() == "Käse 5 €".encode()


def test_write_text_atomically_replaces_existing_file(tmp_path):
    path = tmp_path / "book.json"
    path.write_text("old", encoding="utf-8")
    storage.write_text_atomically(path, "new")
    assert path.read_text(encoding="utf-8") == "new"


def test_write_text_atomically_creates_missing_target_file(tmp_path):
    path = tmp_path / "book.json"
    storage.write_text_atomically(path, "new")
    assert path.read_text(encoding="utf-8") == "new"


def test_write_text_atomically_does_not_create_missing_directory(tmp_path):
    directory = tmp_path / "missing"
    with pytest.raises(FileNotFoundError):
        storage.write_text_atomically(directory / "book.json", "new")
    assert not directory.exists()


def test_write_text_atomically_leaves_no_temporary_file(tmp_path):
    path = tmp_path / "book.json"
    storage.write_text_atomically(path, "new")
    assert list(tmp_path.iterdir()) == [path]


def test_write_text_atomically_creates_temporary_file_in_target_directory(tmp_path, monkeypatch):
    sources = _record_replace(monkeypatch)
    storage.write_text_atomically(tmp_path / "book.json", "new")
    assert [source.parent for source in sources] == [tmp_path]


def test_write_text_atomically_names_temporary_file_after_target(tmp_path, monkeypatch):
    sources = _record_replace(monkeypatch)
    storage.write_text_atomically(tmp_path / "book.json", "new")
    name = sources[0].name
    assert name.startswith(".book.json.") and name.endswith(".tmp")


def test_write_text_atomically_uses_unique_temporary_names(tmp_path, monkeypatch):
    sources = _record_replace(monkeypatch)
    path = tmp_path / "book.json"
    storage.write_text_atomically(path, "first")
    storage.write_text_atomically(path, "second")
    assert len(sources) == 2 and sources[0] != sources[1]


def test_write_text_atomically_flushes_content_before_fsync(tmp_path, monkeypatch):
    text = "Käse 5 €"
    sizes = []

    def recording_fsync(fd):
        sizes.append(os.fstat(fd).st_size)

    monkeypatch.setattr(os, "fsync", recording_fsync)
    storage.write_text_atomically(tmp_path / "book.json", text)
    assert sizes == [len(text.encode("utf-8"))]


def test_write_text_atomically_fsyncs_before_replace(tmp_path, monkeypatch):
    events = []
    original_fsync = os.fsync
    original_replace = os.replace

    def recording_fsync(fd):
        events.append("fsync")
        return original_fsync(fd)

    def recording_replace(source, destination):
        events.append("replace")
        return original_replace(source, destination)

    monkeypatch.setattr(os, "fsync", recording_fsync)
    monkeypatch.setattr(os, "replace", recording_replace)
    storage.write_text_atomically(tmp_path / "book.json", "new")
    assert events == ["fsync", "replace"]


def test_write_text_atomically_calls_replace_once(tmp_path, monkeypatch):
    sources = _record_replace(monkeypatch)
    storage.write_text_atomically(tmp_path / "book.json", "new")
    assert len(sources) == 1


@pytest.mark.parametrize("function_name, error", FAILURES, ids=FAILURE_IDS)
def test_write_text_atomically_failure_keeps_target_unchanged(
    tmp_path, monkeypatch, function_name, error
):
    path = tmp_path / "book.json"
    path.write_bytes(b"old content")
    _make_failing(monkeypatch, function_name, error)
    with pytest.raises(type(error)):
        storage.write_text_atomically(path, "new content")
    assert path.read_bytes() == b"old content"


@pytest.mark.parametrize("function_name, error", FAILURES, ids=FAILURE_IDS)
def test_write_text_atomically_failure_removes_temporary_file(
    tmp_path, monkeypatch, function_name, error
):
    path = tmp_path / "book.json"
    path.write_bytes(b"old content")
    _make_failing(monkeypatch, function_name, error)
    with pytest.raises(type(error)):
        storage.write_text_atomically(path, "new content")
    assert list(tmp_path.glob(".book.json.*.tmp")) == []


@pytest.mark.parametrize("function_name, error", FAILURES, ids=FAILURE_IDS)
def test_write_text_atomically_failure_propagates_original_error(
    tmp_path, monkeypatch, function_name, error
):
    path = tmp_path / "book.json"
    path.write_bytes(b"old content")
    _make_failing(monkeypatch, function_name, error)
    with pytest.raises(type(error)) as raised:
        storage.write_text_atomically(path, "new content")
    assert raised.value is error


def test_add_keeps_existing_transactions_when_replace_fails(tmp_path, monkeypatch):
    book = JsonStorage(tmp_path / "book.json")
    old = [_transaction(1, "-1.00"), _transaction(2, "-2.00")]
    book.add_all(old)
    _make_failing(monkeypatch, "replace", OSError("cannot replace"))
    with pytest.raises(OSError):
        book.add(_transaction(3, "-3.00"))
    assert book.all() == [
        dataclasses.replace(old[0], id=1),
        dataclasses.replace(old[1], id=2),
    ]


def _write_records(path, records):
    path.write_text(json.dumps(records), encoding="utf-8")


def _record(day, amount="-1.00", id=None):
    record = {
        "date": f"2026-03-{day:02d}",
        "amount": amount,
        "category": "groceries",
        "description": "",
    }
    if id is not None:
        record = {"id": id, **record}
    return record


def _count_replace_calls(monkeypatch):
    original_replace = os.replace
    calls = []

    def counting_replace(source, destination):
        calls.append(destination)
        return original_replace(source, destination)

    monkeypatch.setattr(os, "replace", counting_replace)
    return calls


def test_add_assigns_ids_starting_at_one(tmp_path):
    book = JsonStorage(tmp_path / "book.json")
    book.add(_transaction(1, "-1.00"))
    book.add(_transaction(2, "-2.00"))
    assert [t.id for t in book.all()] == [1, 2]


def test_add_returns_transaction_with_id(tmp_path):
    transaction = _transaction(1, "-1.00")
    saved = JsonStorage(tmp_path / "book.json").add(transaction)
    assert saved == dataclasses.replace(transaction, id=1)


def test_add_continues_after_highest_id(tmp_path):
    path = tmp_path / "book.json"
    _write_records(path, [_record(1, id=3), _record(2, id=7)])
    saved = JsonStorage(path).add(_transaction(3, "-3.00"))
    assert saved.id == 8


def test_add_all_assigns_consecutive_ids_in_list_order(tmp_path):
    book = JsonStorage(tmp_path / "book.json")
    first = _transaction(1, "-1.00")
    second = _transaction(2, "-2.00")
    saved = book.add_all([first, second])
    assert saved == [dataclasses.replace(first, id=1), dataclasses.replace(second, id=2)]
    assert book.all() == saved


def test_add_with_id_raises_value_error(tmp_path):
    path = tmp_path / "book.json"
    book = JsonStorage(path)
    book.add(_transaction(1, "-1.00"))
    before = path.read_bytes()
    with pytest.raises(ValueError):
        book.add(dataclasses.replace(_transaction(2, "-2.00"), id=5))
    assert path.read_bytes() == before


def test_add_all_with_id_raises_value_error_and_writes_nothing(tmp_path):
    path = tmp_path / "book.json"
    with pytest.raises(ValueError):
        JsonStorage(path).add_all(
            [_transaction(1, "-1.00"), dataclasses.replace(_transaction(2, "-2.00"), id=5)]
        )
    assert not path.exists()


def test_id_is_first_key_and_a_number_in_file(tmp_path):
    path = tmp_path / "book.json"
    JsonStorage(path).add(_transaction(1, "-1.00"))
    record = json.loads(path.read_text(encoding="utf-8"))[0]
    assert next(iter(record)) == "id"
    assert type(record["id"]) is int


def test_delete_leaves_gap_and_next_id_continues(tmp_path):
    book = JsonStorage(tmp_path / "book.json")
    book.add_all([_transaction(1, "-1.00"), _transaction(2, "-2.00"), _transaction(3, "-3.00")])
    book.delete(2)
    assert [t.id for t in book.all()] == [1, 3]
    assert book.add(_transaction(4, "-4.00")).id == 4


def test_file_without_ids_gets_ids_in_file_order(tmp_path):
    path = tmp_path / "book.json"
    _write_records(path, [_record(1), _record(2), _record(3)])
    assert [t.id for t in JsonStorage(path).all()] == [1, 2, 3]


def test_mixed_file_assigns_missing_ids_after_highest_id(tmp_path):
    path = tmp_path / "book.json"
    _write_records(path, [_record(1), _record(2, id=5), _record(3), _record(4, id=2)])
    assert [t.id for t in JsonStorage(path).all()] == [6, 5, 7, 2]


def test_reading_does_not_change_file(tmp_path):
    path = tmp_path / "book.json"
    _write_records(path, [_record(1), _record(2, id=4)])
    before = path.read_bytes()
    JsonStorage(path).all()
    assert path.read_bytes() == before


def test_duplicate_ids_in_file_raise_value_error(tmp_path):
    path = tmp_path / "book.json"
    _write_records(path, [_record(1, id=2), _record(2, id=2)])
    with pytest.raises(ValueError):
        JsonStorage(path).all()


@pytest.mark.parametrize("invalid_id", ["abc", 0])
def test_invalid_id_in_file_raises_invalid_transaction(tmp_path, invalid_id):
    path = tmp_path / "book.json"
    _write_records(path, [_record(1, id=invalid_id)])
    with pytest.raises(InvalidTransaction):
        JsonStorage(path).all()


def test_update_replaces_transaction_at_same_position(tmp_path):
    book = JsonStorage(tmp_path / "book.json")
    book.add_all([_transaction(1, "-1.00"), _transaction(2, "-2.00"), _transaction(3, "-3.00")])
    middle = book.all()[1]
    changed = dataclasses.replace(middle, amount=Decimal("-9.99"), description="changed")
    book.update(changed)
    stored = book.all()
    assert stored[1] == changed
    assert [t.id for t in stored] == [1, 2, 3]
    assert [t.amount for t in stored] == [Decimal("-1.00"), Decimal("-9.99"), Decimal("-3.00")]


def test_update_writes_file_once(tmp_path, monkeypatch):
    book = JsonStorage(tmp_path / "book.json")
    saved = book.add(_transaction(1, "-1.00"))
    calls = _count_replace_calls(monkeypatch)
    book.update(dataclasses.replace(saved, amount=Decimal("-2.00")))
    assert len(calls) == 1


def test_delete_removes_and_returns_transaction(tmp_path):
    book = JsonStorage(tmp_path / "book.json")
    first, second = book.add_all([_transaction(1, "-1.00"), _transaction(2, "-2.00")])
    assert book.delete(first.id) == first
    assert book.all() == [second]


def test_delete_writes_file_once(tmp_path, monkeypatch):
    book = JsonStorage(tmp_path / "book.json")
    saved = book.add(_transaction(1, "-1.00"))
    calls = _count_replace_calls(monkeypatch)
    book.delete(saved.id)
    assert len(calls) == 1


def test_update_unknown_id_raises_unknown_transaction_id(tmp_path):
    path = tmp_path / "book.json"
    book = JsonStorage(path)
    book.add(_transaction(1, "-1.00"))
    before = path.read_bytes()
    with pytest.raises(storage.UnknownTransactionId):
        book.update(dataclasses.replace(_transaction(2, "-2.00"), id=99))
    assert path.read_bytes() == before


def test_delete_unknown_id_raises_unknown_transaction_id(tmp_path):
    path = tmp_path / "book.json"
    book = JsonStorage(path)
    book.add(_transaction(1, "-1.00"))
    before = path.read_bytes()
    with pytest.raises(storage.UnknownTransactionId):
        book.delete(99)
    assert path.read_bytes() == before


def test_delete_on_missing_file_raises_and_creates_no_file(tmp_path):
    path = tmp_path / "book.json"
    with pytest.raises(storage.UnknownTransactionId):
        JsonStorage(path).delete(1)
    assert not path.exists()


def test_unknown_transaction_id_is_lookup_error():
    assert issubclass(storage.UnknownTransactionId, LookupError)


def test_format_csv_transactions_empty_list_returns_only_header():
    assert storage.format_csv_transactions([]) == "date,amount,category,description\n"


@pytest.mark.parametrize("amount, expected", [("12.5", "12.50"), ("2500", "2500.00")])
def test_format_csv_transactions_writes_amount_with_two_decimals(amount, expected):
    text = storage.format_csv_transactions([_transaction(1, amount, "salary")])
    assert text == HEADER + f"2026-03-01,{expected},salary,\n"


def test_format_csv_transactions_writes_line_without_id():
    transaction = dataclasses.replace(_transaction(1, "-900.00", "rent", "March rent"), id=7)
    assert storage.format_csv_transactions([transaction]) == (
        HEADER + "2026-03-01,-900.00,rent,March rent\n"
    )


@pytest.mark.parametrize(
    "description, expected_field",
    [
        ("Market, weekly", '"Market, weekly"'),
        ('The "best" shop', '"The ""best"" shop"'),
        ("line one\nline two", '"line one\nline two"'),
    ],
    ids=["comma", "quote", "newline"],
)
def test_format_csv_transactions_quotes_special_description(description, expected_field):
    text = storage.format_csv_transactions([_transaction(1, "-5.00", "groceries", description)])
    assert text == HEADER + f"2026-03-01,-5.00,groceries,{expected_field}\n"


def test_format_csv_transactions_writes_empty_description_as_empty_field():
    text = storage.format_csv_transactions([_transaction(31, "2500.00", "salary")])
    assert text.endswith("salary,\n")


def test_format_csv_transactions_uses_lf_line_endings():
    transactions = [_transaction(1, "-5.00"), _transaction(2, "-6.00", description="a\nb")]
    assert "\r" not in storage.format_csv_transactions(transactions)


def test_csv_roundtrip_returns_same_transactions_without_id():
    transactions = [
        dataclasses.replace(_transaction(1, "-900.00", "rent", "Miete, März"), id=1),
        dataclasses.replace(_transaction(2, "-5.50", "groceries", 'say "hi"'), id=2),
        dataclasses.replace(_transaction(3, "12.50", "salary", "two\nlines ä ö ü"), id=3),
        dataclasses.replace(_transaction(4, "2500", "salary"), id=4),
    ]
    result = storage.parse_csv_transactions(storage.format_csv_transactions(transactions))
    assert result.errors == []
    assert result.transactions == [dataclasses.replace(t, id=None) for t in transactions]
