"""Web view: a WSGI application that shows, edits and imports transactions as HTML."""

import csv
import dataclasses
import datetime
import re
from collections.abc import Callable, Iterable
from decimal import Decimal
from email.parser import BytesParser
from email.policy import HTTP
from html import escape
from http import HTTPStatus
from typing import NamedTuple
from urllib.parse import parse_qs
from wsgiref.types import StartResponse, WSGIApplication, WSGIEnvironment

from haushaltsbuch.formatting import (
    format_amount,
    format_cannot_read_file,
    format_csv_line_error,
    format_import_summary,
    format_percentage,
    format_transaction_action,
    is_year,
    parse_month,
    parse_transaction,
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
from haushaltsbuch.storage import (
    CsvParseResult,
    JsonStorage,
    UnknownTransactionId,
    parse_csv_transactions,
)

LIST_PATH = "/"
REPORT_PATH = "/report"
NEW_PATH = "/transactions/new"
IMPORT_PATH = "/import"
ALL_CATEGORIES = "all"
HTML_CONTENT_TYPE = "text/html; charset=utf-8"
MISSING_PERIOD_MESSAGE = "Missing period, expected YYYY-MM or YYYY"
TOTAL_PERCENTAGE = Decimal("100")
STYLE = "body { font-family: sans-serif; } .amount { text-align: right; }"
MAX_REQUEST_BYTES = 1024 * 1024
SUCCESS_ACTIONS = ("saved", "updated", "deleted")
IMPORTED_PARAMETER = "imported"
FORM_FIELDS = ("date", "amount", "category", "description")
FILE_FIELD = "file"
NO_HEADERS: tuple[tuple[str, str], ...] = ()


class Response(NamedTuple):
    """Status, HTML body and extra headers of an answer."""

    status: HTTPStatus
    html: str
    headers: tuple[tuple[str, str], ...] = NO_HEADERS


class _Request(NamedTuple):
    query: dict[str, str]
    content_type: str
    body: bytes
    transaction_id: int | None


Handler = Callable[[JsonStorage, _Request], Response]


def create_app(storage: JsonStorage) -> WSGIApplication:
    """Create the WSGI application that shows and edits the transactions of the storage."""

    def app(environ: WSGIEnvironment, start_response: StartResponse) -> list[bytes]:
        path = environ["PATH_INFO"]
        route = _match_route(path)
        if route is None:
            return _respond(start_response, _message_page(HTTPStatus.NOT_FOUND, "Not found"))
        handlers, transaction_id = route
        method = environ["REQUEST_METHOD"]
        if method not in handlers:
            response = _message_page(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed")
            allow = ("Allow", ", ".join(handlers))
            return _respond(start_response, response._replace(headers=(allow,)))
        body = b""
        if method == "POST":
            rejection = _reject_post(environ, path)
            if rejection is not None:
                return _respond(start_response, rejection)
            body = environ["wsgi.input"].read(_content_length(environ))
        request = _Request(
            _first_values(environ["QUERY_STRING"]),
            environ.get("CONTENT_TYPE", ""),
            body,
            transaction_id,
        )
        return _respond(start_response, handlers[method](storage, request))

    return app


def _match_route(path: str) -> tuple[dict[str, Handler], int | None] | None:
    static_routes = {
        LIST_PATH: {"GET": _show_list},
        REPORT_PATH: {"GET": _show_report},
        NEW_PATH: {"GET": _show_new_form, "POST": _create_transaction},
        IMPORT_PATH: {"GET": _show_import_form, "POST": _import_csv},
    }
    if path in static_routes:
        return static_routes[path], None
    match = re.fullmatch(r"/transactions/([0-9]+)/(edit|delete)", path)
    if match is None:
        return None
    if match.group(2) == "edit":
        handlers = {"GET": _show_edit_form, "POST": _update_transaction}
    else:
        handlers = {"GET": _show_delete_page, "POST": _delete_transaction}
    return handlers, int(match.group(1))


def _reject_post(environ: WSGIEnvironment, path: str) -> Response | None:
    if _is_foreign_origin(environ):
        return _message_page(HTTPStatus.FORBIDDEN, "Forbidden")
    if _content_length(environ) > MAX_REQUEST_BYTES:
        if path == IMPORT_PATH:
            return _import_error_page(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "File too large (max 1 MB)"
            )
        return _message_page(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Request too large")
    return None


def _is_foreign_origin(environ: WSGIEnvironment) -> bool:
    origin = environ.get("HTTP_ORIGIN")
    return origin is not None and origin != "http://" + environ.get("HTTP_HOST", "")


def _content_length(environ: WSGIEnvironment) -> int:
    try:
        return max(int(environ.get("CONTENT_LENGTH") or 0), 0)
    except ValueError:
        return 0


def _first_values(query_string: str) -> dict[str, str]:
    parsed = parse_qs(query_string, keep_blank_values=True)
    return {name: values[0] for name, values in parsed.items()}


def _read_form(request: _Request) -> dict[str, str]:
    form = _first_values(request.body.decode("utf-8", errors="replace"))
    return {field: form.get(field, "") for field in FORM_FIELDS}


def _respond(start_response: StartResponse, response: Response) -> list[bytes]:
    body = response.html.encode("utf-8")
    headers = [
        ("Content-Type", HTML_CONTENT_TYPE),
        ("Content-Length", str(len(body))),
        *response.headers,
    ]
    start_response(f"{response.status.value} {response.status.phrase}", headers)
    return [body]


def _redirect(location: str) -> Response:
    return Response(HTTPStatus.SEE_OTHER, "", (("Location", location),))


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
        f'<a href="{NEW_PATH}">New transaction</a>\n'
        f'<a href="{IMPORT_PATH}">Import</a>\n'
        f'<form method="get" action="{REPORT_PATH}">'
        f'<input name="period" value="{escape(period)}">'
        '<button type="submit">Report</button></form></nav>'
    )


def _message_page(status: HTTPStatus, message: str, period: str = "") -> Response:
    return Response(status, _page(message, period, f"<h1>{message}</h1>"))


def _error_paragraph(message: object) -> str:
    return f'<p class="error">{escape(str(message))}</p>'


def _success_paragraph(message: str) -> str:
    return f'<p class="success">{escape(message)}</p>'


def _unknown_id_page(error: UnknownTransactionId) -> Response:
    return _message_page(HTTPStatus.NOT_FOUND, escape(str(error)))


def _show_list(storage: JsonStorage, request: _Request) -> Response:
    return _list_page(
        storage,
        request.query.get("month", ""),
        request.query.get("category", ""),
        _success_messages(request.query),
    )


def _success_messages(query: dict[str, str]) -> str:
    messages = []
    for action in SUCCESS_ACTIONS:
        if _is_number(query.get(action)):
            messages.append(format_transaction_action(int(query[action]), action))
    if _is_number(query.get(IMPORTED_PARAMETER)):
        messages.append(format_import_summary(int(query[IMPORTED_PARAMETER]), 0))
    return "\n".join(_success_paragraph(message) for message in messages)


def _is_number(text: str | None) -> bool:
    return text is not None and re.fullmatch("[0-9]+", text) is not None


def _list_page(
    storage: JsonStorage, month_text: str, category_text: str, success: str = ""
) -> Response:
    title = "Transactions"
    form = _filter_form(month_text, category_text)
    try:
        year, month = parse_month(month_text) if month_text else (None, None)
    except ValueError as error:
        return _list_error_page(form, error)
    all_transactions = storage.all()
    category = None if category_text in ("", ALL_CATEGORIES) else category_text
    try:
        transactions = filter_transactions(all_transactions, year, month, category)
    except ValueError as error:
        return _list_error_page(form, error)
    content = f"{success}\n{form}\n{_transactions_table(transactions)}"
    return Response(HTTPStatus.OK, _page(title, "", content))


def _list_error_page(form: str, error: ValueError) -> Response:
    content = f"{form}\n{_error_paragraph(error)}"
    return Response(HTTPStatus.BAD_REQUEST, _page("Transactions", "", content))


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


def _transactions_table(transactions: list[Transaction], with_actions: bool = True) -> str:
    if not transactions:
        return "<p>No transactions found.</p>"
    header = (
        "<tr><th>ID</th><th>Date</th><th>Category</th>"
        '<th class="amount">Amount</th><th>Description</th>'
        + ("<th>Actions</th>" if with_actions else "")
        + "</tr>"
    )
    rows = "\n".join(_transaction_row(transaction, with_actions) for transaction in transactions)
    return f"<table>\n{header}\n{rows}\n</table>"


def _transaction_row(transaction: Transaction, with_actions: bool) -> str:
    actions = ""
    if with_actions:
        base = f"/transactions/{transaction.id}"
        actions = f'<td><a href="{base}/edit">Edit</a> <a href="{base}/delete">Delete</a></td>'
    return (
        f"<tr><td>{transaction.id}</td>"
        f"<td>{transaction.date.isoformat()}</td>"
        f"<td>{escape(transaction.category)}</td>"
        f"{_amount_cell(format_amount(transaction.amount))}"
        f"<td>{escape(transaction.description)}</td>{actions}</tr>"
    )


def _amount_cell(text: str) -> str:
    return f'<td class="amount">{text}</td>'


def _transaction_form_page(
    title: str, action: str, values: dict[str, str], error: object | None = None
) -> Response:
    status = HTTPStatus.OK if error is None else HTTPStatus.BAD_REQUEST
    error_html = "" if error is None else _error_paragraph(f"Error: {error}")
    form = _transaction_form(action, values)
    return Response(status, _page(title, "", f"<h1>{title}</h1>\n{error_html}\n{form}"))


def _transaction_form(action: str, values: dict[str, str]) -> str:
    options = "".join(_option(value, value == values["category"]) for value in sorted(CATEGORIES))
    return (
        f'<form method="post" action="{action}">'
        f'<input type="date" name="date" value="{escape(values["date"])}">'
        f'<input name="amount" value="{escape(values["amount"])}">'
        f'<select name="category">{options}</select>'
        f'<input name="description" value="{escape(values["description"])}">'
        '<button type="submit">Save</button></form>'
    )


def _form_values(transaction: Transaction) -> dict[str, str]:
    return {
        "date": transaction.date.isoformat(),
        "amount": str(transaction.amount),
        "category": transaction.category,
        "description": transaction.description,
    }


def _show_new_form(storage: JsonStorage, request: _Request) -> Response:
    values = {
        "date": datetime.date.today().isoformat(),
        "amount": "",
        "category": "",
        "description": "",
    }
    return _transaction_form_page("New transaction", NEW_PATH, values)


def _create_transaction(storage: JsonStorage, request: _Request) -> Response:
    values = _read_form(request)
    try:
        transaction = parse_transaction(*(values[field] for field in FORM_FIELDS))
    except ValueError as error:
        return _transaction_form_page("New transaction", NEW_PATH, values, error)
    saved = storage.add(transaction)
    return _redirect(f"{LIST_PATH}?saved={saved.id}")


def _show_edit_form(storage: JsonStorage, request: _Request) -> Response:
    try:
        existing = storage.get(request.transaction_id)
    except UnknownTransactionId as error:
        return _unknown_id_page(error)
    action = f"/transactions/{existing.id}/edit"
    return _transaction_form_page(f"Edit transaction {existing.id}", action, _form_values(existing))


def _update_transaction(storage: JsonStorage, request: _Request) -> Response:
    try:
        existing = storage.get(request.transaction_id)
    except UnknownTransactionId as error:
        return _unknown_id_page(error)
    values = _read_form(request)
    try:
        parsed = parse_transaction(*(values[field] for field in FORM_FIELDS))
    except ValueError as error:
        action = f"/transactions/{existing.id}/edit"
        return _transaction_form_page(f"Edit transaction {existing.id}", action, values, error)
    storage.update(dataclasses.replace(parsed, id=existing.id))
    return _redirect(f"{LIST_PATH}?updated={existing.id}")


def _show_delete_page(storage: JsonStorage, request: _Request) -> Response:
    try:
        existing = storage.get(request.transaction_id)
    except UnknownTransactionId as error:
        return _unknown_id_page(error)
    title = f"Delete transaction {existing.id}"
    content = (
        f"<h1>{title}</h1>\n{_transactions_table([existing], with_actions=False)}\n"
        f'<form method="post" action="/transactions/{existing.id}/delete">'
        '<button type="submit">Delete</button></form>\n'
        f'<a href="{LIST_PATH}">Cancel</a>'
    )
    return Response(HTTPStatus.OK, _page(title, "", content))


def _delete_transaction(storage: JsonStorage, request: _Request) -> Response:
    try:
        deleted = storage.delete(request.transaction_id)
    except UnknownTransactionId as error:
        return _unknown_id_page(error)
    return _redirect(f"{LIST_PATH}?deleted={deleted.id}")


def _import_form() -> str:
    return (
        f'<form method="post" action="{IMPORT_PATH}" enctype="multipart/form-data">'
        f'<input type="file" name="{FILE_FIELD}">'
        '<button type="submit">Import</button></form>'
    )


def _show_import_form(storage: JsonStorage, request: _Request) -> Response:
    return Response(HTTPStatus.OK, _page("Import", "", f"<h1>Import</h1>\n{_import_form()}"))


def _import_error_page(status: HTTPStatus, message: object) -> Response:
    content = f"<h1>Import</h1>\n{_error_paragraph(f'Error: {message}')}\n{_import_form()}"
    return Response(status, _page("Import", "", content))


def _read_uploaded_file(request: _Request) -> tuple[str, bytes] | None:
    raw_message = f"Content-Type: {request.content_type}\r\n\r\n".encode() + request.body
    message = BytesParser(policy=HTTP).parsebytes(raw_message)
    if not message.is_multipart():
        return None
    for part in message.iter_parts():
        file_name = part.get_filename()
        if part.get_param("name", header="content-disposition") == FILE_FIELD and file_name:
            return file_name, part.get_payload(decode=True)
    return None


def _import_csv(storage: JsonStorage, request: _Request) -> Response:
    upload = _read_uploaded_file(request)
    if upload is None:
        return _import_error_page(HTTPStatus.BAD_REQUEST, "No file selected")
    file_name, content = upload
    cannot_read = _import_error_page(HTTPStatus.BAD_REQUEST, format_cannot_read_file(file_name))
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return cannot_read
    try:
        result = parse_csv_transactions(text)
    except csv.Error:
        return cannot_read
    except ValueError as error:
        return _import_error_page(HTTPStatus.BAD_REQUEST, error)
    storage.add_all(result.transactions)
    if not result.errors:
        return _redirect(f"{LIST_PATH}?{IMPORTED_PARAMETER}={len(result.transactions)}")
    return Response(HTTPStatus.OK, _page("Import", "", _import_result_html(result)))


def _import_result_html(result: CsvParseResult) -> str:
    messages = (
        format_csv_line_error(line_error.line_number, line_error.reason)
        for line_error in result.errors
    )
    errors = "\n".join(_error_paragraph(f"Error: {message}") for message in messages)
    summary = format_import_summary(len(result.transactions), len(result.errors))
    return f'{errors}\n<p>{summary}</p>\n<a href="{LIST_PATH}">Back to transactions</a>'


def _show_report(storage: JsonStorage, request: _Request) -> Response:
    return _report_page(storage, request.query.get("period", ""))


def _report_page(storage: JsonStorage, period: str) -> Response:
    if not period:
        return _report_error_page(period, MISSING_PERIOD_MESSAGE)
    try:
        content_builder = _yearly_report_builder if is_year(period) else _monthly_report_builder
        build_content = content_builder(period)
    except ValueError as error:
        return _report_error_page(period, error)
    return Response(
        HTTPStatus.OK, _page(f"Report {period}", period, build_content(storage.all()))
    )


def _report_error_page(period: str, message: object) -> Response:
    return Response(HTTPStatus.BAD_REQUEST, _page("Report", period, _error_paragraph(message)))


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
