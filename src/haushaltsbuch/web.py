"""Read-only web view: a WSGI application that renders transactions and reports as HTML."""

from collections.abc import Callable, Iterable
from decimal import Decimal
from html import escape
from http import HTTPStatus
from urllib.parse import parse_qs
from wsgiref.types import StartResponse, WSGIApplication, WSGIEnvironment

from haushaltsbuch.formatting import (
    format_amount,
    format_percentage,
    is_year,
    parse_month,
    parse_year,
)
from haushaltsbuch.models import CATEGORIES, Transaction
from haushaltsbuch.reports import (
    Balance,
    filter_transactions,
    monthly_balance,
    monthly_expense_report,
    yearly_report,
)
from haushaltsbuch.storage import JsonStorage

LIST_PATH = "/"
REPORT_PATH = "/report"
ALL_CATEGORIES = "all"
ALLOWED_METHOD = "GET"
HTML_CONTENT_TYPE = "text/html; charset=utf-8"
MISSING_PERIOD_MESSAGE = "Missing period, expected YYYY-MM or YYYY"
TOTAL_PERCENTAGE = Decimal("100")
STYLE = "body { font-family: sans-serif; } .amount { text-align: right; }"

Response = tuple[HTTPStatus, str]


def create_app(storage: JsonStorage) -> WSGIApplication:
    """Create the WSGI application that shows the transactions of the storage."""

    def app(environ: WSGIEnvironment, start_response: StartResponse) -> list[bytes]:
        path = environ["PATH_INFO"]
        if path not in (LIST_PATH, REPORT_PATH):
            return _respond(start_response, _message_page(HTTPStatus.NOT_FOUND, "Not found"))
        if environ["REQUEST_METHOD"] != ALLOWED_METHOD:
            response = _message_page(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed")
            return _respond(start_response, response, [("Allow", ALLOWED_METHOD)])
        query = _first_values(environ["QUERY_STRING"])
        if path == LIST_PATH:
            response = _list_page(storage, query.get("month", ""), query.get("category", ""))
        else:
            response = _report_page(storage, query.get("period", ""))
        return _respond(start_response, response)

    return app


def _first_values(query_string: str) -> dict[str, str]:
    parsed = parse_qs(query_string, keep_blank_values=True)
    return {name: values[0] for name, values in parsed.items()}


def _respond(
    start_response: StartResponse,
    response: Response,
    extra_headers: Iterable[tuple[str, str]] = (),
) -> list[bytes]:
    status, html = response
    body = html.encode("utf-8")
    headers = [
        ("Content-Type", HTML_CONTENT_TYPE),
        ("Content-Length", str(len(body))),
        *extra_headers,
    ]
    start_response(f"{status.value} {status.phrase}", headers)
    return [body]


def _page(title: str, period: str, content: str) -> str:
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        f'<head><meta charset="utf-8"><title>{title}</title><style>{STYLE}</style></head>\n'
        f"<body>\n{_navigation(period)}\n{content}\n</body>\n</html>\n"
    )


def _navigation(period: str) -> str:
    return (
        f'<nav><a href="{LIST_PATH}">Transactions</a>\n'
        f'<form method="get" action="{REPORT_PATH}">'
        f'<input name="period" value="{escape(period)}">'
        '<button type="submit">Report</button></form></nav>'
    )


def _message_page(status: HTTPStatus, message: str, period: str = "") -> Response:
    return status, _page(message, period, f"<h1>{message}</h1>")


def _error_paragraph(message: object) -> str:
    return f'<p class="error">{escape(str(message))}</p>'


def _list_page(storage: JsonStorage, month_text: str, category_text: str) -> Response:
    title = "Transactions"
    form = _filter_form(month_text, category_text)
    try:
        year, month = parse_month(month_text) if month_text else (None, None)
    except ValueError as error:
        return HTTPStatus.BAD_REQUEST, _page(title, "", f"{form}\n{_error_paragraph(error)}")
    all_transactions = storage.all()
    category = None if category_text in ("", ALL_CATEGORIES) else category_text
    try:
        transactions = filter_transactions(all_transactions, year, month, category)
    except ValueError as error:
        return HTTPStatus.BAD_REQUEST, _page(title, "", f"{form}\n{_error_paragraph(error)}")
    return HTTPStatus.OK, _page(title, "", f"{form}\n{_transactions_table(transactions)}")


def _filter_form(month: str, category: str) -> str:
    options = "".join(
        _option(value, value == category) for value in [ALL_CATEGORIES, *sorted(CATEGORIES)]
    )
    return (
        f'<form method="get" action="{LIST_PATH}">'
        f'<input name="month" value="{escape(month)}">'
        f'<select name="category">{options}</select>'
        '<button type="submit">Filter</button></form>'
    )


def _option(value: str, selected: bool) -> str:
    selected_attribute = " selected" if selected and value != ALL_CATEGORIES else ""
    return f'<option value="{value}"{selected_attribute}>{value}</option>'


def _transactions_table(transactions: list[Transaction]) -> str:
    if not transactions:
        return "<p>No transactions found.</p>"
    header = (
        "<tr><th>ID</th><th>Date</th><th>Category</th>"
        '<th class="amount">Amount</th><th>Description</th></tr>'
    )
    rows = "\n".join(_transaction_row(transaction) for transaction in transactions)
    return f"<table>\n{header}\n{rows}\n</table>"


def _transaction_row(transaction: Transaction) -> str:
    return (
        f"<tr><td>{transaction.id}</td>"
        f"<td>{transaction.date.isoformat()}</td>"
        f"<td>{escape(transaction.category)}</td>"
        f"{_amount_cell(format_amount(transaction.amount))}"
        f"<td>{escape(transaction.description)}</td></tr>"
    )


def _amount_cell(text: str) -> str:
    return f'<td class="amount">{text}</td>'


def _report_page(storage: JsonStorage, period: str) -> Response:
    if not period:
        return _report_error_page(period, MISSING_PERIOD_MESSAGE)
    try:
        content_builder = _yearly_report_builder if is_year(period) else _monthly_report_builder
        build_content = content_builder(period)
    except ValueError as error:
        return _report_error_page(period, error)
    return HTTPStatus.OK, _page(f"Report {period}", period, build_content(storage.all()))


def _report_error_page(period: str, message: object) -> Response:
    return HTTPStatus.BAD_REQUEST, _page("Report", period, _error_paragraph(message))


def _yearly_report_builder(period: str) -> Callable[[list[Transaction]], str]:
    year = parse_year(period)
    return lambda transactions: _yearly_report_html(transactions, year)


def _monthly_report_builder(period: str) -> Callable[[list[Transaction]], str]:
    year, month = parse_month(period)
    return lambda transactions: _monthly_report_html(transactions, year, month)


def _table(rows: Iterable[str]) -> str:
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def _monthly_report_html(transactions: list[Transaction], year: int, month: int) -> str:
    label = f"{year:04}-{month:02}"
    balance = monthly_balance(transactions, year, month)
    if balance.is_empty:
        return f"<p>No transactions in {label}.</p>"
    report = monthly_expense_report(transactions, year, month)
    if report.rows:
        rows = [_expense_row(row.category, row.total, row.percentage) for row in report.rows]
        rows.append(_expense_row("Total", report.total, TOTAL_PERCENTAGE))
        expenses_html = _table(rows)
    else:
        expenses_html = "<p>No expenses.</p>"
    balance_html = _table(
        [
            _balance_row("Income", balance.income),
            _balance_row("Expenses", balance.expenses),
            _balance_row("Balance", balance.net),
        ]
    )
    return f"<h1>Report {label}</h1>\n{expenses_html}\n{balance_html}"


def _expense_row(label: str, total: Decimal, percentage: Decimal) -> str:
    return (
        f"<tr><td>{label}</td>{_amount_cell(format_amount(total))}"
        f"{_amount_cell(format_percentage(percentage))}</tr>"
    )


def _balance_row(label: str, amount: Decimal) -> str:
    return f"<tr><td>{label}</td>{_amount_cell(format_amount(amount))}</tr>"


def _yearly_report_html(transactions: list[Transaction], year: int) -> str:
    report = yearly_report(transactions, year)
    if report.total.is_empty:
        return f"<p>No transactions in {year:04}.</p>"
    header = (
        "<tr><th>Month</th>"
        + "".join(f'<th class="amount">{name}</th>' for name in ("Income", "Expenses", "Balance"))
        + "</tr>"
    )
    rows = [header]
    for monthly in report.months:
        label = f"{year:04}-{monthly.month:02}"
        link = f'<a href="{REPORT_PATH}?period={label}">{label}</a>'
        rows.append(_yearly_row(link, monthly.balance))
    rows.append(_yearly_row("Total", report.total))
    return f"<h1>Report {year:04}</h1>\n{_table(rows)}"


def _yearly_row(first_cell: str, balance: Balance) -> str:
    amounts = (balance.income, balance.expenses, balance.net)
    return f"<tr><td>{first_cell}</td>" + "".join(
        _amount_cell(format_amount(amount)) for amount in amounts
    ) + "</tr>"
