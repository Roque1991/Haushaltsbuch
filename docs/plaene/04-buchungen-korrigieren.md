# Plan: Aufgabe 04 – Buchungen korrigieren

## Ziel
Buchungen bekommen eine feste, fortlaufende ID, die `JsonStorage` vergibt (alte Dateien ohne ID werden beim Lesen migriert). Über die neuen Befehle `edit <id>` und `delete <id>` lassen sich Buchungen gezielt ändern und löschen. Jeder Befehl schreibt dabei genau einmal atomar.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `src/haushaltsbuch/models.py:15-34` | models | geändert | Feld `id: int \| None = None` als letztes Feld, Prüfung in `__post_init__` |
| `src/haushaltsbuch/storage.py:81-139` | storage | geändert | `UnknownTransactionId`, ID-Vergabe und Migration in `all`, `add`/`add_all` mit Rückgabe, neue Methoden `get`, `update`, `delete`, `_to_record` mit `"id"` als erstem Schlüssel, `_from_record` liest optionale ID |
| `src/haushaltsbuch/cli.py:1,23-63,140-149` | cli | geändert | Parser für `edit`/`delete`, gemeinsames Lesen von Betrag und Datum, `new` gibt die ID aus, `list` mit ID-Spalte, Verteilung in `main` |
| `tests/test_models.py` | – | geändert | ID-Tests |
| `tests/test_storage.py` | – | geändert | ID-, Migrations-, `update`/`delete`-Tests, 3 bestehende Tests anpassen |
| `tests/test_cli.py` | – | geändert | `edit`/`delete`/`list`/`new`-Tests, 2 bestehende Tests anpassen |
| `docs/architektur.md` | – | geändert | siehe unten |
| `.claude/rules/cli.md` | – | geändert | siehe unten |

## Neue Funktionen mit Signatur
- `models.Transaction(date, amount, category, description="", id: int | None = None)`: lässt als ID nur `None` oder ein `int` ≥ 1 zu, kein `bool`; sonst `InvalidTransaction`.
- `storage.UnknownTransactionId(LookupError)`: wird mit `transaction_id: int` erzeugt, Meldung `Unknown transaction id <id>`.
- `storage.JsonStorage.all() -> list[Transaction]` (geändert): Alle Buchungen haben eine ID. Fehlende IDs werden in Dateireihenfolge ab höchster ID + 1 vergeben, ohne zu schreiben. Bei doppelter ID entsteht ein `ValueError`, bei ungültiger ID ein `InvalidTransaction` (aus `Transaction`).
- `storage.JsonStorage.add(transaction: Transaction) -> Transaction` (geändert): speichert und gibt die Buchung mit ID zurück.
- `storage.JsonStorage.add_all(transactions: list[Transaction]) -> list[Transaction]` (geändert): Hat eine Buchung schon eine ID, entsteht ein `ValueError`, bevor geschrieben wird. Die IDs werden fortlaufend über `dataclasses.replace` vergeben, mit einem einzigen Schreibvorgang.
- `storage.JsonStorage.get(transaction_id: int) -> Transaction`: gibt die Buchung zurück oder wirft `UnknownTransactionId`.
- `storage.JsonStorage.update(transaction: Transaction) -> None`: ersetzt die Buchung mit derselben ID an ihrer Position. Ist die ID unbekannt, entsteht `UnknownTransactionId`, und es wird nicht geschrieben.
- `storage.JsonStorage.delete(transaction_id: int) -> Transaction`: entfernt die Buchung und gibt sie zurück. Ist die ID unbekannt, entsteht `UnknownTransactionId`; es wird nicht geschrieben und auch keine Datei angelegt.
- `storage._write(self, transactions: list[Transaction]) -> None` (privat): einzige Schreibstelle, über `write_text_atomically`.
- `storage._with_ids(transactions: list[Transaction]) -> list[Transaction]` (privat): prüft die vorhandenen IDs auf Dubletten und vergibt fehlende IDs ab Maximum + 1.
- `cli._parse_amount(text: str) -> Decimal` und `cli._parse_date(text: str) -> datetime.date`: gemeinsames Lesen von Betrag und Datum, genutzt von `new` und `edit`.
- `cli._edit_transaction(storage: JsonStorage, args: argparse.Namespace) -> int`: Ablauf siehe unten.
- `cli._delete_transaction(storage: JsonStorage, args: argparse.Namespace) -> int`: löscht die Buchung und gibt `Transaction <id> deleted.` aus; bei unbekannter ID `Error: …` und Exit-Code 1.

`_edit_transaction` arbeitet in dieser Reihenfolge:
1. Prüfen, ob es überhaupt etwas zu ändern gibt.
2. Betrag und Datum lesen.
3. Die Buchung mit `get` holen.
4. Die geänderte Buchung mit `replace` erzeugen.
5. `update` aufrufen.
6. `Transaction <id> updated.` ausgeben.

Für `edit` und `delete` wird das Argument mit `add_argument("transaction_id", type=int)` angelegt (`delete` braucht es für Exit-Code 2 bei `abc`). Bei `edit` sind alle Optionen standardmäßig `None`, also „nicht angegeben“.

## Testfälle
| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| test_models.py | `test_id_defaults_to_none` | Standardwert `None` | 1, 28 |
| test_models.py | `test_valid_id_is_accepted` | `id=6` ist gültig | 2, 28 |
| test_models.py | `test_invalid_id_raises_invalid_transaction` (parametrisiert: `0`, `-1`, `"1"`, `True`) | Ablehnung | 2, 28 |
| test_models.py | `test_replace_keeps_id` | `replace(t, amount=…)` behält die ID | 4, 22, 28 |
| test_storage.py | `test_add_assigns_ids_starting_at_one` | IDs `1..n` | 3, 29 |
| test_storage.py | `test_add_returns_transaction_with_id` | Rückgabe von `add` | 11 |
| test_storage.py | `test_add_continues_after_highest_id` | Datei mit IDs 3 und 7, neue Buchung bekommt 8 | 3, 29 |
| test_storage.py | `test_add_all_assigns_consecutive_ids_in_list_order` | IDs in Listenreihenfolge, Rückgabe | 3, 11, 29 |
| test_storage.py | `test_add_with_id_raises_value_error` | `ValueError`, Datei unverändert | 11, 29 |
| test_storage.py | `test_add_all_with_id_raises_value_error_and_writes_nothing` | nichts wird geschrieben | 11 |
| test_storage.py | `test_id_is_first_key_and_a_number_in_file` | `json.loads`: erster Schlüssel `"id"`, Typ `int` | 5 |
| test_storage.py | `test_delete_leaves_gap_and_next_id_continues` | IDs 1, 3; danach bekommt `add` die 4 | 4, 29 |
| test_storage.py | `test_file_without_ids_gets_ids_in_file_order` | JSON von Hand ohne IDs, IDs `1..n` | 6, 29 |
| test_storage.py | `test_mixed_file_assigns_missing_ids_after_highest_id` | gemischte Datei | 6, 29 |
| test_storage.py | `test_reading_does_not_change_file` | Bytes vor und nach `all()` gleich | 7, 29 |
| test_storage.py | `test_duplicate_ids_in_file_raise_value_error` | doppelte ID | 8, 29 |
| test_storage.py | `test_invalid_id_in_file_raises_invalid_transaction` (parametrisiert: `"abc"`, `0`) | ungültige ID-Werte | 8 |
| test_storage.py | `test_update_replaces_transaction_at_same_position` | Position und ID bleiben | 20, 23, 29 |
| test_storage.py | `test_update_writes_file_once` | genau ein `os.replace` | 24 |
| test_storage.py | `test_delete_removes_and_returns_transaction` | Rückgabe, Buchung ist weg | 23, 29 |
| test_storage.py | `test_delete_writes_file_once` | genau ein `os.replace` | 24 |
| test_storage.py | `test_update_unknown_id_raises_unknown_transaction_id` | Fehlertyp, Datei unverändert | 23, 29 |
| test_storage.py | `test_delete_unknown_id_raises_unknown_transaction_id` | Fehlertyp, Datei unverändert | 23, 29 |
| test_storage.py | `test_delete_on_missing_file_raises_and_creates_no_file` | keine Datei entsteht | 13 |
| test_storage.py | `test_unknown_transaction_id_is_lookup_error` | Vererbung von `LookupError` | 23 |
| test_storage.py | anpassen: `test_added_transaction_can_be_loaded_again`, `test_add_all_appends_to_existing_transactions_in_order`, `test_add_keeps_existing_transactions_when_replace_fails` | erwarten IDs | 31 |
| test_cli.py | `test_new_prints_saved_id` | `Transaction 1 saved.` | 9, 30 |
| test_cli.py | `test_example_edit_prints_updated` | Beispiel: `edit 6 --amount -14.20 --description "weekly shopping"` (Datei mit ID 5 vorbereitet) | 15, 20, 30 |
| test_cli.py | `test_example_edited_record_in_file` | JSON-Eintrag wie im Beispiel | 5, 15, 30 |
| test_cli.py | `test_example_delete_prints_deleted` | `Transaction 6 deleted.`, Exit-Code 0 | 12, 30 |
| test_cli.py | `test_example_second_delete_reports_unknown_id` | `Error: Unknown transaction id 6`, Exit-Code 1 | 13, 30 |
| test_cli.py | `test_edit_changes_only_given_field` (parametrisiert je Feld: amount, category, description, date) | die anderen Felder bleiben | 15, 30 |
| test_cli.py | `test_edit_empty_description_clears_description` | `--description ""` | 17 |
| test_cli.py | `test_edit_invalid_input_returns_exit_code_1_and_keeps_file` (parametrisiert: `--amount abc`, `--amount 0`, `--date 2026-13-01`, `--category hobby`) | `Error:` auf stderr, Datei-Bytes unverändert | 16, 30 |
| test_cli.py | `test_edit_unknown_category_prints_same_message_as_new` | `Error: unknown category 'hobby'` | 16 |
| test_cli.py | `test_edit_without_option_reports_nothing_to_change` | genaue Meldung, Exit-Code 1 | 18, 30 |
| test_cli.py | `test_edit_unknown_id_returns_exit_code_1` | Meldung, Exit-Code 1 | 19, 30 |
| test_cli.py | `test_delete_unknown_id_keeps_file` (parametrisiert: `99`, `0`, `-1`) | Meldung, Datei-Bytes unverändert | 13, 30 |
| test_cli.py | `test_delete_on_missing_file_reports_unknown_id` | Exit-Code 1, keine Datei angelegt | 13 |
| test_cli.py | `test_delete_with_non_numeric_id_exits_with_code_2` | `SystemExit` mit Code 2 | 14, 30 |
| test_cli.py | `test_delete_without_id_exits_with_code_2` | `SystemExit` mit Code 2 | 14 |
| test_cli.py | `test_edit_with_non_numeric_id_exits_with_code_2` | `SystemExit` mit Code 2 | 14 |
| test_cli.py | `test_list_shows_id_as_first_column` | Zeile beginnt mit `"   1  2026-12-01"` | 21, 30 |
| test_cli.py | `test_edit_does_not_catch_corrupt_file_error` | Datei mit doppelter ID: `ValueError` wird nicht abgefangen | 8 |
| test_cli.py | anpassen: `test_import_example_saves_valid_transactions_in_order`, `test_import_appends_to_existing_transactions` | erwarten IDs `1..3` bzw. `1, 2` | 10, 31 |

## Reihenfolge (TDD)
1. Die vier Model-Tests → in `Transaction` das Feld `id` und die Prüfung ergänzen, `bool` dabei ausdrücklich ausschließen.
2. `test_id_is_first_key_and_a_number_in_file` und `test_file_without_ids_gets_ids_in_file_order` → `_to_record` und `_from_record` mit ID, dazu `_with_ids` in `all()`.
3. Tests zur gemischten Datei, zum unveränderten Lesen, zu doppelten und ungültigen IDs → in `_with_ids` auf Dubletten prüfen.
4. Tests zur Vergabe ab 1, zur Fortsetzung und zur Reihenfolge bei `add_all`, dazu die Rückgabe-Tests → `add_all` vergibt IDs und gibt die Liste zurück; die drei bestehenden Storage-Tests anpassen.
5. Tests, dass `add`/`add_all` mit ID einen `ValueError` werfen → Prüfung vor dem Schreiben.
6. Tests zu `UnknownTransactionId`, `get`, `update`, `delete`, zur Lücke und zum einmaligen Schreiben → Methoden über `_write` umsetzen.
7. `test_new_prints_saved_id` sowie die zwei Import-Tests anpassen → `_add_transaction` gibt die ID aus.
8. `test_list_shows_id_as_first_column` → in `_list_transactions` das Präfix `f"{t.id:>4}  "` ergänzen.
9. `delete`-Tests (auch Exit-Code 2 und fehlende Datei) → Parser und `_delete_transaction`.
10. `_parse_amount`/`_parse_date` herausziehen, ohne neuen Test (Refactoring, nur grün halten).
11. `edit`-Tests je Feld, leere Beschreibung, keine Option, ungültige Eingaben, unbekannte ID, kaputte Datei, Beispiel → Parser und `_edit_transaction`.
12. Docstring in `cli.py:1` um `edit | delete` ergänzen, dann `ruff check` und die ganze Testsuite.

## Architektur-Check
- **Schichten:** `UnknownTransactionId` und die ID-Vergabe liegen in `storage`, die Prüfung der ID in `models`. `cli` importiert nur nach links, `reports` bleibt unberührt.
- **Unveränderlichkeit:** IDs vergeben und `edit` ändern geschieht beides über `dataclasses.replace` (Krit. 22).
- **Atomares Schreiben:** Alle Schreibvorgänge laufen über `_write` → `write_text_atomically`. Bei Fehlern (unbekannte ID, ID bei `add`) wird vorher abgebrochen, also gibt es höchstens einen Schreibvorgang je Befehl.
- **Fehlerbehandlung:**
  - `storage` wirft nur Exceptions und fängt keine ab.
  - `cli` fängt `UnknownTransactionId`, `ValueError` und `InvalidOperation` nur an Benutzereingaben ab.
  - Aufrufe von `storage` stehen außerhalb von `try`-Blöcken, die `ValueError` abfangen. Sonst würde eine kaputte Datei (doppelte ID → `ValueError`, ungültige ID → `InvalidTransaction`) als Benutzerfehler gemeldet statt mit Traceback abzubrechen.
  - Deshalb holt `edit` die Buchung zuerst mit `get` (fängt nur `UnknownTransactionId`) und baut erst danach die geänderte Buchung im `try`-Block.
- **Eigener Fehlertyp:** `UnknownTransactionId` weicht von „ValueError reicht“ ab. Die Aufgabe verlangt ihn, er wird deshalb in `docs/architektur.md` festgehalten.
- **Decimal:** Beträge werden nur über `_parse_amount` aus dem String erzeugt, in Tests als `Decimal("…")`.
- **Abhängigkeiten:** nur die Standardbibliothek; alle Ausgaben, Hilfetexte und Testnamen sind englisch.

## Änderung an docs/architektur.md
Tabellenzeile `storage.py` ersetzen. Alt:
```
| `storage.py`  | Buchungen lesen und atomar schreiben (`JsonStorage`, `write_text_atomically`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) | `models`                         |
```
Neu:
```
| `storage.py`  | Buchungen lesen und atomar schreiben (`JsonStorage`, `write_text_atomically`), IDs vergeben, Buchungen ändern und löschen (`UnknownTransactionId`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) | `models`                         |
```

Im Abschnitt „Fehlerbehandlung“ die Zeile ersetzen. Alt:
```
- Nur `cli.py` fängt Fehler ab, die auf Benutzereingaben zurückgehen, also `InvalidTransaction`, ein ungültiges Datum oder einen nicht lesbaren Betrag. Es schreibt eine kurze Meldung `Error: …` nach `stderr` und gibt **Exit-Code 1** zurück.
```
Neu:
```
- Nur `cli.py` fängt Fehler ab, die auf Benutzereingaben zurückgehen, also `InvalidTransaction`, ein ungültiges Datum, einen nicht lesbaren Betrag oder eine unbekannte Buchungs-ID (`UnknownTransactionId`). Es schreibt eine kurze Meldung `Error: …` nach `stderr` und gibt **Exit-Code 1** zurück.
- Für die meisten ungültigen Eingaben ohne Bezug zu einer Buchung reicht `ValueError`. Ausnahme ist `UnknownTransactionId` (in `storage.py`, abgeleitet von `LookupError`): „nicht gefunden“ muss sich von „ungültige Eingabe“ unterscheiden lassen, z. B. für 404 vs. 400 in einer späteren Web-Oberfläche.
- Aufrufe von `storage` stehen in `cli.py` nie in einem `try`-Block, der `ValueError` abfängt, damit eine kaputte Datei nicht als Benutzerfehler gemeldet wird.
```

Neuen Abschnitt direkt vor `## Abhängigkeiten` einfügen:
```
## Buchungs-IDs

- Jede gespeicherte Buchung hat eine ID: eine positive Ganzzahl, in der JSON-Datei als Zahl und als erster Schlüssel (`"id": 6`). `Transaction.id` ist `None`, solange die Buchung nicht gespeichert ist.
- `JsonStorage` vergibt IDs beim Speichern (höchste vorhandene ID + 1). Eine ID ändert sich nie; nach dem Löschen wird nicht neu nummeriert. Wird die Buchung mit der höchsten ID gelöscht, kann ihre ID wieder vergeben werden.
- Einträge ohne ID (ältere Dateien) bekommen beim Lesen IDs in Dateireihenfolge ab der höchsten vorhandenen ID + 1. Lesen schreibt nie; dauerhaft werden die IDs erst beim nächsten Speichern.
- Doppelte oder ungültige IDs in der Datei gelten als kaputte Datei und brechen mit Traceback ab.
```

## Änderung an .claude/rules/cli.md
Zeile 17 ersetzen. Alt:
```
- Fehler aus Benutzereingaben (`InvalidTransaction`, ungültiges Datum, `InvalidOperation` beim Betrag) abfangen und als eine Zeile `Error: <message>` nach `stderr` schreiben, ohne Traceback.
```
Neu:
```
- Fehler aus Benutzereingaben (`InvalidTransaction`, ungültiges Datum, `InvalidOperation` beim Betrag, `UnknownTransactionId`) abfangen und als eine Zeile `Error: <message>` nach `stderr` schreiben, ohne Traceback.
- Aufrufe von `storage` nie in einen `try`-Block legen, der `ValueError` abfängt; Fehler einer kaputten Datei müssen als Traceback durchkommen.
```

## Automatisch getroffene Entscheidungen
- **Offene Frage 1, Wiederverwendung von IDs:** Es bleibt bei „höchste ID + 1“, ohne `next_id`-Zähler. Das ist einfach, und das Dateiformat bleibt eine Liste.
- **Offene Frage 2, ID im Vergleich mit `==`:** Die ID zählt beim Vergleich mit, und die betroffenen Tests werden angepasst. Buchungen mit verschiedener ID sind verschiedene Buchungen; `compare=False` wäre überraschend.
- **Offene Frage 3, eigener Fehlertyp `UnknownTransactionId`:** Ja, so wie in der Aufgabe gefordert. „Nicht gefunden“ muss für Aufgabe 08 von „ungültig“ unterscheidbar sein. Das wird in `docs/architektur.md` dokumentiert.
- **Offene Frage 4, ID in `list`:** Ja, als minimale Spalte. Ohne sie findet der Nutzer die ID für `edit`/`delete` nicht.
- **Offene Frage 5, Ausgabe `Transaction <id> saved.` bei `new`:** Ja, damit die ID gleich sichtbar ist.
- **Zusätzliche Methode `JsonStorage.get`:** wird ergänzt. So steht die Suche nach einer ID nicht in `cli`, und `edit` kann die Buchung holen, bevor es Benutzerfehler abfängt.
- **Kaputte Datei:** Doppelte IDs werfen einen `ValueError`, ungültige ID-Werte das `InvalidTransaction` aus `Transaction`, kein eigener Typ. Dass sie nicht abgefangen werden, sichert die Aufrufstruktur in `cli` (Regel in `cli.md`).
- **Prüfreihenfolge bei `edit`:** erst „Nothing to change“, dann Betrag und Datum lesen, dann die ID suchen, dann die Prüfung durch `Transaction`. Eingabefehler, die keine Datei brauchen, werden so zuerst gemeldet.
- **`update` mit `id=None`:** keine Sonderbehandlung. `None` passt zu keiner gespeicherten Buchung, also entsteht `UnknownTransactionId`; das ist weniger Code.
- **`edit --date ""`:** Anders als bei `new` gilt ein leerer Wert nicht als „heute“, sondern geht an `_parse_date` und führt zu `Error:` mit Exit-Code 1. Nur `None` heißt „nicht angegeben“.
- **Zusätzlich angepasster Test:** `test_add_keeps_existing_transactions_when_replace_fails` vergleicht ebenfalls mit Buchungen ohne ID. Er wird über die vier in Kriterium 31 genannten hinaus angepasst.

## Risiken und offene Fragen
- Die Meldung bei einem nicht lesbaren Betrag (`InvalidOperation`, z. B. `[<class 'decimal.ConversionSyntax'>]`) ist wenig sprechend. Sie entspricht aber bewusst `new` (Krit. 16). Eine bessere Meldung gehört in eine eigene Aufgabe.
- `delete -1` und `edit -1`: `argparse` nimmt `-1` als Positionsargument an, solange keine Option wie eine negative Zahl aussieht. Der parametrisierte Test sichert das ab.
- Gestapelter Branch auf Aufgabe 03: Ändert sich `write_text_atomically` im Review von 03 noch, muss `_write` nachgezogen werden.
