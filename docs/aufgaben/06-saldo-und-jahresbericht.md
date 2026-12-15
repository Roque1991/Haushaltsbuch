# Aufgabe 06: Saldo und Jahresbericht

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** im Monatsbericht auch meine Einnahmen und den Saldo sehen, und für ein ganzes Jahr Einnahmen, Ausgaben und Saldo je Monat,
**damit** ich erkenne, ob ich mehr ausgebe, als ich einnehme.

Der Saldo ist Einnahmen minus Ausgaben, also das, was am Ende übrig bleibt (oder fehlt).

## Beispiel

Buchungen: Januar 2026 `salary 2500.00`, `rent -900.00`; März 2026 wie in Aufgabe 01 (`rent -900.00`, `groceries -200.00`, `groceries -100.00`, `transport -50.00`, `salary 2500.00`).

```
$ haushaltsbuch report 2026-03
Report 2026-03
rent         -900,00 €   72,0 %
groceries    -300,00 €   24,0 %
transport     -50,00 €    4,0 %
Total      -1.250,00 €  100,0 %

Income      2.500,00 €
Expenses   -1.250,00 €
Balance     1.250,00 €
```

```
$ haushaltsbuch report 2026
Report 2026
Month             Income      Expenses       Balance
2026-01       2.500,00 €     -900,00 €    1.600,00 €
2026-02           0,00 €        0,00 €        0,00 €
2026-03       2.500,00 €   -1.250,00 €    1.250,00 €
2026-04           0,00 €        0,00 €        0,00 €
2026-05           0,00 €        0,00 €        0,00 €
2026-06           0,00 €        0,00 €        0,00 €
2026-07           0,00 €        0,00 €        0,00 €
2026-08           0,00 €        0,00 €        0,00 €
2026-09           0,00 €        0,00 €        0,00 €
2026-10           0,00 €        0,00 €        0,00 €
2026-11           0,00 €        0,00 €        0,00 €
2026-12           0,00 €        0,00 €        0,00 €
Total         5.000,00 €   -2.150,00 €    2.850,00 €
```

## Akzeptanzkriterien

### Monatsbericht

1. Der Ausgabenteil von `report <YYYY-MM>` bleibt Zeichen für Zeichen erhalten: Zeilen je Kategorie und `Total` mit `100,0 %`. Die Kriterien 1–9 aus Aufgabe 01 gelten weiter.
2. Danach folgen eine Leerzeile und die drei Zeilen `Income`, `Expenses` und `Balance`: Bezeichnung linksbündig mit Breite 10, Betrag über `format_amount` rechtsbündig mit Breite 12, also bündig mit der Zeile `Total`.
3. `Income` ist die Summe der positiven Beträge des Monats, `Expenses` die Summe der negativen (mit Minus). `Balance` ist `Income + Expenses`.
4. Ein Betrag von null erscheint als `0,00 €`, nie als `-0,00 €`.
5. **Monat nur mit Einnahmen:** Statt der Kategoriezeilen und `Total` erscheint `No expenses.` Danach folgen die Leerzeile und die drei Zeilen, mit `Expenses` = `0,00 €`.
6. **Monat ohne Buchungen** (oder keine Datei): `No transactions in 2026-03.`, Exit-Code `0`.
7. **Ausdrückliche Änderungen am bisherigen Format aus Aufgabe 01:**
   - Auf den Bericht folgen eine Leerzeile und drei weitere Zeilen (Kriterium 2).
   - Ein Monat ohne Ausgaben, aber mit Einnahmen zeigt nicht mehr `No expenses in 2026-03.`, sondern Kriterium 5.
   - Ein Monat ganz ohne Buchungen zeigt nicht mehr `No expenses in 2026-03.`, sondern `No transactions in 2026-03.`

### Jahresbericht

8. `haushaltsbuch report <YYYY>` (genau vier Ziffern) zeigt den Jahresbericht: Kopfzeile `Report 2026`, Spaltenüberschrift, je eine Zeile für alle zwölf Monate `2026-01` bis `2026-12` (auch Monate ohne Buchungen, mit `0,00 €`), am Ende die Zeile `Total`.
9. Je Monat werden `Income`, `Expenses` und `Balance` wie in Kriterium 3 berechnet. `Total` ist die Summe über das Jahr.
10. Spalten: Monat bzw. Bezeichnung linksbündig mit Breite 10, danach drei Beträge rechtsbündig mit Breite 14 je Spalte. Bis `-999.999,99 €` steht alles bündig.
11. **Jahr ohne Buchungen** (oder keine Datei): `No transactions in 2026.`, Exit-Code `0`.
12. **Ungültiges Jahr:** Vier Ziffern, die kein gültiges Jahr sind (z. B. `0000`), führen zu `Error: Invalid year '0000', expected YYYY` auf `stderr`, Exit-Code `1`.
13. Eine Eingabe, die weder `YYYY` noch ein gültiger Monat ist, ergibt wie bisher `Error: Invalid month '<eingabe>', expected YYYY-MM`, Exit-Code `1`. So bleiben die Tests aus Aufgabe 01 gültig.

### Architektur

14. `reports.py` bekommt zwei **reine Funktionen**:
    - `monthly_balance(transactions, year, month)`: gibt Einnahmen, Ausgaben und Saldo zurück (z. B. als `Balance`).
    - `yearly_report(transactions, year)`: gibt Jahr, zwölf Monatszeilen und die Summe zurück.

    Beide prüfen ihre Parameter selbst und werfen `ValueError` bei ungültigem Monat oder Jahr.
15. `monthly_expense_report` bleibt unverändert. Seine Tests in `tests/test_reports.py` bleiben grün.
16. `cli.py` liest das Jahr analog zu `_parse_month` und verteilt im Befehl `report` auf `_show_monthly_report` bzw. `_show_yearly_report`. Der Hilfetext lautet `YYYY-MM or YYYY`.
17. Alle Summen werden mit `Decimal` berechnet. `reports.py` gibt nichts aus und formatiert nichts. Zur Laufzeit nur die Standardbibliothek, Ausgaben englisch.

### Tests (TDD)

18. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
19. `tests/test_reports.py` prüft:
    - Einnahmen, Ausgaben und Saldo
    - Filter auf den Monat bzw. das Jahr
    - nur Einnahmen, nur Ausgaben, leere Liste
    - negativer Saldo
    - zwölf Monate auch ohne Buchungen
    - Jahressumme
    - andere Jahre gehen nicht ein
    - ungültige Parameter werfen `ValueError`
20. `tests/test_cli.py` prüft:
    - beide Beispiele mit exakter Ausgabe
    - Monat nur mit Einnahmen
    - Monat und Jahr ohne Buchungen
    - ungültiges Jahr
    - Bündigkeit großer Beträge im Jahresbericht
21. **Anzupassende bestehende Tests** wegen Kriterium 7:
    - `EXAMPLE_REPORT` (`tests/test_cli.py:37`)
    - `test_report_empty_month_prints_no_expenses`
    - `test_report_month_with_only_income_prints_no_expenses`
    - `test_report_missing_file_prints_no_expenses`
    - `test_report_large_amount_is_aligned`: Er prüft heute, dass alle Zeilen außer der ersten gleich lang sind. Wegen der Leerzeile darf er nur noch die Zeilen der Tabelle prüfen.
22. Alle Tests sind grün, `ruff check` meldet keinen Befund.

## Nicht im Umfang

- Kategorien im Jahresbericht
- Vergleich mit dem Vorjahr, Durchschnittswerte, Diagramme
- Beliebige Zeiträume
- Export des Berichts

## Offene Fragen

1. **Meldung bei falscher Eingabe:** Eine neue gemeinsame Meldung `Invalid period '<x>', expected YYYY-MM or YYYY` wäre klarer, bricht aber `test_report_invalid_month_returns_exit_code_1`. Empfehlung: die bisherige Monatsmeldung behalten (Kriterium 13) und nur für vierstellige Eingaben die Jahresmeldung ausgeben.
2. **Leerer Monat:** Statt wie bisher `No expenses in …` zeigt ein Monat ohne Buchungen `No transactions in …` (Kriterium 6). Empfehlung: ja, weil der Bericht jetzt auch Einnahmen umfasst. Die Alternative ist, die alte Meldung zu behalten; dann müssten drei Tests weniger angepasst werden.
3. **Alle zwölf Monate im Jahresbericht:** Die Alternative wäre, nur Monate mit Buchungen zu zeigen. Empfehlung: alle zwölf, das ist übersichtlicher und gleichförmig.
