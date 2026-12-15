# Plan: Aufgabe 08 – Web-Oberfläche bearbeiten

## Ziel
Die Web-Oberfläche kann jetzt auch schreiben: Buchungen anlegen, ändern und löschen und CSV-Dateien hochladen. Jeder erfolgreiche POST endet nach dem Muster Post/Redirect/Get (nach dem Absenden leitet der Server mit `303` auf eine GET-Seite weiter, sodass Neuladen nichts erneut sendet). Damit `web` und `cli` dieselbe Prüflogik und dieselben Meldungen nutzen, ziehen das Umwandeln von Eingabetexten in eine `Transaction` und die Import- und Erfolgsmeldungen von `cli.py` nach `formatting.py`.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `docs/architektur.md` | – | geändert (Orchestrator, **vor** jedem Code) | `formatting`/`web` in der Tabelle, Abschnitt „Web-Ansicht“ (schreibt jetzt), Fehlerregeln 404 und `parse_csv_transactions` (Wortlaut unten) |
| `.claude/rules/cli.md` | – | geändert (Orchestrator) | Zeile 12 und Zeile 18 (Wortlaut unten) |
| `src/haushaltsbuch/formatting.py` | formatting | geändert | neu: `parse_transaction`, `format_transaction_action`, `format_csv_line_error`, `format_cannot_read_file`; umgezogen: `format_import_summary` (aus `cli.py:267-270`) |
| `src/haushaltsbuch/cli.py` | cli | geändert | `_parse_amount`, `_parse_date`, `_changes_from_args` (`cli.py:86-92`, `cli.py:110-120`) und `format_import_summary` löschen; `_add_transaction` (`cli.py:99`) und `_edit_transaction` (`cli.py:123`) nutzen `parse_transaction`; `_import_transactions` (`cli.py:273`) nutzt die Meldungsfunktionen; Erfolgsmeldungen über `format_transaction_action` |
| `src/haushaltsbuch/web.py` | web | geändert | Routing für neue Pfade und Methoden, Origin-Prüfung, Lesen des Rumpfs (Body) mit Größengrenze, Formular- und Multipart-Auswertung, Formular-, Lösch- und Importseiten, Weiterleitungen, Erfolgsmeldungen, Links „Edit“/„Delete“ in der Liste |
| `tests/test_formatting.py` | Test | geändert | Tests der neuen bzw. umgezogenen Funktionen |
| `tests/test_cli.py` | Test | geändert | `test_format_import_summary` (`tests/test_cli.py:300`) zieht nach `test_formatting.py` um; neue Tests für Meldung und Identität |
| `tests/test_web.py` | Test | geändert | `call_app` (`tests/test_web.py:46`) erweitern, Hilfsfunktionen für Formular und Multipart, neue Tests |

## Neue Funktionen mit Signatur
- `formatting.parse_transaction(date_text: str, amount_text: str, category: str, description: str) -> Transaction`: wandelt Eingabetexte in eine `Transaction` ohne ID um. Wirft `ValueError(f"Invalid date '{date_text}', expected YYYY-MM-DD")`, `ValueError(f"Invalid amount '{amount_text}'")` (fängt `InvalidOperation` ab) oder `InvalidTransaction` aus dem Modell.
- `formatting.format_transaction_action(transaction_id: int, action: str) -> str`: gibt `Transaction 7 saved.` zurück, ebenso für `updated` und `deleted`.
- `formatting.format_import_summary(imported: int, skipped: int) -> str`: unverändert aus `cli.py:267` übernommen.
- `formatting.format_csv_line_error(line_number: int, reason: str) -> str`: gibt `line 4: invalid amount 'abc'` zurück (ohne `Error: `). Die Funktion nimmt Zahl und Text statt `CsvLineError`, weil `formatting` `storage` nicht importieren darf.
- `formatting.format_cannot_read_file(file_name: str) -> str`: gibt `Cannot read file 'march.csv'` zurück.

Private Hilfsfunktionen in `web.py` (Namen sind Vorschläge; der Entwickler darf sie anpassen):
- `_match_route(path: str) -> tuple[allowed_methods, handler] | None`
- `_is_foreign_origin(environ) -> bool`
- `_content_length(environ) -> int`: ein fehlender oder ungültiger Wert zählt als 0.
- `_read_form(environ) -> dict[str, str]`: `parse_qs` mit `keep_blank_values=True`, Dekodierung mit `errors="replace"`, es zählt der erste Wert.
- `_read_uploaded_file(environ) -> tuple[str, bytes] | None`: `email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(b"Content-Type: " + content_type + b"\r\n\r\n" + body)`, danach den Teil mit `name="file"` suchen.
- `_transaction_form(action, values, error) -> str`
- `_delete_page(transaction) -> Response`
- `_import_page(...) -> Response`
- `_success_messages(query) -> str`
- `_redirect(location) -> Response`

`Response` wird um Header erweitert, z. B. `(status, html, headers)`.

### HTML-Vertrag (ergänzt `docs/plaene/07-web-ansicht.md`, der dort weiter gilt)
- **Navigation (jede Seite):** zusätzlich `<a href="/transactions/new">New transaction</a>` und `<a href="/import">Import</a>`.
- **Liste:** Die Kopfzeile aus 07 bleibt gleich; nach `<th>Description</th>` folgt `<th>Actions</th>`. Jede Zeile endet mit `<td><a href="/transactions/7/edit">Edit</a> <a href="/transactions/7/delete">Delete</a></td>`.
- **Erfolgsmeldung:** `<p class="success">Transaction 7 saved.</p>` (ebenso `updated`/`deleted`), beim Import `<p class="success">Imported 3 transactions, skipped 0 lines.</p>`.
- **Buchungsformular:** `<form method="post" action="/transactions/new">` bzw. `action="/transactions/7/edit"`. Darin `<input type="date" name="date" value="…">`, `<input name="amount" value="…">`, `<select name="category">` mit `sorted(CATEGORIES)` (die gewählte Option trägt `selected`, im neuen Formular ist keine gewählt), `<input name="description" value="…">` und `<button type="submit">Save</button>`.
- **Titel:** `New transaction`, `Edit transaction 7`, `Delete transaction 7`, `Import`, `Forbidden`.
- **Fehler auf neuen Seiten:** `<p class="error">Error: MELDUNG</p>`, also **mit** Präfix, wortgleich zur CLI. Die Seiten aus 07 bleiben ohne Präfix, damit ihre Tests grün bleiben.
- **Löschseite:** Tabelle mit genau dieser Buchung, `<form method="post" action="/transactions/7/delete"><button type="submit">Delete</button></form>` und `<a href="/">Cancel</a>`.
- **Importformular:** `<form method="post" action="/import" enctype="multipart/form-data"><input type="file" name="file"><button type="submit">Import</button></form>`.
- **Importergebnis (200):** je Zeilenfehler ein `<p class="error">Error: line 4: invalid amount &#x27;abc&#x27;</p>`, danach `<p>Imported 3 transactions, skipped 2 lines.</p>` und `<a href="/">Back to transactions</a>`.
- **Statuscodes:**
  - `303 See Other` mit `Location`, leerem Körper und `Content-Length: 0`.
  - `403 Forbidden` mit `<h1>Forbidden</h1>`.
  - `404` mit `<h1>Unknown transaction id 7</h1>` bzw. `<h1>Not found</h1>`.
  - `413 Request Entity Too Large` (Phrase aus `HTTPStatus`) mit Importformular und `Error: File too large (max 1 MB)`.
  - `405` mit `Allow: GET` für `/` und `/report`, mit `Allow: GET, POST` für alle neuen Pfade.
- **Escaping:** Jeder Formularwert, jeder Dateiname und jede Meldung läuft durch `html.escape` (`quote=True`).

### Ablauf einer Anfrage in `web.py`
1. **Route suchen:** Gibt es keine, folgt 404 `Not found`. Das Muster `^/transactions/([^/]+)/(edit|delete)$` verlangt für die ID `[0-9]+`, sonst ebenfalls 404 `Not found`.
2. **Methode prüfen:** Ist sie nicht erlaubt, folgt 405 mit `Allow`.
3. **Nur bei POST:**
   - Herkunft prüfen: Ist `HTTP_ORIGIN` gesetzt und ungleich `"http://" + HTTP_HOST`, folgt 403.
   - Größe prüfen: Ist `CONTENT_LENGTH` größer als `MAX_REQUEST_BYTES = 1024 * 1024`, folgt 413. Das geschieht, bevor der Rumpf gelesen wird.
   - Den Rumpf mit genau `CONTENT_LENGTH` Bytes aus `wsgi.input` lesen.
4. **Bearbeiten/Löschen:** `storage.get(id)` steht in einem `try`, der nur `UnknownTransactionId` abfängt (404). Erst danach wird das Formular ausgewertet.
5. **Formular auswerten:** `parse_transaction(...)` steht in einem `try`, der `ValueError` abfängt (400), außerhalb jedes Speicherzugriffs. Beim Bearbeiten folgen `dataclasses.replace(parsed, id=existing.id)` und `storage.update`, beim Anlegen `storage.add`.
6. **Import:**
   - Ist keine Datei oder ein leerer Dateiname angekommen, folgt 400 `No file selected`.
   - `content.decode("utf-8-sig")` mit `UnicodeDecodeError` ergibt 400 `format_cannot_read_file(name)`.
   - `parse_csv_transactions` fängt `csv.Error` ab (400, dieselbe Meldung) und `ValueError` (400 `Error: {error}`).
   - Danach `storage.add_all`. Ohne Zeilenfehler folgt 303 `/?imported=n`, sonst 200 mit der Ergebnisseite.
7. **Liste:** Für `saved`, `updated`, `deleted`, `imported` gilt jeweils der erste Wert, und zwar nur, wenn er `re.fullmatch("[0-9]+", …)` erfüllt. Alles andere wird ignoriert. `imported=n` wird zu `format_import_summary(n, 0)`.

### Änderungen in `cli.py`
- **`new`:** `parse_transaction(args.date or datetime.date.today().isoformat(), args.amount, args.category, args.description)` in `try … except ValueError`. Danach `storage.add` und `print(format_transaction_action(saved.id, "saved"))`.
- **`edit`:**
  - Die Prüfung „Nothing to change“ bleibt.
  - `storage.get` steht im `try` für `UnknownTransactionId`.
  - Danach werden die Felder ergänzt: ein fehlendes Argument übernimmt den bisherigen Wert, `existing.date.isoformat()` bzw. `str(existing.amount)`.
  - Dann `parse_transaction` im `try` für `ValueError`, `dataclasses.replace(parsed, id=existing.id)` und `storage.update`.
- **`import`:** Die Meldungen werden über `format_cannot_read_file`, `format_csv_line_error` und `format_import_summary` gebaut. Ausgabe und Exit-Codes bleiben unverändert.

## Testfälle
Hilfen in `test_web.py`:
- `call_app(app, path="/", query="", method="GET", body=b"", content_type="", environ_extra=None)` setzt `CONTENT_TYPE`, `CONTENT_LENGTH` und `wsgi.input=io.BytesIO(body)`. Die bisherigen Aufrufe funktionieren weiter.
- `post_form(app, path, fields, **kw)` kodiert mit `urlencode`.
- `multipart_body(file_name, content: bytes) -> tuple[bytes, str]` gibt Rumpf und `Content-Type` mit festem `boundary` zurück; `file_name=None` lässt den Datei-Teil weg.
- `EXAMPLE_CSV` wie in `tests/test_cli.py:155`.

| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| test_formatting.py | test_parse_transaction_returns_transaction_without_id | Felder korrekt, `id is None`, Betrag `Decimal("-12.50")` | 23 |
| test_formatting.py | test_parse_transaction_rejects_invalid_amount (param. `-12,50`, `abc`, `""`) | `ValueError`, Meldung `Invalid amount '<text>'` | 3, 23 |
| test_formatting.py | test_parse_transaction_rejects_invalid_date (param. `2026-13-01`, `""`) | `Invalid date '<text>', expected YYYY-MM-DD` | 3, 23 |
| test_formatting.py | test_parse_transaction_unknown_category_raises_invalid_transaction | `InvalidTransaction`, `unknown category 'hobby'` | 3 |
| test_formatting.py | test_format_import_summary (umgezogen, param.) | Einzahl/Mehrzahl | 12, 28 |
| test_formatting.py | test_format_csv_line_error | `line 4: invalid amount 'abc'` | 12 |
| test_formatting.py | test_format_cannot_read_file | `Cannot read file 'march.csv'` | 12 |
| test_formatting.py | test_format_transaction_action (param. saved/updated/deleted) | `Transaction 7 saved.` | 19 |
| test_cli.py | test_cli_uses_shared_functions_from_formatting | `cli.parse_transaction is formatting.parse_transaction`, ebenso `format_import_summary` | 23 |
| test_cli.py | test_new_invalid_amount_prints_invalid_amount_message | stderr `Error: Invalid amount '-12,50'\n` | 3 |
| test_cli.py | test_edit_invalid_amount_prints_invalid_amount_message | stderr `Error: Invalid amount 'abc'\n`, Datei unverändert | 6 |
| test_web.py | test_new_form_has_all_fields_and_save_button | `type="date"` mit heutigem Datum, `amount`, `description`, `Save` | 1 |
| test_web.py | test_new_form_offers_all_categories | eine `<option>` je Kategorie | 1 |
| test_web.py | test_post_new_saves_transaction_and_redirects | `303`, `Location: /?saved=1`, gespeicherte Werte | 2, 18 |
| test_web.py | test_post_new_invalid_amount_returns_400_with_cli_message_and_keeps_input | Beispiel `-12,50`: 400, `Error: Invalid amount ...` maskiert, `value="-12,50"`, Beschreibung erhalten, Datei nicht angelegt | 3 |
| test_web.py | test_post_new_invalid_input_saves_nothing (param. Datum, Kategorie `hobby`, Betrag `0`, `1.234`) | 400, Meldung wie CLI, keine Datei, kein `Traceback` | 3 |
| test_web.py | test_post_new_keeps_selected_category_after_error | `<option value="rent" selected>` | 3 |
| test_web.py | test_list_rows_link_to_edit_and_delete | beide Links je Zeile, Kopfzeile aus 07 unverändert | 4, 8 |
| test_web.py | test_edit_form_is_prefilled_with_current_values | `value="2026-03-05"`, `value="-12.50"`, gewählte Kategorie, Beschreibung | 4 |
| test_web.py | test_post_edit_updates_transaction_keeping_id_and_redirects | `303 /?updated=2`, ID und Position gleich, andere Buchungen unverändert | 5, 18 |
| test_web.py | test_post_edit_invalid_input_returns_400_and_keeps_file | 400, Eingabe erhalten, Dateibytes unverändert | 6 |
| test_web.py | test_unknown_id_returns_404 (param. GET/POST × edit/delete) | 404, `Unknown transaction id 99`, Datei unverändert | 7, 8 |
| test_web.py | test_non_numeric_id_returns_404_not_found (param. `abc`, `-1`, `1.5`) | 404 `Not found` | 7 |
| test_web.py | test_get_delete_shows_transaction_and_post_form | Buchung sichtbar, `<form method="post" action="/transactions/1/delete">` | 8 |
| test_web.py | test_post_delete_removes_transaction_and_redirects | `303 /?deleted=1`, Buchung weg | 8, 18 |
| test_web.py | test_get_requests_never_change_file (param. alle GET-Routen) | Dateibytes vorher gleich nachher | 9 |
| test_web.py | test_import_form_uses_multipart_with_file_field | `enctype="multipart/form-data"`, `type="file"`, `Import` | 10 |
| test_web.py | test_import_all_valid_saves_and_redirects | `303 /?imported=2`, 2 Buchungen gespeichert | 11, 13 |
| test_web.py | test_import_with_utf8_bom_succeeds | BOM wird entfernt, 303 | 11 |
| test_web.py | test_import_example_shows_line_errors_and_summary | 200, Meldungen in Reihenfolge, 3 Buchungen gespeichert, Link `/` | 12, 14 |
| test_web.py | test_import_whole_file_error_returns_400_and_saves_nothing (param. falsche Kopfzeile, nicht UTF-8, `csv.Error` wie `tests/test_cli.py:251`) | 400, Meldung wortgleich, keine Datei | 12, 15 |
| test_web.py | test_import_without_file_returns_400_no_file_selected (param. kein Teil, leerer Dateiname) | 400 `Error: No file selected` | 15 |
| test_web.py | test_import_too_large_returns_413_and_saves_nothing | `CONTENT_LENGTH=1048577`: 413, Meldung, keine Datei | 16 |
| test_web.py | test_import_file_name_is_escaped_in_error | Dateiname `<b>.csv` erscheint nur maskiert | 21 |
| test_web.py | test_success_message_is_shown (param. saved/updated/deleted/imported) | `<p class="success">` mit CLI-Text | 19 |
| test_web.py | test_non_integer_success_parameter_is_ignored (param. `abc`, `<b>x</b>`, `-1`, `""`) | kein `class="success"`, kein Rohtext | 19, 21 |
| test_web.py | test_post_with_foreign_origin_returns_403_and_saves_nothing (param. new, edit, delete, import) | 403, Datei unverändert | 20 |
| test_web.py | test_post_with_matching_origin_is_accepted | `Origin: http://127.0.0.1` ergibt 303 | 20 |
| test_web.py | test_form_values_are_escaped (param. Fehlerseite beim Anlegen, Bearbeitungsformular) | `"><script>` nur maskiert | 21 |
| test_web.py | test_unknown_transactions_path_returns_404 (param. `/transactions`, `/transactions/1`, `/transactions/1/edit/x`) | 404 | 22 |
| test_web.py | test_disallowed_method_returns_405_with_allow_header (param. `PUT /transactions/new` mit `GET, POST`, `POST /` mit `GET`) | 405 und `Allow` | 22 |
| test_web.py | test_post_does_not_catch_corrupt_file_error | doppelte IDs, `POST /transactions/new` löst `ValueError` aus | Architektur |
| test_web.py | test_web_does_not_import_cgi | AST-Prüfung | 17, 25 |
| test_web.py | test_web_does_not_write_files_directly | AST: kein `open`, `write_text`, `write_bytes`, `write_text_atomically` | 24 |

## Reihenfolge (TDD)
0. Der Orchestrator überträgt die Änderungen an `docs/architektur.md` und `.claude/rules/cli.md`.
1. Tests zu `parse_transaction` → Funktion in `formatting.py` anlegen.
2. Test zur Identität in `test_cli.py` und die beiden CLI-Meldungstests → `cli.py` `new`/`edit` auf `parse_transaction` umstellen und die alten Hilfsfunktionen löschen. Alle bisherigen CLI-Tests bleiben grün.
3. Tests zu Import- und Erfolgsmeldungen in `test_formatting.py`, dazu `tests/test_cli.py:300` entfernen → Funktionen verschieben bzw. anlegen; `cli.py` nutzt sie.
4. Tests zu 404, 405 und `Allow` bei den neuen Pfaden → Routing-Tabelle mit erlaubten Methoden je Route.
5. Tests zum neuen Formular → `_transaction_form`, GET `/transactions/new`.
6. `test_post_new_saves…` → Rumpf lesen, `_read_form`, `storage.add`, `_redirect`.
7. Tests zu ungültigen Eingaben beim Anlegen → `try` um `parse_transaction`, Formular mit Eingaben und Fehler.
8. Erfolgsmeldungen und Links in der Liste → `_success_messages`, Spalte `Actions`.
9. Tests zum Bearbeiten (GET, POST, ungültig, unbekannte ID, nicht numerisch) → Routen für Bearbeiten.
10. Tests zum Löschen und dazu, dass GET nichts ändert → Bestätigungsseite, POST zum Löschen.
11. Import-Tests in der Reihenfolge: Formular, alles gültig, BOM, Beispiel, Fehler in der ganzen Datei, keine Datei → `_read_uploaded_file`, Importablauf.
12. Test zur Größe (413) → `_content_length` vor dem Lesen prüfen.
13. Origin-Tests → `_is_foreign_origin` vor jeder POST-Verarbeitung.
14. Escaping-Tests, die Prüfung der nicht abgefangenen kaputten Datei und die AST-Tests → meist sofort grün, als Absicherung trotzdem schreiben.
15. Alle Tests und `ruff check` laufen grün.

## Architektur-Check
- **Schichten:** `formatting` importiert nur `models` und die Standardbibliothek (`datetime`, `re`, `decimal`). Deshalb nimmt `format_csv_line_error` Zahl und Text statt `CsvLineError`. `web` importiert weiter nur `models`, `storage`, `reports` und `formatting`, nie `cli`. Der bestehende Test `tests/test_web.py:466` sichert das ab.
- **Keine Fachlogik in `web`/`cli`:** Prüfung und Umwandlung stehen in `parse_transaction` bzw. `Transaction.__post_init__`. CSV wird nur über `parse_csv_transactions` gelesen.
- **Decimal:** `parse_transaction` erzeugt `Decimal(amount_text)` aus dem String. Das Bearbeitungsformular zeigt `str(transaction.amount)`, das als `Decimal` wieder eingelesen werden kann.
- **Fehler:** `ValueError` bzw. `InvalidTransaction` ergibt 400, `UnknownTransactionId` ergibt 404. Speicherzugriffe stehen nie in einem `try` mit `ValueError`; Ausnahme ist `parse_csv_transactions`, das nur Text auswertet (wie schon `cli.py:280`). Die Ausnahme wird in `docs/architektur.md` festgehalten. Eine kaputte Datei ergibt 500 mit Traceback.
- **Schreiben:** nur über `JsonStorage.add`/`add_all`/`update`/`delete`, also atomar. Ein AST-Test sichert das ab.
- **Standardbibliothek:** `email.parser`, `email.policy`, `io`, `re`, `urllib.parse`; kein `cgi`.
- **`Transaction`:** bleibt unverändert; Änderungen nur über `dataclasses.replace`. Kategorien kommen nur aus `CATEGORIES`.
- **Ein- und Ausgabe:** `web.py` gibt nichts mit `print` aus; der bestehende Test `tests/test_web.py:456` bleibt gültig.

## Änderung an docs/architektur.md

Die Tabellenzeile, die mit `` | `formatting.py` | `` beginnt, wird ersetzt durch:
```
| `formatting.py` | Beträge und Prozente formatieren (`format_amount`, `format_percentage`), Monats- und Jahresangaben lesen (`parse_month`, `is_year`, `parse_year`), Eingabetexte in eine `Transaction` umwandeln (`parse_transaction`), gemeinsame Meldungen von `cli` und `web` (`format_transaction_action`, `format_import_summary`, `format_csv_line_error`, `format_cannot_read_file`) | `models`, Standardbibliothek     |
```

Die Tabellenzeile, die mit `` | `web.py` | `` beginnt, wird ersetzt durch:
```
| `web.py`        | WSGI-App (`create_app`): Anfragen und Formulare auswerten, CSV-Uploads lesen, über `JsonStorage` schreiben, HTML erzeugen, HTTP-Status setzen | `models`, `storage`, `reports`, `formatting` |
```

Die Regel, die mit „- Formatierung von Beträgen und Prozenten und das Lesen von Monats- und Jahresangaben stehen nur in `formatting.py`“ beginnt, wird ersetzt durch:
```
- Formatierung von Beträgen und Prozenten, das Lesen von Monats- und Jahresangaben, das Umwandeln von Eingabetexten in eine `Transaction` (`parse_transaction`) und die Meldungen zu Buchungen und zum Import stehen nur in `formatting.py` und werden von `cli` und `web` gemeinsam genutzt. So lauten Prüfung und Meldungen in beiden Oberflächen gleich.
```

Im Abschnitt „Fehlerbehandlung“ wird der Satz „`web.py` antwortet mit Status **400** und zeigt dieselbe Meldung (HTML-maskiert) auf der Seite.“ ersetzt durch:
```
`web.py` antwortet mit Status **400** und zeigt dieselbe Meldung (HTML-maskiert) auf der Seite, bei einer unbekannten Buchungs-ID mit Status **404**.
```

Der Punkt „- Aufrufe von `storage` stehen in `cli.py` und `web.py` nie in einem `try`-Block, der `ValueError` abfängt, damit eine kaputte Datei nicht als Benutzerfehler gemeldet wird.“ wird ersetzt durch:
```
- Aufrufe von `storage` stehen in `cli.py` und `web.py` nie in einem `try`-Block, der `ValueError` abfängt, damit eine kaputte Datei nicht als Benutzerfehler gemeldet wird. Ausgenommen ist `parse_csv_transactions`: Es liest keine Datei, sondern wertet nur übergebenen Text aus; sein `ValueError` (falsche Kopfzeile) ist ein Benutzerfehler.
```

Im Abschnitt „Web-Ansicht“ wird der Punkt „- Die Web-Ansicht liest nur. Sie liest die Buchungen bei jeder Anfrage neu, sodass Änderungen über die Kommandozeile nach einem Neuladen sichtbar sind.“ ersetzt durch:
```
- Die Web-Ansicht liest die Buchungen bei jeder Anfrage neu, sodass Änderungen über die Kommandozeile nach einem Neuladen sichtbar sind.
- Sie legt Buchungen an, ändert und löscht sie und importiert CSV-Dateien. Geschrieben wird nur über `JsonStorage` (`add`, `add_all`, `update`, `delete`), also atomar. `GET` ändert nie Daten; Löschen braucht eine Bestätigungsseite und einen `POST`.
- Post/Redirect/Get: Jeder erfolgreiche `POST` antwortet mit `303 See Other` und `Location`. Einzige Ausnahme ist ein Import mit übersprungenen Zeilen, dessen Ergebnisseite direkt mit `200` erscheint. Erfolgsmeldungen kommen nur über die Query-Parameter `saved`, `updated`, `deleted` und `imported` mit einer Ganzzahl; andere Werte werden ignoriert. Der Server hält keinen Zustand zwischen Anfragen.
- Ein `POST` mit einem `Origin`-Header ungleich `http://` + `HTTP_HOST` wird mit `403` abgelehnt (Schutz vor Anfragen fremder Seiten, CSRF). Fehlt `Origin`, wird er angenommen.
- Anfragen mit `CONTENT_LENGTH` über 1 MB werden vor dem Lesen mit `413` abgelehnt. `multipart/form-data` wird mit `email.parser.BytesParser` und `email.policy.HTTP` ausgewertet, nicht mit dem Modul `cgi`, das es seit Python 3.13 nicht mehr gibt.
```

Im selben Abschnitt wird der Punkt „- Unbekannte Pfade ergeben 404, andere Methoden als `GET` ergeben 405 mit `Allow: GET`.“ ersetzt durch:
```
- Unbekannte Pfade und nicht numerische IDs im Pfad ergeben 404. Nicht erlaubte Methoden ergeben 405 mit `Allow`: `GET` für `/` und `/report`, `GET, POST` für `/transactions/new`, `/transactions/<id>/edit`, `/transactions/<id>/delete` und `/import`.
```

## Änderung an .claude/rules/cli.md

Zeile 12 (beginnt mit „- Diese Formatierung steht in genau einer Funktion“) wird ersetzt durch:
```
- Diese Formatierung steht in genau einer Funktion (`format_amount(amount: Decimal) -> str`) in `formatting.py` und wird von `cli` und `web` überall verwendet, nie ein `f"{amount}"` direkt in der Ausgabe. Dasselbe gilt für `format_percentage`, das Lesen von Monat und Jahr (`parse_month`, `is_year`, `parse_year`), das Umwandeln von Eingaben in eine `Transaction` (`parse_transaction`) und die Meldungen `format_transaction_action`, `format_import_summary`, `format_csv_line_error` und `format_cannot_read_file`; `cli.py` enthält davon keine eigene Kopie.
```

Zeile 18 (beginnt mit „- Fehler aus Benutzereingaben (`InvalidTransaction`, ungültiges Datum, `InvalidOperation` beim Betrag“) wird ersetzt durch:
```
- Fehler aus Benutzereingaben (`ValueError` aus `parse_transaction`, darunter `InvalidTransaction`, ungültiges Datum und nicht lesbarer Betrag, sowie `UnknownTransactionId`) abfangen und als eine Zeile `Error: <message>` nach `stderr` schreiben, ohne Traceback.
```

## Automatisch getroffene Entscheidungen
- **Offene Frage 1 (Import mit übersprungenen Zeilen):** Die Ergebnisseite erscheint direkt mit 200 und einem deutlichen Link zur Liste, weil der Server dafür keinen Zustand braucht.
- **Offene Frage 2 (`Origin`):** Die Prüfung wird für jeden POST aufgenommen, weil sie klein ist und CSRF von fremden Seiten verhindert.
- **Offene Frage 3 (Grenze):** 1 MB = 1.048.576 Bytes laut `CONTENT_LENGTH`. Die Grenze gilt für jeden POST, damit kein Formular unbegrenzt gelesen wird. Die Meldung `File too large (max 1 MB)` gilt für `/import`; andere Pfade bekommen eine Meldeseite `Request too large`.
- **Offene Frage 4 (Erfolgsmeldungen):** Query-Parameter mit `[0-9]+`, weil das ohne Zustand auskommt und leicht zu testen ist.
- **Meldung bei ungültigem Betrag:** `Invalid amount '<text>'` statt der bisherigen unlesbaren `InvalidOperation`-Meldung der CLI, weil das Beispiel der Aufgabe genau diesen Text verlangt und Kriterium 3 Gleichheit mit der CLI fordert.
- **Meldung bei ungültigem Datum:** `Invalid date '<text>', expected YYYY-MM-DD`, passend zu den Meldungen für Monat und Jahr.
- **Präfix `Error: ` nur auf neuen Seiten:** Die Aufgabe verlangt es dort wörtlich; die Seiten aus 07 bleiben unverändert, damit ihre Tests grün bleiben (Kriterium 28).
- **CLI `edit` prüft die ID zuerst:** `parse_transaction` braucht alle Felder, also wird die bestehende Buchung vorher gelesen. Bei unbekannter ID und gleichzeitig ungültiger Eingabe meldet die CLI jetzt die unbekannte ID; beim Web ist es genauso.
- **Leeres Datum:** Im Web ist es ein Fehler. In der CLI bedeutet ein fehlendes `--date` weiterhin „heute“, wie bisher.
- **Leere IDs mit führenden Nullen:** `[0-9]+` wird akzeptiert und mit `int` gelesen; `0` ergibt `Unknown transaction id 0` (404).
- **Kategorie im neuen Formular:** Keine Option ist vorgewählt; eine ungültige Kategorie aus einem manipulierten POST kann nicht als `selected` erscheinen und wird nur in der Meldung (maskiert) gezeigt.
- **Prüfreihenfolge:** 404, dann 405, dann 403, dann 413, dann die Verarbeitung, damit ein fremder oder zu großer Upload nie gelesen wird.
- **Fehlender oder ungültiger `CONTENT_LENGTH`:** zählt als 0, so wird nie blockierend gelesen.
- **Falscher `Content-Type` beim Import:** wird wie „keine Datei gewählt“ behandelt (400).
- **Weiterleitungsziel relativ (`/?saved=7`):** Das ist nach RFC 9110 erlaubt und vermeidet Host-Angaben im Code.
- **Navigation:** Links „New transaction“ und „Import“ stehen auf jeder Seite, damit beide Funktionen von überall erreichbar sind.
- **Keine eigene Regeldatei `web.md`:** Die Regeln stehen in `docs/architektur.md`, wie in Plan 07 entschieden.

## Risiken und offene Fragen
- **Escaping in Tests:** Wegen `quote=True` erscheint `'` als `&#x27;`. Tests müssen gegen `html.escape("Error: …")` vergleichen.
- **„Heute“ im Test:** Der Test für das vorbelegte Datum vergleicht mit `datetime.date.today()`. Um Mitternacht kann er einmal fehlschlagen; das ist hinnehmbar.
- **Doppelter Import beim Neuladen** der 200-Ergebnisseite bleibt möglich (Offene Frage 1). Die Doku sollte darauf hinweisen.
- **`wsgiref` liest `wsgi.input` ohne Zeitlimit:** Gibt ein Client einen zu großen `CONTENT_LENGTH` an und sendet weniger, hängt die Anfrage. Für einen lokalen Einzelnutzer ist das unkritisch.
- **Liste mit Spalte `Actions`:** Die Kopfzeile aus 07 bleibt als Teilstring erhalten; Tests, die die ganze Zeile vergleichen, gibt es laut `tests/test_web.py:123` nicht.
- **Doku nachziehen:** `README.md` und `CHANGELOG.md` brauchen die neuen Seiten, den Origin-Schutz und die geänderte CLI-Meldung für ungültige Beträge; das übernimmt der `doku-schreiber`.
