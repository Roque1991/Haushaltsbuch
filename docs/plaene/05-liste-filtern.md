# Plan: Aufgabe 05 – Liste filtern

## Ziel
`list` bekommt die Filter `--month YYYY-MM` und `--category <name>` (kombinierbar per UND) und eine Tabelle mit Kopfzeile und festen Spalten, sortiert nach Datum und ID. Filtern und Sortieren übernimmt eine reine Funktion in `reports.py` (ohne Seiteneffekte, gleiche Eingabe ergibt immer dasselbe Ergebnis). Prüfen der Eingaben und Formatieren macht `cli.py`.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `src/haushaltsbuch/models.py` | models | geändert | Kategorieprüfung aus `Transaction.__post_init__` (`models.py:34-35`) in `validate_category` auslagern. Damit steht der Wortlaut `unknown category '<name>'` an genau einer Stelle. |
| `src/haushaltsbuch/reports.py` | reports | geändert | Neue Funktion `filter_transactions` hinzufügen. Sie nutzt das vorhandene `_validate_month` (`reports.py:33`) und `validate_category`. |
| `src/haushaltsbuch/cli.py` | cli | geändert | Optionen `--month`/`--category` am `list`-Parser (`cli.py:35`) ergänzen. `_list_transactions(storage, args)` neu schreiben (`cli.py:123-126`) und dabei `_parse_month` (`cli.py:138`) wiederverwenden. Neue Spaltenkonstanten und eine Funktion für Tabellenzeilen anlegen, in `main` `args` übergeben (`cli.py:216`). |
| `tests/test_models.py` | Test | geändert | Test für `validate_category` |
| `tests/test_reports.py` | Test | geändert | Tests für `filter_transactions` ohne Dateisystem |
| `tests/test_cli.py` | Test | geändert | Neue `list`-Tests. Bestehende Tests anpassen: `test_new_transaction_appears_in_list` (`tests/test_cli.py:16`) und `test_list_shows_id_as_first_column` (`tests/test_cli.py:458`). |

## Neue Funktionen mit Signatur
- `models.validate_category(category: str) -> None`: Wirft `InvalidTransaction("unknown category '<name>'")`, wenn `category` nicht in `CATEGORIES` steht. `Transaction.__post_init__` ruft sie statt der bisherigen Inline-Prüfung auf.
- `reports.filter_transactions(transactions: Iterable[Transaction], year: int | None = None, month: int | None = None, category: str | None = None) -> list[Transaction]`:
  - Liefert eine neue Liste der passenden Buchungen, sortiert nach `(date, id)`.
  - Wirft `ValueError`, wenn nur `year` oder nur `month` gesetzt ist.
  - Bei ungültigem Monat oder Jahr wirft das vorhandene `_validate_month` den `ValueError`.
  - Bei unbekannter Kategorie wirft `validate_category` den Fehler, und zwar `InvalidTransaction`, eine Unterklasse von `ValueError`.
- `cli._list_transactions(storage: JsonStorage, args: argparse.Namespace) -> int`: Ablauf:
  1. Monat mit `_parse_month` lesen, falls angegeben, im `try`-Block.
  2. `storage.all()` außerhalb jedes `try`-Blocks aufrufen.
  3. `filter_transactions` im `try`-Block aufrufen.
  4. Je nach Ergebnis `No transactions found.` ausgeben oder Kopfzeile und Zeilen. Fehler gehen als `Error: …` nach `stderr` mit `EXIT_INVALID_INPUT`.
- `cli._format_list_line(id_text: str, date_text: str, category: str, amount_text: str, description: str) -> str`: Baut eine Tabellenzeile mit festen Breiten und entfernt mit `rstrip()` die Leerzeichen am Zeilenende. Wird für Kopfzeile und Buchungszeilen genutzt.
- Neue Konstanten in `cli.py`: `ID_COLUMN_WIDTH = 4`, `DATE_COLUMN_WIDTH = 10`, `COLUMN_GAP = "  "`. Dazu kommen die vorhandenen `CATEGORY_COLUMN_WIDTH = 10` und `AMOUNT_COLUMN_WIDTH = 12` (`cli.py:19-20`).
  - Zeilenaufbau: `f"{id:>4}{GAP}{date:<10}{GAP}{category:<10}{amount:>12}{GAP}{description}".rstrip()`.
  - Abgeglichen mit dem Beispiel: Kopfzeile `"  ID  Date        Category        Amount  Description"` und Zeile `"   5  2026-02-28  groceries     -12,50 €  Bakery"` stimmen.

## Testfälle
| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| tests/test_models.py | `test_validate_category_rejects_unknown_category_with_message` | `InvalidTransaction` mit `unknown category 'hobby'` | 3, 12 |
| tests/test_reports.py | `test_filter_without_filters_returns_all_transactions` | ohne Parameter alle Buchungen | 1 |
| tests/test_reports.py | `test_filter_by_month_excludes_other_months_and_years` | März 2026 ohne Februar, April und 2025-03 | 2, 17 |
| tests/test_reports.py | `test_filter_by_category` | nur die Kategorie | 3, 17 |
| tests/test_reports.py | `test_filter_by_month_and_category_combined` | UND-Verknüpfung | 4, 17 |
| tests/test_reports.py | `test_filter_sorts_by_date_then_id` | unsortierte Eingabe, gleiches Datum mit IDs 7 und 3, Ergebnis 3 vor 7 | 8, 17 |
| tests/test_reports.py | `test_filter_empty_list_returns_empty_list` | `[]` → `[]` | 10, 17 |
| tests/test_reports.py | `test_filter_does_not_modify_input_list` | Eingabeliste nach dem Aufruf unverändert (rein) | 12 |
| tests/test_reports.py | `test_filter_invalid_month_raises_value_error` (parametrisiert 0, 13) | `ValueError` | 12, 17 |
| tests/test_reports.py | `test_filter_invalid_year_raises_value_error` | Jahr 0 → `ValueError` | 12, 17 |
| tests/test_reports.py | `test_filter_year_without_month_raises_value_error` | `ValueError` | 12, 17 |
| tests/test_reports.py | `test_filter_month_without_year_raises_value_error` | `ValueError` | 12, 17 |
| tests/test_reports.py | `test_filter_unknown_category_raises_value_error` | `ValueError` | 12, 17 |
| tests/test_reports.py | `test_reports_module_imports_only_models_and_stdlib` (vorhanden) | bleibt grün | 15 |
| tests/test_cli.py | `test_list_prints_example_output` | Beispiel 1, exakte Ausgabe mit den 5 Buchungen per `_prepare_book` | 1, 5, 6, 7, 8, 9 |
| tests/test_cli.py | `test_list_filtered_by_month_and_category_prints_example_output` | Beispiel 2, exakt | 2, 3, 4 |
| tests/test_cli.py | `test_list_unknown_match_prints_no_transactions_found` | Beispiel 3 (`--category leisure`): `No transactions found.\n`, Exit 0 | 10 |
| tests/test_cli.py | `test_list_month_excludes_same_month_of_other_year` | Buchung 2025-03 fehlt bei `--month 2026-03` | 2 |
| tests/test_cli.py | `test_list_large_amount_is_aligned` | Mit `-10000.00` beginnt die Beschreibung in Kopf- und allen Zeilen an derselben Stelle (Index von `"  "` + Beschreibungstext) | 6 |
| tests/test_cli.py | `test_list_has_no_trailing_whitespace` | keine Zeile endet auf Leerzeichen, auch nicht bei leerer Beschreibung | 7 |
| tests/test_cli.py | `test_list_shows_full_long_description` | Beschreibung mit 80 Zeichen ungekürzt | 9 |
| tests/test_cli.py | `test_list_missing_file_prints_no_transactions_found` | fehlende Datei, Exit 0, Datei wird nicht angelegt | 10 |
| tests/test_cli.py | `test_list_empty_book_prints_no_transactions_found` | Datei mit `[]` | 10 |
| tests/test_cli.py | `test_list_invalid_month_returns_exit_code_1` (parametrisiert `2026-3`, `2026-13`, `march`, `0000-01`) | exakt `Error: Invalid month '<x>', expected YYYY-MM\n`, Exit 1 | 2 |
| tests/test_cli.py | `test_list_unknown_category_returns_exit_code_1` | exakt `Error: unknown category 'hobby'\n`, Exit 1 | 3 |
| tests/test_cli.py | `test_list_option_without_value_exits_with_code_2` (parametrisiert `--month`, `--category`) | `SystemExit` mit Code 2 | 11 |
| tests/test_cli.py | `test_list_does_not_catch_corrupt_file_error` | doppelte IDs, `--category groceries` → `ValueError` kommt durch | Architektur (storage nicht im `try`) |
| tests/test_cli.py | `test_new_transaction_appears_in_list` (anpassen, Zeile 16) | erwartet `-12,50 €` statt `-12.50` | 19 |
| tests/test_cli.py | `test_list_shows_id_as_first_column` (anpassen, Zeile 458) | zweite Zeile (nach der Kopfzeile) beginnt mit `"   1  2026-12-01"` | 19 |

## Reihenfolge (TDD)
1. Test `test_validate_category_rejects_unknown_category_with_message` → `validate_category` in `models.py` anlegen und `__post_init__` darauf umstellen. Die vorhandenen Tests (u. a. `test_new_with_unknown_category_prints_message`) bleiben grün.
2. `test_filter_without_filters_returns_all_transactions` und `test_filter_empty_list_returns_empty_list` → `filter_transactions` gibt `sorted(...)` zurück.
3. `test_filter_sorts_by_date_then_id` → Sortierschlüssel `(date, id)` ergänzen.
4. `test_filter_by_month_excludes_other_months_and_years` → Monatsfilter einbauen.
5. Tests für ungültigen Monat und Jahr sowie für Jahr ohne Monat und Monat ohne Jahr → Validierung über `_validate_month` und eine Prüfung, dass `year` und `month` nur gemeinsam gesetzt sind.
6. `test_filter_by_category`, `test_filter_unknown_category_raises_value_error`, `test_filter_by_month_and_category_combined` → Kategoriefilter mit `validate_category`.
7. `test_filter_does_not_modify_input_list` → sollte sofort grün sein. Die Reinheit wird damit nur abgesichert.
8. `test_list_prints_example_output` und die angepassten bestehenden `list`-Tests → Konstanten, `_format_list_line`, neues `_list_transactions(storage, args)`, `main` übergibt `args`.
9. `test_list_has_no_trailing_whitespace`, `test_list_large_amount_is_aligned`, `test_list_shows_full_long_description` → sollten mit Schritt 8 grün sein. Falls nicht: `rstrip` und Breiten nachziehen.
10. Leeres Ergebnis (fehlende Datei, `[]`, kein Treffer) → Ausgabe `No transactions found.`
11. `test_list_filtered_by_month_and_category_prints_example_output` → Optionen `--month` (help `YYYY-MM`) und `--category` am Parser, Aufruf von `_parse_month` und `filter_transactions`.
12. Tests für ungültigen Monat, unbekannte Kategorie und fehlenden Wert → Fehlerpfade mit `try`/`except ValueError` nur um `_parse_month` bzw. `filter_transactions`, nicht um `storage.all()`.
13. `test_list_does_not_catch_corrupt_file_error` → sichert die Trennung ab. Danach die ganze Suite und `ruff check` laufen lassen.

## Architektur-Check
- **Schichten:** `reports` importiert nur `models` (`Transaction`, `validate_category`) und die Standardbibliothek; der vorhandene AST-Test prüft das. `cli` importiert `filter_transactions`, der Import zeigt also nach links.
- **Reine Rechnung in `reports`:** `filter_transactions` bekommt die Liste übergeben, gibt eine neue Liste zurück, greift auf keine Datei zu und gibt nichts aus.
- **Parameterprüfung in `reports`:** Die Funktion wirft selbst `ValueError` bei ungültigem Monat oder Jahr. Das entspricht der getroffenen Entscheidung, auch wenn `cli` vorher prüft.
- **Fehlerbehandlung:** Nur `cli.py` fängt `ValueError` ab und gibt `Error: …` mit `EXIT_INVALID_INPUT` aus. `storage.all()` steht außerhalb jedes `try`-Blocks, sodass eine kaputte Datei als Traceback durchkommt (`.claude/rules/cli.md`). Für Monat und Filter reicht `ValueError`, ein eigener Fehlertyp ist nicht nötig.
- **Kategorien:** Die Kategorien stehen weiterhin nur in `CATEGORIES`. Der Wortlaut der Meldung steht nur in `validate_category`, die `new`, `edit`, `import` und `list` gemeinsam nutzen.
- **Beträge:** Ausgabe nur über `format_amount`, kein `float`. Tests erzeugen Beträge aus Strings bzw. aus JSON-Strings.
- **Ausgabe:** feste Spaltenbreiten als Konstanten, bündig bis `-10.000,00 €`, wie entschieden.
- **Weitere Regeln:** `_parse_month` wird wiederverwendet, ohne zweite Umsetzung. Der Unterbefehl heißt `_list_transactions(storage, args)`. Code und Meldungen sind englisch. Laufzeit nur mit der Standardbibliothek.
- **Doku-Dateien:** Weder `docs/architektur.md` noch `.claude/rules/` müssen geändert werden.

## Automatisch getroffene Entscheidungen
- **Unbekannte Kategorie im Filter (offene Frage 1):** Exit-Code 1 mit `Error: unknown category '<name>'`, ohne argparse-`choices`, also ohne die automatische Wertprüfung von argparse. So ist die Meldung gleich wie bei `new`, und `CATEGORIES` wird nur in Modell und Reports geprüft.
- **Kopfzeile (offene Frage 2):** ja, wie im Beispiel. Ohne Überschrift ist die ID-Spalte unverständlich.
- **Wortlaut der Kategoriemeldung an einer Stelle:** Neues `models.validate_category` wirft `InvalidTransaction`, eine Unterklasse von `ValueError`. Damit ist Kriterium 12 erfüllt, und der Meldungstext wird in `reports` nicht doppelt geschrieben.
- **Reihenfolge in `_list_transactions`:** erst `_parse_month`, dann `storage.all()`, dann `filter_transactions`. Ein ungültiger Monat wird so auch ohne Datei gemeldet, und `storage` steht nie im `try`-Block.
- **Sortierung bei `id is None`:** Schlüssel `(date, id or 0)`. Gespeicherte Buchungen haben immer eine ID. Der Schlüssel verhindert nur einen `TypeError`, wenn die reine Funktion ungespeicherte Buchungen bekommt.
- **Leeres `--category ""`:** gilt als unbekannte Kategorie (Exit 1), weil nur `None` „kein Filter“ bedeutet.
- **Prüfreihenfolge bei zwei Fehlern:** Ist der Monat ungültig und die Kategorie unbekannt, wird nur der Monatsfehler gemeldet.
- **`rstrip` auf der ganzen Zeile:** Auch Leerzeichen am Ende einer Beschreibung entfallen in der Anzeige. Das entspricht wörtlich Kriterium 7, die gespeicherten Daten bleiben unverändert.
- **Hilfetext:** `list` bekommt `help="show transactions, optionally filtered by month and category"`, `--month` bekommt `help="YYYY-MM"`.

## Risiken und offene Fragen
- Die Kategoriespalte hat 10 Zeichen ohne Abstand zur Betragsspalte. `-10.000,00 €` füllt die 12 Zeichen der Betragsspalte genau aus. Eine künftige Kategorie mit 10 Zeichen würde daher direkt an den Betrag stoßen. Mit den heutigen Kategorien (höchstens 9 Zeichen) ist das unkritisch; der Bericht hat dasselbe Verhalten.
- Kriterium 19 nennt `tests/test_cli.py:13`. Der Test steht tatsächlich in Zeile 16, gemeint ist derselbe Test.
- `README.md`/`CHANGELOG.md` (neue `list`-Optionen) zieht der `doku-schreiber` nach, sie gehören nicht in diesen Plan.
