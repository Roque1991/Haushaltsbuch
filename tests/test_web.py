import ast
import datetime
import html
import importlib
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults

import pytest

import haushaltsbuch
from haushaltsbuch.models import CATEGORIES, Transaction
from haushaltsbuch.storage import JsonStorage

PACKAGE_DIRECTORY = Path(haushaltsbuch.__file__).parent
ALLOWED_WEB_IMPORTS = {
    "haushaltsbuch.models",
    "haushaltsbuch.storage",
    "haushaltsbuch.reports",
    "haushaltsbuch.formatting",
}
AMOUNT_STYLE = ".amount { text-align: right; }"

PAGES = [
    ("/", "", "Transactions"),
    ("/report", "period=2026-03", "Report 2026-03"),
    ("/report", "period=2026", "Report 2026"),
    ("/report", "period=2026-13", "Report"),
    ("/nowhere", "", "Not found"),
]
PAGE_IDS = ["list", "monthly-report", "yearly-report", "report-error", "not-found"]

MARCH_EXPENSES = [
    ("-900.00", "rent"),
    ("-200.00", "groceries"),
    ("-100.00", "groceries"),
    ("-50.00", "transport"),
    ("2500.00", "salary"),
]


def call_app(app, path="/", query="", method="GET"):
    environ = {"PATH_INFO": path, "QUERY_STRING": query, "REQUEST_METHOD": method}
    setup_testing_defaults(environ)
    response = {}

    def start_response(status, headers, exc_info=None):
        response["status"] = status
        response["headers"] = dict(headers)

    raw_body = b"".join(app(environ, start_response))
    body = re.sub(r">\s+<", "><", raw_body.decode("utf-8"))
    return response["status"], response["headers"], body


@pytest.fixture
def book(tmp_path):
    return JsonStorage(tmp_path / "book.json")


@pytest.fixture
def app(book):
    web = importlib.import_module("haushaltsbuch.web")
    return web.create_app(book)


def add(book, day, amount, category, description=""):
    return book.add(
        Transaction(datetime.date.fromisoformat(day), Decimal(amount), category, description)
    )


@pytest.fixture
def example_list_book(book):
    add(book, "2026-03-01", "-900.00", "rent", "March rent")
    add(book, "2026-03-03", "-45.90", "groceries", "Market, weekly shopping")
    add(book, "2026-03-31", "2500.00", "salary")
    add(book, "2026-04-01", "-900.00", "rent", "April rent")
    add(book, "2026-02-28", "-12.50", "groceries", "Bakery")
    return book


@pytest.fixture
def march_book(book):
    for amount, category in MARCH_EXPENSES:
        add(book, "2026-03-10", amount, category)
    return book


@pytest.fixture
def yearly_book(march_book):
    add(march_book, "2026-01-05", "2500.00", "salary")
    add(march_book, "2026-01-06", "-900.00", "rent")
    return march_book


def assert_in_order(body, fragments):
    positions = [body.index(fragment) for fragment in fragments]
    assert positions == sorted(positions)


def error_paragraph(message):
    return f'<p class="error">{html.escape(message)}</p>'


def amount_cells(*amounts):
    return "".join(f'<td class="amount">{amount}</td>' for amount in amounts)


def test_list_shows_all_transactions_sorted_by_date_then_id(app, example_list_book):
    status, _, body = call_app(app)
    assert status == "200 OK"
    assert_in_order(
        body,
        ["2026-02-28", "2026-03-01", "2026-03-03", "2026-03-31", "2026-04-01"],
    )


def test_list_shows_column_headers(app, example_list_book):
    _, _, body = call_app(app)
    assert (
        "<th>ID</th><th>Date</th><th>Category</th>"
        '<th class="amount">Amount</th><th>Description</th>'
    ) in body


def test_list_amounts_are_formatted_and_right_aligned(app, example_list_book):
    _, _, body = call_app(app)
    assert '<td class="amount">-12,50 €</td>' in body
    assert '<td class="amount">2.500,00 €</td>' in body
    assert AMOUNT_STYLE in body


def test_list_filtered_by_month(app, example_list_book):
    _, _, body = call_app(app, query="month=2026-03")
    assert "March rent" in body and "Market, weekly shopping" in body
    assert "2026-03-31" in body
    assert "April rent" not in body and "Bakery" not in body


def test_list_filtered_by_category(app, example_list_book):
    _, _, body = call_app(app, query="category=groceries")
    assert "Market, weekly shopping" in body and "Bakery" in body
    assert "March rent" not in body and "April rent" not in body


def test_list_filtered_by_month_and_category(app, example_list_book):
    _, _, body = call_app(app, query="month=2026-03&category=groceries")
    assert "Market, weekly shopping" in body
    assert "Bakery" not in body and "March rent" not in body and "April rent" not in body


def test_list_empty_parameters_mean_no_filter(app, example_list_book):
    status, _, body = call_app(app, query="month=&category=")
    assert status == "200 OK"
    for description in ["Bakery", "March rent", "Market, weekly shopping", "April rent"]:
        assert description in body
    assert "2026-03-31" in body


def test_list_category_all_means_no_filter(app, example_list_book):
    status, _, body = call_app(app, query="category=all")
    assert status == "200 OK"
    for description in ["Bakery", "March rent", "Market, weekly shopping", "April rent"]:
        assert description in body
    assert "2026-03-31" in body


def test_list_form_offers_all_categories_and_all(app, example_list_book):
    _, _, body = call_app(app)
    assert '<form method="get" action="/">' in body
    assert '<input name="month" value="">' in body
    assert '<select name="category">' in body
    assert '<option value="all">all</option>' in body
    values = re.findall(r'<option value="([^"]*)"', body)
    assert values == ["all", *sorted(CATEGORIES)]


def test_list_form_keeps_selected_filter_values(app, example_list_book):
    _, _, body = call_app(app, query="month=2026-03&category=groceries")
    assert '<input name="month" value="2026-03">' in body
    assert re.search(r'<option[^>]*value="groceries"[^>]*selected[^>]*>', body)
    assert body.count("selected") == 1


def test_list_without_matches_shows_no_transactions_found(app, example_list_book):
    status, _, body = call_app(app, query="month=2030-01")
    assert status == "200 OK"
    assert "<p>No transactions found.</p>" in body


def test_list_missing_file_shows_no_transactions_found(tmp_path, app):
    status, _, body = call_app(app)
    assert status == "200 OK"
    assert "<p>No transactions found.</p>" in body
    assert not (tmp_path / "book.json").exists()


@pytest.mark.parametrize("month", ["2026-13", "march", "0000-01"])
def test_list_invalid_month_returns_400_with_message_and_form(app, month):
    status, _, body = call_app(app, query=urlencode({"month": month}))
    assert status == "400 Bad Request"
    assert error_paragraph(f"Invalid month '{month}', expected YYYY-MM") in body
    assert '<form method="get" action="/">' in body


def test_list_unknown_category_returns_400_with_message(app):
    status, _, body = call_app(app, query="category=hobby")
    assert status == "400 Bad Request"
    assert error_paragraph("unknown category 'hobby'") in body


def test_monthly_report_shows_categories_total_and_balance(app, march_book):
    status, _, body = call_app(app, "/report", "period=2026-03")
    assert status == "200 OK"
    assert_in_order(
        body,
        [
            "<h1>Report 2026-03</h1>",
            f"<td>rent</td>{amount_cells('-900,00 €', '72,0 %')}",
            f"<td>groceries</td>{amount_cells('-300,00 €', '24,0 %')}",
            f"<td>transport</td>{amount_cells('-50,00 €', '4,0 %')}",
            f"<td>Total</td>{amount_cells('-1.250,00 €', '100,0 %')}",
            f"<td>Income</td>{amount_cells('2.500,00 €')}",
            f"<td>Expenses</td>{amount_cells('-1.250,00 €')}",
            f"<td>Balance</td>{amount_cells('1.250,00 €')}",
        ],
    )


def test_monthly_report_without_transactions_shows_message(app, march_book):
    status, _, body = call_app(app, "/report", "period=2026-05")
    assert status == "200 OK"
    assert "<p>No transactions in 2026-05.</p>" in body


def test_monthly_report_with_only_income_shows_no_expenses(app, book):
    add(book, "2026-03-10", "100.00", "salary")
    status, _, body = call_app(app, "/report", "period=2026-03")
    assert status == "200 OK"
    assert "<p>No expenses.</p>" in body
    assert f"<td>Balance</td>{amount_cells('100,00 €')}" in body


def yearly_row(month, income, expenses, balance):
    link = f'<td><a href="/report?period=2026-{month:02}">2026-{month:02}</a></td>'
    return link + amount_cells(income, expenses, balance)


def test_yearly_report_shows_months_and_total(app, yearly_book):
    status, _, body = call_app(app, "/report", "period=2026")
    assert status == "200 OK"
    zero = ("0,00 €", "0,00 €", "0,00 €")
    rows = {month: zero for month in range(1, 13)}
    rows[1] = ("2.500,00 €", "-900,00 €", "1.600,00 €")
    rows[3] = ("2.500,00 €", "-1.250,00 €", "1.250,00 €")
    expected = [yearly_row(month, *amounts) for month, amounts in rows.items()]
    assert "<h1>Report 2026</h1>" in body
    for column in ["Month", "Income", "Expenses", "Balance"]:
        assert f">{column}</th>" in body
    assert_in_order(
        body,
        [*expected, f"<td>Total</td>{amount_cells('5.000,00 €', '-2.150,00 €', '2.850,00 €')}"],
    )


def test_yearly_report_links_each_month_to_monthly_report(app, yearly_book):
    _, _, body = call_app(app, "/report", "period=2026")
    for month in range(1, 13):
        label = f"2026-{month:02}"
        assert f'<td><a href="/report?period={label}">{label}</a></td>' in body


def test_yearly_report_without_transactions_shows_message(app, march_book):
    status, _, body = call_app(app, "/report", "period=2025")
    assert status == "200 OK"
    assert "<p>No transactions in 2025.</p>" in body


@pytest.mark.parametrize(
    ("period", "message"),
    [
        ("2026-13", "Invalid month '2026-13', expected YYYY-MM"),
        ("202", "Invalid month '202', expected YYYY-MM"),
        ("0000", "Invalid year '0000', expected YYYY"),
    ],
)
def test_report_invalid_period_returns_400_with_cli_message(app, period, message):
    status, _, body = call_app(app, "/report", urlencode({"period": period}))
    assert status == "400 Bad Request"
    assert error_paragraph(message) in body


@pytest.mark.parametrize("query", ["", "period="])
def test_report_missing_period_returns_400(app, query):
    status, _, body = call_app(app, "/report", query)
    assert status == "400 Bad Request"
    assert error_paragraph("Missing period, expected YYYY-MM or YYYY") in body


@pytest.mark.parametrize(("path", "query", "title"), PAGES, ids=PAGE_IDS)
def test_every_page_has_navigation(app, march_book, path, query, title):
    _, _, body = call_app(app, path, query)
    assert '<a href="/">Transactions</a>' in body
    assert '<form method="get" action="/report">' in body
    assert '<input name="period" value="' in body


def test_report_amounts_and_percentages_are_right_aligned(app, march_book):
    _, _, body = call_app(app, "/report", "period=2026-03")
    assert '<td class="amount">-900,00 €</td>' in body
    assert '<td class="amount">72,0 %</td>' in body
    assert '<td class="amount">100,0 %</td>' in body
    assert AMOUNT_STYLE in body


def test_unknown_path_returns_404(app):
    status, _, body = call_app(app, "/nowhere")
    assert status == "404 Not Found"
    assert "Not found" in body


@pytest.mark.parametrize("path", ["/", "/report"])
def test_post_returns_405_with_allow_header(app, path):
    status, headers, _ = call_app(app, path, method="POST")
    assert status == "405 Method Not Allowed"
    assert headers["Allow"] == "GET"


@pytest.mark.parametrize(
    ("path", "query", "method", "status_code"),
    [
        ("/", "", "GET", "200"),
        ("/report", "period=2026-13", "GET", "400"),
        ("/nowhere", "", "GET", "404"),
        ("/", "", "POST", "405"),
    ],
    ids=["200", "400", "404", "405"],
)
def test_every_response_is_utf8_html(app, march_book, path, query, method, status_code):
    status, headers, _ = call_app(app, path, query, method)
    assert status.startswith(status_code)
    assert headers["Content-Type"] == "text/html; charset=utf-8"
    assert headers["Content-Length"].isdigit()


def test_response_body_is_utf8_with_matching_content_length(app, march_book):
    environ = {"PATH_INFO": "/", "QUERY_STRING": "", "REQUEST_METHOD": "GET"}
    setup_testing_defaults(environ)
    headers = {}

    def start_response(status, response_headers, exc_info=None):
        headers.update(response_headers)

    raw_body = b"".join(app(environ, start_response))
    assert "€".encode() in raw_body
    assert int(headers["Content-Length"]) == len(raw_body)


@pytest.mark.parametrize(("path", "query", "title"), PAGES, ids=PAGE_IDS)
def test_every_page_is_html5_with_title(app, march_book, path, query, title):
    _, _, body = call_app(app, path, query)
    assert body.startswith("<!DOCTYPE html>")
    assert '<html lang="en">' in body
    assert '<meta charset="utf-8">' in body
    assert f"<title>{title}</title>" in body
    assert body.count("<style>") == 1
    assert AMOUNT_STYLE in body


@pytest.mark.parametrize(("path", "query", "title"), PAGES, ids=PAGE_IDS)
def test_pages_have_no_script_and_no_external_resources(app, march_book, path, query, title):
    _, _, body = call_app(app, path, query)
    for forbidden in ["<script", "<link", "src=", "http://", "https://"]:
        assert forbidden not in body


@pytest.mark.parametrize("description", ["<script>alert(1)</script>", "\"&'"])
def test_description_is_escaped(app, book, description):
    add(book, "2026-03-10", "-5.00", "other", description)
    _, _, body = call_app(app)
    assert html.escape(description) in body
    assert description not in body


def test_invalid_month_in_query_is_escaped_in_form_and_message(app):
    month = "<b>x</b>"
    _, _, body = call_app(app, query=urlencode({"month": month}))
    assert month not in body
    assert error_paragraph(f"Invalid month '{month}', expected YYYY-MM") in body
    assert f'<input name="month" value="{html.escape(month)}">' in body


def test_unknown_category_in_query_is_escaped(app):
    _, _, body = call_app(app, query=urlencode({"category": "<i>"}))
    assert "<i>" not in body
    assert error_paragraph("unknown category '<i>'") in body


def test_period_in_query_is_escaped_in_navigation_and_message(app):
    period = '"><b>'
    _, _, body = call_app(app, "/report", urlencode({"period": period}))
    assert period not in body
    assert "<b>" not in body
    assert error_paragraph(f"Invalid month '{period}', expected YYYY-MM") in body
    assert f'<input name="period" value="{html.escape(period)}">' in body


def test_app_reads_transactions_on_every_request(app, book):
    _, _, first_body = call_app(app)
    assert "Added later" not in first_body
    add(book, "2026-03-10", "-5.00", "other", "Added later")
    _, _, second_body = call_app(app)
    assert "Added later" in second_body


def test_app_does_not_catch_corrupt_file_error(tmp_path, app):
    record = {
        "id": 1,
        "date": "2026-03-05",
        "amount": "-12.50",
        "category": "groceries",
        "description": "",
    }
    (tmp_path / "book.json").write_text(json.dumps([record, record]), encoding="utf-8")
    with pytest.raises(ValueError):
        call_app(app)


def test_app_writes_nothing_to_stdout(app, march_book, capsys):
    capsys.readouterr()
    for path, query, _ in PAGES:
        call_app(app, path, query)
    assert capsys.readouterr().out == ""


def _imported_modules(source_path):
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            if module == "haushaltsbuch":
                modules.extend(f"haushaltsbuch.{alias.name}" for alias in node.names)
            else:
                modules.append(module)
    return modules


def test_web_does_not_call_print():
    tree = ast.parse((PACKAGE_DIRECTORY / "web.py").read_text(encoding="utf-8"))
    called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "print" not in called


def test_web_imports_only_stdlib_and_lower_layers():
    disallowed = [
        module
        for module in _imported_modules(PACKAGE_DIRECTORY / "web.py")
        if module not in ALLOWED_WEB_IMPORTS and module.split(".")[0] not in sys.stdlib_module_names
    ]
    assert disallowed == []


def test_web_does_not_import_cli():
    modules = _imported_modules(PACKAGE_DIRECTORY / "web.py")
    assert "haushaltsbuch.cli" not in modules
    assert ".cli" not in modules


def test_only_cli_imports_web():
    importers = [
        source.name
        for source in PACKAGE_DIRECTORY.glob("*.py")
        if source.name != "cli.py"
        and {"haushaltsbuch.web", ".web"} & set(_imported_modules(source))
    ]
    assert importers == []
