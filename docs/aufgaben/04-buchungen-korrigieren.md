# Aufgabe 04: Buchungen korrigieren

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** eine falsch erfasste Buchung ändern oder löschen,
**damit** meine Berichte stimmen, ohne dass ich die JSON-Datei von Hand bearbeiten muss.

## Beispiel

```
$ haushaltsbuch new -12.50 groceries --description "shopping" --date 2026-03-05
Transaction 6 saved.
$ haushaltsbuch edit 6 --amount -14.20 --description "weekly shopping"
Transaction 6 updated.
$ haushaltsbuch delete 6
Transaction 6 deleted.
$ haushaltsbuch delete 6
Error: Unknown transaction id 6
```

Der letzte Befehl endet mit Exit-Code `1`. Vor dem Löschen stand die Buchung so in der JSON-Datei:

```json
{
  "id": 6,
  "date": "2026-03-05",
  "amount": "-14.20",
  "category": "groceries",
  "description": "weekly shopping"
}
```

## Akzeptanzkriterien

### ID

1. `Transaction` bekommt als letztes Feld `id: int | None` mit dem Standardwert `None`. `None` heißt: noch nicht gespeichert. Jede Buchung, die aus `JsonStorage` kommt, hat eine ID.
2. `Transaction` prüft die ID: erlaubt sind `None` oder eine Ganzzahl ≥ 1 (kein `bool`, kein String). Sonst wirft sie `InvalidTransaction`.
3. Die ID ist eine fortlaufende positive Ganzzahl. `JsonStorage` vergibt sie beim Speichern: höchste vorhandene ID + 1, in einer leeren Datei `1`. Bei `add_all` gehen die IDs in der Reihenfolge der Liste weiter.
4. Eine ID ändert sich nie. Beim Bearbeiten bleibt sie gleich; nach dem Löschen wird nicht neu nummeriert, es bleiben Lücken.
5. In der JSON-Datei steht die ID als Zahl und als erster Schlüssel (`"id": 6`).

### Bestehende Dateien ohne ID (Migration)

6. Einträge ohne `"id"` werden weiter gelesen. Beim Lesen vergibt `JsonStorage` ihnen IDs, in der Reihenfolge der Datei, ab der höchsten schon vorhandenen ID + 1. Eine Datei ganz ohne IDs bekommt also `1..n`.
7. Lesen schreibt die Datei nicht. Die IDs werden erst beim nächsten Speichern dauerhaft festgehalten. Bis dahin sind sie stabil, weil sie sich eindeutig aus der Reihenfolge in der Datei ergeben.
8. Doppelte IDs oder ungültige ID-Werte in der Datei (z. B. `"abc"`, `0`) gelten als kaputte Datei. Sie werfen eine Exception, die `cli.py` nicht abfängt (Traceback, siehe `docs/architektur.md`).

### `new` und `import`

9. `new` speichert mit neuer ID und gibt `Transaction <id> saved.` aus. **Änderung:** Bisher lautete die Ausgabe `Transaction saved.`
10. `import` vergibt fortlaufende IDs in der Reihenfolge der CSV-Datei. Die Ausgabe bleibt unverändert.
11. `add` und `add_all` nehmen nur Buchungen ohne ID an. Eine Buchung mit gesetzter ID führt zu einem `ValueError` (Programmfehler, nichts wird still überschrieben). Beide geben die gespeicherten Buchungen mit ihren IDs zurück.

### `delete`

12. `haushaltsbuch delete <id>` löscht die Buchung, gibt `Transaction <id> deleted.` aus und endet mit Exit-Code `0`.
13. **Unbekannte ID** (auch `0`, negative Zahlen oder eine fehlende JSON-Datei): `Error: Unknown transaction id <id>` auf `stderr`, Exit-Code `1`, die Datei bleibt unverändert.
14. Ist die ID keine Ganzzahl (z. B. `abc`) oder fehlt sie, meldet `argparse` den Fehler mit Exit-Code `2`.

### `edit`

15. `haushaltsbuch edit <id>` nimmt die Optionen `--amount`, `--category`, `--description` und `--date`, mit denselben Formaten wie bei `new`. Nur die angegebenen Felder ändern sich, alle anderen bleiben.
16. Die geänderte Buchung entsteht über `dataclasses.replace` und wird dabei von `Transaction` geprüft. Ungültige Werte führen zu denselben Fehlermeldungen wie bei `new` (`Error: …` auf `stderr`), Exit-Code `1`, die Datei bleibt unverändert.
17. `--description ""` setzt eine leere Beschreibung. Eine nicht angegebene Option ändert nichts.
18. **Keine Option angegeben:** `Error: Nothing to change, use --amount, --category, --description or --date` auf `stderr`, Exit-Code `1`.
19. **Unbekannte ID:** wie Kriterium 13.
20. Die Buchung behält ihre Position in der Datei und ihre ID. Die Ausgabe ist `Transaction <id> updated.`

### `list`

21. `list` zeigt die ID als erste Spalte (rechtsbündig, Breite 4, dann zwei Leerzeichen) vor der bisherigen Zeile. Sonst bleibt `list` unverändert; die neue Formatierung folgt in Aufgabe 05.

### Architektur

22. `Transaction` bleibt unveränderlich (`frozen=True`). Auch das Vergeben einer ID in `storage.py` geschieht über `dataclasses.replace`.
23. `storage.py` bekommt die Methoden `update(transaction)` (ersetzt die Buchung mit derselben ID an ihrer Stelle) und `delete(transaction_id)` (gibt die gelöschte Buchung zurück). Bei einer unbekannten ID werfen beide `UnknownTransactionId` (in `storage.py`, abgeleitet von `LookupError`).
24. Jeder Speichervorgang läuft über das atomare Schreiben aus Aufgabe 03, mit genau einem Schreibvorgang je Befehl.
25. `cli.py` bekommt `_delete_transaction(storage, args) -> int` und `_edit_transaction(storage, args) -> int`. Betrag und Datum werden mit derselben Logik gelesen wie bei `new`, ohne zweite Umsetzung. `cli.py` fängt `UnknownTransactionId`, `ValueError` und `InvalidOperation` ab.
26. Zur Laufzeit nur die Standardbibliothek. Befehle, Hilfetexte, Ausgaben und Fehlermeldungen sind englisch.

### Tests (TDD)

27. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
28. `tests/test_models.py` prüft:
    - Die ID ist standardmäßig `None`.
    - Eine gültige ID wird angenommen.
    - `0`, `-1`, `"1"` und `True` werfen `InvalidTransaction`.
    - `dataclasses.replace` behält die ID.
29. `tests/test_storage.py` prüft:
    - IDs `1..n` beim Hinzufügen.
    - Fortsetzung nach der höchsten ID.
    - Fortlaufende IDs bei `add_all`.
    - Lücke nach dem Löschen, keine Neunummerierung.
    - Migration einer Datei ohne IDs (JSON von Hand in `tmp_path` geschrieben).
    - Gemischte Datei mit und ohne IDs.
    - Lesen verändert die Datei nicht.
    - Doppelte IDs werfen einen Fehler.
    - `update` ersetzt an derselben Stelle.
    - `delete` entfernt die Buchung.
    - Eine unbekannte ID wirft `UnknownTransactionId`.
    - Eine Buchung mit ID bei `add` wirft `ValueError`.
30. `tests/test_cli.py` prüft:
    - das Beispiel oben
    - `edit` je Feld
    - `edit` mit ungültigem Betrag, Datum und ungültiger Kategorie
    - `edit` ohne Option
    - `edit` und `delete` mit unbekannter ID
    - `delete` mit nicht numerischer ID (Exit-Code `2`)
    - `list` zeigt die ID
    - `new` gibt die ID aus
31. Bestehende Tests, die geladene Buchungen mit Buchungen ohne ID vergleichen, werden angepasst und erwarten die IDs: `tests/test_storage.py:26`, `tests/test_storage.py:165`, `tests/test_cli.py:186`, `tests/test_cli.py:203`.
32. Alle Tests sind grün, `ruff check` meldet keinen Befund.

## Nicht im Umfang

- Rückgängig machen, Papierkorb, Änderungshistorie
- Rückfrage vor dem Löschen (`--yes`)
- Mehrere IDs auf einmal, Löschen nach Filter
- Andere ID-Formate (z. B. UUID)
- Neue Formatierung von `list` (Aufgabe 05)

## Offene Fragen

1. **Wiederverwendung von IDs:** Mit „höchste ID + 1“ bekommt die nächste neue Buchung dieselbe ID, wenn zuvor die Buchung mit der höchsten ID gelöscht wurde. Empfehlung: so lassen, denn es ist einfach und die Datei bleibt eine Liste. Die Alternative wäre ein Zähler `next_id` in der Datei, was deren Format ändert (Liste → Objekt).
2. **ID beim Vergleich:** Die ID gehört zum Vergleich mit `==`, deshalb müssen vier bestehende Tests angepasst werden (Kriterium 31). Empfehlung: so lassen, weil zwei Buchungen mit verschiedener ID verschiedene Buchungen sind. Die Alternative `field(compare=False)` vermeidet die Anpassungen, ist aber überraschend.
3. **Eigener Fehlertyp `UnknownTransactionId`:** Er weicht vom Grundsatz „ValueError reicht“ ab. Empfehlung: eigener Typ, weil die Web-Oberfläche in Aufgabe 08 „nicht gefunden“ (404) von „ungültige Eingabe“ (400) unterscheiden muss.
4. **ID in `list` schon in dieser Aufgabe:** Ohne sie fände der Nutzer die ID für `edit` und `delete` nicht. Empfehlung: ja, als minimale Ergänzung (Kriterium 21).
5. **Neue Ausgabe bei `new`** (`Transaction 6 saved.`): Empfehlung: ja, damit die ID gleich sichtbar ist.
