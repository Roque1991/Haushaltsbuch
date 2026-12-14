# Review: Aufgabe 04 – Buchungen korrigieren

## Ergebnis
kritisch: 0, sollte: 2, Kleinigkeit: 3
pytest: 167/167, ruff: keine Befunde

Gegenüber `feat/03-sicheres-speichern` gibt es keine Commits (`git diff feat/03-sicheres-speichern...HEAD` ist leer). Geprüft wurden deshalb die nicht committeten Änderungen in `src/haushaltsbuch/{models,storage,cli}.py` und `tests/test_{models,storage,cli}.py` sowie die neue Datei `docs/plaene/04-buchungen-korrigieren.md`.

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| sollte | src/haushaltsbuch/cli.py:93-96 | Die Prüfung „Nothing to change“ zählt die vier Optionen ein zweites Mal auf, obwohl `_changes_from_args` (cli.py:79-89) sie schon einzeln behandelt. Kommt eine neue Option dazu, müssen beide Stellen angepasst werden. | Erst `changes = _changes_from_args(args)` aufrufen, danach `if not changes:` prüfen. Die Reihenfolge der Fehlermeldungen bleibt gleich, weil das Lesen ohne angegebene Optionen nicht fehlschlagen kann. |
| sollte | tests/test_cli.py:464 | Kriterium 8 wird auf CLI-Ebene nur mit doppelten IDs geprüft. Für einen ungültigen ID-Wert in der Datei (`"abc"`, `0` → `InvalidTransaction`, eine Unterklasse von `ValueError`) fehlt ein Test, der zeigt, dass `edit` und `delete` ihn nicht abfangen. Gerade dieser Fall wäre durch ein verschobenes `try` leicht zu verschlucken. Der Code ist im Moment korrekt, weil `get`, `update` und `delete` außerhalb von `try` mit `ValueError` stehen (cli.py:101-110, 115-118). | Den Test parametrisieren, z. B. mit doppelter ID und `id: "abc"`, und je einen Fall für `edit` und `delete` aufnehmen. |
| Kleinigkeit | src/haushaltsbuch/storage.py:105-110 | `get` wiederholt die Suchschleife aus `_position_of` (storage.py:171-175). | `existing = self.all(); return existing[_position_of(existing, transaction_id)]` |
| Kleinigkeit | tests/test_cli.py:307, tests/test_storage.py:384 | Der Parameter `id` überdeckt die eingebaute Funktion `id`. | z. B. `transaction_id` |
| Kleinigkeit | src/haushaltsbuch/storage.py:85 | `UnknownTransactionId` speichert die ID nur im Meldungstext. Für Aufgabe 08 (404) wäre ein Attribut `transaction_id` praktisch. | Optional `self.transaction_id = transaction_id` |

Ohne Befund geprüft:
- **Importrichtung:** `cli` importiert nur nach links.
- **`reports`:** unberührt.
- **Beträge:** `Decimal` nur aus Strings, auch in den Tests.
- **Unveränderlichkeit:** `Transaction` bleibt `frozen`, IDs werden über `dataclasses.replace` vergeben.
- **Schreiben:** Es gibt nur eine Schreibstelle, `_write`, und die läuft atomar.
- **Fehlerbehandlung:** `storage` fängt nichts ab. `cli` fängt nur Benutzerfehler ab.
- **Rest:** keine neuen Laufzeitabhängigkeiten, alle Tests in `tmp_path` und mit `--file`, alles auf Englisch, nichts aus „Nicht im Umfang“ enthalten.

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 ID-Feld, Standardwert `None` | models.py:23, storage.py:103 | test_models.py:42 |
| 2 Prüfung der ID | models.py:36-39 | test_models.py:46, 51 |
| 3 Vergabe max + 1, Reihenfolge bei `add_all` | storage.py:116-129, 167-168 | test_storage.py:408, 421, 428 |
| 4 ID bleibt, Lücken bleiben | storage.py:131-143 | test_storage.py:464, test_models.py:56, test_cli.py:335 |
| 5 ID als Zahl und erster Schlüssel | storage.py:192-199 | test_storage.py:456, test_cli.py:335 |
| 6 Migration | storage.py:178-189 | test_storage.py:472, 478 |
| 7 Lesen schreibt nicht | storage.py:98-103 | test_storage.py:484 |
| 8 kaputte Datei, kein Abfangen | storage.py:179-181, models.py:36 | test_storage.py:492, 500, test_cli.py:464 (nur Dublette, siehe sollte) |
| 9 `new` gibt die ID aus | cli.py:68-76 | test_cli.py:321 |
| 10 `import` vergibt IDs | storage.py:116-129 | test_cli.py:187, 204 |
| 11 `add`/`add_all` nur ohne ID, mit Rückgabe | storage.py:112-129 | test_storage.py:415, 428, 437, 447 |
| 12 `delete` | cli.py:114-120 | test_cli.py:349 |
| 13 unbekannte ID, auch 0, negativ, fehlende Datei | cli.py:115-118, storage.py:171-175 | test_cli.py:355, 425, 433, test_storage.py:562 |
| 14 Exit-Code 2 | cli.py (Parser, `type=int`) | test_cli.py:440, 446, 452 |
| 15 `edit` je Feld | cli.py:79-89 | test_cli.py:372, 327 |
| 16 Prüfung über `replace`, gleiche Meldungen | cli.py:105-108 | test_cli.py:394, 404 |
| 17 leere Beschreibung | cli.py:85-86 | test_cli.py:379 |
| 18 keine Option | cli.py:93-96 | test_cli.py:410 |
| 19 `edit` mit unbekannter ID | cli.py:101-104 | test_cli.py:418 |
| 20 Position und ID bleiben, Ausgabe | storage.py:131-136, cli.py:110 | test_storage.py:507, test_cli.py:327, 335 |
| 21 ID-Spalte in `list` | cli.py:123-126 | test_cli.py:458 |
| 22 `frozen`, `replace` | models.py:15, storage.py:125, 186 | test_models.py:10, 56 |
| 23 `update`/`delete`/`UnknownTransactionId` | storage.py:82-86, 131-143 | test_storage.py:507, 527, 542, 552, 569 |
| 24 ein atomarer Schreibvorgang je Befehl | storage.py:145-147 | test_storage.py:519, 534 (`add_all` bestehend) |
| 25 gemeinsames Lesen, abgefangene Fehler | cli.py:55-60, 92-120 | indirekt über die `new`- und `edit`-Tests |
| 26 nur Standardbibliothek, Englisch | alle Module | Durchsicht des Codes |
| 27 TDD | laut Tester-Meldung | nicht am Code nachprüfbar |
| 28 Model-Tests | – | test_models.py:42-58 |
| 29 Storage-Tests | – | test_storage.py:408-570 |
| 30 CLI-Tests | – | test_cli.py:321-467 |
| 31 bestehende Tests angepasst | – | test_storage.py (3 Tests), test_cli.py:187, 204 |
| 32 grün, `ruff` sauber | – | 167 bestanden, `ruff check --no-cache` ohne Befund |
