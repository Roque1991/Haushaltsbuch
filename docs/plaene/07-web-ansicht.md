# Plan: Aufgabe 07 – Web-Ansicht (nur lesen)

## Ziel
Buchungsliste, Monats- und Jahresbericht werden zusätzlich als HTML-Seiten über einen lokalen WSGI-Server (`haushaltsbuch serve`) angezeigt. WSGI ist die Standardschnittstelle zwischen Python-Webserver und Anwendung. Damit `web` die Formatierung nicht doppelt enthält oder `cli` importieren muss, ziehen Formatierung und Parsen von Monat und Jahr in ein neues Modul `formatting.py`, das `cli` und `web` gemeinsam nutzen.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `docs/architektur.md` | – | geändert (Orchestrator, **vor** jedem Code) | neue Schichtenfolge, Module `formatting`/`web`, erweiterte Ein-/Ausgabe- und Fehlerregeln (Wortlaut unten) |
| `.claude/rules/cli.md` | – | geändert (Orchestrator) | `format_amount` liegt in `formatting.py` (Wortlaut unten) |
| `src/haushaltsbuch/formatting.py` | formatting | neu | `format_amount`, `format_percentage`, `parse_month`, `is_year`, `parse_year` (umgezogen aus `cli.py:177-195`, `cli.py:210-223`) |
| `src/haushaltsbuch/web.py` | web | neu | `create_app(storage)`, Routing, HTML-Erzeugung, HTTP-Status |
| `src/haushaltsbuch/cli.py` | cli | geändert | Funktionen aus `cli.py:177-223` löschen und aus `formatting` importieren; Befehl `serve` in `_build_parser` (`cli.py:35`), neue Funktion `_serve`, Verteilung in `main` (`cli.py:316`), Docstring in `cli.py:1` |
| `tests/test_formatting.py` | Test | neu | umgezogene Tests aus `tests/test_cli.py:79-97`, Parse-Tests, Import-Test |
| `tests/test_web.py` | Test | neu | App direkt aufrufen, ohne Server |
| `tests/test_cli.py` | Test | geändert | `tests/test_cli.py:79-97` entfernen; `serve`-Tests mit gepatchtem `make_server` |

## Neue Funktionen mit Signatur
- `formatting.format_amount(amount: Decimal) -> str`: unverändert aus `cli.py:177` übernommen (`-1.234,50 €`).
- `formatting.format_percentage(percentage: Decimal) -> str`: unverändert aus `cli.py:182` übernommen (`72,0 %`).
- `formatting.parse_month(text: str) -> tuple[int, int]`: bisher `_parse_month` (`cli.py:186`); wirft `ValueError("Invalid month '<text>', expected YYYY-MM")`.
- `formatting.is_year(text: str) -> bool`: bisher `_is_year` (`cli.py:210`); prüft auf genau vier Ziffern.
- `formatting.parse_year(text: str) -> int`: bisher `_parse_year` (`cli.py:214`); wirft `ValueError("Invalid year '<text>', expected YYYY")`.
- `web.create_app(storage: JsonStorage) -> wsgiref.types.WSGIApplication`: gibt die WSGI-Anwendung zurück, die `GET /` und `GET /report` bedient.
- `cli._serve(storage: JsonStorage, args: argparse.Namespace) -> int`: prüft den Port, startet `make_server(HOST, port, create_app(storage))` mit `serve_forever()` und gibt bei Strg+C `Server stopped.` aus.

Private Hilfsfunktionen in `web.py` (Namen sind Vorschläge): `_page(title, body) -> str`, `_navigation(period: str) -> str`, `_filter_form(month: str, category: str) -> str`, `_transactions_table(transactions) -> str`, `_monthly_report_html(...)`, `_yearly_report_html(...)`, `_respond(start_response, status, html, extra_headers=()) -> list[bytes]`.

### Vertrag für das HTML (verbindlich für Tester und Entwickler)
Die Tests prüfen nur die folgenden Bruchstücke, nicht die ganze Seite. Leerzeichen und Zeilenumbrüche zwischen Tags gehören nicht zum Vertrag, innerhalb der genannten Bruchstücke aber schon.
- **Gerüst:** Die Seite beginnt mit `<!DOCTYPE html>` und enthält `<html lang="en">`, `<meta charset="utf-8">`, `<title>…</title>` sowie genau einen `<style>`-Block mit der Regel `.amount { text-align: right; }`. Kein `<script`, kein `<link`, kein `src=`, keine Adresse mit `http://` oder `https://`.
- **Titel:** Liste `Transactions`; Bericht `Report 2026-03` bzw. `Report 2026`; Bericht mit Fehler `Report`; 404 `Not found`; 405 `Method not allowed`.
- **Navigation auf jeder Seite:** `<a href="/">Transactions</a>` und `<form method="get" action="/report">` mit `<input name="period" value="…">`. Auf Berichtsseiten steht dort der übergebene `period`, maskiert; sonst bleibt der Wert leer.
- **Filterformular der Liste:** `<form method="get" action="/">` mit `<input name="month" value="…">` und `<select name="category">`. Die Auswahl enthält `<option value="all">all</option>` und danach `sorted(CATEGORIES)`; die gewählte Option trägt `selected`.
- **Tabelle der Liste:** Kopfzeile `<th>ID</th><th>Date</th><th>Category</th><th class="amount">Amount</th><th>Description</th>`. Jeder Betrag steht als `<td class="amount">-12,50 €</td>`, jeder Prozentwert als `<td class="amount">72,0 %</td>`.
- **Meldungen:** `<p>No transactions found.</p>`, `<p>No transactions in 2026-03.</p>`, `<p>No transactions in 2026.</p>`, `<p>No expenses.</p>`. Fehler erscheinen als `<p class="error">MELDUNG</p>`, ohne das Präfix `Error: `.
- **Monatsbericht:** `<h1>Report 2026-03</h1>`. Je Kategorie eine Zeile `<td>rent</td><td class="amount">-900,00 €</td><td class="amount">72,0 %</td>`, danach `Total` mit `100,0 %`. Darunter die Zeilen `Income`, `Expenses` und `Balance` als `<td>Income</td><td class="amount">…</td>`.
- **Jahresbericht:** `<h1>Report 2026</h1>`, Spalten `Month`/`Income`/`Expenses`/`Balance`. Jeder Monat steht als `<td><a href="/report?period=2026-03">2026-03</a></td>`, danach drei Betragszellen; am Ende die Zeile `Total`.
- **Escaping:** Alle Benutzerwerte laufen durch `html.escape(value)` mit Standard `quote=True`. Dadurch wird `'` zu `&#x27;` und `"` zu `&quot;`. Tests vergleichen deshalb gegen `html.escape(message)`, nicht gegen den Rohtext.
- **Antwort:** Header `Content-Type: text/html; charset=utf-8` und `Content-Length`; der Körper ist UTF-8. Status `200 OK`, `400 Bad Request`, `404 Not Found`, `405 Method Not Allowed`; 405 zusätzlich mit `Allow: GET`.

### Ablauf in `web.py`
1. Ist `PATH_INFO` weder `/` noch `/report`, antwortet die App mit 404.
2. Ist `REQUEST_METHOD` nicht `GET`, antwortet sie mit 405.
3. Query-Parameter liest sie mit `urllib.parse.parse_qs(..., keep_blank_values=True)`; gilt ein Parameter mehrfach, zählt der erste Wert.
4. **Liste:** `month` leer heißt kein Filter, sonst `parse_month` in einem `try`. `storage.all()` steht außerhalb jedes `try`. Danach folgt `filter_transactions` (`reports.py:70`) in einem `try`, der `ValueError` abfängt; das gilt für eine unbekannte Kategorie. `category` leer oder `all` heißt kein Filter.
5. **Bericht:** `period` fehlt oder ist leer: 400 mit `Missing period, expected YYYY-MM or YYYY`. `is_year` entscheidet zwischen `parse_year` und `parse_month`, wie in `cli.py:226-229`. `storage.all()` steht außerhalb des `try`. Die Werte kommen aus `monthly_balance` und `monthly_expense_report` bzw. `yearly_report` (`reports.py:102`, `reports.py:143`, `reports.py:153`). Ein leerer Bericht prüft `balance.is_empty` bzw. `report.total.is_empty`, wie in `cli.py:239` und `cli.py:268`.

### Ablauf in `cli._serve`
- Konstanten: `HOST = "127.0.0.1"`, `DEFAULT_PORT = 8000`, `MIN_PORT = 1`, `MAX_PORT = 65535`.
- Parser: `serve` mit `--port`, `type=int`, `default=DEFAULT_PORT`.
- `from wsgiref.simple_server import make_server` steht auf Modulebene, damit Tests `monkeypatch.setattr(cli, "make_server", fake)` nutzen können.
- Der Port wird **vor** `make_server` geprüft. Liegt er außerhalb des Bereichs, gibt `_print_error(f"Invalid port '{port}', expected 1-65535")` eine Meldung aus.
- `make_server` steht in `try … except OSError`, im Fehlerfall `_print_error(f"Cannot start server on port {port}")`.
- Danach folgt `print(f"Serving on http://{HOST}:{port}/ (press Ctrl+C to stop)", flush=True)`.
- `serve_forever()` steht in `try … except KeyboardInterrupt`, dort `print("Server stopped.")`, mit `finally: server.server_close()`. Rückgabe `EXIT_OK`.

## Testfälle
| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| test_formatting.py | test_format_amount_edge_cases (umgezogen, parametrisiert) | Grenzfälle wie `-1.234.567,89 €` | 3, 15 |
| test_formatting.py | test_format_amount_uses_german_separators_and_euro_sign (umgezogen) | Trennzeichen und `€` | 3 |
| test_formatting.py | test_format_percentage_uses_comma_and_space (umgezogen) | `72,0 %` | 3 |
| test_formatting.py | test_parse_month_returns_year_and_month | `"2026-03"` ergibt `(2026, 3)` | 3 |
| test_formatting.py | test_parse_month_rejects_invalid_text (param. `2026-3`, `2026-13`, `march`, `0000-01`) | `ValueError` mit genauer Meldung | 3 |
| test_formatting.py | test_is_year_accepts_only_four_digits (param.) | `2026` wahr; `202`, `2026-03` falsch | 3 |
| test_formatting.py | test_parse_year_returns_year | `"2026"` ergibt `2026` | 3 |
| test_formatting.py | test_parse_year_rejects_year_0000 | `Invalid year '0000', expected YYYY` | 3 |
| test_formatting.py | test_formatting_imports_only_stdlib_and_models | AST-Prüfung wie `tests/test_storage.py:196` | 26 |
| test_cli.py | test_cli_uses_format_amount_from_formatting | `cli.format_amount is formatting.format_amount` | 3 |
| test_cli.py | bestehende `list`-/`report`-Tests unverändert | Verhalten der CLI bleibt gleich | 3 |
| test_cli.py | test_serve_binds_to_localhost_with_given_port | Fake erhält `("127.0.0.1", 8123, app)` | 4, 21 |
| test_cli.py | test_serve_uses_default_port_8000 | ohne `--port` gilt 8000 | 4 |
| test_cli.py | test_serve_passes_wsgi_app_to_server | übergebene App ist aufrufbar | 21 |
| test_cli.py | test_serve_has_no_host_option | `serve --host x` endet mit `SystemExit` 2 | 4 |
| test_cli.py | test_serve_prints_start_and_stop_messages | stdout lautet genau `Serving on http://127.0.0.1:8123/ (press Ctrl+C to stop)\nServer stopped.\n` | 5 |
| test_cli.py | test_serve_returns_exit_code_0_after_ctrl_c | Rückgabe 0 | 5 |
| test_cli.py | test_serve_closes_server_after_ctrl_c | `server_close` wurde aufgerufen | 5 |
| test_cli.py | test_serve_port_in_use_returns_exit_code_1 | Fake wirft `OSError`: stderr `Error: Cannot start server on port 8123\n`, stdout leer, Rückgabe 1 | 6 |
| test_cli.py | test_serve_invalid_port_returns_exit_code_1 (param. `0`, `65536`) | genaue Meldung, Rückgabe 1, `make_server` nicht aufgerufen | 6 |
| test_cli.py | test_serve_non_numeric_port_exits_with_code_2 | `--port abc` endet mit `SystemExit` 2 | 6 |
| test_web.py | test_list_shows_all_transactions_sorted_by_date_then_id | Reihenfolge der IDs 5, 1, 2, 3, 4 (Beispiel aus `tests/test_cli.py:507`) | 8 |
| test_web.py | test_list_shows_column_headers | `<th>`-Kopfzeile laut Vertrag | 8 |
| test_web.py | test_list_amounts_are_formatted_and_right_aligned | `<td class="amount">-12,50 €</td>` und CSS-Regel | 15 |
| test_web.py | test_list_filtered_by_month | nur Buchungen aus 2026-03 | 8 |
| test_web.py | test_list_filtered_by_category | nur `groceries` | 8 |
| test_web.py | test_list_filtered_by_month_and_category | nur ID 2 | 8 |
| test_web.py | test_list_empty_parameters_mean_no_filter | `?month=&category=` zeigt alle | 8 |
| test_web.py | test_list_category_all_means_no_filter | `?category=all` zeigt alle | 8 |
| test_web.py | test_list_form_offers_all_categories_and_all | eine Option je Kategorie aus `CATEGORIES` sowie `all` | 8 |
| test_web.py | test_list_form_keeps_selected_filter_values | `value="2026-03"` und `selected` an der gewählten Kategorie | 8 |
| test_web.py | test_list_without_matches_shows_no_transactions_found | Meldung, Status 200 | 9 |
| test_web.py | test_list_missing_file_shows_no_transactions_found | keine Datei vorhanden: Meldung, Datei wird nicht angelegt | 9 |
| test_web.py | test_list_invalid_month_returns_400_with_message_and_form (param. `2026-13`, `march`, `0000-01`) | 400, maskierte Meldung, Formular vorhanden | 10 |
| test_web.py | test_list_unknown_category_returns_400_with_message | 400, `unknown category 'hobby'` (maskiert) | 10 |
| test_web.py | test_monthly_report_shows_categories_total_and_balance | Zeilen und Werte wie `EXAMPLE_REPORT` (`tests/test_cli.py:40`) | 11 |
| test_web.py | test_monthly_report_without_transactions_shows_message | `No transactions in 2026-03.` | 11 |
| test_web.py | test_monthly_report_with_only_income_shows_no_expenses | `No expenses.` und Saldo | 11 |
| test_web.py | test_yearly_report_shows_months_and_total | zwölf Monatszeilen und `Total` mit den Werten aus `tests/test_cli.py:56` | 12 |
| test_web.py | test_yearly_report_links_each_month_to_monthly_report | zwölf Links `/report?period=2026-MM` | 12 |
| test_web.py | test_yearly_report_without_transactions_shows_message | `No transactions in 2026.` | 12 |
| test_web.py | test_report_invalid_period_returns_400_with_cli_message (param. `2026-13` und `202` mit der Monatsmeldung, `0000` mit der Jahresmeldung) | 400 mit derselben Meldung wie die CLI | 13 |
| test_web.py | test_report_missing_period_returns_400 (param. `""`, `"period="`) | `Missing period, expected YYYY-MM or YYYY` | 13 |
| test_web.py | test_every_page_has_navigation (param. `/`, Monatsbericht, Jahresbericht, 400, 404) | Link `/` und Formular `/report` mit `period` | 14 |
| test_web.py | test_report_amounts_and_percentages_are_right_aligned | `class="amount"` an Betrags- und Prozentzellen | 15 |
| test_web.py | test_unknown_path_returns_404 | Status 404 und `Not found` | 16 |
| test_web.py | test_post_returns_405_with_allow_header (param. `/`, `/report`) | Status 405 und `Allow: GET` | 16 |
| test_web.py | test_every_response_is_utf8_html (param. 200/400/404/405) | `Content-Type: text/html; charset=utf-8` | 17 |
| test_web.py | test_every_page_is_html5_with_title | Doctype, `lang="en"`, `<title>` | 17 |
| test_web.py | test_pages_have_no_script_and_no_external_resources | kein `<script`, `<link`, `src=`, `http` | 17 |
| test_web.py | test_description_is_escaped (param. `<script>alert(1)</script>`, `"&'`) | maskierte Form enthalten, Rohtext nicht | 18 |
| test_web.py | test_invalid_month_in_query_is_escaped_in_form_and_message | `?month=<b>x</b>` erscheint nur maskiert | 18 |
| test_web.py | test_unknown_category_in_query_is_escaped | `?category=<i>` erscheint nur maskiert | 18 |
| test_web.py | test_period_in_query_is_escaped_in_navigation_and_message | `?period="><b>` erscheint nur maskiert | 18 |
| test_web.py | test_app_reads_transactions_on_every_request | Buchung nach der ersten Anfrage ergänzen; zweite Anfrage zeigt sie | 7 |
| test_web.py | test_app_does_not_catch_corrupt_file_error | doppelte IDs in der Datei lösen `pytest.raises(ValueError)` aus | 19 |
| test_web.py | test_app_writes_nothing_to_stdout | `capsys.readouterr().out == ""` | 1 |
| test_web.py | test_web_does_not_call_print | AST-Prüfung wie `tests/test_reports.py:151` | 1 |
| test_web.py | test_web_imports_only_stdlib_and_lower_layers | erlaubt: Standardbibliothek, `models`, `storage`, `reports`, `formatting` | 1, 22 |
| test_web.py | test_web_does_not_import_cli | AST-Prüfung | 26 |
| test_web.py | test_only_cli_imports_web | alle `*.py` im Paket außer `cli.py` | 26 |

Hilfsfunktion in `test_web.py`: `call_app(app, path="/", query="", method="GET") -> tuple[str, dict[str, str], str]`. Sie baut `environ` mit `PATH_INFO`, `QUERY_STRING` und `REQUEST_METHOD` und ruft danach `wsgiref.util.setup_testing_defaults(environ)` auf. Ein `start_response` hält Status und Header fest; der Körper wird als UTF-8 dekodiert. Die Daten liegen in `tmp_path` und werden über `JsonStorage.add` angelegt.

Fake-Server für `test_cli.py`: Er hält `host`, `port` und `app` fest. `serve_forever()` wirft `KeyboardInterrupt`, `server_close()` merkt sich den Aufruf.

## Reihenfolge (TDD)
0. Der Orchestrator überträgt die Änderungen an `docs/architektur.md` und `.claude/rules/cli.md`, bevor es Code gibt.
1. `tests/test_formatting.py` mit den umgezogenen und den Parse-Tests ist rot, weil das Modul fehlt → `formatting.py` durch Verschieben anlegen; `cli.py` importiert von dort und löscht seine Kopien; `tests/test_cli.py:79-97` entfernen. `test_cli_uses_format_amount_from_formatting` und alle bisherigen CLI-Tests werden grün.
2. `test_formatting_imports_only_stdlib_and_models` → ist sofort grün, wenn `formatting.py` nur `datetime`, `re` und `decimal` importiert (Absicherungstest).
3. `test_every_response_is_utf8_html` und `test_every_page_is_html5_with_title` für `/` → `create_app` mit `_page` und `_respond`.
4. Tests zu Spalten, Sortierung und Rechtsbündigkeit der Liste → `_transactions_table` mit `filter_transactions`.
5. Tests zu Filtern, `all`, leeren Parametern, Formular, leerem Ergebnis und fehlender Datei → `_filter_form`, Parameter lesen.
6. Tests mit Status 400 für Monat und Kategorie → `try`-Blöcke ohne Speicherzugriff, `<p class="error">`.
7. Escaping-Tests für Beschreibung und Query → `html.escape` an jeder Ausgabestelle.
8. Tests zum Monatsbericht (Inhalt, leerer Monat, nur Einnahmen) → `_monthly_report_html`.
9. Tests zum Jahresbericht (Inhalt, Links, leeres Jahr) → `_yearly_report_html`.
10. Tests zu ungültigem oder fehlendem `period` und zu dessen Escaping → Auswahl zwischen Monat und Jahr, Meldung für fehlenden Wert.
11. Navigation auf jeder Seite → `_navigation(period)`.
12. 404 und 405 mit Header `Allow` → Routing.
13. Neues Lesen je Anfrage, nicht abgefangene kaputte Datei, keine Ausgabe auf stdout → ist durch die Struktur meist schon grün; als Absicherung trotzdem schreiben.
14. Import- und AST-Tests für `web` → ist grün, wenn die Importe stimmen.
15. `serve`-Tests in `test_cli.py` → Parser-Eintrag, Konstanten, `_serve`, Verteilung in `main`.
16. Alle Tests und `ruff check` laufen grün.

## Architektur-Check
- **Schichten:** `formatting` importiert nur die Standardbibliothek (darf laut Kriterium auch `models`). `web` importiert `models`, `storage`, `reports` und `formatting`, aber nie `cli`. `cli` importiert `web` nur für `create_app`. Import-Tests sichern das ab. Weil das die bisherige Kette `models → storage → reports → cli` ändert, wird **zuerst** `docs/architektur.md` angepasst.
- **`reports` bleibt rein:** `web` übergibt `storage.all()` als Liste und rechnet nicht selbst (Kriterium 20).
- **Decimal:** Beträge bleiben `Decimal` und werden nur über `format_amount` zu Text; Testdaten entstehen aus Strings.
- **Fehler:** `parse_month` und `parse_year` werfen `ValueError` (Vorgabe „`ValueError` reicht“); `reports` prüft seine Parameter weiterhin selbst. `web` macht fachliche Eingabefehler zu Status 400, wie `cli` zu Exit-Code 1. Speicherzugriffe stehen nie in einem `try` mit `ValueError`, also führt eine kaputte Datei zu 500 und Traceback (Kriterium 19).
- **Ein- und Ausgabe:** `print`, `sys.exit` und `argparse` gibt es nur in `cli.py`; `web.py` gibt nur über `start_response` und den Rückgabewert aus.
- **Abhängigkeiten:** nur `wsgiref`, `html` und `urllib.parse` aus der Standardbibliothek; `[project] dependencies` bleibt leer.
- **Kategorien:** Das Formular liest `CATEGORIES`. `all` ist ein Wert nur für die Oberfläche und wird nicht als Kategorie gespeichert.
- **`Transaction`:** bleibt unverändert und unveränderlich.

## Änderung an docs/architektur.md

Abschnitt „Schichten und Importrichtung“ wird vollständig ersetzt durch:

````
## Schichten und Importrichtung

Der Code liegt im Paket `src/haushaltsbuch/` und ist in fünf Schichten geteilt; die oberste Schicht besteht aus zwei gleichrangigen Oberflächen:

```
models  →  storage  →  reports  →  formatting  →  cli | web
```

| Modul           | Aufgabe                                                                 | darf importieren                 |
|-----------------|-------------------------------------------------------------------------|----------------------------------|
| `models.py`     | Fachliche Datentypen (`Transaction`), Validierung, `InvalidTransaction` | nur Standardbibliothek           |
| `storage.py`    | Buchungen lesen und atomar schreiben (`JsonStorage`, `write_text_atomically`), IDs vergeben, Buchungen ändern und löschen (`UnknownTransactionId`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) | `models`                         |
| `reports.py`    | Auswertungen über Buchungen, z. B. Summen je Kategorie oder Monat       | `models`, bei Bedarf `storage`   |
| `formatting.py` | Beträge und Prozente formatieren (`format_amount`, `format_percentage`), Monats- und Jahresangaben lesen (`parse_month`, `is_year`, `parse_year`) | `models`, Standardbibliothek     |
| `cli.py`        | Kommandozeile: Argumente parsen, Ausgabe formatieren, Exit-Code setzen, Webserver starten (`serve`) | alle Schichten                   |
| `web.py`        | WSGI-App (`create_app`): Anfragen auswerten, HTML erzeugen, HTTP-Status setzen | `models`, `storage`, `reports`, `formatting` |

Regeln:

- Imports zeigen nur nach links, also von einer höheren Schicht zu einer tieferen. `models` kennt keine andere Schicht.
- `cli` und `web` sind gleichrangig. `web` importiert nie `cli`. `cli` importiert `web` nur, um den Server zu starten. Kein anderes Modul importiert `cli` oder `web`.
- Ein- und Ausgabe auf der Kommandozeile (`print`, `sys.exit`, `argparse`) gibt es nur in `cli.py`. HTTP-Ein- und -Ausgabe gibt es nur in `web.py`; `web.py` schreibt nichts auf `stdout`.
- Formatierung von Beträgen und Prozenten und das Lesen von Monats- und Jahresangaben stehen nur in `formatting.py` und werden von `cli` und `web` gemeinsam genutzt.
- `reports` rechnet nur. Am besten bekommt es eine Liste von `Transaction`-Objekten übergeben, statt selbst auf eine Datei zuzugreifen. So lässt es sich ohne Dateisystem testen.
- Zirkuläre Imports sind damit ausgeschlossen. Wer einen Import „nach rechts“ braucht, hat Code in der falschen Schicht.

Begründung für `formatting` und `web`: Eine zweite Oberfläche (Browser) soll dieselbe Fachlogik und dieselbe Formatierung nutzen wie die Kommandozeile. Ohne eigenes Modul müsste `web` entweder `cli` importieren (Import zwischen gleichrangigen Oberflächen) oder `format_amount` ein zweites Mal enthalten (doppelte Formatierung). Beides wird so vermieden.
````

Im Abschnitt „Fehlerbehandlung“ werden diese beiden Punkte ersetzt:

```
- Nur die Oberflächen fangen Fehler ab, die auf Benutzereingaben zurückgehen, also `InvalidTransaction`, ein ungültiges Datum, einen ungültigen Monat oder ein ungültiges Jahr, einen nicht lesbaren Betrag oder eine unbekannte Buchungs-ID (`UnknownTransactionId`). `cli.py` schreibt eine kurze Meldung `Error: …` nach `stderr` und gibt **Exit-Code 1** zurück. `web.py` antwortet mit Status **400** und zeigt dieselbe Meldung (HTML-maskiert) auf der Seite.
- Aufrufe von `storage` stehen in `cli.py` und `web.py` nie in einem `try`-Block, der `ValueError` abfängt, damit eine kaputte Datei nicht als Benutzerfehler gemeldet wird.
```

Der Punkt „Unerwartete Fehler …“ bekommt am Ende den Satz:

```
  In der Web-Ansicht fängt `web.py` sie ebenfalls nicht ab; der WSGI-Server antwortet mit Status 500 und schreibt den Traceback ins Log.
```

Neuer Abschnitt vor „Abhängigkeiten“:

```
## Web-Ansicht

- `haushaltsbuch serve` startet einen Server aus `wsgiref.simple_server`, der nur an `127.0.0.1` bindet; eine Option für den Host gibt es nicht. Zugriff aus dem Netz ist nicht vorgesehen.
- Die Web-Ansicht liest nur. Sie liest die Buchungen bei jeder Anfrage neu, sodass Änderungen über die Kommandozeile nach einem Neuladen sichtbar sind.
- Alle Benutzerdaten (Beschreibung, Kategorie, Werte aus Query-Parametern, Fehlermeldungen) werden vor der Ausgabe mit `html.escape` maskiert.
- Antworten sind HTML5 mit `Content-Type: text/html; charset=utf-8`. Kein JavaScript, keine externen Ressourcen; CSS nur inline in einem `<style>`-Block.
- Unbekannte Pfade ergeben 404, andere Methoden als `GET` ergeben 405 mit `Allow: GET`.
```

## Änderung an .claude/rules/cli.md

Frontmatter `paths` erweitern:

```
paths:
  - "src/haushaltsbuch/cli.py"
  - "src/haushaltsbuch/formatting.py"
```

Zeile 11 wird ersetzt durch:

```
- Diese Formatierung steht in genau einer Funktion (`format_amount(amount: Decimal) -> str`) in `formatting.py` und wird von `cli` und `web` überall verwendet, nie ein `f"{amount}"` direkt in der Ausgabe. Dasselbe gilt für `format_percentage` und das Lesen von Monat und Jahr (`parse_month`, `is_year`, `parse_year`); `cli.py` enthält davon keine eigene Kopie.
```

Zeile 25 wird ersetzt durch:

```
- `cli.py` parst nur Argumente, ruft `storage`/`reports`/`formatting` auf und formatiert die Ausgabe. Keine Fachlogik und keine Validierung, die `Transaction` schon macht. `web` importiert `cli.py` nur für `serve` (`create_app`), nie umgekehrt.
```

Im Abschnitt „Tests“ wird ergänzt:

```
- `serve` wird ohne echten Socket getestet: `make_server` wird in `cli` per `monkeypatch` ersetzt; dessen `serve_forever` wirft `KeyboardInterrupt`.
```

**Hinweis zu dieser Zeile:** Der Halbsatz „`web` importiert `cli.py` nur für `serve` (`create_app`), nie umgekehrt“ hat die Richtung vertauscht. Gemeint ist, und so soll der Orchestrator die Zeile übertragen: „`cli.py` importiert `web` nur für `serve` (`create_app`); `web` importiert nie `cli`.“

## Automatisch getroffene Entscheidungen
- **Offene Frage 1, `formatting.py`:** Das Modul wird wie in Kriterium 1 angelegt, weil nur so `web` weder `cli` importiert noch die Formatierung doppelt enthält.
- **Offene Frage 2, Adressen:** Es gelten Query-Parameter (`/report?period=…`), weil Formulare mit `GET` sie ohne JavaScript erzeugen.
- **Öffentliche Namen in `formatting`:** `parse_month`, `is_year` und `parse_year` sind ohne Unterstrich benannt, weil `cli` und `web` sie modulübergreifend nutzen.
- **Prüfreihenfolge:** Erst der Pfad (404), dann die Methode (405), weil 405 im HTTP-Sinn bedeutet, dass die Ressource existiert.
- **Leeres `period`:** `?period=` wird wie ein fehlender Wert behandelt (Meldung `Missing period…`), passend zu „leerer Parameter heißt kein Filter“ bei der Liste.
- **Fehleranzeige ohne Präfix `Error: `:** Die Seite zeigt nur die Meldung, wie im Beispiel der Aufgabe; Status 400 kennzeichnet den Fehler.
- **Fehler bei Kategorie:** Eine unbekannte Kategorie in der Liste ergibt 400 mit `unknown category '…'`, dieselbe Meldung wie in der CLI.
- **Navigationsfeld `period`:** Auf Berichtsseiten steht der übergebene Wert (maskiert) im Feld, damit Nutzer ihn korrigieren können.
- **Mehrfache Query-Parameter:** Es zählt der erste Wert; das ist die einfachste eindeutige Regel.
- **Port-Prüfung vor `make_server`:** Port 0 würde sonst einen zufälligen freien Port wählen, statt abgelehnt zu werden.
- **`flush=True` bei der Startmeldung:** Sonst bleibt die Meldung bei umgeleitetem stdout im Puffer, solange `serve_forever` läuft.
- **`server_close()` im `finally`:** Der Socket wird sauber freigegeben; die Tests prüfen das über den Fake.
- **Header `Content-Length`:** Er wird gesetzt, weil das wenig kostet und `wsgiref` die Länge sonst nicht kennt.
- **Typen aus `wsgiref.types`:** `WSGIApplication`, `WSGIEnvironment` und `StartResponse` gibt es seit Python 3.11 (Mindestversion), also keine eigene Typdefinition.
- **`paths` in `rules/cli.md` um `formatting.py` erweitert:** Die Formatregeln gelten für den Code, der jetzt dort steht.
- **Keine eigene Regeldatei `web.md`:** Die Aufgabe verlangt sie nicht; die Regeln für `web` stehen in `docs/architektur.md`.

## Risiken und offene Fragen
- **Escaping in Tests:** Wegen `html.escape(quote=True)` erscheint `'` als `&#x27;`. Tests müssen gegen `html.escape(meldung)` prüfen, sonst schlagen sie trotz richtiger Umsetzung fehl.
- **Vertauschte Richtung in Zeile 25 von `rules/cli.md`:** Der Orchestrator muss die korrigierte Fassung aus dem Hinweis übernehmen.
- **Log von `wsgiref`:** `WSGIRequestHandler` schreibt Zugriffsprotokolle nach `stderr`. Das kommt aus der Standardbibliothek, nicht aus `web.py`, und widerspricht der Regel nicht; beim Start fällt es aber auf.
- **Doku nachziehen:** `README.md` und `CHANGELOG.md` brauchen den Befehl `serve` und die Adressen; das übernimmt der `doku-schreiber`.
- **Zeichensatz in der Adresse:** `wsgiref` liefert `PATH_INFO` als Latin-1-dekodierten Text, und `parse_qs` ersetzt ungültiges UTF-8. Nicht-ASCII-Eingaben in Filtern führen deshalb höchstens zu 400, nie zu einem Absturz; ein Test dafür ist optional.
