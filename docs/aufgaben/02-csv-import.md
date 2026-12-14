# Aufgabe 02: CSV-Import

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** Buchungen aus einer CSV-Datei auf einmal einlesen,
**damit** ich sie nicht einzeln mit `new` eintippen muss, etwa nach einem Export aus der Banking-App.

## Beispiel

Datei `march.csv`:

```
date,amount,category,description
2026-03-01,-900.00,rent,March rent
2026-03-03,-45.90,groceries,"Market, weekly shopping"
2026-03-05,abc,groceries,Bakery
2026-03-07,-12.00,hobby,Cinema
2026-03-31,2500.00,salary,
```

```
$ haushaltsbuch import march.csv
Error: line 4: invalid amount 'abc'
Error: line 5: unknown category 'hobby'
Imported 3 transactions, skipped 2 lines.
```

Die Fehlerzeilen stehen auf `stderr`, die Zusammenfassung auf `stdout`. Der Exit-Code ist `1`, weil Zeilen übersprungen wurden; die drei gültigen Buchungen sind trotzdem gespeichert.

## Akzeptanzkriterien

### Dateiformat

1. Der Befehl `haushaltsbuch import <csv-datei>` liest eine CSV-Datei in UTF-8, getrennt durch Komma.
2. Die erste Zeile ist die Kopfzeile, genau `date,amount,category,description`. Felder in Anführungszeichen (z. B. eine Beschreibung mit Komma) werden korrekt gelesen; dafür wird das Modul `csv` der Standardbibliothek genutzt.
3. `date` steht im Format `YYYY-MM-DD`, `amount` mit Punkt als Dezimaltrennzeichen und ohne Tausendertrennzeichen (wie bei `new`, z. B. `-12.50`). `category` muss in `CATEGORIES` stehen. `description` darf leer sein.
4. Für Datum, Betrag und Kategorie gelten dieselben Regeln wie bei `new`: `Decimal` aus dem String, höchstens zwei Nachkommastellen, Betrag ungleich 0. Die Prüfung übernimmt `Transaction`, sie wird nicht doppelt geschrieben.
5. Leere Zeilen werden ohne Meldung übersprungen und nicht gezählt.

### Fehlerhafte Zeilen melden, nicht abbrechen

6. Eine Zeile ist fehlerhaft, wenn sie nicht genau vier Felder hat, das Datum ungültig ist, der Betrag keine Zahl ist oder `Transaction` sie ablehnt.
7. Für jede fehlerhafte Zeile erscheint auf `stderr` eine Meldung `Error: line <n>: <grund>`, ohne Traceback. `<n>` ist die Zeilennummer in der Datei, die Kopfzeile ist Zeile 1.
8. Eine fehlerhafte Zeile bricht den Import nicht ab. Alle gültigen Zeilen werden importiert, auch die nach einer fehlerhaften.
9. Zum Schluss erscheint auf `stdout` `Imported <n> transactions, skipped <m> lines.` (bei `n` bzw. `m` gleich 1 jeweils Singular: `transaction`, `line`).
10. Die gültigen Buchungen werden an die bestehenden in der JSON-Datei angehängt, in der Reihenfolge der CSV-Datei, mit einem einzigen Schreibvorgang.

### Exit-Codes und Fehler, die den ganzen Import betreffen

11. Sind alle Zeilen gültig, ist der Exit-Code `0`. Wurde mindestens eine Zeile übersprungen, ist er `1`.
12. **Datei fehlt** oder ist nicht lesbar: `Error: Cannot read file '<pfad>'` auf `stderr`, Exit-Code `1`, nichts wird importiert.
13. **Falsche oder fehlende Kopfzeile** (auch bei leerer Datei): `Error: Invalid header, expected date,amount,category,description` auf `stderr`, Exit-Code `1`, nichts wird importiert.
14. **Nur Kopfzeile:** `Imported 0 transactions, skipped 0 lines.`, Exit-Code `0`.
15. **Fehlendes Argument:** `argparse` meldet den Fehler mit Exit-Code `2`.

### Architektur

16. Das Einlesen und Prüfen der CSV-Zeilen ist ohne Dateisystem testbar: eine Funktion bekommt den Text bzw. die Zeilen und liefert die gültigen `Transaction`-Objekte und die Fehler je Zeile (Zeilennummer, Grund) zurück. Sie gibt nichts aus und wirft für fehlerhafte Zeilen keine Exception.
17. Die Funktion liegt in einer Schicht, die `docs/architektur.md` erlaubt (naheliegend `storage.py`, weil es um das Lesen von Buchungen geht). Ein neues Modul gibt es nur, wenn vorher `docs/architektur.md` angepasst und begründet wird.
18. `cli.py` liest die Datei, ruft die Funktion auf, speichert über `JsonStorage`, gibt Meldungen aus und setzt den Exit-Code. Der Unterbefehl bekommt eine eigene Funktion nach dem Muster `_<verb>_...(storage, args) -> int`.
19. Zur Laufzeit nur die Standardbibliothek. Befehl, Hilfetext, Ausgaben und Fehlermeldungen sind englisch.

### Tests (TDD)

20. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
21. Die Funktion aus Kriterium 16 wird ohne Dateisystem getestet: gültige Zeilen, Anführungszeichen mit Komma, leere Beschreibung, leere Zeilen, jede Fehlerart aus Kriterium 6 mit Zeilennummer, gültige Zeile nach einer fehlerhaften.
22. `tests/test_cli.py` testet den Befehl über `main([...])` mit `--file` und einer CSV-Datei in `tmp_path`: das Beispiel oben (Ausgabe, Exit-Code, gespeicherte Buchungen), alles gültig, Anhängen an vorhandene Buchungen, fehlende Datei, falsche Kopfzeile, nur Kopfzeile.
23. Alle Tests sind grün.

## Nicht im Umfang

- Andere Formate: Semikolon als Trenner, Komma als Dezimaltrennzeichen, Datum `TT.MM.JJJJ`, Excel-Dateien, Kodierungen außer UTF-8
- Spalten in anderer Reihenfolge oder zusätzliche Spalten
- Erkennen doppelter Buchungen
- Zuordnen unbekannter Kategorien (z. B. `hobby` → `leisure`)
- Probelauf ohne Speichern (`--dry-run`) und Export nach CSV
