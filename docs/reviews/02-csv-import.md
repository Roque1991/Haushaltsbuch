# Review: Aufgabe 02 – CSV-Import

## Ergebnis
kritisch: 0, sollte: 2, Kleinigkeit: 4
pytest: 90/90 bestanden, ruff: keine Befunde

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| sollte | src/haushaltsbuch/cli.py:130 | Der Block `except ValueError` ist breit. Er soll nur die Kopfzeilen-Meldung fangen, würde aber auch jeden künftigen `ValueError` aus `parse_csv_transactions` als Benutzerfehler ausgeben, statt ihn mit Traceback abbrechen zu lassen. Derzeit kann kein anderer `ValueError` entweichen, weil `_transaction_from_csv_row` alles in `_InvalidCsvRow` übersetzt. Im Plan ist das so entschieden; das Risiko zeigt sich erst bei späteren Änderungen. | Eine eigene Exception (z. B. `InvalidCsvHeader(ValueError)`) in `storage.py` anlegen und gezielt diese fangen. |
| sollte | tests/test_cli.py:189-195, 224-229, 232-242, 245-249 | Mehrere Tests prüfen gleichzeitig Exit-Code, stdout/stderr und den Zustand der Datei. Das widerspricht der Regel „eine Assertion-Idee pro Test“ (`.claude/rules/test.md`). Bei den Beispiel-Tests (167-187) ist die Aufteilung dagegen sauber umgesetzt. | Nach dem Muster der Beispiel-Tests aufteilen oder bewusst als einen fachlichen Fall stehen lassen. |
| Kleinigkeit | src/haushaltsbuch/storage.py:57-58 | `_InvalidCsvRow` wird erst nach `parse_csv_transactions` definiert, das die Klasse benutzt. Das funktioniert, liest sich aber von unten nach oben. | Die Klasse vor `parse_csv_transactions` stellen. |
| Kleinigkeit | src/haushaltsbuch/storage.py:68, 72, 76 | Die Verkettung ist uneinheitlich: zweimal `from None`, einmal `from error`. | Einheitlich schreiben, da die Ausnahme ohnehin nie mit Traceback erscheint. |
| Kleinigkeit | tests/test_storage.py:198-203 | `allowed` enthält `"haushaltsbuch.models"`, aber verglichen wird nur `module.split(".")[0]`. Dieser Eintrag im Set wird also nie getroffen; wirksam ist allein die Bedingung `module != "haushaltsbuch.models"`. | Den Eintrag aus dem Set entfernen oder den Vergleich vereinfachen. |
| Kleinigkeit | src/haushaltsbuch/storage.py:66 | `datetime.date.fromisoformat` nimmt unter Python 3.11 auch `20260301` und Wochendaten wie `2026-W10-1` an. Kriterium 3 nennt aber `YYYY-MM-DD`. Das Verhalten ist dasselbe wie bei `new` (cli.py:45), also nicht neu. | Kann bleiben. Bei Bedarf in einer eigenen Aufgabe für `new` und `import` gemeinsam verschärfen. |

Geprüft und ohne Befund:
- **Schichten:** `storage` importiert nur `models` und die Standardbibliothek. Der Parser gibt nichts aus.
- **Decimal:** Beträge entstehen nur über `Decimal(str)`, kein `float`.
- **Sonderwerte:** NaN und sNaN werden von `is_finite` in `models.py:25` abgefangen.
- **Ausgabe und Exit-Codes:** `print` und Exit-Codes gibt es nur in `cli.py`.
- **Unicode:** `UnicodeDecodeError` wird vor dem Parsen separat gefangen.
- **Speichern:** `add_all([])` schreibt nichts.
- **Laufzeitabhängigkeiten:** nur die Standardbibliothek.
- **Tests:** alle in `tmp_path`, alle CLI-Tests mit `--file`.
- **Sprache:** Namen, Ausgaben und Meldungen sind englisch.

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 UTF-8, Komma | cli.py:121, storage.py:38 | test_cli.py:184, 209 |
| 2 Kopfzeile, Anführungszeichen, Modul `csv` | storage.py:38-40 | test_storage.py:47, 142 |
| 3 Formate, leere Beschreibung | storage.py:61-76 | test_storage.py:37, 54, 94 |
| 4 Prüfung nur über `Transaction` | storage.py:73-76, models.py:33-34 | test_storage.py:104, 116; test_models.py:32; test_cli.py:130 |
| 5 Leerzeilen ohne Meldung | storage.py:48-49 | test_storage.py:60, 67 |
| 6 Fehlerarten | storage.py:62-76 | test_storage.py:79-116 |
| 7 `Error: line <n>: <grund>`, Startzeile | storage.py:44, cli.py:133-134 | test_cli.py:167; test_storage.py:67, 73 |
| 8 kein Abbruch bei fehlerhafter Zeile | storage.py:50-53 | test_storage.py:121; test_cli.py:184 |
| 9 Zusammenfassung, Singular/Plural | cli.py:112-115, 136 | test_cli.py:174, 281 |
| 10 Anhängen, Reihenfolge, ein Schreibvorgang | storage.py:97-102, cli.py:135 | test_storage.py:158, 168, 183; test_cli.py:198 |
| 11 Exit-Code 0/1 | cli.py:137 | test_cli.py:179, 189 |
| 12 Datei fehlt oder nicht lesbar | cli.py:119-129 | test_cli.py:216, 224, 232; test_storage.py:152 |
| 13 falsche oder fehlende Kopfzeile, leere Datei | storage.py:39-40, cli.py:130-132 | test_storage.py:142, 147; test_cli.py:245, 252 |
| 14 nur Kopfzeile | storage.py:41-54 | test_storage.py:128; test_cli.py:258 |
| 15 fehlendes Argument → Exit-Code 2 | cli.py:39-40 | test_cli.py:264 |
| 16 Parser ohne Dateisystem | storage.py:32-54 | test_storage.py:37-152 |
| 17 erlaubte Schicht (`storage`) | storage.py | test_storage.py:189 |
| 18 eigene Funktion `_import_transactions(storage, args) -> int` | cli.py:118-137, 145-146 | test_cli.py:167-264 |
| 19 nur Standardbibliothek, englisch | storage.py:3-11, cli.py:39-40 | test_storage.py:189 |
| 20 TDD (zuerst rot) | am Code nicht prüfbar; laut Ablauf vom `tester` gemeldet | – |
| 21 Parser-Tests vollständig | – | test_storage.py:37-152 |
| 22 CLI-Tests vollständig | – | test_cli.py:167-264 |
| 23 alle Tests grün | – | pytest 90/90 |

Aus „Nicht im Umfang“ ist nichts in die Umsetzung geraten.
