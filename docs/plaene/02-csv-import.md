# Plan: Aufgabe 02 – CSV-Import

## Ziel
Ein neuer Unterbefehl `haushaltsbuch import <csv-datei>` liest Buchungen aus einer UTF-8-CSV-Datei, mit oder ohne BOM (Byte Order Mark, ein unsichtbares Kennzeichen am Dateianfang). Fehlerhafte Zeilen werden je Zeile gemeldet und übersprungen. Alle gültigen Buchungen werden mit einem einzigen Schreibvorgang an die JSON-Datei angehängt. Das Parsen geschieht ohne Dateisystem in `storage.py`.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `src/haushaltsbuch/models.py` | models | geändert | Die Meldung für unbekannte Kategorien (`models.py:33-36`) wird zu `unknown category '<name>'`, z. B. `f"unknown category {self.category!r}"`. Die Liste der erlaubten Kategorien fällt weg. Das wirkt auch auf `new`. |
| `src/haushaltsbuch/storage.py` | storage | geändert | Neue Konstante `CSV_HEADER`, neue Datentypen `CsvLineError` und `CsvParseResult`, neue Funktion `parse_csv_transactions` (nutzt `csv` und `io`) und neue Methode `JsonStorage.add_all`. `add` (`storage.py:26-28`) ruft künftig `add_all([transaction])` auf. Den Modul-Docstring (`storage.py:1`) um den CSV-Import ergänzen. |
| `src/haushaltsbuch/cli.py` | cli | geändert | Unterbefehl `import` in `_build_parser` (`cli.py:21-36`) registrieren. Neue Funktion `_import_transactions` nach dem Muster von `_add_transaction` (`cli.py:44-52`), Hilfsfunktion `format_import_summary`, Verteilung in `main` (`cli.py:107-114`). Modul-Docstring (`cli.py:1`) um `import` ergänzen. Neuer Import `csv`, nur für `csv.Error`. |
| `tests/test_models.py` | Test | geändert | Test für den genauen Text der neuen Kategorie-Meldung. |
| `tests/test_storage.py` | Test | geändert | Tests für `parse_csv_transactions` ohne Dateisystem, für `add_all` und für die Importregel von `storage`. |
| `tests/test_cli.py` | Test | geändert | Tests für den Befehl `import` über `main([...])` mit `--file` und einer CSV-Datei in `tmp_path`, dazu ein Test für die neue Meldung bei `new`. |
| `docs/architektur.md` | Doku | geändert | Zwei Zeilen der Schichtentabelle, siehe Abschnitt „Änderung an docs/architektur.md“. Überträgt der Aufrufer. |

## Neue Funktionen mit Signatur
- `storage.CSV_HEADER: tuple[str, ...] = ("date", "amount", "category", "description")`: die einzige erlaubte Kopfzeile.
- `storage.CsvLineError(line_number: int, reason: str)` (frozen dataclass): Startzeile des fehlerhaften Datensatzes in der Datei (Kopfzeile = Zeile 1) und Grund des Fehlers.
- `storage.CsvParseResult(transactions: list[Transaction], errors: list[CsvLineError])` (frozen dataclass): die gültigen Buchungen in CSV-Reihenfolge und die Fehler je Zeile in Zeilenreihenfolge.
- `storage.parse_csv_transactions(text: str) -> CsvParseResult`: liest den Text mit `csv.reader(io.StringIO(text, newline=""))`, prüft die Kopfzeile und baut aus jedem Datensatz eine `Transaction`. Die Funktion gibt nichts aus.
  - **Kopfzeile falsch, fehlend oder Text leer:** wirft `ValueError("Invalid header, expected date,amount,category,description")`.
  - **Fehler des CSV-Readers:** Ein `csv.Error` (z. B. ein Feld über `csv.field_size_limit()`) wird nicht abgefangen, sondern unverändert weitergereicht. Er betrifft die ganze Datei, nicht eine Zeile. Das wird im Docstring festgehalten.
  - **Fehlerhafte Datensätze:** Die Funktion wirft dafür nie eine Exception, sondern sammelt `CsvLineError`.
  - **Leere Datensätze (`[]`):** werden ohne Eintrag übersprungen. Eine Zeile nur aus Leerzeichen ist dagegen `[" "]` und damit ein Fehler.
  - **Zeilennummer:** Es zählt die Startzeile des Datensatzes, also der Wert von `reader.line_num` vor dem Lesen plus 1. So stimmt die Nummer auch bei Feldern in Anführungszeichen mit Zeilenumbruch und nach Leerzeilen.
  - **Gründe:** `expected 4 fields, got <n>`; `invalid date '<text>'` (wenn `datetime.date.fromisoformat` scheitert); `invalid amount '<text>'` (bei `InvalidOperation` aus `Decimal(text)`, gleiches Verhalten wie bei `new`); bei `InvalidTransaction` dessen Meldung `str(error)`. Kategorie, Nachkommastellen und 0 werden nicht selbst geprüft.
- `storage.JsonStorage.add_all(self, transactions: list[Transaction]) -> None`: hängt alle Buchungen mit genau einem Schreibvorgang an die bestehenden an. Bei leerer Liste wird nichts geschrieben.
- `cli.format_import_summary(imported: int, skipped: int) -> str`: erzeugt `Imported <n> transaction(s), skipped <m> line(s).`, bei 1 jeweils im Singular.
- `cli._import_transactions(storage: JsonStorage, args: argparse.Namespace) -> int`: läuft in zwei getrennten `try`-Blöcken ab, weil `UnicodeDecodeError` von `ValueError` erbt.
  1. **Lesen:** `Path(args.csv_file).read_text(encoding="utf-8-sig")`. Bei `OSError` oder `UnicodeDecodeError` schreibt die Funktion `Error: Cannot read file '<args.csv_file>'` nach stderr und gibt `EXIT_INVALID_INPUT` zurück.
  2. **Parsen:** `parse_csv_transactions(text)`. Bei `csv.Error` gibt sie dieselbe Meldung `Cannot read file` aus. Bei `ValueError` (Kopfzeile) schreibt sie `Error: <meldung>`. In beiden Fällen gibt sie `EXIT_INVALID_INPUT` zurück und speichert nichts.
  3. **Ausgabe und Speichern:** Jeder Zeilenfehler geht als `Error: line <n>: <grund>` nach stderr. Danach folgen `storage.add_all(result.transactions)` und die Zusammenfassung auf stdout. Rückgabe ist `EXIT_OK`, wenn `errors` leer ist, sonst `EXIT_INVALID_INPUT`.

## Testfälle
| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| `tests/test_models.py` | `test_unknown_category_message_names_only_the_category` | `str(error) == "unknown category 'hobby'"` bei `Transaction(..., category="hobby")` | 4, 7 (Entscheidung 1) |
| `tests/test_cli.py` | `test_new_with_unknown_category_prints_message` | stderr ist genau `Error: unknown category 'hobby'\n` | 4 (Entscheidung 1) |
| `tests/test_storage.py` | `test_parse_csv_returns_valid_transactions_in_file_order` | Zwei gültige Zeilen ergeben zwei `Transaction` in CSV-Reihenfolge und keine Fehler, Beträge als `Decimal("…")` | 1, 3, 4, 16, 21 |
| `tests/test_storage.py` | `test_parse_csv_reads_quoted_description_with_comma` | `"Market, weekly shopping"` wird zu einem Feld | 2, 21 |
| `tests/test_storage.py` | `test_parse_csv_accepts_empty_description` | `2026-03-31,2500.00,salary,` ergibt `description == ""` | 3, 21 |
| `tests/test_storage.py` | `test_parse_csv_skips_empty_lines_without_error` | Eine Leerzeile erzeugt weder Buchung noch Fehler | 5, 21 |
| `tests/test_storage.py` | `test_parse_csv_line_numbers_count_empty_lines` | Eine fehlerhafte Zeile nach einer Leerzeile bekommt die physische Zeilennummer | 5, 7 |
| `tests/test_storage.py` | `test_parse_csv_reports_start_line_of_multiline_record` | Datensatz ab Zeile 2 mit Betrag `abc` und Beschreibung `"two\nlines"` ergibt `CsvLineError(2, "invalid amount 'abc'")` | 7 (Entscheidung 4) |
| `tests/test_storage.py` | `test_parse_csv_reports_whitespace_only_line_as_wrong_field_count` | Zeile `"   "` ergibt `CsvLineError(<n>, "expected 4 fields, got 1")` | 6, 7 (Entscheidung 5) |
| `tests/test_storage.py` | `test_parse_csv_reports_wrong_field_count_with_line_number` | `2026-03-01,-9.00,rent` ergibt `CsvLineError(2, "expected 4 fields, got 3")` | 6, 7, 21 |
| `tests/test_storage.py` | `test_parse_csv_reports_too_many_fields_with_line_number` | Fünf Felder ergeben `CsvLineError(2, "expected 4 fields, got 5")` | 6, 7, 21 |
| `tests/test_storage.py` | `test_parse_csv_reports_invalid_date_with_line_number` | `2026-13-01` ergibt `CsvLineError(2, "invalid date '2026-13-01'")` | 6, 7, 21 |
| `tests/test_storage.py` | `test_parse_csv_reports_invalid_amount_with_line_number` | `abc` ergibt `CsvLineError(2, "invalid amount 'abc'")` | 6, 7, 21 |
| `tests/test_storage.py` | `test_parse_csv_reports_unknown_category_with_line_number` | `hobby` ergibt `CsvLineError(2, "unknown category 'hobby'")` | 4, 6, 7, 21 |
| `tests/test_storage.py` | `test_parse_csv_reports_amount_rejected_by_transaction` (parametrisiert: `0` → `Amount must not be 0`, `-1.234` → `Amount has more than 2 decimal places: -1.234`) | Die Meldung von `InvalidTransaction` wird unverändert als Grund übernommen | 4, 6, 21 |
| `tests/test_storage.py` | `test_parse_csv_keeps_valid_line_after_invalid_line` | Eine gültige Zeile nach einer fehlerhaften wird übernommen | 8, 21 |
| `tests/test_storage.py` | `test_parse_csv_with_only_header_returns_nothing` | Nur Kopfzeile ergibt zwei leere Listen | 14 |
| `tests/test_storage.py` | `test_parse_csv_rejects_wrong_header` (parametrisiert: falsche Reihenfolge, Zusatzspalte, fehlende Kopfzeile) | wirft `ValueError` mit der Header-Meldung | 13 |
| `tests/test_storage.py` | `test_parse_csv_rejects_empty_text` | `""` wirft `ValueError` mit der Header-Meldung | 13 |
| `tests/test_storage.py` | `test_parse_csv_raises_csv_error_for_oversized_field` | Eine Beschreibung mit `csv.field_size_limit() + 1` Zeichen führt zu `pytest.raises(csv.Error)`; das globale Limit wird nicht verändert | 12, 16 (Entscheidung 6) |
| `tests/test_storage.py` | `test_add_all_appends_to_existing_transactions_in_order` | Vorhandene Buchungen plus `add_all([a, b])` ergeben `[alt, a, b]` | 10 |
| `tests/test_storage.py` | `test_add_all_writes_file_once` | `Path.write_text` wird per `monkeypatch` genau einmal aufgerufen | 10 |
| `tests/test_storage.py` | `test_add_all_with_empty_list_does_not_create_file` | Es entsteht keine Datei | 10, 14 |
| `tests/test_storage.py` | `test_storage_imports_only_stdlib_and_models` | Importregel nach dem Vorbild `tests/test_reports.py:159-170` | 17, 19 |
| `tests/test_cli.py` | `test_import_example_prints_errors_to_stderr` | stderr ist genau `Error: line 4: invalid amount 'abc'\nError: line 5: unknown category 'hobby'\n` | 7, 22 |
| `tests/test_cli.py` | `test_import_example_prints_summary_to_stdout` | stdout ist `Imported 3 transactions, skipped 2 lines.\n` | 9, 22 |
| `tests/test_cli.py` | `test_import_example_returns_exit_code_1` | Exit-Code 1 | 11, 22 |
| `tests/test_cli.py` | `test_import_example_saves_valid_transactions_in_order` | `JsonStorage(file).all()` enthält die 3 gültigen Buchungen in CSV-Reihenfolge | 8, 10, 22 |
| `tests/test_cli.py` | `test_import_all_valid_returns_exit_code_0` | Alle Zeilen gültig: Exit 0, Zusammenfassung mit `skipped 0 lines` | 11, 22 |
| `tests/test_cli.py` | `test_import_appends_to_existing_transactions` | Erst mit `new` anlegen, dann importieren: alt + neu in Reihenfolge | 10, 22 |
| `tests/test_cli.py` | `test_import_file_with_utf8_bom_succeeds` | Datei mit `b"\xef\xbb\xbf"` vor der Kopfzeile wird importiert, Exit 0, Buchung gespeichert | 1, 13 (Entscheidung 3) |
| `tests/test_cli.py` | `test_import_missing_file_returns_exit_code_1` | stderr ist `Error: Cannot read file '<pfad>'\n`, Exit 1, JSON-Datei existiert nicht | 12, 22 |
| `tests/test_cli.py` | `test_import_non_utf8_file_reports_cannot_read` | Datei mit Latin-1-Bytes (z. B. `"Bäcker".encode("latin-1")`): stderr `Error: Cannot read file '<pfad>'\n`, Exit 1, JSON-Datei existiert nicht | 12 (Entscheidung 2) |
| `tests/test_cli.py` | `test_import_csv_reader_error_reports_cannot_read_and_imports_nothing` | Gültige Zeile, danach eine Zeile mit zu großem Feld: stderr `Error: Cannot read file '<pfad>'\n`, Exit 1, JSON-Datei existiert nicht (auch die gültige Zeile nicht importiert) | 12 (Entscheidung 6) |
| `tests/test_cli.py` | `test_import_wrong_header_returns_exit_code_1` | stderr ist die Header-Meldung, Exit 1, nichts gespeichert | 13, 22 |
| `tests/test_cli.py` | `test_import_empty_file_reports_invalid_header` | Leere CSV-Datei ergibt die Header-Meldung, Exit 1 | 13 |
| `tests/test_cli.py` | `test_import_only_header_imports_nothing` | stdout ist `Imported 0 transactions, skipped 0 lines.\n`, Exit 0 | 14, 22 |
| `tests/test_cli.py` | `test_import_without_file_argument_exits_with_code_2` | `pytest.raises(SystemExit)` mit Code 2, Vorbild `test_report_without_month_exits_with_code_2` (`tests/test_cli.py:119`) | 15 |
| `tests/test_cli.py` | `test_format_import_summary` (parametrisiert: (1,1), (1,0), (0,1), (2,2), (0,0)) | Singular und Plural | 9 |

Kriterium 20 (zuerst rote Tests) deckt die Reihenfolge unten ab, Kriterium 23 (alle Tests grün) der letzte Schritt.

## Reihenfolge (TDD)
1. `test_unknown_category_message_names_only_the_category` und `test_new_with_unknown_category_prints_message` → Meldung in `models.py:34-36` ändern. Die bestehenden Tests bleiben grün: kein Test hängt am alten Text, `tests/test_cli.py:22` prüft nur `"Error"`, `tests/test_models.py:27` nur den Typ.
2. `test_parse_csv_returns_valid_transactions_in_file_order` → `CSV_HEADER`, `CsvLineError`, `CsvParseResult` und `parse_csv_transactions` für den Normalfall mit `csv.reader`.
3. `test_parse_csv_reads_quoted_description_with_comma`, `test_parse_csv_accepts_empty_description` → sollten schon grün sein, weil `csv` das erledigt. Bleiben sie rot, den Parser korrigieren.
4. `test_parse_csv_rejects_wrong_header`, `test_parse_csv_rejects_empty_text`, `test_parse_csv_with_only_header_returns_nothing` → Kopfzeile prüfen, `ValueError` werfen.
5. `test_parse_csv_skips_empty_lines_without_error` → leere Datensätze überspringen.
6. Tests zur Feldanzahl und `test_parse_csv_reports_whitespace_only_line_as_wrong_field_count` → Fehler `expected 4 fields, got <n>` sammeln.
7. `test_parse_csv_line_numbers_count_empty_lines`, `test_parse_csv_reports_start_line_of_multiline_record` → Startzeile aus dem `reader.line_num` vor dem Lesen plus 1 bestimmen.
8. Tests für Datum und Betrag → `ValueError` aus `fromisoformat` und `InvalidOperation` aus `Decimal` je Zeile abfangen und in Gründe übersetzen.
9. Tests für Kategorie und für Beträge, die `Transaction` ablehnt → `InvalidTransaction` abfangen und `str(error)` übernehmen.
10. `test_parse_csv_keeps_valid_line_after_invalid_line` → sollte grün sein, sonst die Schleife korrigieren.
11. `test_parse_csv_raises_csv_error_for_oversized_field` → sollte grün sein, weil der Parser `csv.Error` nicht abfängt. Es ist ein Absicherungstest; ein Rot zeigt ein versehentliches Abfangen.
12. `add_all`-Tests → `JsonStorage.add_all` einführen, `add` darauf umstellen, bei leerer Liste nicht schreiben.
13. `test_storage_imports_only_stdlib_and_models` → Absicherung, sollte grün sein.
14. `test_format_import_summary` → `cli.format_import_summary`.
15. `test_import_without_file_argument_exits_with_code_2` → Unterbefehl `import` mit Positionsargument `csv_file` und englischem Hilfetext (z. B. `"import transactions from a CSV file"`) registrieren.
16. `test_import_only_header_imports_nothing`, `test_import_all_valid_returns_exit_code_0` → `_import_transactions` für den Erfolgsfall und Verteilung in `main`.
17. Beispiel-Tests (stderr, stdout, Exit-Code, gespeicherte Buchungen) → Fehlerzeilen ausgeben, Exit-Code abhängig von `errors`.
18. `test_import_appends_to_existing_transactions` → sollte über `add_all` grün sein.
19. `test_import_missing_file_returns_exit_code_1`, `test_import_non_utf8_file_reports_cannot_read` → `OSError` und `UnicodeDecodeError` beim Lesen abfangen.
20. `test_import_file_with_utf8_bom_succeeds` → `encoding="utf-8-sig"`.
21. `test_import_wrong_header_returns_exit_code_1`, `test_import_empty_file_reports_invalid_header` → `ValueError` aus dem Parser abfangen.
22. `test_import_csv_reader_error_reports_cannot_read_and_imports_nothing` → `csv.Error` aus dem Parser abfangen, vor `add_all`.
23. Alle Tests und `ruff check` grün (Kriterium 23).

## Architektur-Check
- **Schichten:** `parse_csv_transactions` und `add_all` liegen in `storage`, das laut `docs/architektur.md` Buchungen liest und schreibt. `storage` importiert nur `models` und die Standardbibliothek (`csv`, `io`). `cli` importiert `storage` und `csv`, also nach links bzw. aus der Standardbibliothek. Es gibt kein neues Modul (Kriterium 17). Die Doku-Tabelle wird nur nachgezogen, nicht in einer Regel geändert.
- **Ohne Dateisystem testbar:** Der Parser bekommt einen `str`, gibt ein Ergebnisobjekt zurück und gibt nichts aus. Für fehlerhafte Zeilen wirft er nichts (Kriterium 16).
  - Er wirft nur bei Fehlern, die die ganze Datei betreffen: `ValueError` für die Kopfzeile und `csv.Error` aus dem Reader.
  - Das passt zur Regel, dass tiefere Schichten Fehler werfen und nicht selbst behandeln.
- **Decimal:** Beträge entstehen nur über `Decimal(text)` aus dem CSV-String, wie bei `new` (Entscheidung 7). Tests verwenden nur `Decimal("…")`.
- **Fehlerbehandlung:**
  - Die fachliche Prüfung bleibt in `Transaction.__post_init__` (`models.py:24-36`) und wird nicht doppelt geschrieben (Kriterium 4). Dass die Meldung zum Beispiel passt, kommt von der geänderten Meldung in `models.py`, nicht von einer Prüfung im Parser.
  - Für die Kopfzeile reicht `ValueError` (getroffene Entscheidung).
  - `print` und Exit-Codes gibt es nur in `cli.py`. Abgefangen werden dort nur Fehler aus der Benutzereingabe: `OSError`, `UnicodeDecodeError`, `csv.Error` und `ValueError`. Exit-Codes laufen nur über `EXIT_OK` und `EXIT_INVALID_INPUT`.
  - Eine kaputte JSON-Datei wird weiterhin nicht abgefangen.
- **Ein Schreibvorgang, nichts bei Dateifehlern:** `add_all` schreibt einmal und wird erst nach erfolgreichem Parsen aufgerufen. `add` nutzt es mit, damit es keine doppelte Logik gibt.
- **Unveränderlichkeit, Kategorien:** `Transaction` bleibt frozen. Kategorien werden nur über `CATEGORIES` in `Transaction` geprüft.
- **Standardbibliothek, Englisch:** nur `csv`, `io` und `pathlib`. Befehl, Hilfetext, Meldungen und Testnamen sind englisch.
- **CLI-Regeln:** eigene Funktion `_import_transactions(storage, args) -> int`, registriert in `_build_parser`. `main` verteilt nur. Jeder Fehlerpfad hat einen CLI-Test mit `capsys`.

## Änderung an docs/architektur.md
In der Tabelle unter „Schichten und Importrichtung“ zwei Zeilen ersetzen. Der Aufrufer überträgt sie wörtlich.

Alt:
```
| `storage.py`  | Buchungen lesen und schreiben (`JsonStorage`)                           | `models`                         |
| `reports.py`  | Auswertungen über Buchungen, z. B. Summen je Kategorie oder Monat (noch nicht angelegt) | `models`, bei Bedarf `storage`   |
```

Neu:
```
| `storage.py`  | Buchungen lesen und schreiben (`JsonStorage`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) | `models`                         |
| `reports.py`  | Auswertungen über Buchungen, z. B. Summen je Kategorie oder Monat       | `models`, bei Bedarf `storage`   |
```

Begründung: `reports.py` gibt es seit Aufgabe 01. Der CSV-Import gehört zur Aufgabe „Buchungen lesen“ von `storage`. Die Regeln selbst ändern sich nicht.

## Entscheidungen des Nutzers
1. Die Kategorie-Meldung in `models.py` wird zu `unknown category '<name>'` und gilt auch für `new`. Der Beispieltest prüft den genauen stderr-Text.
2. Ein `UnicodeDecodeError` beim Lesen gilt als „nicht lesbar“: `Error: Cannot read file '<pfad>'`, Exit 1.
3. UTF-8 mit BOM ist erlaubt (`encoding="utf-8-sig"`).
4. Bei mehrzeiligen Datensätzen wird die Startzeile gemeldet.
5. Eine Zeile nur aus Leerzeichen ist ein Fehler `expected 4 fields, got 1`.
6. `csv.Error` gilt als „Datei nicht lesbar“, Exit 1, nichts wird importiert. Der Parser reicht den Fehler unverändert weiter, `cli.py` fängt ihn ab.
7. Beträge verhalten sich wie bei `new`, ohne strengere Formatprüfung.
8. `docs/architektur.md` wird nachgezogen (siehe eigener Abschnitt).

## Risiken und offene Fragen
- **Groß- und Kleinschreibung der Gründe (Kleinigkeit, blockiert nicht):** Die übrigen Meldungen von `Transaction` bleiben groß geschrieben (`Amount must not be 0`, `Amount has more than 2 decimal places: …`). Neben den klein geschriebenen Gründen (`invalid amount 'abc'`, `unknown category 'hobby'`) ergibt das gemischte Schreibweisen auf stderr. Kein Kriterium verlangt eine einheitliche Schreibweise, deshalb übernimmt der Plan diese Meldungen unverändert. Sollen sie ebenfalls klein geschrieben werden, wäre das eine weitere Änderung an `models.py` mit eigenem Test.
- **Hinweis zu Entscheidung 1:** Bei `new` mit unbekannter Kategorie fehlt künftig die Liste der erlaubten Kategorien in der Meldung. Das ist so gewollt und wird nur hier festgehalten.
