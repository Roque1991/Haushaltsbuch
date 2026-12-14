# Review: Aufgabe 01 – Monatsbericht

## Ergebnis
kritisch: 1, sollte: 2, Kleinigkeit: 3
pytest: 41/41 bestanden. ruff: 1 Befund. `ruff check` meldet zwar „All checks passed!“, aber nur wegen eines veralteten Caches; `ruff check --no-cache` findet I001.

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| kritisch | `tests/test_reports.py:7` | ruff I001: Der Import-Block ist falsch sortiert. `from haushaltsbuch.reports import monthly_expense_report` steht im Drittanbieter-Block direkt unter `pytest` statt bei den `haushaltsbuch`-Imports (Z. 9–10). Ohne `--no-cache` fällt das nicht auf, weil der ruff-Cache veraltet ist. | Den Import unter `from haushaltsbuch.models import Transaction` setzen. Zum Prüfen `ruff check --no-cache` verwenden. |
| sollte | `tests/test_reports.py:149-169` | Der AST-Test hält nicht, was sein Name verspricht. Er prüft nur eine Ausschlussliste (`storage`, `cli`) und nicht „nur models + stdlib“. `from . import storage` würde er übersehen: `node.module` ist dann `None`, also wird nur `""` eingetragen, und die Alias-Namen werden nur bei gesetztem `module` übernommen (Z. 158, 161). | Entweder den Test umbenennen (z. B. `test_reports_module_does_not_import_storage_or_cli`) oder positiv prüfen, dass alle Importe aus `sys.stdlib_module_names` oder `haushaltsbuch.models` kommen. Relative Importe vollständig erfassen. |
| sollte | `tests/test_cli.py:46-48` | `format_amount` ist nur für einen Tausenderwert und `12.5` getestet. Es fehlen Millionen (`-1.234.567,89 €`), ein positiver Wert über 1.000 und Beträge unter 1 (`-0,05 €`). Die Funktion ist laut `.claude/rules/cli.md` die einzige Stelle für dieses Format. | Fehlende Randfälle als parametrisierten Test ergänzen. |
| Kleinigkeit | `src/haushaltsbuch/reports.py:37` | Der Aufruf `datetime.date(year, month, 1)` mit Inline-Kommentar ist nur als Validierung gedacht, aber nicht auf Anhieb als solche zu erkennen. | In eine sprechende Hilfsfunktion auslagern, z. B. `_validate_month(year, month)`. Dann kann der Kommentar entfallen. |
| Kleinigkeit | `src/haushaltsbuch/cli.py:16` | `CATEGORY_COLUMN_WIDTH = 10` passt zu den heutigen `CATEGORIES` (längster Name 9 Zeichen). Eine Kategorie ab 10 Zeichen würde die Spalten ohne Abstand aneinanderhängen. Das steht so auch im Plan unter „Risiken“. | Belassen oder die Breite aus `max(len(c) for c in CATEGORIES) + 1` ableiten. |
| Kleinigkeit | `src/haushaltsbuch/cli.py:55-58` | Der bestehende Befehl `_list_transactions` gibt Beträge weiterhin ohne `format_amount` aus und hat nicht die Signatur `(storage, args)`. Das gehört nicht zu dieser Aufgabe und ist im Plan bereits als offene Frage vermerkt. | Als eigene Aufgabe nachziehen. |

Ohne Befund geprüft:
- **Schichten:** `reports.py` importiert nur `models` und die Standardbibliothek.
- **Decimal:** kein `float`, Startwert `Decimal("0")`, `quantize` mit `ROUND_HALF_UP`.
- **Division durch null:** kann nicht auftreten, weil `_percentage` nur für vorhandene Zeilen aufgerufen wird.
- **Sortierung:** Schlüssel `(total, category)`, damit steht die größte Ausgabe zuerst und Gleichstände werden alphabetisch sortiert.
- **Unveränderlichkeit:** Die Ergebnistypen sind frozen dataclasses (unveränderliche Datenklassen).
- **Fehler und Exit-Codes:** `raise ... from None` vorhanden. Fehlerbehandlung und Exit-Codes nur in `cli.py`, über die Konstanten `EXIT_OK` und `EXIT_INVALID_INPUT`.
- **Tests:** schreiben nur in `tmp_path` und rufen `main` mit `--file` auf.
- **Sprache:** Code und Ausgaben sind englisch.
- **Umfang:** Nichts aus „Nicht im Umfang“ wurde umgesetzt.

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 Summe und Prozent je Kategorie | reports.py:33-47, cli.py:91-105 | test_reports.py:31, :102; test_cli.py:55 |
| 2 nur Buchungen des Monats | reports.py:50-52 | test_reports.py:42, :53, :58 |
| 3 nur Ausgaben | reports.py:52 | test_reports.py:65, :71 |
| 4 Kategorien ohne Ausgaben fehlen | reports.py:38-46 | test_reports.py:81 |
| 5 Sortierung | reports.py:45 | test_reports.py:86, :91 |
| 6 Zeile `Total` mit 100,0 % | cli.py:104 | test_reports.py:38; test_cli.py:55 |
| 7 nur Decimal | reports.py:38-56 | test_reports.py:129 |
| 8 Rundung ROUND_HALF_UP, 33,3 % | reports.py:55-56 | test_reports.py:111, :122 |
| 9 Format von Betrag und Prozent | cli.py:61-67 | test_cli.py:46, :51, :55 |
| 10 leerer Monat | cli.py:98-100, reports.py:42 | test_reports.py:71, :76; test_cli.py:75, :84 |
| 11 keine Datei | storage.all() (bestehender Code), cli.py:97 | test_cli.py:93 |
| 12 ungültiges Format, Exit-Code 1 | cli.py:70-79, :92-96 | test_cli.py:99 (parametrisiert, inkl. `0000-05`) |
| 13 fehlendes Argument, Exit-Code 2 | cli.py:34-35 (argparse) | test_cli.py:107 |
| 14 reine Funktion mit Ergebnisobjekt | reports.py:14-47 | test_reports.py (gesamte Datei) |
| 15 reports nur models + stdlib, keine E/A | reports.py:3-9 | test_reports.py:149 (lückenhaft, siehe Befund) |
| 16 Funktion `_show_monthly_report(storage, args)` | cli.py:91, :112-113 | test_cli.py:55 ff. |
| 17 englisch | cli.py:34-35, :94, :99 | test_cli.py:55, :75, :99 |
| 18 TDD (Test zuerst) | nicht am Code nachprüfbar | – |
| 19 Inhalte von test_reports.py | – | alle geforderten Fälle vorhanden |
| 20 Inhalte von test_cli.py | – | Beispiel, leerer Monat und ungültiges Format vorhanden |
| 21 alle Tests grün | – | 41/41 bestanden |

Die Zeilenangaben zu `cli.py` beziehen sich auf den Stand im Arbeitsverzeichnis.

---

# Review: Aufgabe 01 – Monatsbericht (Runde 2)

## Ergebnis
kritisch: 0, sollte: 0, Kleinigkeit: 3
pytest: 44/44 bestanden. ruff (`ruff check --no-cache`): keine Befunde

## Status der Befunde aus Runde 1
| Stufe (R1) | Befund | Status |
|---|---|---|
| kritisch | ruff I001, Importreihenfolge in `tests/test_reports.py` | **behoben.** Die Imports sind sortiert (`tests/test_reports.py:1-11`). `known-first-party = ["haushaltsbuch"]` steht in `pyproject.toml`. `ruff check --no-cache` läuft ohne Befund. |
| sollte | AST-Test prüft nur eine Ausschlussliste und übersieht relative Importe | **behoben.** Der Test prüft jetzt positiv gegen `sys.stdlib_module_names` und `haushaltsbuch.models` (`tests/test_reports.py:150-171`). Relative Importe werden als `"." * level + module` erfasst und gelten damit als unzulässig. `from . import storage` und `from haushaltsbuch import storage` werden also erkannt. |
| sollte | Randfälle für `format_amount` fehlen | **behoben.** Ein parametrisierter Test deckt Millionen, einen positiven Wert über 1.000 und `-0,05 €` ab (`tests/test_cli.py:46-55`). |
| Kleinigkeit | Validierung per `datetime.date(...)` mit Kommentar | **behoben.** Sie steht jetzt in `_validate_month` (`src/haushaltsbuch/reports.py:33-34`) und ist durch `tests/test_reports.py:140`, `:145` getestet. |
| Kleinigkeit | `CATEGORY_COLUMN_WIDTH = 10` ist fest codiert | bewusst offen gelassen, siehe unten |
| Kleinigkeit | `_list_transactions` ohne `format_amount` | bewusst offen gelassen, siehe unten |

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| Kleinigkeit | `tests/test_reports.py:159-163` | Die Bedingung ist doppelt. `"haushaltsbuch.models"` steht in `allowed`, wird aber nur mit `module.split(".")[0]` verglichen und kann dort nie passen. Erst das zusätzliche `module != "haushaltsbuch.models"` lässt den Import zu. Außerdem würde ein relatives `from .models import X` fälschlich als unzulässig gelten. Das ist strenger als nötig und zurzeit harmlos. | `allowed = sys.stdlib_module_names` setzen und die Ausnahme nur in der Bedingung behalten. Oder Modulnamen vor dem Vergleich in absolute Namen umwandeln. |
| Kleinigkeit | `src/haushaltsbuch/cli.py:16` | `CATEGORY_COLUMN_WIDTH = 10` ist weiterhin fest codiert (aus Runde 1, bewusst offen). | Belassen, oder die Breite aus `CATEGORIES` ableiten. |
| Kleinigkeit | `src/haushaltsbuch/cli.py:55-58` | `_list_transactions` gibt Beträge weiterhin ohne `format_amount` aus und hat nicht die Signatur `(storage, args)` (aus Runde 1, bewusst offen, nicht im Umfang). | Als eigene Aufgabe nachziehen. |

Ohne neuen Befund geprüft:
- **Schichten:** `reports.py` importiert nur die Standardbibliothek und `haushaltsbuch.models`.
- **Rechnen:** `Decimal` mit `ROUND_HALF_UP`. Zu einer Division durch null kann es nicht kommen.
- **Sortierung:** unverändert korrekt.
- **Monatsprüfung:** `_validate_month` wirft `ValueError` aus `datetime`. Das passt zur Regel „tiefere Schichten werfen“. `cli.py` prüft vorher selbst über `_parse_month`, daher erreicht diese Exception den Nutzer nie.
- **Sonstiges:** `.gitignore` enthält jetzt `.ruff_cache/`. Tests schreiben nur in `tmp_path`, CLI-Tests nutzen `--file`.
- **Umfang:** Nichts aus „Nicht im Umfang“ wurde umgesetzt.

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 Summe und Prozent je Kategorie | reports.py:37-51, cli.py:92-106 | test_reports.py:32, :103; test_cli.py:66 |
| 2 nur Buchungen des Monats | reports.py:54-56 | test_reports.py:43, :54, :59 |
| 3 nur Ausgaben | reports.py:56 | test_reports.py:66, :72 |
| 4 Kategorien ohne Ausgaben fehlen | reports.py:42-50 | test_reports.py:82 |
| 5 Sortierung | reports.py:49 | test_reports.py:87, :92 |
| 6 `Total` mit 100,0 % | cli.py:105 | test_reports.py:39; test_cli.py:66 |
| 7 nur Decimal | reports.py:42-60 | test_reports.py:130 |
| 8 ROUND_HALF_UP, 33,3 % | reports.py:59-60 | test_reports.py:112, :123 |
| 9 Format von Betrag und Prozent | cli.py:61-67 | test_cli.py:46-62, :66 |
| 10 leerer Monat | cli.py:99-101 | test_cli.py (Tests zum leeren Monat und „nur Einnahmen“); test_reports.py:72, :77 |
| 11 keine Datei | storage.all(), cli.py:98 | test_cli.py (`test_report_missing_file_prints_no_expenses`) |
| 12 ungültiges Format, Exit-Code 1 | cli.py:70-79, :93-97 | test_cli.py (`test_report_invalid_month_returns_exit_code_1`, 5 Fälle) |
| 13 fehlendes Argument, Exit-Code 2 | cli.py:34-35 | test_cli.py (`test_report_without_month_exits_with_code_2`) |
| 14 reine Funktion mit Ergebnisobjekt | reports.py:14-51 | test_reports.py (gesamte Datei) |
| 15 reports nur models + stdlib, ohne Ein- und Ausgabe | reports.py:3-9 | test_reports.py:150 (prüft jetzt vollständig) |
| 16 `_show_monthly_report(storage, args)` | cli.py:92, :112-113 | test_cli.py (Report-Tests) |
| 17 englisch | cli.py | test_cli.py |
| 18 TDD | am Code nicht nachprüfbar | – |
| 19 Inhalte test_reports.py | – | vollständig |
| 20 Inhalte test_cli.py | – | vollständig |
| 21 alle Tests grün | – | 44/44 |

Fazit: Ohne `kritisch` ist keine weitere Runde nötig.
