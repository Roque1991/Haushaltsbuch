# Aufgabe 09: CSV-Export

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** meine Buchungen in eine CSV-Datei exportieren,
**damit** ich sie sichern, in einer Tabellenkalkulation auswerten oder in ein anderes Haushaltsbuch importieren kann.

## Beispiel

Gespeichert sind die Buchungen aus dem Beispiel von Aufgabe 05.

```
$ haushaltsbuch export march.csv --month 2026-03
Exported 3 transactions to 'march.csv'.
```

Inhalt von `march.csv`:

```
date,amount,category,description
2026-03-01,-900.00,rent,March rent
2026-03-03,-45.90,groceries,"Market, weekly shopping"
2026-03-31,2500.00,salary,
```

```
$ haushaltsbuch export march.csv
Error: File 'march.csv' already exists, use --force to overwrite
```

## Akzeptanzkriterien

### Dateiformat

1. `haushaltsbuch export <csv-datei>` schreibt alle Buchungen. Mit `--month YYYY-MM` werden nur die Buchungen dieses Monats geschrieben. Für den Monat gelten dieselbe Prüfung und dieselbe Fehlermeldung wie bei `list` und `report`.
2. Das Format ist genau das, das `import` liest:
   - Kopfzeile `date,amount,category,description`
   - Komma als Trenner, UTF-8 ohne BOM, Zeilenende `\n`
   - geschrieben mit dem Modul `csv`; Anführungszeichen nur, wo nötig
3. `date` steht als `YYYY-MM-DD`, `amount` mit genau zwei Nachkommastellen, Punkt als Dezimaltrennzeichen und ohne Tausendertrennzeichen (z. B. `-12.50`, `2500.00`), ohne Umweg über `float`. `description` darf leer sein.
4. Die ID wird nicht exportiert, weil `import` keine ID-Spalte kennt. Beim erneuten Import entstehen neue IDs.
5. Die Reihenfolge ist dieselbe wie bei `list`: nach Datum, bei gleichem Datum nach ID.
6. **Roundtrip:** Exportiert man Buchungen und importiert die Datei in ein leeres Haushaltsbuch, entstehen dieselben Buchungen (Datum, Betrag, Kategorie, Beschreibung) in derselben Reihenfolge. Das gilt auch für Beschreibungen mit Komma, Anführungszeichen, Zeilenumbruch und Umlauten.

### Ausgabe und Randfälle

7. Bei Erfolg erscheint `Exported <n> transactions to '<pfad>'.` (bei 1 im Singular `transaction`), Exit-Code `0`.
8. **Keine Buchungen** (auch keine JSON-Datei oder kein Treffer für `--month`): Die Datei enthält nur die Kopfzeile. Die Ausgabe ist `Exported 0 transactions to '<pfad>'.`, Exit-Code `0`.
9. **Zieldatei existiert:** `Error: File '<pfad>' already exists, use --force to overwrite` auf `stderr`, Exit-Code `1`, die Datei bleibt unverändert. Mit `--force` wird sie überschrieben.
10. **Zieldatei nicht schreibbar** (Verzeichnis fehlt, Pfad ist ein Verzeichnis, keine Rechte): `Error: Cannot write file '<pfad>'` auf `stderr`, Exit-Code `1`. Es bleibt keine halbe Datei zurück.
11. **Zieldatei ist die eigene JSON-Datei** (gleicher aufgelöster Pfad wie `--file`): `Error: Cannot export to the transaction file itself` auf `stderr`, Exit-Code `1`, auch mit `--force`.
12. Geschrieben wird atomar über die Hilfsfunktion aus Aufgabe 03.
13. Fehlt das Argument, meldet `argparse` den Fehler mit Exit-Code `2`.

### Architektur

14. Das Erzeugen des CSV-Texts übernimmt eine **reine Funktion** in `storage.py`, das Gegenstück zu `parse_csv_transactions`, z. B. `format_csv_transactions(transactions) -> str`. Sie nutzt die vorhandene Konstante `CSV_HEADER` und definiert die Kopfzeile nicht ein zweites Mal.
15. Filtern und Sortieren übernimmt `filter_transactions` aus Aufgabe 05, ohne zweite Umsetzung.
16. `cli.py` bekommt `_export_transactions(storage, args) -> int`. Die Funktion prüft Zieldatei und Monat, ruft Filter, Formatierung und atomares Schreiben auf, gibt Meldungen aus und setzt den Exit-Code.
17. Zur Laufzeit nur die Standardbibliothek. Befehl, Hilfetexte, Ausgaben und Fehlermeldungen sind englisch.

### Tests (TDD)

18. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
19. `tests/test_storage.py` testet die reine Funktion ohne Dateisystem:
    - Kopfzeile
    - Betrag mit zwei Nachkommastellen (`Decimal("12.5")` → `12.50`)
    - Anführungszeichen bei Komma, Anführungszeichen und Zeilenumbruch
    - leere Beschreibung
    - leere Liste ergibt nur die Kopfzeile
    - Roundtrip `parse_csv_transactions(format_csv_transactions(ts))` ergibt dieselben Buchungen ohne ID
20. `tests/test_cli.py` prüft mit Dateien in `tmp_path`:
    - das Beispiel (Ausgabe und Dateiinhalt)
    - `--month`
    - Singular
    - leeres Ergebnis
    - vorhandene Datei ohne und mit `--force`
    - fehlendes Verzeichnis
    - Ziel gleich der JSON-Datei
    - Roundtrip über `export` → `import` in eine neue JSON-Datei → gleiche Buchungen
21. Alle Tests sind grün, `ruff check` meldet keinen Befund.

## Nicht im Umfang

- Andere Formate: Semikolon, Komma als Dezimaltrennzeichen, Excel, andere Kodierungen
- Weitere Filter (z. B. `--category`, Zeiträume), Auswahl von Spalten, Export mit ID
- Export über die Web-Oberfläche (Download)
- Schutz vor Formeln in Tabellenkalkulationen (CSV-Injection)

## Offene Fragen

1. **Vorhandene Zieldatei:** Fehler und `--force` zum Überschreiben (Kriterium 9). Empfehlung: so, damit nichts versehentlich verloren geht. Die Alternative ohne `--force` wäre, immer abzubrechen.
2. **Zeilenende `\n` statt `\r\n`:** `\r\n` ist der Standard des Moduls `csv`. Empfehlung: `\n`, weil es plattformunabhängig lesbar ist; `import` liest beides.
3. **Betrag immer mit zwei Nachkommastellen** statt `str(Decimal)` (das aus `12.5` die Ausgabe `12.5` macht): Empfehlung: zwei Stellen, wie auf einem Kontoauszug. Der Roundtrip bleibt verlustfrei, weil `Decimal("12.5") == Decimal("12.50")`.
4. **Schutz vor Export in die eigene JSON-Datei** (Kriterium 11): Empfehlung: aufnehmen, weil `--force` sonst das Haushaltsbuch selbst überschreiben könnte.
