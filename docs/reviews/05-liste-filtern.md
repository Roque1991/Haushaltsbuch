# Review: Aufgabe 05 – Liste filtern

## Ergebnis
kritisch: 0, sollte: 0, Kleinigkeit: 4
pytest: 198/198 bestanden, ruff: keine Befunde

Geprüft wurde gegen `feat/04-buchungen-korrigieren`. `git diff feat/04-buchungen-korrigieren...HEAD` ist leer, es gibt also keine Commits über dem Basis-Branch. Alle Änderungen liegen uncommittet im Arbeitsverzeichnis: `src/haushaltsbuch/{cli,models,reports}.py`, `tests/test_{cli,models,reports}.py` und der neue, nicht verfolgte Plan `docs/plaene/05-liste-filtern.md`. Der Code hält sich an den Plan. Die Schichten und ihre Importrichtung stimmen. `storage.all()` steht außerhalb jedes `try`-Blocks (src/haushaltsbuch/cli.py:147). Beträge laufen nur über `format_amount`, und `_parse_month` wird wiederverwendet statt neu geschrieben. Die Meldung für eine unbekannte Kategorie steht nur an einer Stelle, in `validate_category` (src/haushaltsbuch/models.py:15).

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| Kleinigkeit | tests/test_cli.py:474 | Die innere Funktion `stored` reicht ihre Argumente nur an `_stored` weiter und bringt nichts. | `_stored(...)` direkt aufrufen. |
| Kleinigkeit | tests/test_reports.py:174, tests/test_cli.py:474 | Der Parametername `id` verdeckt die eingebaute Funktion `id` (Built-in). Das bestehende `_stored` macht es genauso, ruff meldet es nicht. | Bei Gelegenheit in `transaction_id` umbenennen. |
| Kleinigkeit | src/haushaltsbuch/reports.py:46 | Nach der Prüfung `(year is None) != (month is None)` reicht `if year is not None:`. Der Zusatz `and month is not None` ist doppelt. | Vereinfachen (optional, vermutlich für den Typprüfer gedacht). |
| Kleinigkeit | tests/test_cli.py:598 | Der Test prüft nur den Exit-Code 2, nicht, dass `argparse` eine Meldung nach `stderr` schreibt. Die Aufgabe verlangt das auch nicht ausdrücklich. | Optional `capsys` nutzen und prüfen, dass `stderr` nicht leer ist. |

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 `list` ohne Optionen zeigt alles | src/haushaltsbuch/cli.py:141, reports.py:37 | test_cli.py `test_list_prints_example_output`; test_reports.py:194 |
| 2 `--month`, andere Jahre ausgeschlossen, ungültiger Monat inkl. `0000-01` | cli.py:42, 144; cli.py:178 (`_parse_month`) | test_cli.py:519, 581 (parametrisiert); test_reports.py `test_filter_by_month_excludes_other_months_and_years` |
| 3 `--category`, unbekannte → `Error: unknown category '<name>'`, Exit 1 | cli.py:43, 148; models.py:15 | test_cli.py `test_list_unknown_category_returns_exit_code_1`; test_models.py `test_validate_category_rejects_unknown_category_with_message` |
| 4 beide Filter als UND | reports.py:60 (`_matches`) | test_cli.py `test_list_filtered_by_month_and_category_prints_example_output`; test_reports.py `test_filter_by_month_and_category_combined` |
| 5 Kopfzeile, feste Spalten | cli.py:130 (`_format_list_line`), 157 | test_cli.py `test_list_prints_example_output` (exakte Ausgabe) |
| 6 `format_amount`, bündig bis `-10.000,00 €` | cli.py:163 | test_cli.py `test_list_large_amount_is_aligned` |
| 7 keine Leerzeichen am Zeilenende | cli.py:139 (`rstrip`) | test_cli.py `test_list_has_no_trailing_whitespace`, Zeile mit `salary` im Beispieltest |
| 8 Sortierung nach Datum, dann ID | reports.py:56 | test_reports.py `test_filter_sorts_by_date_then_id`; test_cli.py Beispiel 1 |
| 9 Beschreibung ungekürzt | cli.py:138 | test_cli.py `test_list_shows_full_long_description` |
| 10 leeres Ergebnis → `No transactions found.`, Exit 0 | cli.py:152 | test_cli.py `test_list_unknown_match_…`, `test_list_missing_file_…` (Datei wird nicht angelegt), `test_list_empty_book_…` |
| 11 fehlender Wert → argparse, Exit 2 | cli.py:42-43 | test_cli.py:598 |
| 12 reine Funktion mit eigener Parameterprüfung | reports.py:37-65 | test_reports.py: Tests für ungültigen Monat, ungültiges Jahr, Jahr ohne Monat, Monat ohne Jahr und unbekannte Kategorie; `test_filter_does_not_modify_input_list` |
| 13 `_parse_month` wiederverwendet, `_list_transactions(storage, args)` | cli.py:142, 144, 256 | indirekt über die CLI-Tests |
| 14 Spaltenbreiten als Konstanten | cli.py:19-24 | – (Code-Regel) |
| 15 `reports` importiert nur `models` und Standardbibliothek, alles englisch | reports.py:9 | test_reports.py `test_reports_module_imports_only_models_and_stdlib` |
| 16 TDD | laut Ablauf: zuerst Tests (Rot-Phase) | lässt sich am uncommitteten Stand nicht belegen |
| 17 Tests in test_reports.py ohne Dateisystem | – | alle Punkte vorhanden |
| 18 Tests in test_cli.py | – | alle Punkte vorhanden, dazu `test_list_does_not_catch_corrupt_file_error` |
| 19 bestehende Tests angepasst | – | test_cli.py:23 (`-12,50 €`), test_cli.py:461 (`splitlines()[1]`) |
| 20 alles grün, ruff ohne Befund | – | 198 bestanden, `All checks passed!` |

Nicht im Umfang: Es ist nichts hineingeraten, also keine Zeiträume, keine Textsuche, keine Summenzeile und keine anderen Sortierungen. README und CHANGELOG sind noch nicht nachgezogen; das macht laut Ablauf der `doku-schreiber`.
