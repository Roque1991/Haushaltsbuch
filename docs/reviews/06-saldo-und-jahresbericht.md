# Review: Aufgabe 06 – Saldo und Jahresbericht

## Ergebnis
kritisch: 0, sollte: 0, Kleinigkeit: 4
pytest: 230/230, ruff: keine Befunde

Ich habe keine Datei geändert. `git diff feat/05-liste-filtern...HEAD` ist leer, weil HEAD gleich `feat/05-liste-filtern` (4d7bd3b) ist. Alle Änderungen liegen nicht committet im Arbeitsverzeichnis.

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| Kleinigkeit | src/haushaltsbuch/cli.py:280-283 | `_parse_year` prüft `_is_year` noch einmal, obwohl `_show_report` die Funktion nur bei vier Ziffern aufruft. Das ist harmlos und schützt die Funktion, falls sie einmal anders aufgerufen wird. | So lassen oder knapper schreiben. |
| Kleinigkeit | src/haushaltsbuch/cli.py:355 | `_format_balance_row` steht hinter `_show_yearly_report`, die sie benutzt. `_format_yearly_line` dagegen steht davor. Die Reihenfolge ist also uneinheitlich. | Die Funktion neben `_format_yearly_line` stellen. |
| Kleinigkeit | tests/test_reports.py (neue Tests, z. B. `[m.month for m in …]`, `isinstance(v, …)`, `(t for t in …)`) | Variablennamen mit einem Buchstaben passen nicht zur Regel „sprechende Namen“. In Comprehensions ist das aber üblich. | `monthly`, `value`, `transaction` verwenden. |
| Kleinigkeit | tests/test_cli.py:632-636 | `test_report_help_mentions_month_and_year` ruft `main` ohne `--file` auf. `--help` beendet das Programm, bevor auf eine Datei zugegriffen wird, es entsteht also keine Datei. Formal verstößt das trotzdem gegen die Regel „CLI-Tests immer mit `--file`“. | `"--file", str(tmp_path / "book.json")` vor `report` einfügen. |

Was ich geprüft habe und in Ordnung ist:
- **Schichten:** `reports.py` importiert nur `models` und die Standardbibliothek. Es gibt nichts aus und formatiert nichts.
- **Beträge:** Alle Summen sind `Decimal` und starten bei `Decimal("0")`. Ein `-0,00 €` kann nicht entstehen, weil kein Betrag 0 ist, und `x + (-x)` ergibt `+0.00`.
- **Datei lesen:** `storage.all()` gibt eine `list` zurück (storage.py:98). Dass `_show_monthly_report` die Liste zweimal verwendet, ist also korrekt.
- **Fehlerbehandlung:** `storage.all()` steht in keinem `try`-Block. Fehlerausgabe über `_print_error`, Exit-Codes nur über die Konstanten.
- **Jahresbericht:** `yearly_report` läuft nur einmal über die Eingabe (der Generator-Test deckt das ab). Jahre wie `0999` erscheinen über `:04` als `Report 0999`.
- **Umfang:** Nichts aus „Nicht im Umfang“ ist hineingeraten.

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 Ausgabenteil unverändert | cli.py:319-323 | test_cli.py `test_report_prints_example_output`, `test_report_large_amount_is_aligned` sowie die bestehenden Tests aus Aufgabe 01 |
| 2 Leerzeile + Income/Expenses/Balance, Breite 10/12 | cli.py:206-207, 326-329 | `test_report_prints_example_output` |
| 3 Income/Expenses/Balance berechnet | reports.py:430-448 | test_reports.py `test_monthly_balance_of_example`, `..._can_be_negative`; test_cli.py `test_report_month_with_only_expenses_shows_zero_income` |
| 4 Null als `0,00 €` | reports.py:430-438 | `test_report_zero_balance_is_not_negative`, `test_report_month_with_only_income_prints_no_expenses_and_balance` |
| 5 nur Einnahmen: `No expenses.` + Saldoblock | cli.py:324-325 | `test_report_month_with_only_income_prints_no_expenses_and_balance` |
| 6 leerer Monat / keine Datei | cli.py:311-313 | `test_report_empty_month_prints_no_transactions`, `test_report_missing_file_prints_no_transactions` |
| 7 Formatänderungen | cli.py:309-329 | angepasste Tests (siehe 21) |
| 8 zwölf Monate, Kopf, Total | cli.py:338-352, reports.py:451-462 | `test_report_year_prints_example_output`, `test_yearly_report_has_twelve_months_in_order`, `..._months_without_transactions_are_zero` |
| 9 Monatswerte und Jahressumme | reports.py:451-462 | `test_yearly_report_month_rows_of_example`, `..._total_sums_all_months` |
| 10 Spalten 10/14, bündig | cli.py:333-335 | `test_report_year_large_amounts_are_aligned`, `test_report_year_prints_example_output` |
| 11 Jahr ohne Buchungen / keine Datei | cli.py:344-346 | `test_report_year_without_transactions_prints_no_transactions`, `..._missing_file_...` |
| 12 ungültiges Jahr `0000` | cli.py:280-289 | `test_report_invalid_year_returns_exit_code_1` |
| 13 sonstige Eingabe → Monatsmeldung | cli.py:292-295 | `test_report_invalid_period_shows_month_message`, `test_report_invalid_month_returns_exit_code_1` |
| 14 reine Funktionen `monthly_balance`, `yearly_report` mit `ValueError` | reports.py:441-462, 426-427 | `test_monthly_balance_invalid_month/year_...`, `test_yearly_report_invalid_year_...`, `..._accepts_single_pass_iterable` |
| 15 `monthly_expense_report` unverändert | reports.py (nicht geändert) | bestehende Tests in test_reports.py grün |
| 16 `_parse_year`, Verteilung, Hilfetext | cli.py:264, 280-295, 328 | `test_report_help_mentions_month_and_year` |
| 17 Decimal, keine Ausgabe in reports, nur Standardbibliothek | reports.py | `test_monthly_balance_amounts_are_exact_decimals`, `test_reports_module_imports_only_models_and_stdlib` |
| 18 TDD | laut Ablauf (tester vor entwickler) | aus dem Code nicht belegbar |
| 19 Tests in test_reports.py | test_reports.py:661-800 | alle geforderten Punkte vorhanden |
| 20 Tests in test_cli.py | test_cli.py:555-643 | alle geforderten Punkte vorhanden |
| 21 angepasste bestehende Tests | test_cli.py:40-50, 112-148 | `EXAMPLE_REPORT`, drei umbenannte Leer-Tests, Bündigkeitstest auf `lines[1 : lines.index("")]` begrenzt |
| 22 grün, ruff sauber | – | 230 passed, `All checks passed!` |
