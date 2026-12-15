# Aufgabe 08: Web-Oberfläche bearbeiten

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** im Browser Buchungen anlegen, ändern, löschen und CSV-Dateien importieren,
**damit** ich für die tägliche Pflege nicht zur Kommandozeile wechseln muss.

## Beispiel

1. Auf `/` klickt der Nutzer „New transaction“. `GET /transactions/new` zeigt ein Formular mit den Feldern `date` (vorbelegt mit heute), `amount`, `category` (Auswahl) und `description`.
2. Er gibt `amount` = `-12,50` ein und sendet ab. Die Antwort hat Status `400`, das Formular erscheint wieder mit seinen Eingaben und der Meldung `Error: Invalid amount '-12,50'`.
3. Er korrigiert auf `-12.50` und sendet ab. Die Antwort ist `303 See Other` mit `Location: /?saved=7`; die Liste zeigt oben `Transaction 7 saved.`
4. In der Zeile mit ID 7 klickt er „Delete“. `GET /transactions/7/delete` zeigt die Buchung und einen Knopf „Delete“; erst `POST /transactions/7/delete` löscht und leitet auf `/?deleted=7` weiter (`Transaction 7 deleted.`).
5. Auf `/import` lädt er `march.csv` aus Aufgabe 02 hoch. Die Ergebnisseite zeigt `Error: line 4: invalid amount 'abc'`, `Error: line 5: unknown category 'hobby'` und `Imported 3 transactions, skipped 2 lines.`

## Akzeptanzkriterien

### Neue Buchung

1. `GET /transactions/new` zeigt ein Formular:
   - `date` (`type="date"`, vorbelegt mit dem heutigen Datum)
   - `amount` (Text)
   - `category` (Auswahl aus `CATEGORIES`)
   - `description` (Text)
   - Knopf „Save“
2. `POST /transactions/new` (`application/x-www-form-urlencoded`) legt die Buchung nach denselben Regeln wie `new` an. Bei Erfolg folgt `303 See Other` auf `/?saved=<id>`.
3. **Ungültige Eingabe:** Status `400`. Das Formular erscheint erneut mit den eingegebenen Werten und der Meldung `Error: <grund>`; der Grund ist derselbe Text wie in der Kommandozeile. Nichts wird gespeichert, es gibt keinen Traceback.

### Bearbeiten

4. Jede Zeile der Liste hat einen Link „Edit“ auf `GET /transactions/<id>/edit`, ein mit den aktuellen Werten vorbelegtes Formular.
5. `POST /transactions/<id>/edit` übernimmt alle Felder des Formulars. Die neue Buchung entsteht über `dataclasses.replace`, die ID bleibt gleich, gespeichert wird über `storage.update`. Bei Erfolg folgt `303` auf `/?updated=<id>`.
6. Bei ungültiger Eingabe gilt dasselbe wie in Kriterium 3.
7. **Unbekannte ID** bei `GET` oder `POST`: Status `404` mit `Unknown transaction id <id>`. Eine nicht numerische ID im Pfad ergibt `404` mit `Not found`.

### Löschen

8. Jede Zeile der Liste hat einen Link „Delete“ auf `GET /transactions/<id>/delete`, eine Bestätigungsseite mit der Buchung und einem `POST`-Formular. Erst `POST /transactions/<id>/delete` löscht und leitet mit `303` auf `/?deleted=<id>` weiter. Eine unbekannte ID ergibt `404` wie in Kriterium 7.
9. `GET` ändert nie Daten.

### CSV-Upload

10. `GET /import` zeigt ein Formular (`multipart/form-data`) mit einem Dateifeld und dem Knopf „Import“.
11. `POST /import` liest die hochgeladene Datei wie `import`: Dekodierung mit `utf-8-sig`, Auswertung mit `parse_csv_transactions`, ohne zweite Umsetzung.
12. Die Meldungen sind wortgleich mit `import`:
    - fehlerhafte Zeilen: `Error: line <n>: <grund>`
    - Zusammenfassung: `Imported <n> transactions, skipped <m> lines.`
    - falsche Kopfzeile: `Error: Invalid header, expected date,amount,category,description`
    - nicht als UTF-8 lesbar oder `csv.Error`: `Error: Cannot read file '<dateiname>'`
13. **Alle Zeilen gültig:** Die Buchungen werden gespeichert, dann folgt `303` auf `/?imported=<n>`. Die Liste zeigt die Zusammenfassung.
14. **Mit übersprungenen Zeilen:** Die gültigen Buchungen werden gespeichert. Die Ergebnisseite erscheint direkt (Status `200`) mit allen Meldungen und einem Link zur Liste.
15. **Fehler in der ganzen Datei oder keine Datei gewählt** (`Error: No file selected`): Status `400`, das Formular erscheint mit der Meldung, nichts wird gespeichert.
16. **Upload größer als 1 MB** (laut `CONTENT_LENGTH`): Status `413` mit `Error: File too large (max 1 MB)`, nichts wird gespeichert.
17. `multipart/form-data` wird mit der Standardbibliothek ausgewertet, ohne das Modul `cgi`, das es seit Python 3.13 nicht mehr gibt. Möglich ist z. B. `email.parser.BytesParser` mit `email.policy.HTTP`.

### Allgemein

18. **Post/Redirect/Get:** Jeder erfolgreiche `POST` antwortet mit `303` und `Location`, sodass Neuladen nichts erneut absendet (Ausnahme: Kriterium 14).
19. Erfolgsmeldungen kommen nur über die Parameter `saved`, `updated`, `deleted` und `imported` mit einer Ganzzahl. Die Seite zeigt dieselben Texte wie die Kommandozeile (z. B. `Transaction 7 saved.`). Andere Werte werden ignoriert; freier Text aus der URL erscheint nie auf der Seite.
20. **Schutz vor fremden Seiten:** Ein `POST` mit einem `Origin`-Header, der nicht `http://` + `HTTP_HOST` entspricht, wird mit `403 Forbidden` abgelehnt, und nichts wird gespeichert. Fehlt `Origin`, wird der `POST` angenommen.
21. Das Escaping aus Aufgabe 07 gilt auch für alle Formularwerte und Meldungen.
22. Unbekannte Pfade ergeben `404`. Nicht erlaubte Methoden ergeben `405` mit einem passenden `Allow`-Header.

### Architektur

23. `web.py` enthält keine Fachlogik:
    - Das Umwandeln der Felder in eine `Transaction` übernimmt dieselbe Funktion, die auch `new` und `edit` in `cli.py` nutzen. Sie zieht dafür nach `formatting.py`, z. B. `parse_transaction(date_text, amount_text, category, description)`.
    - Die Meldungen zum Import (`format_import_summary`, Format der Zeilenfehler) ziehen ebenfalls von `cli.py` nach `formatting.py`.
24. Geschrieben wird nur über `JsonStorage` (`add`, `add_all`, `update`, `delete`), also atomar (Aufgabe 03).
25. Zur Laufzeit nur die Standardbibliothek. HTML, Meldungen und Testnamen sind englisch.

### Tests (TDD)

26. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
27. `tests/test_web.py` ruft die App mit `environ`-Dicts auf, mit `REQUEST_METHOD`, `CONTENT_TYPE`, `CONTENT_LENGTH` und `wsgi.input` als `io.BytesIO`. `multipart/form-data`-Rümpfe baut ein Hilfsfunktion im Test. Zu testen sind:
    - jede Route bei Erfolg (`303`, `Location`, gespeicherte Daten)
    - ungültige Eingaben (`400`, Eingaben bleiben erhalten, nichts gespeichert)
    - unbekannte ID (`404`)
    - `GET` auf die Löschseite löscht nicht
    - Import: alles gültig, mit Fehlern, falsche Kopfzeile, nicht UTF-8, keine Datei, zu groß
    - fremder `Origin` (`403`)
    - Erfolgsmeldungen, nicht ganzzahliger Parameter wird ignoriert
    - Escaping in Formularwerten
28. Die Tests aus Aufgabe 07 und die CLI-Tests bleiben nach den Umzügen grün. Tests der umgezogenen Funktionen ziehen nach `tests/test_formatting.py` um.
29. Alle Tests sind grün, `ruff check` meldet keinen Befund.

## Nicht im Umfang

- **Login und Benutzerverwaltung:** Der Server bindet nur an `127.0.0.1` und ist nur für den lokalen Einzelnutzer gedacht.
- HTTPS, CSRF-Token (über die Prüfung von `Origin` hinaus)
- Prüfung im Browser per JavaScript
- Mehrere Buchungen auf einmal ändern oder löschen, Rückgängig machen
- Vorschau vor dem Import, mehrere Dateien, Drag and Drop

## Offene Fragen

1. **Import mit übersprungenen Zeilen ohne Weiterleitung** (Kriterium 14): Die Zeilenfehler lassen sich schlecht in eine Weiterleitungs-URL packen. Lädt der Nutzer die Ergebnisseite neu, fragt der Browser nach erneutem Senden und könnte doppelt importieren. Empfehlung: so lassen und den Link zur Liste deutlich zeigen. Die Alternative wäre, die Meldungen serverseitig zwischenzuspeichern; das braucht Zustand im Server.
2. **Prüfung von `Origin`** (Kriterium 20): Ohne Login kann jede andere Webseite, die der Nutzer offen hat, Formulare an `127.0.0.1:8000` schicken (CSRF, also Anfragen, die eine fremde Seite im Namen des Nutzers auslöst). Empfehlung: die Prüfung aufnehmen; sie ist klein und braucht nur die Standardbibliothek.
3. **Grenze von 1 MB für Uploads:** Empfehlung: 1 MB, das reicht für viele tausend Buchungen.
4. **Erfolgsmeldungen über Query-Parameter statt Cookie:** Empfehlung: Query-Parameter mit Ganzzahl, das ist ohne Zustand und leicht zu testen.
