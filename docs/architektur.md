# Architektur

Dieses Dokument legt die Regeln fest, an die sich jede Änderung am Haushaltsbuch hält. Weicht eine Änderung davon ab, wird zuerst dieses Dokument angepasst und begründet.

## Schichten und Importrichtung

Der Code liegt im Paket `src/haushaltsbuch/` und ist in vier Schichten geteilt:

```
models  →  storage  →  reports  →  cli
```

| Modul         | Aufgabe                                                                 | darf importieren                 |
|---------------|-------------------------------------------------------------------------|----------------------------------|
| `models.py`   | Fachliche Datentypen (`Transaction`), Validierung, `InvalidTransaction` | nur Standardbibliothek           |
| `storage.py`  | Buchungen lesen und atomar schreiben (`JsonStorage`, `write_text_atomically`), IDs vergeben, Buchungen ändern und löschen (`UnknownTransactionId`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) | `models`                         |
| `reports.py`  | Auswertungen über Buchungen, z. B. Summen je Kategorie oder Monat       | `models`, bei Bedarf `storage`   |
| `cli.py`      | Kommandozeile: Argumente parsen, Ausgabe formatieren, Exit-Code setzen  | alle Schichten                   |

Regeln:

- Imports zeigen nur nach links, also von einer höheren Schicht zu einer tieferen. `models` kennt keine andere Schicht, `cli` darf alle kennen.
- Keine Schicht importiert `cli`. Ein- und Ausgabe (`print`, `sys.exit`, `argparse`) gibt es nur in `cli.py`.
- `reports` rechnet nur. Am besten bekommt es eine Liste von `Transaction`-Objekten übergeben, statt selbst auf eine Datei zuzugreifen. So lässt es sich ohne Dateisystem testen.
- Zirkuläre Imports sind damit ausgeschlossen. Wer einen Import „nach rechts“ braucht, hat Code in der falschen Schicht.

## Geldbeträge: `Decimal`, nie `float`

Beträge sind immer `decimal.Decimal`, vom Modell über die Berechnung bis zur Datei.

- `float` ist binär und kann viele Dezimalbrüche nicht exakt darstellen: `0.1 + 0.2 == 0.30000000000000004`. In einem Haushaltsbuch summieren sich solche Fehler und Summen stimmen nicht mehr auf den Cent.
- `Decimal` rechnet im Dezimalsystem exakt, so wie man es auf einem Kontoauszug erwartet.
- `Transaction` lehnt Beträge ab, die kein `Decimal` sind, und solche mit mehr als zwei Nachkommastellen.
- Ein `Decimal` wird immer aus einem **String** erzeugt (`Decimal("12.50")`), nie aus einem `float` (`Decimal(12.5)` übernimmt dessen Ungenauigkeit).
- In der JSON-Datei steht der Betrag als String (`"amount": "-12.50"`), damit `json` ihn nicht als `float` liest.

Vorzeichen: Positive Beträge sind Einnahmen, negative Ausgaben. Ein Betrag von 0 ist ungültig.

## Fehlerbehandlung

- Ungültige fachliche Daten werfen `InvalidTransaction` (definiert in `models.py`, abgeleitet von `ValueError`). Die Prüfung steht in `Transaction.__post_init__`, sodass es keine ungültige `Transaction` geben kann.
- Tiefere Schichten fangen Fehler nicht ab und geben nichts aus. Sie werfen Exceptions und überlassen die Reaktion dem Aufrufer.
- Ausnahme Aufräumen: Eine tiefere Schicht darf eine Exception (auch `BaseException` wie `KeyboardInterrupt`) kurz abfangen, um eigene Zwischenstände zu beseitigen (z. B. eine temporäre Datei löschen), muss sie danach aber mit `raise` unverändert weiterwerfen.
- Nur `cli.py` fängt Fehler ab, die auf Benutzereingaben zurückgehen, also `InvalidTransaction`, ein ungültiges Datum, einen nicht lesbaren Betrag oder eine unbekannte Buchungs-ID (`UnknownTransactionId`). Es schreibt eine kurze Meldung `Error: …` nach `stderr` und gibt **Exit-Code 1** zurück.
- Für die meisten ungültigen Eingaben ohne Bezug zu einer Buchung reicht `ValueError`. Ausnahme ist `UnknownTransactionId` (in `storage.py`, abgeleitet von `LookupError`): „nicht gefunden“ muss sich von „ungültige Eingabe“ unterscheiden lassen, z. B. für 404 vs. 400 in einer späteren Web-Oberfläche.
- Aufrufe von `storage` stehen in `cli.py` nie in einem `try`-Block, der `ValueError` abfängt, damit eine kaputte Datei nicht als Benutzerfehler gemeldet wird.
- Bei Erfolg gibt `main()` **0** zurück. Fehler in der Benutzung der Kommandozeile selbst (unbekannter Befehl, fehlendes Argument) meldet `argparse` mit Exit-Code 2.
- Unerwartete Fehler (Programmfehler, kaputte Datei) werden nicht verschluckt, sondern brechen mit Traceback ab. So fallen sie auf, statt falsche Daten zu erzeugen.

## Dateien schreiben

- Dateien mit Nutzerdaten werden nur über `write_text_atomically` in `storage.py` geschrieben: erst vollständig in eine temporäre Datei `.<name>.*.tmp` im selben Verzeichnis, dann `flush` und `os.fsync`, dann ein einziges `os.replace`.
- So ist die Zieldatei nach einem Abbruch (Absturz, Strg+C, volle Platte) entweder ganz alt oder ganz neu, nie halb geschrieben.
- Neu geschriebene Dateien haben die Rechte `0600` (nur der Besitzer darf lesen und schreiben), weil `tempfile` sie so anlegt; für private Finanzdaten ist das gewollt.

## Buchungs-IDs

- Jede gespeicherte Buchung hat eine ID: eine positive Ganzzahl, in der JSON-Datei als Zahl und als erster Schlüssel (`"id": 6`). `Transaction.id` ist `None`, solange die Buchung nicht gespeichert ist.
- `JsonStorage` vergibt IDs beim Speichern (höchste vorhandene ID + 1). Eine ID ändert sich nie; nach dem Löschen wird nicht neu nummeriert. Wird die Buchung mit der höchsten ID gelöscht, kann ihre ID wieder vergeben werden.
- Einträge ohne ID (ältere Dateien) bekommen beim Lesen IDs in Dateireihenfolge ab der höchsten vorhandenen ID + 1. Lesen schreibt nie; dauerhaft werden die IDs erst beim nächsten Speichern.
- Doppelte oder ungültige IDs in der Datei gelten als kaputte Datei und brechen mit Traceback ab.

## Abhängigkeiten

- **Zur Laufzeit nur die Python-Standardbibliothek** (`dataclasses`, `decimal`, `datetime`, `json`, `pathlib`, `argparse` usw.). `[project] dependencies` in `pyproject.toml` bleibt leer.
- Für die Entwicklung sind Werkzeuge erlaubt, die nicht mit ausgeliefert werden, z. B. `pytest`. Sie gehören in eine eigene Gruppe für Entwicklungsabhängigkeiten, nicht in die Laufzeitabhängigkeiten.
- Mindestversion ist Python 3.11 (`requires-python` in `pyproject.toml`).
- Wer eine neue Laufzeitabhängigkeit für nötig hält, ändert zuerst dieses Dokument und begründet, warum die Standardbibliothek nicht reicht.
