# Aufgabe 03: Sicheres Speichern

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich**, dass meine Buchungsdatei unversehrt bleibt, auch wenn das Programm beim Speichern abbricht (Absturz, Strg+C, volle Platte),
**damit** ich nie alle Buchungen auf einmal verliere.

## Beispiel

`book.json` enthält zwei Buchungen. Während `new` die Datei schreibt, bricht der Vorgang ab, z. B. weil die Platte voll ist.

- **Heute:** `JsonStorage` überschreibt `book.json` direkt. Bei einem Abbruch bleibt eine halb geschriebene Datei mit kaputtem JSON zurück, und alle Buchungen sind verloren.
- **Nach dieser Aufgabe:** `book.json` enthält weiterhin genau die zwei alten Buchungen, nur die neue fehlt. Im Verzeichnis bleibt keine temporäre Datei (`.book.json.*.tmp`) zurück.

Bei Erfolg ändert sich auf der Kommandozeile nichts:

```
$ haushaltsbuch new -12.50 groceries --description "shopping"
Transaction saved.
```

## Akzeptanzkriterien

### Atomares Schreiben

1. `JsonStorage` schreibt den neuen Inhalt zuerst vollständig in eine temporäre Datei **im selben Verzeichnis** wie die Zieldatei, also auf demselben Dateisystem. Danach ersetzt `os.replace` die Zieldatei in einem einzigen Schritt („atomar“: Die Zieldatei ist danach entweder ganz alt oder ganz neu, nie halb geschrieben).
2. Vor `os.replace` wird der Inhalt der temporären Datei mit `flush` und `os.fsync` auf den Datenträger geschrieben.
3. Inhalt und Format der JSON-Datei bleiben unverändert: UTF-8, `ensure_ascii=False`, `indent=2`, Beträge als String.
4. Jeder Speichervorgang ruft `os.replace` genau einmal auf. Kriterium 10 aus Aufgabe 02 („ein einziger Schreibvorgang“) gilt weiter.
5. Die temporäre Datei bekommt einen eindeutigen Namen, der mit `.` und dem Namen der Zieldatei beginnt und auf `.tmp` endet (z. B. `.book.json.k3j9x.tmp`), erzeugt mit `tempfile`. Zwei Speichervorgänge kommen sich dabei nicht in die Quere.
6. Das atomare Schreiben steht in genau einer Hilfsfunktion in `storage.py` (z. B. `write_text_atomically(path, text)`), die spätere Aufgaben wiederverwenden können (Export in Aufgabe 09).

### Randfälle

7. **Fehler beim Schreiben der temporären Datei** (z. B. `OSError` bei voller Platte): Die Zieldatei bleibt byte-gleich, die temporäre Datei wird gelöscht und die Exception wird unverändert weitergeworfen.
8. **Fehler bei `os.replace`:** wie Kriterium 7.
9. **Abbruch mit Strg+C** (`KeyboardInterrupt`) während des Schreibens: wie Kriterium 7, auch hier wird aufgeräumt und weitergeworfen.
10. **Zieldatei existiert noch nicht:** Sie wird neu angelegt. Ein fehlendes Verzeichnis wird nicht angelegt; das Schreiben schlägt fehl wie bisher.
11. Nach erfolgreichem Speichern liegt keine temporäre Datei mehr im Verzeichnis.
12. `add_all([])` schreibt weiterhin nichts und legt keine Datei an.

### Kommandozeile

13. Keine sichtbare Änderung: Befehle, Ausgaben und Exit-Codes bleiben gleich. Alle bestehenden Tests in `tests/test_cli.py` bleiben unverändert grün.

### Architektur

14. Geändert wird nur `storage.py`. Zur Laufzeit nur die Standardbibliothek (`os`, `tempfile`).
15. `storage.py` räumt auf, verschluckt aber keinen Fehler. `cli.py` fängt Fehler beim Speichern weiterhin nicht ab: Laut `docs/architektur.md` brechen unerwartete Fehler mit Traceback ab.
16. Source Code, Docstrings und Testnamen sind englisch.

### Tests (TDD)

17. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
18. `tests/test_storage.py` prüft mit Dateien in `tmp_path` und `monkeypatch`:
    - Nach dem Speichern ist der Inhalt korrekt und es gibt keine temporäre Datei.
    - Die temporäre Datei liegt im Verzeichnis der Zieldatei (z. B. Quellpfad von `os.replace` aufzeichnen).
    - Ein Fehler beim Schreiben bzw. bei `os.fsync` lässt die alte Datei byte-gleich, hinterlässt keine temporäre Datei und gibt den `OSError` weiter.
    - Ein Fehler bei `os.replace`: gleiche Prüfungen.
    - `KeyboardInterrupt` während des Schreibens: gleiche Prüfungen.
    - Eine neue Datei wird angelegt.
19. Der bestehende Test `test_add_all_writes_file_once` (`tests/test_storage.py:168`) zählt Aufrufe von `Path.write_text` und hängt damit an der alten Umsetzung. Er wird so angepasst, dass er die Aufrufe von `os.replace` zählt (genau einer). Die Aussage des Tests bleibt dieselbe.
20. Alle Tests sind grün, `ruff check` meldet keinen Befund.

## Nicht im Umfang

- Sperren gegen gleichzeitiges Schreiben mehrerer Prozesse (File-Locking)
- Sicherungskopien oder Versionen der Datei
- `fsync` des Verzeichnisses nach `os.replace`
- Reparieren einer schon kaputten JSON-Datei
- Änderungen an der Kommandozeile

## Offene Fragen

1. **Dateirechte:** `tempfile` legt Dateien mit den Rechten `0600` an (nur der Besitzer darf lesen und schreiben). Nach `os.replace` hat `book.json` deshalb diese Rechte, auch wenn sie vorher z. B. `0644` waren. Empfehlung: so lassen, weil `0600` für private Finanzdaten passt, und im README erwähnen. Die Alternative wäre, die Rechte einer bestehenden Zieldatei zu übernehmen (`shutil.copymode`).
