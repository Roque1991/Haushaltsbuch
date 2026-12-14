Das Projekt ist ein Haushaltsbuch, mit dem verschiedene Haushaltskosten gebucht, summiert und ausgewertet werden können. Python ≥ 3.11, Code in `src/haushaltsbuch/`, Tests in `tests/`.

## Befehle

- Tests: `.venv/bin/python -m pytest`
- App starten: `PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list`
  (Buchung anlegen: `... -m haushaltsbuch.cli new -12.50 groceries --description "shopping"`; eigene Datei mit `--file pfad.json` vor dem Unterbefehl)

## Architektur

@../docs/architektur.md

## Konventionen

- Geldbeträge immer als `Decimal` aus einem String erzeugen (`Decimal("12.50")`), auch in Tests. Nie `float`, nie `Decimal(12.5)`.
- `print`, `sys.exit` und `argparse` nur in `cli.py`. `main(argv)` gibt den Exit-Code als `int` zurück, statt selbst `sys.exit` aufzurufen.
- Erlaubte Kategorien stehen nur in `CATEGORIES` in `models.py`; neue Kategorien dort ergänzen, nirgends sonst hart codieren. `Transaction` ist unveränderlich: Änderungen über `dataclasses.replace`.
- Tests schreiben nur in `tmp_path`; CLI-Tests rufen `main([...])` immer mit `--file` auf, damit keine `haushaltsbuch.json` im Projekt entsteht.
- Source Code auf Englisch: Modul-, Klassen-, Funktions- und Variablennamen, Docstrings, Kommentare, CLI-Befehle, Ausgaben, Fehlermeldungen und Testnamen. Nur die Dokumentation unter `docs/` und diese Datei sind deutsch.
- Prinzipien des Test Driven Development befolgen
- Prinzip des Clean Code befolgen --> sprechende Namen, keine Kommentare wenn nicht notwendig 

## Agententeam

- wird später definiert

## Arbeitsweise

- Vor jedem Abschluss bzw. Commit laufen alle Tests und müssen grün sein.

