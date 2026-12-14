Das Projekt ist ein Haushaltsbuch, mit dem verschiedene Haushaltskosten gebucht, summiert und ausgewertet werden können. Python ≥ 3.11, Code in `src/haushaltsbuch/`, Tests in `tests/`.

## Befehle

- Tests: `.venv/bin/python -m pytest`
- Lint: `.venv/bin/ruff check`
- App starten: `PYTHONPATH=src .venv/bin/python -m haushaltsbuch.cli list`
  (Buchung anlegen: `... -m haushaltsbuch.cli new -12.50 groceries --description "shopping"`; eigene Datei mit `--file pfad.json` vor dem Unterbefehl)

## Architektur

@../docs/architektur.md

## Konventionen

- Geldbeträge immer als `Decimal` aus einem String erzeugen (`Decimal("12.50")`), auch in Tests. Nie `float`, nie `Decimal(12.5)`.
- `print`, `sys.exit` und `argparse` nur in `cli.py`. `main(argv)` gibt den Exit-Code als `int` zurück, statt selbst `sys.exit` aufzurufen.
- Erlaubte Kategorien stehen nur in `CATEGORIES` in `models.py`; neue Kategorien dort ergänzen, nirgends sonst hart codieren. `Transaction` ist unveränderlich: Änderungen über `dataclasses.replace`.
- Tests schreiben nur in `tmp_path`; CLI-Tests rufen `main([...])` immer mit `--file` auf, damit keine `haushaltsbuch.json` im Projekt entsteht.
- Source Code auf Englisch: Modul-, Klassen-, Funktions- und Variablennamen, Docstrings, Kommentare, CLI-Befehle, Ausgaben, Fehlermeldungen und Testnamen. Commit-Nachrichten und PR-Beschreibungen ebenfalls englisch. Nur die Dokumentation unter `docs/` und diese Datei sind deutsch.
- Prinzipien des Test Driven Development befolgen
- Prinzip des Clean Code befolgen --> sprechende Namen, keine Kommentare wenn nicht notwendig 

## Agententeam

Definitionen in `.claude/agents/`. Ablauf je Aufgabe aus `docs/aufgaben/`:

1. `architekt` (opus): schlägt einen Plan vor; der Aufrufer speichert ihn unter `docs/plaene/<aufgabe>.md`. Ändert keine Dateien.
2. `tester` (sonnet): schreibt die Tests nach dem Plan, bevor es Code gibt, prüft, dass die neuen Tests rot sind, und meldet das (z. B. „5 neue Tests, alle rot, wie erwartet“). Ändert nichts unter `src/`.
3. `entwickler` (sonnet): schreibt Code, bis alle Tests grün sind und `ruff check` keinen Befund meldet. Meldet vermutlich falsche Tests, statt sie zu ändern. Ändert nichts unter `tests/`.
4. `reviewer` (opus): prüft die Änderungen und stuft Befunde als `kritisch` / `sollte` / `Kleinigkeit` ein; bei mindestens einem `kritisch` folgt eine weitere Runde: Befunde in `tests/` behebt der `tester`, Befunde in `src/` der `entwickler`, danach prüft der `reviewer` erneut. Der Aufrufer speichert den Befund unter `docs/reviews/<aufgabe>.md`. Ändert keinen Code.
5. `doku-schreiber` (haiku): zieht `README.md` und `CHANGELOG.md` nach. Ändert weder Code noch Tests.

Der Skill `/feature <aufgabe>` führt diesen Ablauf **vollautomatisch bis zum offenen Pull Request** aus, ohne Rückfragen und ohne anzuhalten: Offene Fragen entscheidet der `architekt` nach seiner Empfehlung, danach folgen Commit, Push und PR. Jedes Problem bekommt höchstens eine Korrekturrunde (Review höchstens zwei Runden); was danach offen bleibt, steht im PR, der dann als Entwurf (Draft) geöffnet wird. `/feature-alle` arbeitet alle offenen Aufgaben in Nummernreihenfolge so ab. Den Merge macht immer der Nutzer.

Ruft man die Agenten einzeln auf, entscheidet der Nutzer nach jedem Schritt, ob es weitergeht.

## Arbeitsweise

- Vor jedem Abschluss bzw. Commit laufen alle Tests und müssen grün sein, und `ruff check` meldet keinen Befund.
- Einzige Ausnahme: Der automatische Ablauf (`/feature`, `/feature-alle`) darf einen Stand mit roten Tests oder offenen `kritisch`-Befunden committen, aber nur in einen Entwurfs-PR, der die Probleme nennt. Ein Entwurfs-PR wird erst gemergt, wenn er nachgearbeitet ist und die Regel oben erfüllt.

## Branches und Merge

- Ein Branch pro Aufgabe, benannt nach der Aufgabe: `feat/<nr>-<kurzname>`, z. B. `feat/02-jahresbericht`. Er geht von `main` aus, oder vom Branch der vorherigen Aufgabe, solange deren PR noch nicht gemergt ist (gestapelte PRs). Gestapelte PRs werden in Nummernreihenfolge gemergt.
- Änderungen an Werkzeugen (Agenten, Skills, Einstellungen, Regeln) in einem eigenen kleinen Branch `chore/<thema>`, zeitnah gemergt, damit folgende Aufgaben sie nutzen.
- Gemergt wird, wenn der Ablauf des Agententeams durch ist: Review ohne `kritisch`, alle Tests grün, `ruff check` ohne Befund, README und CHANGELOG nachgezogen.
- Nach `main` nur über einen Pull Request, nie direkt pushen.
- Nach dem Merge wird der Branch lokal und auf GitHub gelöscht, nur wenn er vollständig in `main` enthalten ist (`git branch -d`, nie `-D`). Danach auf `main` wechseln und den neuen Stand holen.

