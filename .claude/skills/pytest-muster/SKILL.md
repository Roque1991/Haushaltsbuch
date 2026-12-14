---
name: pytest-muster
description: Test-Muster des Haushaltsbuchs mit pytest - Fixtures mit tmp_path, parametrize, CLI-Ausgabe mit capsys, Fehlerpfade und Exit-Codes. Gilt beim Schreiben oder Ändern von Tests in tests/ und beim Planen von Testfällen.
user-invocable: false
---

# pytest-Muster

Ausführliche Beispiele zu jeder Regel siehe [beispiele.md](beispiele.md). Lies sie, wenn du einen neuen Test nach einem dieser Muster schreibst.

## Regeln

- **TDD:** Der Test entsteht vor dem Code und schlägt zuerst aus dem richtigen Grund fehl (fehlende Funktion, falsches Ergebnis), nicht wegen eines Fehlers im Test.
- **Eine Prüfidee pro Test**, Name englisch nach dem Muster `test_<was>_<erwartung>`.
- **Dateien nur in `tmp_path`**, nie im Projekt oder im Home-Verzeichnis. Gemeinsame Vorbereitung als Fixture.
- **Beträge** immer `Decimal("12.50")` aus einem String, nie `float`.
- **Reine Funktionen** (`models`, `reports`) ohne Dateisystem testen, mit `Transaction`-Objekten im Speicher.
- **Gleiche Prüfung mit mehreren Eingaben** über `@pytest.mark.parametrize`, nicht per Schleife oder kopiertem Test.
- **CLI-Tests** rufen `main([...])` immer mit `--file str(tmp_path / "book.json")` auf, prüfen den Exit-Code und `stdout`/`stderr` über `capsys.readouterr()`.
- **Vorbereitende Aufrufe** (z. B. `new`) lesen danach `capsys.readouterr()` einmal aus, damit ihre Ausgabe die Prüfung nicht verfälscht.
- **Fehlerpfade:** Exit-Code 1 und `Error: …` auf `stderr`, kein `Traceback`. Fehler von `argparse` mit `pytest.raises(SystemExit)` und `code == 2`.
- **Exceptions** mit `pytest.raises(Typ)` prüfen, bei Bedarf mit `match=`.
- **Genaue Ausgaben** zeichengenau vergleichen, wenn die Aufgabe ein Format vorgibt; sonst nur das Wesentliche mit `in` prüfen.
- Tests importieren nur über das Paket (`from haushaltsbuch.cli import main`), nie über `src.`.
