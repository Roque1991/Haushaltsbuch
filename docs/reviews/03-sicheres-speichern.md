# Review: Aufgabe 03 – Sicheres Speichern

## Ergebnis
kritisch: 0, sollte: 1, Kleinigkeit: 3
pytest: 112/112 bestanden, ruff: keine Befunde

Gegenüber `origin/main` gibt es keine Commits. Geprüft wurden das Arbeitsverzeichnis (`storage.py`, `test_storage.py`, `test_cli.py`) und der neue Plan. Die fehlende Änderung an `docs/architektur.md` ist abgesprochen und wird nicht als Befund gezählt.

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| sollte | tests/test_storage.py:235 | Kriterium 3 (Format unverändert: `ensure_ascii=False`, `indent=2`, Beträge als String) ist nur über den UTF-8-Test der Hilfsfunktion abgedeckt. Kein Test prüft die Datei, die `JsonStorage` tatsächlich schreibt. Der Code selbst ist unverändert richtig (`storage.py:104`). | Einen Test ergänzen, der nach `book.add(...)` den Dateitext liest und z. B. `"amount": "-1.00"`, die Einrückung mit 2 Leerzeichen und einen Umlaut im Klartext prüft. |
| Kleinigkeit | src/haushaltsbuch/storage.py:109-113 | Zwischen `mkstemp` und dem `try` gibt es ein kleines Zeitfenster. Kommt dort ein `KeyboardInterrupt` oder schlägt `open(file_descriptor, ...)` fehl, bleibt die temporäre Datei liegen. Der Dateideskriptor (die Kennung der offenen Datei) bleibt dann offen. Praktisch kaum relevant. | Kann bleiben. Alternativ `temporary_path` vor dem `try` setzen und `mkstemp` mit in den geschützten Block ziehen. |
| Kleinigkeit | tests/test_storage.py:208-232 | `FAILURES`, `FAILURE_IDS` und die Hilfsfunktionen stehen mitten in der Datei und nicht oben bei den anderen Hilfen. | Kosmetik, kann bleiben. |
| Kleinigkeit | tests/test_storage.py:277, :284 | Je zwei Prüfungen sind mit `and` in einer Assertion verbunden. Schlägt sie fehl, zeigt die Meldung nicht, welcher Teil falsch war. | Kann bleiben. Alternativ zwei `assert` oder ein Vergleich mit `fnmatch`. |

Regeln geprüft, ohne Befund:
- **Schichten:** `storage.py` importiert nur die Standardbibliothek (`os`, `tempfile`) und `models`.
- **Fehlerbehandlung:** `except BaseException` räumt die temporäre Datei auf und wirft den Fehler mit `raise` unverändert weiter (`storage.py:119-121`). `cli.py` ist unverändert und fängt `OSError` beim Speichern nicht ab.
- **Aufruf über das Modul:** `os.replace` und `os.fsync` werden über `os.` aufgerufen. Dadurch greift `monkeypatch` in den Tests.
- **Tests:** alle in `tmp_path`, der CLI-Test mit `--file`.
- **Sprache und Code-Stil:** englische Namen und Docstrings, keine überflüssigen Kommentare.
- **Umfang:** Nichts aus „Nicht im Umfang“ ist hineingeraten, also kein File-Locking und kein `fsync` des Verzeichnisses.

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 Temp-Datei im selben Verzeichnis, `os.replace` | src/haushaltsbuch/storage.py:109-118 | tests/test_storage.py:241, :267 |
| 2 `flush` + `os.fsync` vor `replace` | src/haushaltsbuch/storage.py:116-118 | tests/test_storage.py:288, :300 |
| 3 Format unverändert | src/haushaltsbuch/storage.py:104 | tests/test_storage.py:235 (nur UTF-8, siehe `sollte`) |
| 4 genau ein `os.replace` | src/haushaltsbuch/storage.py:118 | tests/test_storage.py:169, :319 |
| 5 eindeutiger Name `.<name>.*.tmp` über `tempfile` | src/haushaltsbuch/storage.py:109-111 | tests/test_storage.py:273, :280 |
| 6 eine Hilfsfunktion `write_text_atomically` | src/haushaltsbuch/storage.py:107 | tests/test_storage.py:235 ff. |
| 7 Schreibfehler: Zieldatei bleibt, Temp-Datei gelöscht, Fehler weitergeworfen | src/haushaltsbuch/storage.py:119-121 | tests/test_storage.py:326, :338, :350 (fsync-oserror) |
| 8 Fehler bei `os.replace` | src/haushaltsbuch/storage.py:119-121 | tests/test_storage.py:326, :338, :350 (replace-oserror), :361 |
| 9 `KeyboardInterrupt` | src/haushaltsbuch/storage.py:119 (`BaseException`) | tests/test_storage.py:326, :338, :350 (fsync-keyboardinterrupt) |
| 10 neue Datei wird angelegt, kein fehlendes Verzeichnis | src/haushaltsbuch/storage.py:109 | tests/test_storage.py:248, :254 |
| 11 keine Temp-Datei nach Erfolg | src/haushaltsbuch/storage.py:118 | tests/test_storage.py:261 |
| 12 `add_all([])` schreibt nichts | src/haushaltsbuch/storage.py:101-102 | tests/test_storage.py:184 |
| 13 Kommandozeile unverändert | cli.py unverändert | bestehende Tests in tests/test_cli.py (nur ergänzt, nicht geändert) |
| 14 nur `storage.py` geändert, nur Standardbibliothek | src/haushaltsbuch/storage.py:7-8 | tests/test_storage.py:190 |
| 15 aufräumen ohne zu verschlucken, `cli` fängt nicht ab | src/haushaltsbuch/storage.py:119-121 | tests/test_storage.py:350, tests/test_cli.py:286 |
| 16 englisch | gesamte Änderung | – (Sichtprüfung) |
| 17 TDD | – | laut Ablauf, nicht am Code prüfbar |
| 18 Testumfang mit `tmp_path` und `monkeypatch` | – | tests/test_storage.py:235-369 |
| 19 `test_add_all_writes_file_once` zählt `os.replace` | – | tests/test_storage.py:169 |
| 20 Tests grün, ruff ohne Befund | – | 112 bestanden, ruff ohne Befund |
