# Aufgabe 01: Monatsbericht

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** für einen Monat sehen, wie sich meine Ausgaben auf die Kategorien verteilen,
**damit** ich erkenne, wofür ich das meiste Geld ausgebe.

## Beispiel

Buchungen im März 2026: `rent -900.00`, `groceries -200.00`, `groceries -100.00`, `transport -50.00`, `salary 2500.00`.

```
$ haushaltsbuch report 2026-03
Report 2026-03
rent         -900,00 €   72,0 %
groceries    -300,00 €   24,0 %
transport     -50,00 €    4,0 %
Total      -1.250,00 €  100,0 %
```

## Akzeptanzkriterien

### Inhalt des Berichts

1. Der Befehl `haushaltsbuch report <YYYY-MM>` zeigt für den angegebenen Monat je Kategorie die Summe der Ausgaben und deren Prozentanteil an den gesamten Ausgaben des Monats.
2. Berücksichtigt werden nur Buchungen, deren Datum in diesem Monat liegt. Buchungen aus anderen Monaten oder Jahren gehen nicht ein.
3. Der Bericht umfasst nur Ausgaben (negative Beträge). Einnahmen (positive Beträge) gehen weder in die Summen noch in die Prozente ein.
4. Kategorien ohne Ausgaben im Monat erscheinen nicht.
5. Die Zeilen sind nach Betrag sortiert, die größte Ausgabe zuerst. Bei gleichem Betrag wird alphabetisch nach Kategorie sortiert.
6. Die letzte Zeile `Total` zeigt die Summe aller Ausgaben des Monats und `100,0 %`.

### Rechnen und Formatieren

7. Alle Summen und Prozente werden mit `Decimal` berechnet, nie mit `float`.
8. Prozente werden auf eine Nachkommastelle gerundet (kaufmännisch, `ROUND_HALF_UP`). Beispiel: drei Kategorien mit je `-10.00` ergeben je `33,3 %`. Die Zeile `Total` zeigt trotzdem `100,0 %`.
9. Beträge erscheinen im Format aus `.claude/rules/cli.md` über `format_amount` (z. B. `-1.250,00 €`). Prozente erscheinen mit Komma und Leerzeichen vor `%` (z. B. `72,0 %`).

### Randfälle

10. **Leerer Monat:** Gibt es im Monat keine Ausgaben, auch weil es nur Einnahmen oder gar keine Buchungen gibt, erscheint `No expenses in 2026-03.` auf `stdout`. Der Exit-Code ist `0`. Es gibt keine Division durch null.
11. **Keine Datei:** Existiert die JSON-Datei nicht, verhält sich der Befehl wie bei einem leeren Monat.
12. **Ungültiges Format:** Ist das Argument kein gültiger Monat im Format `YYYY-MM` (z. B. `2026-3`, `2026-13`, `03-2026`, `march`), erscheint eine Zeile `Error: Invalid month '<eingabe>', expected YYYY-MM` auf `stderr`, ohne Traceback. Der Exit-Code ist `1`.
13. **Fehlendes Argument:** Fehlt der Monat, meldet `argparse` den Fehler mit Exit-Code `2`.

### Architektur

14. Die Berechnung liegt in `src/haushaltsbuch/reports.py` als **reine Funktion**. Eine reine Funktion hat keine Seiteneffekte und liefert bei gleicher Eingabe immer dasselbe Ergebnis. Die Funktion bekommt eine Liste von `Transaction` sowie Jahr und Monat und gibt ein Ergebnisobjekt zurück: Zeilen mit Kategorie, Summe und Prozent sowie die Gesamtsumme.
15. `reports.py` importiert nur `models` und die Standardbibliothek. Es liest keine Datei, gibt nichts aus und formatiert keine Beträge.
16. `cli.py` liest die Buchungen über `JsonStorage`, prüft das Monatsformat, ruft die Funktion aus `reports.py` auf und formatiert die Ausgabe. Der Unterbefehl bekommt eine eigene Funktion nach dem Muster `_<verb>_...(storage, args) -> int`.
17. Befehl, Hilfetext, Ausgaben und Fehlermeldungen sind englisch.

### Tests (TDD)

18. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
19. `tests/test_reports.py` testet die reine Funktion ohne Dateisystem, mit `Transaction`-Objekten im Speicher. Zu testen sind: Summen je Kategorie, Prozente samt Rundung, Sortierung, Filter auf den Monat, ausschließlich Einnahmen und leere Liste.
20. `tests/test_cli.py` testet den Befehl über `main([...])` mit `--file` in `tmp_path` und prüft `stdout`/`stderr` mit `capsys`. Zu testen sind: das Beispiel oben, leerer Monat, ungültiges Format.
21. Alle Tests sind grün.

## Nicht im Umfang

- Einnahmen im Bericht und ein Saldo (Einnahmen minus Ausgaben)
- Berichte über mehrere Monate oder ein ganzes Jahr
- Export (CSV, PDF)
