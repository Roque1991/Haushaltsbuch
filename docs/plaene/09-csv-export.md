# Plan: Aufgabe 09 – CSV-Export

## Ziel
Neuer Unterbefehl `haushaltsbuch export <csv-datei> [--month YYYY-MM] [--force]`. Er schreibt die Buchungen atomar (die Datei ist danach ganz alt oder ganz neu) genau in dem CSV-Format, das `import` liest. Den CSV-Text erzeugt eine reine Funktion in `storage.py`, also eine Funktion ohne Dateizugriff und ohne Ausgabe.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `src/haushaltsbuch/storage.py` | storage | geändert | `format_csv_transactions` neben `parse_csv_transactions` (`storage.py:35`); nutzt `CSV_HEADER` (`storage.py:16`) |
| `src/haushaltsbuch/cli.py` | cli | geändert | Parser `export` in `_build_parser` (`cli.py:52-87`), `_export_transactions`, Weiterleitung in `main` (`cli.py:288-303`), Import von `format_csv_transactions` und `write_text_atomically` (`cli.py:31`), Modul-Docstring um `export` ergänzen (`cli.py:1`) |
| `tests/test_storage.py` | Test | geändert | Tests der reinen Funktion ohne Dateisystem |
| `tests/test_cli.py` | Test | geändert | Export-Tests in `tmp_path`; nutzen `_list_example_book` (`tests/test_cli.py:472`) und `_prepare_book`/`_stored` (`tests/test_cli.py:299-313`) wieder |
| `docs/architektur.md` | Doku | geändert | `format_csv_transactions` in der Zeile zu `storage.py` nennen (siehe unten) |

Unverändert und wiederverwendet: `filter_transactions` (`reports.py:70`, filtert und sortiert nach Datum und ID), `parse_month` (`formatting.py:21`, dieselbe Prüfung und Meldung wie bei `list`/`report`), `write_text_atomically` (`storage.py:150`), `_print_error` (`cli.py:90`).

## Neue Funktionen mit Signatur
- `storage.format_csv_transactions(transactions: Iterable[Transaction]) -> str`: erzeugt den CSV-Text mit der Kopfzeile `CSV_HEADER`, ohne ID-Spalte, in der übergebenen Reihenfolge. Die Funktion nutzt `csv.writer(buffer, lineterminator="\n")` auf einem `io.StringIO` mit Standard-Quoting (Anführungszeichen nur, wo nötig). Der Betrag kommt als `f"{amount:.2f}"` auf dem `Decimal` (kein `float`, kein Tausendertrenner), das Datum als `date.isoformat()`.
- `cli._export_transactions(storage: JsonStorage, args: argparse.Namespace) -> int`: prüft Monat und Zieldatei, ruft `filter_transactions`, `format_csv_transactions` und `write_text_atomically` auf, gibt Meldungen aus und gibt den Exit-Code zurück.
- `cli._format_export_summary(count: int, path: str) -> str`: `Exported <n> transaction(s) to '<path>'.` mit Singular bei 1.

Ablauf in `_export_transactions`:
1. `--month` angegeben: `parse_month` in `try/except ValueError` → `_print_error`.
2. Gleiche Datei: `Path(args.csv_file).resolve() == Path(args.file).resolve()` → `Error: Cannot export to the transaction file itself`. Dieser Fall wird vor der Existenzprüfung behandelt und gilt deshalb auch mit `--force`.
3. Ziel ist ein Verzeichnis → `Error: Cannot write file '<pfad>'`.
4. Ziel existiert und `--force` fehlt → `Error: File '<pfad>' already exists, use --force to overwrite`.
5. `storage.all()` steht außerhalb jedes `try`, damit eine kaputte JSON-Datei mit Traceback abbricht. Danach folgen `filter_transactions(...)` und `format_csv_transactions(...)`.
6. `write_text_atomically(Path(args.csv_file), text)` steht in `try/except OSError` → `Error: Cannot write file '<pfad>'`. Das Aufräumen der temporären Datei übernimmt `write_text_atomically` schon (`storage.py:162-164`).
7. `print(_format_export_summary(len(transactions), args.csv_file))` → `EXIT_OK`.

Argumente: `export.add_argument("csv_file", help="path to the CSV file")`, `--month` (`help="YYYY-MM"`), `--force` (`action="store_true"`, `help="overwrite an existing file"`).

## Testfälle
| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| test_storage.py | `test_format_csv_transactions_empty_list_returns_only_header` | Ergebnis ist genau `"date,amount,category,description\n"` | 2, 8, 14, 19 |
| test_storage.py | `test_format_csv_transactions_writes_amount_with_two_decimals` | `Decimal("12.5")` → `12.50`, `Decimal("2500")` → `2500.00` | 3, 19 |
| test_storage.py | `test_format_csv_transactions_writes_line_without_id` | `Transaction(..., id=7)` → Zeile `2026-03-01,-900.00,rent,March rent` ohne ID, unquotiert | 2, 3, 4 |
| test_storage.py | `test_format_csv_transactions_quotes_special_description` (parametrisiert: Komma, `"`, `\n`) | Feld steht in Anführungszeichen, `"` wird verdoppelt | 2, 19 |
| test_storage.py | `test_format_csv_transactions_writes_empty_description_as_empty_field` | Zeile endet auf `salary,\n` | 3, 19 |
| test_storage.py | `test_format_csv_transactions_uses_lf_line_endings` | kein `\r` im Ergebnis | 2 |
| test_storage.py | `test_csv_roundtrip_returns_same_transactions_without_id` | `parse_csv_transactions(format_csv_transactions(ts))` ergibt `[replace(t, id=None) …]` und keine Fehler; Beschreibungen mit Komma, `"`, `\n`, Umlauten | 6, 19 |
| test_cli.py | `test_export_example_prints_summary` | stdout `Exported 3 transactions to '<pfad>'.\n`, Exit 0 | 1, 7, 20 |
| test_cli.py | `test_export_example_writes_expected_bytes` | `read_bytes()` ist gleich dem Beispiel aus der Aufgabe, UTF-8, kein BOM, `\n` | 1, 2, 3, 20 |
| test_cli.py | `test_export_without_month_writes_all_sorted_by_date_then_id` | alle 5 Buchungen aus `_list_example_book`, sortiert; dazu zwei Buchungen mit gleichem Datum, die in umgekehrter ID-Reihenfolge gespeichert sind | 1, 5, 15 |
| test_cli.py | `test_export_single_transaction_uses_singular` | `Exported 1 transaction to …` | 7, 20 |
| test_cli.py | `test_export_without_matches_writes_only_header` (parametrisiert: JSON-Datei fehlt, Monat ohne Treffer) | Datei enthält nur die Kopfzeile, `Exported 0 transactions …`, Exit 0 | 8, 20 |
| test_cli.py | `test_export_invalid_month_returns_exit_code_1` (parametrisiert: `2026-13`, `0000-01`, `2026-3`) | dieselbe Meldung wie bei `list`, keine Datei angelegt | 1 |
| test_cli.py | `test_export_existing_file_returns_exit_code_1_and_keeps_file` | Meldung auf stderr, Inhalt unverändert | 9, 20 |
| test_cli.py | `test_export_existing_file_with_force_overwrites` | neuer Inhalt, Exit 0 | 9, 20 |
| test_cli.py | `test_export_unwritable_target_reports_cannot_write` (parametrisiert: Verzeichnis fehlt, Ziel ist ein Verzeichnis) | `Error: Cannot write file '<pfad>'`, Exit 1 | 10, 20 |
| test_cli.py | `test_export_failed_replace_leaves_no_temporary_file` | `os.replace` per `monkeypatch` wirft `PermissionError`; Meldung „Cannot write“, keine `.*.tmp` und keine Zieldatei in `tmp_path` | 10, 12 |
| test_cli.py | `test_export_to_transaction_file_is_rejected` (parametrisiert: ohne/mit `--force`, Pfad über `sub/../book.json`) | Meldung, Exit 1, JSON-Datei unverändert | 11, 20 |
| test_cli.py | `test_export_roundtrip_via_import_recreates_transactions` | `export`, dann `import` in eine neue JSON-Datei → gleiche Felder in gleicher Reihenfolge, auch für Komma, `"`, `\n`, Umlaute | 6, 20 |
| test_cli.py | `test_export_without_file_argument_exits_with_code_2` | `SystemExit` mit Code 2 | 13 |
| test_cli.py | `test_export_does_not_catch_corrupt_file_error` | eine kaputte JSON-Datei bricht mit Exception ab | Architektur |

Kriterien 17 und 21 prüfen `ruff check` und der Review. Kriterium 18 erfüllt die Reihenfolge unten.

## Reihenfolge (TDD)
1. `test_format_csv_transactions_empty_list_returns_only_header` → `format_csv_transactions` schreibt nur `CSV_HEADER` mit `lineterminator="\n"`.
2. `…_writes_line_without_id`, `…_writes_amount_with_two_decimals`, `…_writes_empty_description_as_empty_field` → Zeilen schreiben: `isoformat`, `f"{amount:.2f}"`, Kategorie, Beschreibung.
3. `…_quotes_special_description`, `…_uses_lf_line_endings`, `test_csv_roundtrip_…` → sollten mit dem Standard-Quoting von `csv` grün sein. Ist ein Test schon vor der Umsetzung grün, meldet der Tester das als Absicherungstest.
4. `test_export_without_file_argument_exits_with_code_2`, `test_export_example_prints_summary`, `test_export_example_writes_expected_bytes` → Parser `export`, Weiterleitung in `main`, einfaches `_export_transactions` mit `filter_transactions` und `write_text_atomically`, `_format_export_summary`.
5. `…_without_month_writes_all_sorted…`, `…_single_transaction_uses_singular`, `…_without_matches_writes_only_header` → Singular und Monat optional.
6. `…_invalid_month_returns_exit_code_1` → `parse_month` mit `_print_error`.
7. `…_to_transaction_file_is_rejected` → Vergleich der aufgelösten Pfade.
8. `…_existing_file_returns_exit_code_1_and_keeps_file`, `…_existing_file_with_force_overwrites` → Existenzprüfung und `--force`.
9. `…_unwritable_target_reports_cannot_write`, `…_failed_replace_leaves_no_temporary_file` → Prüfung auf Verzeichnis und `except OSError` um `write_text_atomically`.
10. `…_does_not_catch_corrupt_file_error`, `…_roundtrip_via_import…` → Absicherung, danach `docs/architektur.md` anpassen und `ruff check` laufen lassen.

## Architektur-Check
- **Schichten:** `format_csv_transactions` liegt in `storage` und importiert nur `models` und die Standardbibliothek (`csv`, `io`). `cli` importiert `storage`, `reports` und `formatting`, also nur Imports nach links. `reports` bleibt unverändert.
- **Reine Funktion:** Formatierung ohne Datei, ohne Ausgabe und ohne Sortieren. Sortieren und Filtern macht nur `filter_transactions` (Kriterium 15). Die Kopfzeile kommt nur aus `CSV_HEADER` (Kriterium 14).
- **Decimal:** `format(Decimal, ".2f")` rechnet dezimal und ohne `float`. `Transaction` garantiert höchstens zwei Nachkommastellen, deshalb wird nicht gerundet.
- **Fehler:** Monatsfehler bleibt `ValueError` aus `parse_month`. Die Fehler zur Zieldatei entstehen in `cli.py`. `OSError` wird nur um `write_text_atomically` gefangen, nie `ValueError` um `storage`-Aufrufe. `storage.all()` steht ohne `try`, eine kaputte Datei ergibt also einen Traceback. Exit-Codes laufen nur über `EXIT_OK`/`EXIT_INVALID_INPUT`.
- **Dateien schreiben:** Geschrieben wird nur über `write_text_atomically`, mit temporärer Datei, `fsync` und `os.replace`. Es bleibt keine halbe Datei zurück, die neue Datei hat Rechte `0600`.
- **CLI-Regeln:** eigene Funktion `_export_transactions`, `main` leitet nur weiter, Texte englisch, Fehler gehen nach stderr. Die Export-Meldung ist kein gemeinsamer Text von `cli` und `web`, deshalb bleibt sie privat in `cli.py`. `.claude/rules/cli.md` muss nicht geändert werden.
- **Abhängigkeiten:** nur die Standardbibliothek.

## Änderung an docs/architektur.md
Anker: In der Tabelle unter „Schichten und Importrichtung“ wird die bestehende Zeile, die mit `` | `storage.py`    | `` beginnt, ersetzt durch:

```
| `storage.py`    | Buchungen lesen und atomar schreiben (`JsonStorage`, `write_text_atomically`), IDs vergeben, Buchungen ändern und löschen (`UnknownTransactionId`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) und in CSV-Text umwandeln (`format_csv_transactions`) | `models`                         |
```

Begründung: Der Export ist das Gegenstück zum Import und gehört in dieselbe Schicht. Die Tabelle nennt die öffentlichen Funktionen von `storage`.

## Automatisch getroffene Entscheidungen
- **Vorhandene Zieldatei (Frage 1):** Fehler, `--force` überschreibt. So geht nichts versehentlich verloren, und Überschreiben bleibt trotzdem möglich.
- **Zeilenende (Frage 2):** `\n` über `lineterminator="\n"`. Das ist plattformunabhängig lesbar, und `import` liest beide Varianten.
- **Betrag (Frage 3):** immer zwei Nachkommastellen über `f"{amount:.2f}"`. Das entspricht einem Kontoauszug, und der Roundtrip bleibt verlustfrei.
- **Export in die eigene JSON-Datei (Frage 4):** wird über den aufgelösten Pfad abgelehnt, auch mit `--force`. Sonst könnte `--force` das Haushaltsbuch selbst zerstören.
- **Reihenfolge der Prüfungen:** Monat, dann eigene JSON-Datei, dann Verzeichnis, dann vorhandene Datei. Fehler in der Eingabe kommen so vor Dateifragen, und Kriterium 11 greift unabhängig von `--force`.
- **Ziel ist ein Verzeichnis:** wird vor der Existenzprüfung erkannt und als `Cannot write file` gemeldet. Kriterium 10 verlangt diese Meldung, und `Path.exists()` würde sonst „already exists“ melden.
- **Pfad in Meldungen:** so, wie der Nutzer ihn angegeben hat (`args.csv_file`), nicht aufgelöst. Das entspricht dem Beispiel und dem Verhalten von `import`.
- **Export-Meldung in `cli.py` statt `formatting.py`:** Nur die Kommandozeile exportiert. So sind keine Änderungen an `.claude/rules/cli.md` und an der Zeile zu `formatting` in der Architektur nötig.
- **Test „keine Rechte“:** wird über ein `os.replace` geprüft, das per `monkeypatch` scheitert, statt über `chmod`. Das ist deterministisch und läuft auch als root und unter jedem Betriebssystem.

## Risiken und offene Fragen
- `write_text_atomically` öffnet die Datei im Textmodus ohne `newline`-Argument (`storage.py:157`). Unter Windows würde `\n` zu `\r\n`. Unter macOS und Linux ist das egal, und `import` liest beides. Eine spätere Härtung mit `newline=""` wäre möglich, gehört aber nicht zu dieser Aufgabe.
- Vergleich über `resolve()` erkennt keine Hardlinks auf die JSON-Datei. Das ist ein seltener Randfall, `Path.samefile` wäre bei vorhandener Datei eine mögliche Ergänzung.
- Ein Symlink als Ziel wird durch `os.replace` ersetzt und nicht durchgeschrieben. Das ist hinnehmbar und durch `--force` bewusst gewählt.
