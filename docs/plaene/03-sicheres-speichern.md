# Plan: Aufgabe 03 – Sicheres Speichern

## Ziel
`JsonStorage` schreibt die Buchungsdatei atomar: erst in eine temporäre Datei im selben Verzeichnis, dann `flush` und `fsync`, dann ein einziges `os.replace`. „Atomar“ heißt: Die Datei ist danach entweder ganz alt oder ganz neu. Bei jedem Fehler, auch bei Strg+C, bleibt die alte Datei byte-gleich, die temporäre Datei wird gelöscht und der Fehler weitergeworfen.

## Betroffene Dateien
| Datei | Schicht | neu/geändert | Was |
|---|---|---|---|
| `src/haushaltsbuch/storage.py` | storage | geändert | Neue Hilfsfunktion `write_text_atomically`; `JsonStorage.add_all` (`storage.py:102`) nutzt sie statt `Path.write_text`; Imports `os`, `tempfile` |
| `tests/test_storage.py` | Test | geändert | Neue Tests für die Hilfsfunktion und für `JsonStorage`; `test_add_all_writes_file_once` (`tests/test_storage.py:168`) zählt künftig `os.replace` |
| `tests/test_cli.py` | Test | geändert | Ein Test, dass `main` einen Speicherfehler nicht abfängt (Kriterium 15) |
| `docs/architektur.md` | Doku | geändert | Atomares Schreiben und „aufräumen und weiterwerfen“ als erlaubtes Muster festhalten (siehe unten) |

`cli.py`, `models.py` und `reports.py` bleiben unverändert.

## Neue Funktionen mit Signatur
- `storage.write_text_atomically(path: Path, text: str) -> None`: Schreibt `text` als UTF-8 atomar nach `path`. Ablauf:
  - Temporäre Datei mit `tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")` anlegen.
  - Text schreiben, `flush`, `os.fsync`, danach genau ein `os.replace(temp, path)`.
  - Bei jeder `BaseException`: temporäre Datei mit `unlink(missing_ok=True)` löschen und den Fehler mit `raise` unverändert weiterwerfen.
- `JsonStorage.add_all(transactions: list[Transaction]) -> None` (geändert): baut den JSON-Text wie bisher (`ensure_ascii=False`, `indent=2`) und ruft `write_text_atomically(self.path, text)` auf. Eine leere Liste schreibt weiterhin nichts.

## Testfälle
Alle Tests arbeiten in `tmp_path`. Fehler werden mit `monkeypatch.setattr(os, "fsync" | "replace", …)` erzeugt.

| Testdatei | Testname (englisch) | prüft | Kriterium |
|---|---|---|---|
| `tests/test_storage.py` | `test_write_text_atomically_writes_text_as_utf8` | Inhalt mit Umlaut/€ ist nach dem Aufruf byte-genau UTF-8 | 3, 6 |
| `tests/test_storage.py` | `test_write_text_atomically_replaces_existing_file` | alte Datei wird durch den neuen Inhalt ersetzt | 1 |
| `tests/test_storage.py` | `test_write_text_atomically_creates_missing_target_file` | Zieldatei wird neu angelegt | 10, 18 |
| `tests/test_storage.py` | `test_write_text_atomically_does_not_create_missing_directory` | `FileNotFoundError`, Verzeichnis existiert danach nicht | 10 |
| `tests/test_storage.py` | `test_write_text_atomically_leaves_no_temporary_file` | nach Erfolg liegt im Verzeichnis nur die Zieldatei | 11, 18 |
| `tests/test_storage.py` | `test_write_text_atomically_creates_temporary_file_in_target_directory` | aufgezeichneter Quellpfad von `os.replace` liegt in `path.parent` | 1, 18 |
| `tests/test_storage.py` | `test_write_text_atomically_names_temporary_file_after_target` | Quellname beginnt mit `.book.json.` und endet auf `.tmp` | 5 |
| `tests/test_storage.py` | `test_write_text_atomically_uses_unique_temporary_names` | zwei Aufrufe ergeben zwei verschiedene Quellpfade | 5 |
| `tests/test_storage.py` | `test_write_text_atomically_flushes_content_before_fsync` | im Fake-`fsync` gilt `os.fstat(fd).st_size == len(text.encode("utf-8"))` | 2 |
| `tests/test_storage.py` | `test_write_text_atomically_fsyncs_before_replace` | Ereignisreihenfolge ist `["fsync", "replace"]` | 2 |
| `tests/test_storage.py` | `test_write_text_atomically_calls_replace_once` | genau ein Aufruf von `os.replace` | 4 |
| `tests/test_storage.py` | `test_write_text_atomically_failure_keeps_target_unchanged` (parametrisiert: `fsync`/`OSError`, `replace`/`OSError`, `fsync`/`KeyboardInterrupt`) | Bytes der alten Datei unverändert | 7, 8, 9, 18 |
| `tests/test_storage.py` | `test_write_text_atomically_failure_removes_temporary_file` (gleiche Parameter) | danach keine Datei `.book.json.*.tmp` | 7, 8, 9, 18 |
| `tests/test_storage.py` | `test_write_text_atomically_failure_propagates_original_error` (gleiche Parameter) | `pytest.raises` fängt dasselbe Exception-Objekt (`is`) | 7, 8, 9, 15 |
| `tests/test_storage.py` | `test_add_keeps_existing_transactions_when_replace_fails` | Datei mit zwei Buchungen, `os.replace` wirft `OSError`; `all()` liefert die zwei alten Buchungen | Beispiel, 8 |
| `tests/test_storage.py` | `test_add_all_writes_file_once` (angepasst) | zählt `os.replace`-Aufrufe, genau 1 | 4, 19 |
| `tests/test_storage.py` | `test_add_all_with_empty_list_does_not_create_file` (bestehend, `:183`) | unverändert grün | 12 |
| `tests/test_storage.py` | `test_storage_imports_only_stdlib_and_models` (bestehend, `:189`) | `os`, `tempfile` sind Standardbibliothek | 14 |
| `tests/test_cli.py` | `test_new_does_not_catch_storage_error` | `os.replace` wirft `OSError`; `main([... "new" ...])` mit `--file` wirft ihn weiter | 15 |
| `tests/test_cli.py` | bestehende Tests | unverändert grün | 13 |

## Reihenfolge (TDD)
1. `test_write_text_atomically_writes_text_as_utf8`, `…_replaces_existing_file`, `…_creates_missing_target_file` → `write_text_atomically` minimal anlegen (`mkstemp` im Zielverzeichnis, schreiben, `os.replace`).
2. `…_does_not_create_missing_directory`, `…_leaves_no_temporary_file` → sollten mit Schritt 1 grün sein. Ist einer schon vor der Implementierung grün, im Testbericht vermerken.
3. `…_creates_temporary_file_in_target_directory`, `…_names_temporary_file_after_target`, `…_uses_unique_temporary_names` → `prefix`/`suffix` von `mkstemp` setzen.
4. `…_flushes_content_before_fsync`, `…_fsyncs_before_replace`, `…_calls_replace_once` → `flush` und `os.fsync(fileno)` vor `os.replace` ergänzen.
5. Die drei parametrisierten Fehler-Tests → `try/except BaseException`: temporäre Datei löschen, `raise`.
6. `test_add_all_writes_file_once` auf `os.replace` umstellen (rot, solange `add_all` noch `Path.write_text` nutzt), dazu `test_add_keeps_existing_transactions_when_replace_fails` → `add_all` auf `write_text_atomically` umstellen.
7. `test_new_does_not_catch_storage_error` → keine Codeänderung nötig. Der Test sichert ab, dass `cli.py` den Fehler nicht abfängt, und ist deshalb sofort grün; im Testbericht vermerken.
8. `docs/architektur.md` wie unten ergänzen; dann alle Tests und `ruff check` laufen lassen.

## Architektur-Check
- **Schichten:** Nur `storage.py` ändert sich und importiert nur die Standardbibliothek und `models`. `cli.py` bleibt unverändert (Kriterium 14).
- **Abhängigkeiten:** `os` und `tempfile` gehören zur Standardbibliothek. Der Test `test_storage_imports_only_stdlib_and_models` sichert das ab.
- **Fehlerbehandlung:** `storage` fängt `BaseException` nur, um die temporäre Datei zu löschen, und wirft den Fehler danach unverändert weiter. Es verschluckt also nichts und gibt nichts aus. Die Regel „Tiefere Schichten fangen Fehler nicht ab“ liest sich bisher absolut, deshalb wird dieses Muster in `docs/architektur.md` ausdrücklich erlaubt (siehe unten). `cli.py` fängt `OSError` beim Speichern nicht ab, wie die Regeln für unerwartete Fehler es verlangen.
- **Geldbeträge:** Das JSON-Format bleibt gleich, Beträge stehen weiter als String in der Datei. Kein `float`.
- **Englisch und Clean Code:** Sprechender Name `write_text_atomically`, Docstring englisch, keine Kommentare nötig.
- **TDD:** Jeder Schritt beginnt mit einem roten Test. Ausnahmen sind die reinen Absicherungstests aus Schritt 2 und 7.

## Änderung an docs/architektur.md
In der Tabelle unter „Schichten und Importrichtung“ wird die Zeile für `storage.py` ersetzt durch:

```
| `storage.py`  | Buchungen lesen und atomar schreiben (`JsonStorage`, `write_text_atomically`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) | `models`                         |
```

Unter „Fehlerbehandlung“ kommt nach dem Punkt „Tiefere Schichten fangen Fehler nicht ab …“ eine neue Zeile hinzu:

```
- Ausnahme Aufräumen: Eine tiefere Schicht darf eine Exception (auch `BaseException` wie `KeyboardInterrupt`) kurz abfangen, um eigene Zwischenstände zu beseitigen (z. B. eine temporäre Datei löschen), muss sie danach aber mit `raise` unverändert weiterwerfen.
```

Neuer Abschnitt vor „Abhängigkeiten“:

```
## Dateien schreiben

- Dateien mit Nutzerdaten werden nur über `write_text_atomically` in `storage.py` geschrieben: erst vollständig in eine temporäre Datei `.<name>.*.tmp` im selben Verzeichnis, dann `flush` und `os.fsync`, dann ein einziges `os.replace`.
- So ist die Zieldatei nach einem Abbruch (Absturz, Strg+C, volle Platte) entweder ganz alt oder ganz neu, nie halb geschrieben.
- Neu geschriebene Dateien haben die Rechte `0600` (nur der Besitzer darf lesen und schreiben), weil `tempfile` sie so anlegt; für private Finanzdaten ist das gewollt.
```

Begründung: Kriterium 15 verlangt Aufräumen ohne Verschlucken. Die bestehende Regel schließt das Abfangen bisher aus. Kriterium 6 und die geplante Aufgabe 09 brauchen eine feste Regel, an welcher Stelle Dateien geschrieben werden.

## Automatisch getroffene Entscheidungen
- **Dateirechte (offene Frage 1):** Die Rechte `0600` von `tempfile` bleiben, kein `shutil.copymode`. Für private Finanzdaten passt das, und es spart Code. Der `doku-schreiber` erwähnt es im README und im CHANGELOG.
- **Temporäre Datei mit `tempfile.mkstemp` statt `NamedTemporaryFile(delete=False)`:** `mkstemp` setzt `dir`, `prefix` und `suffix` direkt. Das Aufräumen bleibt vollständig in unserer Hand.
- **`except BaseException` statt `except Exception`:** Nur so wird auch bei `KeyboardInterrupt` aufgeräumt (Kriterium 9).
- **Schreibfehler über einen Fake-`os.fsync` simulieren:** Kriterium 18 nennt `os.fsync` ausdrücklich. Eingebaute Dateiobjekte wie `TextIOWrapper.write` lassen sich nicht per `monkeypatch` ersetzen.
- **`flush` prüfen über `os.fstat(fd).st_size` im Fake-`fsync`:** So lässt sich die Reihenfolge `flush` vor `fsync` ohne Mock des Dateiobjekts nachweisen.
- **Zusätzlicher CLI-Test für Kriterium 15:** Er sichert ab, dass `cli.py` Speicherfehler nicht abfängt. Er ändert nur Tests, nicht `cli.py`, und widerspricht damit nicht Kriterium 14.
- **Neue Abschnitte in `docs/architektur.md`:** Das Aufräum-Muster weicht vom Wortlaut der bestehenden Fehlerregel ab und muss deshalb zuerst dort stehen.

## Risiken und offene Fragen
- `storage.py` muss `os.replace` und `os.fsync` über das Modul `os` aufrufen (`import os`, nicht `from os import replace`). Sonst greift `monkeypatch.setattr(os, …)` in den Tests nicht.
- Die neuen `0600`-Rechte gelten erst ab dem nächsten Speichern. Wer `book.json` mit anderen Nutzern teilt, merkt das; das README muss es nennen.
- `fsync` des Verzeichnisses fehlt (laut Aufgabe nicht im Umfang). Bei einem Stromausfall direkt nach `os.replace` kann die Umbenennung auf manchen Dateisystemen verloren gehen; dann bleibt die alte Datei bestehen, nichts geht kaputt.
- Unter Windows kann `os.replace` scheitern, wenn ein anderes Programm die Zieldatei offen hat. Dann greift Kriterium 8: Aufräumen und Weiterwerfen.
