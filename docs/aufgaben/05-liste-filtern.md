# Aufgabe 05: Liste filtern

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** die Buchungsliste nach Monat und Kategorie filtern und übersichtlich formatiert sehen,
**damit** ich einzelne Buchungen samt ID schnell finde, etwa um sie zu korrigieren.

## Beispiel

Gespeichert sind (ID, Datum, Betrag, Kategorie, Beschreibung): `1 2026-03-01 -900.00 rent "March rent"`, `2 2026-03-03 -45.90 groceries "Market, weekly shopping"`, `3 2026-03-31 2500.00 salary ""`, `4 2026-04-01 -900.00 rent "April rent"`, `5 2026-02-28 -12.50 groceries "Bakery"`.

```
$ haushaltsbuch list
  ID  Date        Category        Amount  Description
   5  2026-02-28  groceries     -12,50 €  Bakery
   1  2026-03-01  rent         -900,00 €  March rent
   2  2026-03-03  groceries     -45,90 €  Market, weekly shopping
   3  2026-03-31  salary      2.500,00 €
   4  2026-04-01  rent         -900,00 €  April rent
```

```
$ haushaltsbuch list --month 2026-03 --category groceries
  ID  Date        Category        Amount  Description
   2  2026-03-03  groceries     -45,90 €  Market, weekly shopping
```

```
$ haushaltsbuch list --category leisure
No transactions found.
```

## Akzeptanzkriterien

### Filter

1. `list` ohne Optionen zeigt alle Buchungen.
2. `--month YYYY-MM` zeigt nur Buchungen dieses Monats. Monate anderer Jahre gehen nicht ein. Ein ungültiger Monat führt zu derselben Meldung wie bei `report`: `Error: Invalid month '<eingabe>', expected YYYY-MM` auf `stderr`, Exit-Code `1`. Das gilt auch für Werte, die das Muster erfüllen, aber kein gültiges Datum sind (z. B. `0000-01`).
3. `--category <name>` zeigt nur Buchungen dieser Kategorie. Eine Kategorie, die nicht in `CATEGORIES` steht, führt zu `Error: unknown category '<name>'` auf `stderr`, Exit-Code `1`. Der Wortlaut ist derselbe wie bei `new`.
4. Beide Filter zusammen gelten gemeinsam (UND).

### Darstellung

5. Zuerst kommt eine Kopfzeile, dann eine Zeile je Buchung, mit festen Spalten wie im Beispiel: ID (rechtsbündig, Breite 4), zwei Leerzeichen, Datum `YYYY-MM-DD`, zwei Leerzeichen, Kategorie (linksbündig, Breite 10), Betrag (rechtsbündig, Breite 12), zwei Leerzeichen, Beschreibung.
6. Beträge erscheinen über `format_amount` (z. B. `-1.250,00 €`). Bis `-10.000,00 €` stehen alle Zeilen bis zum Beginn der Beschreibung bündig.
7. Leerzeichen am Zeilenende entfallen (z. B. bei leerer Beschreibung).
8. Sortiert wird nach Datum aufsteigend, bei gleichem Datum nach ID aufsteigend.
9. Die Beschreibung erscheint vollständig, ohne Kürzung.

### Randfälle

10. **Leeres Ergebnis** (keine Datei, keine Buchungen oder kein Treffer für den Filter): `No transactions found.` auf `stdout`, ohne Kopfzeile, Exit-Code `0`.
11. Fehlt der Wert zu `--month` oder `--category`, meldet `argparse` den Fehler mit Exit-Code `2`.

### Architektur

12. Filtern und Sortieren übernimmt eine **reine Funktion** in `reports.py` (keine Seiteneffekte, gleiche Eingabe gibt immer dasselbe Ergebnis), z. B. `filter_transactions(transactions, year=None, month=None, category=None) -> list[Transaction]`. Sie prüft ihre Parameter selbst und wirft `ValueError` bei:
    - ungültigem Monat (außerhalb 1–12) oder Jahr
    - Jahr ohne Monat oder Monat ohne Jahr
    - unbekannter Kategorie
13. `cli.py` liest den Monat mit dem vorhandenen `_parse_month`, ohne zweite Umsetzung, ruft die Funktion auf und formatiert die Ausgabe. Der Unterbefehl heißt `_list_transactions(storage, args) -> int`.
14. Die Spaltenbreiten stehen als Konstanten in `cli.py`, wie `CATEGORY_COLUMN_WIDTH`.
15. `reports.py` importiert weiterhin nur `models` und die Standardbibliothek. Befehle, Optionen, Hilfetexte und Meldungen sind englisch.

### Tests (TDD)

16. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
17. `tests/test_reports.py` testet die Funktion ohne Dateisystem:
    - Filter auf den Monat, ohne denselben Monat eines anderen Jahres
    - Filter auf die Kategorie
    - beide Filter zusammen
    - Sortierung nach Datum, bei gleichem Datum nach ID
    - leere Liste
    - jeder ungültige Parameter aus Kriterium 12 wirft `ValueError`
18. `tests/test_cli.py` prüft:
    - die drei Beispiele oben mit exakter Ausgabe
    - Bündigkeit bei `-10.000,00 €`
    - kein Leerzeichen am Zeilenende
    - fehlende Datei
    - ungültiger Monat
    - unbekannte Kategorie
19. Der bestehende Test `test_new_transaction_appears_in_list` (`tests/test_cli.py:13`) erwartet `-12.50` und wird auf `-12,50 €` angepasst. Ebenso wird der `list`-Test aus Aufgabe 04 an das neue Format angepasst.
20. Alle Tests sind grün, `ruff check` meldet keinen Befund.

## Nicht im Umfang

- Zeiträume von–bis, Filter auf ein ganzes Jahr
- Textsuche in der Beschreibung, mehrere Kategorien auf einmal
- Summenzeile unter der Liste
- Andere Sortierungen, Kürzen langer Beschreibungen, Seitenweise Ausgabe

## Offene Fragen

1. **Unbekannte Kategorie im Filter:** Exit-Code `1` mit `Error: unknown category …` (wie bei `new`) oder `argparse` mit `choices` und Exit-Code `2`? Empfehlung: Exit-Code `1`, gleich wie bei `new`, und `CATEGORIES` wird nur in `reports` geprüft.
2. **Kopfzeile:** Empfehlung: ja, weil die ID-Spalte ohne Überschrift unverständlich ist.
