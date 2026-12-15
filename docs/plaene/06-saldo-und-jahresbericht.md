# Plan: Aufgabe 06 – Saldo und Jahresbericht

## Ziel
Der Monatsbericht `report YYYY-MM` zeigt unter der Ausgabentabelle zusätzlich Einnahmen (`Income`), Ausgaben (`Expenses`) und Saldo (`Balance`). Neu ist `report YYYY`: ein Jahresbericht mit diesen drei Werten für jeden der zwölf Monate und einer Summenzeile. Gerechnet wird in zwei reinen Funktionen in `reports.py` (reine Funktion: ohne Datei, ohne Ausgabe, nur Rückgabewert), formatiert wird nur in `cli.py`.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `src/haushaltsbuch/reports.py` | reports | geändert | neue Dataclasses `Balance`, `MonthlyBalance`, `YearlyReport`; neue Funktionen `monthly_balance`, `yearly_report`, `_validate_year`; `monthly_expense_report` (`reports.py:69`) und `_validate_month` (`reports.py:33`) bleiben unverändert und werden wiederverwendet |
| `src/haushaltsbuch/cli.py` | cli | geändert | Argument von `report` heißt jetzt `period`, Hilfetext `YYYY-MM or YYYY` (`cli.py:44-45`); neue Funktionen `_show_report` (verteilt), `_parse_year`, `_is_year`, `_show_yearly_report`, `_format_balance_line`, `_format_yearly_line`; `_show_monthly_report` (`cli.py:198`) gibt den Saldoblock aus und hat die neuen Leer-Meldungen; `main` ruft `_show_report` auf (`cli.py:254`); neue Konstanten `PERIOD_COLUMN_WIDTH = 10`, `YEARLY_AMOUNT_COLUMN_WIDTH = 14` |
| `tests/test_reports.py` | Tests | geändert | neue Tests für `monthly_balance` und `yearly_report` |
| `tests/test_cli.py` | Tests | geändert | `EXAMPLE_REPORT` (`tests/test_cli.py:40`) und drei Leer-Tests (`:93`, `:102`, `:111`) anpassen, Bündigkeitstest (`:83`) auf die Tabellenzeilen begrenzen, neue Tests für den Jahresbericht |

## Neue Funktionen mit Signatur
- `reports.Balance` (frozen dataclass): `income: Decimal`, `expenses: Decimal`. Dazu zwei Properties: `net -> Decimal` ist der Saldo `income + expenses`, `is_empty -> bool` ist wahr, wenn beide Werte 0 sind. Weil kein Betrag 0 sein darf, heißt das genau: keine Buchung.
- `reports.MonthlyBalance` (frozen dataclass): `month: int`, `balance: Balance`, also eine Zeile des Jahresberichts.
- `reports.YearlyReport` (frozen dataclass): `year: int`, `months: tuple[MonthlyBalance, ...]` (immer 12, Januar zuerst), `total: Balance`.
- `reports.monthly_balance(transactions: Iterable[Transaction], year: int, month: int) -> Balance`: summiert Einnahmen und Ausgaben eines Monats; wirft `ValueError` bei ungültigem Monat oder Jahr (über `_validate_month`).
- `reports.yearly_report(transactions: Iterable[Transaction], year: int) -> YearlyReport`: liefert für alle zwölf Monate eine `Balance` und die Jahressumme. Die Eingabe wird nur einmal durchlaufen, ein Generator reicht also. Wirft `ValueError` bei ungültigem Jahr.
- `reports._validate_year(year: int) -> None`: prüft mit `datetime.date(year, 1, 1)`, wirft `ValueError` für z. B. 0 oder 10000.
- `cli._is_year(text: str) -> bool`: wahr bei genau vier Ziffern (`[0-9]{4}`).
- `cli._parse_year(text: str) -> int`: aufgebaut wie `_parse_month` (`cli.py:178`); wirft `ValueError("Invalid year '<text>', expected YYYY")`.
- `cli._show_report(storage: JsonStorage, args: argparse.Namespace) -> int`: ruft bei `_is_year(args.period)` `_show_yearly_report` auf, sonst `_show_monthly_report`.
- `cli._show_yearly_report(storage: JsonStorage, args: argparse.Namespace) -> int`: gibt den Jahresbericht aus bzw. `No transactions in YYYY.`
- `cli._format_balance_line(label: str, amount: Decimal) -> str`: Bezeichnung linksbündig in Breite `CATEGORY_COLUMN_WIDTH`, Betrag `format_amount` rechtsbündig in Breite `AMOUNT_COLUMN_WIDTH`.
- `cli._format_yearly_line(label: str, income: str, expenses: str, balance: str) -> str`: Bezeichnung linksbündig in Breite 10, drei Texte rechtsbündig in Breite 14. Dient für die Kopfzeile und, mit `format_amount`, für die Monats- und `Total`-Zeilen.

## Testfälle
| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| tests/test_reports.py | `test_monthly_balance_of_example` | März-Beispiel: income 2500.00, expenses -1250.00, net 1250.00 | 3, 14, 19 |
| tests/test_reports.py | `test_monthly_balance_ignores_other_months_and_years` | Feb., Apr. und März 2025 zählen nicht | 19 |
| tests/test_reports.py | `test_monthly_balance_only_income_has_zero_expenses` | expenses == 0, net == income | 5, 19 |
| tests/test_reports.py | `test_monthly_balance_only_expenses_has_zero_income` | income == 0 | 19 |
| tests/test_reports.py | `test_monthly_balance_can_be_negative` | net < 0 bei mehr Ausgaben als Einnahmen | 19 |
| tests/test_reports.py | `test_monthly_balance_empty_list_is_empty` | Liste leer: `is_empty`, alles 0 | 6, 19 |
| tests/test_reports.py | `test_monthly_balance_with_transactions_is_not_empty` | `is_empty` ist falsch | 6 |
| tests/test_reports.py | `test_monthly_balance_amounts_are_exact_decimals` | -0.10 + -0.20 == Decimal("-0.30"), Typ `Decimal` | 17 |
| tests/test_reports.py | `test_monthly_balance_invalid_month_raises_value_error` (Parameter 0, 13) | `ValueError` | 14, 19 |
| tests/test_reports.py | `test_monthly_balance_invalid_year_raises_value_error` | Jahr 0 → `ValueError` | 14, 19 |
| tests/test_reports.py | `test_yearly_report_has_twelve_months_in_order` | `[m.month for m in months] == [1..12]`, auch bei leerer Liste | 8, 19 |
| tests/test_reports.py | `test_yearly_report_months_without_transactions_are_zero` | z. B. Februar: income und expenses 0 | 8, 19 |
| tests/test_reports.py | `test_yearly_report_month_rows_of_example` | Januar 2500/-900, März 2500/-1250 | 9 |
| tests/test_reports.py | `test_yearly_report_total_sums_all_months` | total: 5000.00 / -2150.00 / net 2850.00 | 9, 19 |
| tests/test_reports.py | `test_yearly_report_ignores_other_years` | 2025-12-31 und 2027-01-01 zählen nicht | 19 |
| tests/test_reports.py | `test_yearly_report_empty_list_total_is_empty` | `total.is_empty` | 11, 19 |
| tests/test_reports.py | `test_yearly_report_accepts_single_pass_iterable` | Generator als Eingabe ergibt dasselbe wie eine Liste | 14 |
| tests/test_reports.py | `test_yearly_report_invalid_year_raises_value_error` (Parameter 0, 10000) | `ValueError` | 14, 19 |
| tests/test_reports.py | bestehender `test_reports_module_imports_only_models_and_stdlib` | weiter nur `models` und Standardbibliothek, kein `print` | 17 |
| tests/test_reports.py | bestehende `monthly_expense_report`-Tests | bleiben unverändert grün | 15 |
| tests/test_cli.py | `test_report_prints_example_output` (mit angepasstem `EXAMPLE_REPORT`) | erstes Beispiel Zeichen für Zeichen, inkl. Leerzeile und Saldoblock | 1, 2, 7, 20, 21 |
| tests/test_cli.py | `test_report_large_amount_is_aligned` (angepasst) | nur die Zeilen von der ersten Kategoriezeile bis vor die Leerzeile sind gleich lang | 1, 21 |
| tests/test_cli.py | `test_report_empty_month_prints_no_transactions` (umbenannt aus `..._no_expenses`) | `No transactions in 2026-03.\n` | 6, 7, 21 |
| tests/test_cli.py | `test_report_month_with_only_income_prints_no_expenses_and_balance` (umbenannt) | exakte Ausgabe: Kopfzeile, `No expenses.`, Leerzeile, drei Zeilen mit `Expenses        0,00 €` | 5, 7, 20, 21 |
| tests/test_cli.py | `test_report_missing_file_prints_no_transactions` (umbenannt) | `No transactions in 2026-03.\n`, Exit 0 | 6, 21 |
| tests/test_cli.py | `test_report_zero_balance_is_not_negative` | income 100.00 + rent -100.00 ergibt die Zeile `Balance         0,00 €`, die Ausgabe enthält kein `-0,00` | 4 |
| tests/test_cli.py | `test_report_month_with_only_expenses_shows_zero_income` | Zeile `Income          0,00 €` | 3, 4 |
| tests/test_cli.py | `test_report_year_prints_example_output` | zweites Beispiel Zeichen für Zeichen (Konstante `EXAMPLE_YEARLY_REPORT`) | 8, 9, 10, 20 |
| tests/test_cli.py | `test_report_year_without_transactions_prints_no_transactions` | Buchungen nur in 2025: `No transactions in 2026.\n`, Exit 0 | 11, 20 |
| tests/test_cli.py | `test_report_year_missing_file_prints_no_transactions` | `No transactions in 2026.\n`, Exit 0, keine Datei angelegt | 11 |
| tests/test_cli.py | `test_report_invalid_year_returns_exit_code_1` | `0000`: stderr `Error: Invalid year '0000', expected YYYY\n`, stdout leer | 12, 20 |
| tests/test_cli.py | `test_report_invalid_period_shows_month_message` (Parameter `202`, `20265`, `2026-`) | `Error: Invalid month '<x>', expected YYYY-MM\n`, Exit 1 | 13 |
| tests/test_cli.py | bestehender `test_report_invalid_month_returns_exit_code_1` | bleibt unverändert grün | 13 |
| tests/test_cli.py | `test_report_year_large_amounts_are_aligned` | Januar 999999.99 Einnahme, Februar -999999.99 Ausgabe: alle Zeilen außer der ersten gleich lang (52 Zeichen) | 10, 20 |
| tests/test_cli.py | `test_report_help_mentions_month_and_year` | `main(["report", "--help"])` endet mit `SystemExit` Code 0, stdout enthält `YYYY-MM or YYYY` | 16 |
| tests/test_cli.py | `test_report_year_does_not_catch_corrupt_file_error` | doppelte IDs in der Datei ergeben `ValueError`-Traceback | Architektur (Fehlerbehandlung) |

## Reihenfolge (TDD)
1. Die `monthly_balance`-Tests in `test_reports.py` (Beispiel, Filter, nur Einnahmen/Ausgaben, negativ, leer, `is_empty`, Decimal, ungültig) → `Balance` mit `net`/`is_empty` und `monthly_balance` über `_validate_month`.
2. Die `yearly_report`-Tests (zwölf Monate, Nullmonate, Beispiel, Summe, andere Jahre, leer, Generator, ungültiges Jahr) → `_validate_year`, `MonthlyBalance`, `YearlyReport`, `yearly_report` mit einem Durchlauf über die Eingabe.
3. `EXAMPLE_REPORT` anpassen, `test_report_zero_balance_is_not_negative`, `test_report_month_with_only_expenses_shows_zero_income` → `_format_balance_line`; `_show_monthly_report` gibt Leerzeile und die drei Zeilen aus (`storage.all()` nur einmal lesen, dann `monthly_expense_report` und `monthly_balance` damit aufrufen).
4. Die drei Leer-Tests umbenennen und anpassen, `test_report_large_amount_is_aligned` begrenzen → `_show_monthly_report`: bei `balance.is_empty` `No transactions in …`, ohne Kategoriezeilen `No expenses.` und danach der Saldoblock.
5. `test_report_help_mentions_month_and_year`, `test_report_invalid_year_returns_exit_code_1`, `test_report_invalid_period_shows_month_message` → Argument `period` mit Hilfetext, `_is_year`, `_parse_year`, `_show_report`, Aufruf in `main`.
6. `test_report_year_prints_example_output`, `..._without_transactions...`, `..._missing_file...`, `..._large_amounts_are_aligned`, `..._does_not_catch_corrupt_file_error` → `_format_yearly_line`, `_show_yearly_report` (`storage.all()` außerhalb jedes `try`).
7. Alle Tests und `ruff check` grün; der Hilfetext des Unterbefehls `report` lautet jetzt `show a monthly or yearly report`.

## Architektur-Check
- **Schichten:** `reports.py` importiert weiterhin nur `models` und die Standardbibliothek. Es bekommt `Transaction`-Listen übergeben und hat weder Dateizugriff noch Ausgabe; der bestehende AST-Test sichert das ab. Die Formatierung (`format_amount`, Spaltenbreiten) liegt nur in `cli.py`.
- **Decimal:** Alle Summen starten bei `Decimal("0")`, und jedes `Decimal` in den Tests wird aus einem String erzeugt. Eine `-0,00 €` kann nicht entstehen: Einnahmen und Ausgaben summieren nur Werte mit gleichem Vorzeichen, und `x + (-x)` ergibt im Standardkontext `+0`. Kriterium 4 wird zusätzlich in der CLI getestet.
- **Fehler:** `reports` wirft `ValueError` bei ungültigem Monat oder Jahr, wie entschieden. `cli.py` fängt nur den `ValueError` aus `_parse_month`/`_parse_year` ab, nie um `storage.all()` herum. Ausgabe `Error: …` auf stderr, Exit-Code über `EXIT_INVALID_INPUT`/`EXIT_OK`. Wie festgelegt kein eigener Fehlertyp.
- **CLI-Regeln:** Jeder Unterbefehl hat seine eigene Funktion; `main` verteilt nur an `_show_report`. Beträge laufen immer über `format_amount`. Die Spaltenbreiten sind fest, wie vom Nutzer entschieden.
- **`Transaction` und `CATEGORIES`** werden nicht berührt. Keine neue Abhängigkeit.
- **`docs/architektur.md` und `.claude/rules/`:** Es ist keine Änderung nötig, der Plan hält alle Regeln ein.

## Automatisch getroffene Entscheidungen
1. **Meldung bei falscher Eingabe (offene Frage 1):** Die bisherige Monatsmeldung bleibt; die Jahresmeldung `Invalid year '<x>', expected YYYY` erscheint nur bei genau vier Ziffern. So bleibt `test_report_invalid_month_returns_exit_code_1` unverändert gültig (Kriterium 13).
2. **Leerer Monat (offene Frage 2):** `No transactions in YYYY-MM.`, weil der Bericht jetzt auch Einnahmen umfasst und „No expenses“ bei vorhandenen Einnahmen irreführend wäre.
3. **Alle zwölf Monate (offene Frage 3):** Ja, die Tabelle ist dann gleichförmig und Lücken fallen sofort auf. So steht es auch im Beispiel.
4. **Monat nur mit Einnahmen:** Die Kopfzeile `Report YYYY-MM` bleibt, darunter steht `No expenses.`. Das Kriterium ersetzt ausdrücklich nur die Kategoriezeilen und `Total`.
5. **Datentyp `Balance`:** Gespeichert werden nur `income` und `expenses`. `net` und `is_empty` sind Properties, so kann der Saldo nie von `income + expenses` abweichen, und die Leer-Prüfung (Fachlogik) liegt in `reports`, nicht in `cli`.
6. **Leer-Erkennung über `is_empty`:** Weil Beträge von 0 ungültig sind, bedeuten Einnahmen und Ausgaben von 0 genau „keine Buchung“. Ein zusätzlicher Buchungszähler ist deshalb unnötig.
7. **Struktur des Jahresberichts:** `months` als `tuple[MonthlyBalance, ...]` mit ausdrücklicher Monatsnummer statt reinem Index. Das liest sich in der CLI klarer.
8. **Ein Durchlauf in `yearly_report`:** Die Eingabe ist `Iterable`. Würde man zwölfmal `monthly_balance` aufrufen, wäre ein Generator nach dem ersten Aufruf verbraucht.
9. **Argumentname `period` statt `month`:** Das Argument nimmt jetzt Monat oder Jahr entgegen; die Fehlermeldungen bleiben davon unberührt.
10. **Gültige Jahre:** 1 bis 9999 (Prüfung über `datetime.date`), passend zu `_parse_month` und dem Nutzerentscheid, dass `0000` ein Fehler ist.
11. **Kopfzeile des Jahresberichts:** Die Spaltentitel stehen rechtsbündig in den Betragsspalten, wie im Beispiel. Dafür gibt es eine gemeinsame Formatierfunktion für Kopf-, Monats- und Summenzeilen.
12. **Hilfetext des Unterbefehls `report`:** `show a monthly or yearly report`, weil der bisherige Text nur Monatsausgaben beschreibt.

## Risiken und offene Fragen
- Die Aufgabe verweist für `EXAMPLE_REPORT` auf `tests/test_cli.py:37`, die Konstante steht aber auf Zeile 40. Das blockiert nichts, der `tester` sollte nach dem Namen suchen.
- Der Zeilenumbruch in der argparse-Hilfe hängt von der Terminalbreite ab. Der Hilfetest prüft deshalb nur den kurzen Text `YYYY-MM or YYYY` als Teilstring.
- `README.md` und `CHANGELOG.md` (neuer Befehl `report YYYY`, geänderte Meldungen) zieht der `doku-schreiber` nach. Sie sind nicht Teil dieses Plans.
