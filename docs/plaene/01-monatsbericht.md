# Plan: Aufgabe 01 – Monatsbericht

## Ziel
Neuer Befehl `haushaltsbuch report <YYYY-MM>`. Er zeigt für einen Monat die Ausgaben je Kategorie mit Summe und Prozentanteil, sortiert nach Betrag, und darunter die Zeile `Total`. Die Berechnung liegt als reine Funktion (ohne Seiteneffekte) in `reports.py`, Eingabe und Ausgabe liegen in `cli.py`.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `src/haushaltsbuch/reports.py` | reports | neu | Ergebnistypen `CategoryExpense`, `MonthlyReport` und die reine Funktion `monthly_expense_report`. Importiert nur `models` und die Standardbibliothek (`dataclasses`, `datetime`, `decimal`). |
| `src/haushaltsbuch/cli.py` | cli | geändert | Unterbefehl `report` in `_build_parser` (`cli.py:15-27`) eintragen und in `main` verteilen (`cli.py:52-57`). Dazu kommen `format_amount`, `format_percentage`, `_parse_month` und `_show_monthly_report`. Import von `monthly_expense_report` zwischen `models` und `storage` einsortieren (ruff `I`). |
| `tests/test_reports.py` | Test | neu | Tests der reinen Funktion mit `Transaction`-Objekten im Speicher, ohne Dateisystem |
| `tests/test_cli.py` | Test | geändert | Tests für den Befehl `report` sowie für `format_amount` und `format_percentage` |

Wiederverwendet werden:
- `JsonStorage.all()`: liefert `[]`, wenn die Datei fehlt (`storage.py:20-22`). Damit ist Kriterium 11 ohne neuen Code erfüllt.
- `Transaction` und `CATEGORIES` aus `models.py:7` und `models.py:16`.
- `EXIT_OK` und `EXIT_INVALID_INPUT` aus `cli.py:11-12`.

## Neue Funktionen mit Signatur
- `reports.CategoryExpense` (frozen dataclass, also unveränderlich): Felder `category: str`, `total: Decimal` (negativ) und `percentage: Decimal` (auf eine Nachkommastelle gerundet). Eine Zeile des Berichts.
- `reports.MonthlyReport` (frozen dataclass): Felder `year: int`, `month: int`, `rows: tuple[CategoryExpense, ...]` und `total: Decimal`. Bei leerem Monat gilt `rows == ()` und `total == Decimal("0")`.
- `reports.monthly_expense_report(transactions: Iterable[Transaction], year: int, month: int) -> MonthlyReport`: filtert auf Ausgaben im angegebenen Monat und summiert je Kategorie. Prozentwerte sind `(total / month_total * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)`, die Division läuft nur, wenn Zeilen vorhanden sind. Sortiert wird mit dem Schlüssel `(total, category)`; da Ausgaben negativ sind, steht die größte Ausgabe zuerst. Ein ungültiger Monat oder ein ungültiges Jahr wirft `ValueError`, Prüfung über `datetime.date(year, month, 1)`.
- `cli.format_amount(amount: Decimal) -> str`: formatiert z. B. als `-1.250,00 €`. Umsetzung über `f"{amount:,.2f}"` auf dem `Decimal` mit anschließendem Tausch von `,` und `.`. Kein `locale`, kein `float`.
- `cli.format_percentage(percentage: Decimal) -> str`: formatiert z. B. als `72,0 %` (eine Nachkommastelle, Komma, Leerzeichen vor `%`).
- `cli._parse_month(text: str) -> tuple[int, int]`: prüft den Text mit `re.fullmatch(r"[0-9]{4}-[0-9]{2}", text)` und danach mit `datetime.date(year, month, 1)`. So fallen auch `2026-13` und `0000-05` durch. Jeder Fehler wirft `ValueError(f"Invalid month '{text}', expected YYYY-MM")`. Innerhalb von `except` mit `raise ... from None` werfen, sonst meldet ruff `B904`.
- `cli._show_monthly_report(storage: JsonStorage, args: argparse.Namespace) -> int`: Ablauf in dieser Reihenfolge:
  1. `_parse_month` aufrufen. Bei `ValueError` eine Zeile `Error: …` nach `stderr` schreiben und `EXIT_INVALID_INPUT` zurückgeben.
  2. `storage.all()` aufrufen, ohne Fehler abzufangen.
  3. `monthly_expense_report` aufrufen.
  4. Sind keine Zeilen vorhanden, `No expenses in YYYY-MM.` ausgeben. Sonst die Kopfzeile `Report YYYY-MM`, die Zeilen und `Total` mit `100,0 %` ausgeben.
  5. `EXIT_OK` zurückgeben.

  Feste Spaltenbreiten `f"{label:<10}{format_amount(total):>12}{format_percentage(pct):>9}"` geben das Beispiel aus der Aufgabe zeichengenau wieder und richten auch `-10.000,00 €` (12 Zeichen) sauber aus. Die Breiten als benannte Konstanten anlegen, z. B. `CATEGORY_COLUMN_WIDTH`.

## Testfälle
| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| tests/test_reports.py | `test_sums_expenses_per_category` | Zwei Buchungen `groceries` (-200.00, -100.00) ergeben eine Zeile mit `Decimal("-300.00")` | 1 |
| tests/test_reports.py | `test_total_is_sum_of_all_expenses` | `report.total == Decimal("-1250.00")` für die Beispieldaten | 6 |
| tests/test_reports.py | `test_ignores_transactions_from_other_months` | Buchungen vom letzten Tag des Vormonats und vom ersten Tag des Folgemonats zählen nicht | 2 |
| tests/test_reports.py | `test_ignores_same_month_of_other_year` | 2025-03 zählt nicht für 2026-03 | 2 |
| tests/test_reports.py | `test_includes_first_and_last_day_of_month` | Buchungen vom 01. und 31. März zählen | 2 |
| tests/test_reports.py | `test_ignores_income` | `salary 2500.00` beeinflusst weder Zeilen noch Total noch Prozente | 3 |
| tests/test_reports.py | `test_only_income_gives_empty_report` | Nur Einnahmen ergeben `rows == ()` und `total == Decimal("0")` | 3, 10 |
| tests/test_reports.py | `test_empty_transaction_list_gives_empty_report` | Leere Liste ergibt einen leeren Bericht, ohne Division durch null | 10 |
| tests/test_reports.py | `test_categories_without_expenses_are_omitted` | Nur Kategorien mit Ausgaben erscheinen | 4 |
| tests/test_reports.py | `test_rows_sorted_by_largest_expense_first` | Reihenfolge rent, groceries, transport | 5 |
| tests/test_reports.py | `test_equal_totals_sorted_alphabetically` | Gleiche Beträge werden nach Kategorie alphabetisch sortiert | 5 |
| tests/test_reports.py | `test_percentages_of_example` | 72.0 / 24.0 / 4.0 | 1, 8 |
| tests/test_reports.py | `test_three_equal_expenses_give_33_3_percent_each` | Jede Zeile hat `Decimal("33.3")` | 8 |
| tests/test_reports.py | `test_percentage_rounds_half_up` | rent -39.98 und groceries -0.02 ergeben 100.0 und 0.1 (`ROUND_HALF_EVEN` gäbe 0.0) | 8 |
| tests/test_reports.py | `test_amounts_and_percentages_are_exact_decimals` | -0.10 + -0.20 ergibt genau `Decimal("-0.30")`, alle Werte sind `Decimal` | 7 |
| tests/test_reports.py | `test_invalid_month_raises_value_error` | Monat 0 und 13 werfen `ValueError` (parametrisiert) | Entscheidung „Validierung in reports“ |
| tests/test_reports.py | `test_invalid_year_raises_value_error` | Jahr 0 wirft `ValueError` | Entscheidung „Validierung in reports“ |
| tests/test_reports.py | `test_reports_module_imports_only_models_and_stdlib` | Untersucht `reports.py` per `ast`: kein Import von `storage` oder `cli`, kein `print`, kein `open` | 15 |
| tests/test_cli.py | `test_format_amount_uses_german_separators_and_euro_sign` | `Decimal("-1250.00")` wird zu `-1.250,00 €`, `Decimal("12.5")` zu `12,50 €` | 9 |
| tests/test_cli.py | `test_format_percentage_uses_comma_and_space` | `Decimal("72.0")` wird zu `72,0 %` | 9 |
| tests/test_cli.py | `test_report_prints_example_output` | Die Beispieldaten werden mit `new` angelegt, die `stdout` von `report 2026-03` entspricht genau dem Beispieltext, Exit-Code 0 | 1, 5, 6, 9, 16, 17 |
| tests/test_cli.py | `test_report_large_amount_is_aligned` | Bei `-10.000,00 €` haben alle Zeilen dieselbe Länge | Entscheidung „Tabellenausgabe“ |
| tests/test_cli.py | `test_report_empty_month_prints_no_expenses` | `No expenses in 2026-03.` auf `stdout`, Exit-Code 0 | 10 |
| tests/test_cli.py | `test_report_month_with_only_income_prints_no_expenses` | wie oben, mit nur einer Einnahme | 10 |
| tests/test_cli.py | `test_report_missing_file_prints_no_expenses` | `--file` zeigt auf eine nicht existierende Datei in `tmp_path`, Exit-Code 0 | 11 |
| tests/test_cli.py | `test_report_invalid_month_returns_exit_code_1` | parametrisiert mit `2026-3`, `2026-13`, `03-2026`, `march` und `0000-05`. Erwartet wird genau `Error: Invalid month '<eingabe>', expected YYYY-MM` auf `stderr`, ohne `Traceback`, Exit-Code 1 | 12 |
| tests/test_cli.py | `test_report_without_month_exits_with_code_2` | `pytest.raises(SystemExit)`, `code == 2` | 13 |

## Reihenfolge (TDD)
1. `test_empty_transaction_list_gives_empty_report`: `reports.py` mit den beiden Dataclasses und einer Funktion anlegen, die einen leeren Bericht liefert.
2. `test_sums_expenses_per_category` und `test_total_is_sum_of_all_expenses`: je Kategorie und insgesamt summieren.
3. `test_ignores_income`, `test_only_income_gives_empty_report` und `test_categories_without_expenses_are_omitted`: nur `amount < 0` berücksichtigen.
4. Die drei Monatsfilter-Tests: nach `date.year == year and date.month == month` filtern.
5. `test_rows_sorted_by_largest_expense_first` und `test_equal_totals_sorted_alphabetically`: mit dem Schlüssel `(total, category)` sortieren.
6. Die Prozent-Tests, darunter `test_percentage_rounds_half_up`: `quantize` mit `ROUND_HALF_UP`, Division nur bei vorhandenen Zeilen.
7. `test_amounts_and_percentages_are_exact_decimals`: sollte schon grün sein. Andernfalls nachbessern, Startwert der Summen ist `Decimal("0")`.
8. `test_invalid_month_raises_value_error` und `test_invalid_year_raises_value_error`: Prüfung über `datetime.date(year, month, 1)`.
9. `test_reports_module_imports_only_models_and_stdlib`: sollte schon grün sein und dient als Absicherung.
10. `test_format_amount_uses_german_separators_and_euro_sign` → `format_amount`.
11. `test_format_percentage_uses_comma_and_space` → `format_percentage`.
12. `test_report_without_month_exits_with_code_2`: Subparser `report` mit dem Pflichtargument `month` und englischem Hilfetext anlegen.
13. `test_report_empty_month_prints_no_expenses`, `..._only_income_...` und `test_report_missing_file_prints_no_expenses`: `_show_monthly_report` mit leerem Zweig anlegen und in `main` verteilen.
14. `test_report_prints_example_output` und `test_report_large_amount_is_aligned`: Tabellenausgabe mit festen Breiten.
15. `test_report_invalid_month_returns_exit_code_1`: `_parse_month` anlegen und den `ValueError` in `_show_monthly_report` abfangen.
16. Abschluss: `.venv/bin/python -m pytest` ist grün und `.venv/bin/ruff check` meldet keinen Befund.

## Architektur-Check
- **Schichten:** `reports` importiert nur `models` und die Standardbibliothek, `cli` importiert `reports`. Kein Import zeigt nach rechts, abgesichert durch den AST-Test.
- **`reports` rechnet nur:** Die Funktion bekommt eine Liste übergeben, liest keine Datei, gibt nichts aus und formatiert keine Beträge. Die Formatierung (`format_amount`, `format_percentage`) liegt in `cli.py`, wie `.claude/rules/cli.md` es verlangt.
- **Decimal:** Summen und Prozente rechnen durchgehend mit `Decimal`, gerundet wird über `quantize`. Die Tests erzeugen Beträge nur aus Strings. Beim Formatieren entsteht nie ein `float`, auch nicht über `locale`.
- **Fehler:**
  - `reports` wirft `ValueError`, wie entschieden.
  - `cli` prüft das Format selbst und fängt nur den `ValueError` aus `_parse_month` ab. Ausgabe ist `Error: …` auf `stderr` mit `EXIT_INVALID_INPUT`.
  - Ein `ValueError` aus `reports` nach erfolgreicher CLI-Prüfung wäre ein Programmfehler. Er wird nicht abgefangen und bricht mit Traceback ab.
  - Eine kaputte JSON-Datei wird ebenfalls nicht abgefangen.
  - Exit-Code 2 kommt von `argparse`.
- **Laufzeitabhängigkeiten:** nur die Standardbibliothek (`re`, `datetime`, `decimal`, `dataclasses`).
- **Kategorien und `Transaction`:** Es werden keine Kategorien hart codiert, `Transaction` bleibt unverändert. Die Ergebnistypen sind ebenfalls frozen.
- **ruff (`E`, `F`, `W`, `I`, `B`, `UP`, Zeilenlänge 100):**
  - Imports sortieren.
  - `tuple[...]` und `X | None` statt `typing.Tuple`/`Optional` verwenden (`UP`).
  - `raise ... from None` in `_parse_month` (`B904`).
  - `Iterable` aus `collections.abc` importieren (`UP035`).
- **Englisch und Clean Code:** Befehl, Hilfetext, Meldungen und Testnamen sind englisch. Spaltenbreiten werden als benannte Konstanten angelegt.

## Risiken und offene Fragen
- **Feste Kategoriebreite 10:** Sie passt zu den heutigen `CATEGORIES`, deren längste Namen 9 Zeichen haben. Eine spätere Kategorie mit 10 oder mehr Zeichen würde die Ausrichtung verschieben. Nach der getroffenen Entscheidung reicht das, es sollte aber bekannt sein.
- **`format_amount` gibt es noch nicht:** Kriterium 9 setzt die Funktion voraus, sie entsteht erst mit diesem Plan. `_list_transactions` (`cli.py:46-49`) gibt Beträge weiter mit `f"{t.amount:>10}"` aus und verstößt damit gegen `.claude/rules/cli.md`. Außerdem folgt es nicht dem Muster `(storage, args)`. Beides ist nicht Teil dieser Aufgabe. Klären, ob das als eigene Aufgabe nachgezogen werden soll.
- **AST-Importtest (`test_reports_module_imports_only_models_and_stdlib`):** Er geht über die in Kriterium 19 genannten Testinhalte hinaus. Klären, ob er gewünscht ist oder ob die Prüfung von Kriterium 15 dem Reviewer überlassen bleibt.
- **Zeilen mit 0,0 %:** Sehr kleine Anteile (unter 0,05 %) erscheinen als `0,0 %`. Ebenso kann die Summe der gerundeten Zeilen von 100,0 abweichen (z. B. 99,9 % oder 100,1 %), während `Total` fest `100,0 %` zeigt. Kriterium 8 erlaubt das ausdrücklich.
- **Umfang des `.claude/rules/test.md`-Musters:** Es lautet `test/**/*.py` statt `tests/**/*.py` und hat keinen YAML-Frontmatter-Block (der `---`-Kopf am Dateianfang). Die Regel greift für `tests/` deshalb womöglich nicht automatisch. Für diesen Plan ist das ohne Folgen, die Regeln sind trotzdem berücksichtigt (eine Assertion-Idee pro Test, nur `tmp_path`).
