# Architektur

Dieses Dokument legt die Regeln fest, an die sich jede Änderung am Haushaltsbuch hält. Weicht eine Änderung davon ab, wird zuerst dieses Dokument angepasst und begründet.

## Schichten und Importrichtung

Der Code liegt im Paket `src/haushaltsbuch/` und ist in fünf Schichten geteilt; die oberste Schicht besteht aus zwei gleichrangigen Oberflächen:

```
models  →  storage  →  reports  →  formatting  →  cli | web
```

| Modul           | Aufgabe                                                                 | darf importieren                 |
|-----------------|-------------------------------------------------------------------------|----------------------------------|
| `models.py`     | Fachliche Datentypen (`Transaction`), Validierung, `InvalidTransaction` | nur Standardbibliothek           |
| `storage.py`    | Buchungen lesen und atomar schreiben (`JsonStorage`, `write_text_atomically`), IDs vergeben, Buchungen ändern und löschen (`UnknownTransactionId`), Buchungen aus CSV-Text einlesen (`parse_csv_transactions`) und in CSV-Text umwandeln (`format_csv_transactions`) | `models`                         |
| `reports.py`    | Auswertungen über Buchungen, z. B. Summen je Kategorie oder Monat       | `models`, bei Bedarf `storage`   |
| `formatting.py` | Beträge und Prozente formatieren (`format_amount`, `format_percentage`), Monats- und Jahresangaben lesen (`parse_month`, `is_year`, `parse_year`), Eingabetexte in eine `Transaction` umwandeln (`parse_transaction`), gemeinsame Meldungen von `cli` und `web` (`format_transaction_action`, `format_import_summary`, `format_csv_line_error`, `format_cannot_read_file`) | `models`, Standardbibliothek     |
| `cli.py`        | Kommandozeile: Argumente parsen, Ausgabe formatieren, Exit-Code setzen, Webserver starten (`serve`) | alle Schichten                   |
| `web.py`        | WSGI-App (`create_app`): Anfragen und Formulare auswerten, CSV-Uploads lesen, über `JsonStorage` schreiben, HTML erzeugen, HTTP-Status setzen | `models`, `storage`, `reports`, `formatting` |

Regeln:

- Imports zeigen nur nach links, also von einer höheren Schicht zu einer tieferen. `models` kennt keine andere Schicht.
- `cli` und `web` sind gleichrangig. `web` importiert nie `cli`. `cli` importiert `web` nur, um den Server zu starten. Kein anderes Modul importiert `cli` oder `web`.
- Ein- und Ausgabe auf der Kommandozeile (`print`, `sys.exit`, `argparse`) gibt es nur in `cli.py`. HTTP-Ein- und -Ausgabe gibt es nur in `web.py`; `web.py` schreibt nichts auf `stdout`.
- Formatierung von Beträgen und Prozenten, das Lesen von Monats- und Jahresangaben, das Umwandeln von Eingabetexten in eine `Transaction` (`parse_transaction`) und die Meldungen zu Buchungen und zum Import stehen nur in `formatting.py` und werden von `cli` und `web` gemeinsam genutzt. So lauten Prüfung und Meldungen in beiden Oberflächen gleich.
- `reports` rechnet nur. Am besten bekommt es eine Liste von `Transaction`-Objekten übergeben, statt selbst auf eine Datei zuzugreifen. So lässt es sich ohne Dateisystem testen.
- Zirkuläre Imports sind damit ausgeschlossen. Wer einen Import „nach rechts“ braucht, hat Code in der falschen Schicht.

Begründung für `formatting` und `web`: Eine zweite Oberfläche (Browser) soll dieselbe Fachlogik und dieselbe Formatierung nutzen wie die Kommandozeile. Ohne eigenes Modul müsste `web` entweder `cli` importieren (Import zwischen gleichrangigen Oberflächen) oder `format_amount` ein zweites Mal enthalten (doppelte Formatierung). Beides wird so vermieden.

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
- Nur die Oberflächen fangen Fehler ab, die auf Benutzereingaben zurückgehen, also `InvalidTransaction`, ein ungültiges Datum, einen ungültigen Monat oder ein ungültiges Jahr, einen nicht lesbaren Betrag oder eine unbekannte Buchungs-ID (`UnknownTransactionId`). `cli.py` schreibt eine kurze Meldung `Error: …` nach `stderr` und gibt **Exit-Code 1** zurück. `web.py` antwortet mit Status **400** und zeigt dieselbe Meldung (HTML-maskiert) auf der Seite, bei einer unbekannten Buchungs-ID mit Status **404**.
- Für die meisten ungültigen Eingaben ohne Bezug zu einer Buchung reicht `ValueError`. Ausnahme ist `UnknownTransactionId` (in `storage.py`, abgeleitet von `LookupError`): „nicht gefunden“ muss sich von „ungültige Eingabe“ unterscheiden lassen, z. B. für 404 vs. 400 in einer späteren Web-Oberfläche.
- Aufrufe von `storage` stehen in `cli.py` und `web.py` nie in einem `try`-Block, der `ValueError` abfängt, damit eine kaputte Datei nicht als Benutzerfehler gemeldet wird. Ausgenommen ist `parse_csv_transactions`: Es liest keine Datei, sondern wertet nur übergebenen Text aus; sein `ValueError` (falsche Kopfzeile) ist ein Benutzerfehler.
- Bei Erfolg gibt `main()` **0** zurück. Fehler in der Benutzung der Kommandozeile selbst (unbekannter Befehl, fehlendes Argument) meldet `argparse` mit Exit-Code 2.
- Unerwartete Fehler (Programmfehler, kaputte Datei) werden nicht verschluckt, sondern brechen mit Traceback ab. So fallen sie auf, statt falsche Daten zu erzeugen. In der Web-Ansicht fängt `web.py` sie ebenfalls nicht ab; der WSGI-Server antwortet mit Status 500 und schreibt den Traceback ins Log.

## Dateien schreiben

- Dateien mit Nutzerdaten werden nur über `write_text_atomically` in `storage.py` geschrieben: erst vollständig in eine temporäre Datei `.<name>.*.tmp` im selben Verzeichnis, dann `flush` und `os.fsync`, dann ein einziges `os.replace`.
- So ist die Zieldatei nach einem Abbruch (Absturz, Strg+C, volle Platte) entweder ganz alt oder ganz neu, nie halb geschrieben.
- Neu geschriebene Dateien haben die Rechte `0600` (nur der Besitzer darf lesen und schreiben), weil `tempfile` sie so anlegt; für private Finanzdaten ist das gewollt.

## Buchungs-IDs

- Jede gespeicherte Buchung hat eine ID: eine positive Ganzzahl, in der JSON-Datei als Zahl und als erster Schlüssel (`"id": 6`). `Transaction.id` ist `None`, solange die Buchung nicht gespeichert ist.
- `JsonStorage` vergibt IDs beim Speichern (höchste vorhandene ID + 1). Eine ID ändert sich nie; nach dem Löschen wird nicht neu nummeriert. Wird die Buchung mit der höchsten ID gelöscht, kann ihre ID wieder vergeben werden.
- Einträge ohne ID (ältere Dateien) bekommen beim Lesen IDs in Dateireihenfolge ab der höchsten vorhandenen ID + 1. Lesen schreibt nie; dauerhaft werden die IDs erst beim nächsten Speichern.
- Doppelte oder ungültige IDs in der Datei gelten als kaputte Datei und brechen mit Traceback ab.

## Web-Ansicht

- `haushaltsbuch serve` startet einen Server aus `wsgiref.simple_server`, der nur an `127.0.0.1` bindet; eine Option für den Host gibt es nicht. Zugriff aus dem Netz ist nicht vorgesehen.
- Die Web-Ansicht liest die Buchungen bei jeder Anfrage neu, sodass Änderungen über die Kommandozeile nach einem Neuladen sichtbar sind.
- Sie legt Buchungen an, ändert und löscht sie und importiert CSV-Dateien. Geschrieben wird nur über `JsonStorage` (`add`, `add_all`, `update`, `delete`), also atomar. `GET` ändert nie Daten; Löschen braucht eine Bestätigungsseite und einen `POST`.
- Post/Redirect/Get: Jeder erfolgreiche `POST` antwortet mit `303 See Other` und `Location`. Einzige Ausnahme ist ein Import mit übersprungenen Zeilen, dessen Ergebnisseite direkt mit `200` erscheint. Erfolgsmeldungen kommen nur über die Query-Parameter `saved`, `updated`, `deleted` und `imported` mit einer Ganzzahl; andere Werte werden ignoriert. Der Server hält keinen Zustand zwischen Anfragen.
- Ein `POST` mit einem `Origin`-Header ungleich `http://` + `HTTP_HOST` wird mit `403` abgelehnt (Schutz vor Anfragen fremder Seiten, CSRF). Fehlt `Origin`, wird er angenommen.
- Anfragen mit `CONTENT_LENGTH` über 1 MB werden vor dem Lesen mit `413` abgelehnt. `multipart/form-data` wird mit `email.parser.BytesParser` und `email.policy.HTTP` ausgewertet, nicht mit dem Modul `cgi`, das es seit Python 3.13 nicht mehr gibt.
- Alle Benutzerdaten (Beschreibung, Kategorie, Werte aus Query-Parametern, Fehlermeldungen) werden vor der Ausgabe mit `html.escape` maskiert.
- Antworten sind HTML5 mit `Content-Type: text/html; charset=utf-8`. Kein JavaScript, keine externen Ressourcen; CSS nur inline in einem `<style>`-Block.
- Unbekannte Pfade und nicht numerische IDs im Pfad ergeben 404. Nicht erlaubte Methoden ergeben 405 mit `Allow`: `GET` für `/` und `/report`, `GET, POST` für `/transactions/new`, `/transactions/<id>/edit`, `/transactions/<id>/delete` und `/import`.

## Abhängigkeiten

- **Zur Laufzeit nur die Python-Standardbibliothek** (`dataclasses`, `decimal`, `datetime`, `json`, `pathlib`, `argparse` usw.). `[project] dependencies` in `pyproject.toml` bleibt leer.
- Für die Entwicklung sind Werkzeuge erlaubt, die nicht mit ausgeliefert werden, z. B. `pytest`. Sie gehören in eine eigene Gruppe für Entwicklungsabhängigkeiten, nicht in die Laufzeitabhängigkeiten.
- Mindestversion ist Python 3.11 (`requires-python` in `pyproject.toml`).
- Wer eine neue Laufzeitabhängigkeit für nötig hält, ändert zuerst dieses Dokument und begründet, warum die Standardbibliothek nicht reicht.
