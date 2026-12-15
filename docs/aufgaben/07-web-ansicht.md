# Aufgabe 07: Web-Ansicht (nur lesen)

**Status:** erledigt

## User Story

**Als** Nutzer des Haushaltsbuchs
**möchte ich** meine Buchungen und Berichte im Browser ansehen,
**damit** ich sie bequemer lesen und zwischen Monaten wechseln kann als auf der Kommandozeile.

## Beispiel

```
$ haushaltsbuch serve --port 8000
Serving on http://127.0.0.1:8000/ (press Ctrl+C to stop)
^C
Server stopped.
```

Im Browser:

- `http://127.0.0.1:8000/` zeigt eine Tabelle aller Buchungen mit den Spalten `ID`, `Date`, `Category`, `Amount`, `Description` und ein Filterformular (Monat, Kategorie).
- `http://127.0.0.1:8000/?month=2026-03&category=groceries` zeigt nur die passenden Buchungen.
- `http://127.0.0.1:8000/report?period=2026-03` zeigt den Monatsbericht aus Aufgabe 06.
- `http://127.0.0.1:8000/report?period=2026` zeigt den Jahresbericht; jeder Monat verlinkt auf seinen Monatsbericht.
- `http://127.0.0.1:8000/report?period=2026-13` antwortet mit Status `400` und der Meldung `Invalid month '2026-13', expected YYYY-MM`.

## Akzeptanzkriterien

### Architektur zuerst

1. **Vor jedem Code** wird `docs/architektur.md` geändert und begründet:
   - Neue Schichtenfolge `models → storage → reports → formatting → cli | web`.
   - Neues Modul `formatting.py`: formatiert Beträge und Prozente und liest Monats- und Jahresangaben. Es darf `models` und die Standardbibliothek importieren.
   - Neues Modul `web.py`: WSGI-App (WSGI ist die Standardschnittstelle zwischen Python-Webserver und Anwendung), wertet Anfragen aus, erzeugt HTML und setzt HTTP-Status. Es darf `models`, `storage`, `reports` und `formatting` importieren.
   - `cli` und `web` sind gleichrangig. `web` importiert nie `cli`. `cli` importiert `web` nur, um den Server zu starten.
   - Die Regel zur Ein- und Ausgabe wird erweitert: `print`, `sys.exit` und `argparse` gibt es weiterhin nur in `cli.py`, HTTP-Ein- und -Ausgabe nur in `web.py`. `web.py` schreibt nichts auf `stdout`.
   - Begründung: Eine zweite Oberfläche soll dieselbe Fachlogik und dieselbe Formatierung nutzen. Formatierung darf nicht doppelt existieren, und `web` darf `cli` nicht importieren.
2. `.claude/rules/cli.md` wird angepasst: `format_amount` steht in `formatting.py` und wird von `cli` und `web` genutzt. Wie die Änderung an `docs/architektur.md` gibt der Plan die neuen Zeilen wörtlich vor, und der Orchestrator überträgt sie im Feature-Branch; Tester und Entwickler ändern keine Dateien unter `.claude/`.
3. `format_amount`, `format_percentage`, `_parse_month` (künftig `parse_month`) und das Lesen des Jahres aus Aufgabe 06 ziehen nach `formatting.py` um. `cli.py` nutzt sie von dort, sein Verhalten ändert sich nicht. Die zugehörigen Tests ziehen nach `tests/test_formatting.py` um.

### Server

4. Der neue Befehl `haushaltsbuch serve` hat die Option `--port` mit dem Standard `8000`. Der Server bindet nur an `127.0.0.1`; eine Option für den Host gibt es nicht.
5. Beim Start erscheint auf `stdout` `Serving on http://127.0.0.1:<port>/ (press Ctrl+C to stop)`. Strg+C beendet den Server mit `Server stopped.` und Exit-Code `0`.
6. Fehler beim Start und bei der Portangabe:
   - **Port belegt oder nicht nutzbar:** `Error: Cannot start server on port <port>` auf `stderr`, Exit-Code `1`.
   - **Port außerhalb 1–65535:** `Error: Invalid port '<port>', expected 1-65535`, Exit-Code `1`.
   - **Port keine Zahl:** `argparse` meldet den Fehler mit Exit-Code `2`.
7. Der Server nutzt `wsgiref.simple_server`. Die Buchungen werden bei jeder Anfrage neu gelesen, sodass Änderungen über die Kommandozeile nach einem Neuladen sichtbar sind.

### Seiten

8. **Buchungsliste** `GET /`: dieselben Spalten und dieselbe Sortierung wie `list` (Aufgabe 05), als HTML-Tabelle. Dazu kommt ein Filterformular (`GET`) mit einem Textfeld `month` und einer Auswahl `category` (alle Werte aus `CATEGORIES` sowie „all“). Ein leerer Parameter bedeutet: kein Filter.
9. Ohne Treffer erscheint auf der Seite `No transactions found.`
10. Ein ungültiger Filter führt zu Status `400`. Die Seite zeigt dieselbe Meldung wie die Kommandozeile (z. B. `Invalid month '…', expected YYYY-MM`) und das Formular.
11. **Bericht** `GET /report?period=YYYY-MM`: Inhalt wie der Monatsbericht aus Aufgabe 06, also Kategoriezeilen, `Total`, `Income`, `Expenses`, `Balance` und dieselben Meldungen bei leerem Monat.
12. **Bericht** `GET /report?period=YYYY`: Jahresbericht wie in Aufgabe 06. Jeder Monat verlinkt auf `/report?period=<YYYY-MM>`.
13. Ein ungültiger `period` führt zu Status `400` mit derselben Meldung wie in der Kommandozeile. Fehlt `period`, lautet die Meldung `Missing period, expected YYYY-MM or YYYY` (Status `400`).
14. Jede Seite hat eine Navigation mit einem Link zur Buchungsliste und einem Formular `GET /report` mit dem Feld `period`.
15. Beträge erscheinen über `format_amount`, Prozente über `format_percentage`, jeweils rechtsbündig.
16. Unbekannter Pfad: Status `404` mit `Not found`. Andere Methoden als `GET`: Status `405` mit dem Header `Allow: GET`.
17. Jede Antwort hat `Content-Type: text/html; charset=utf-8` und ist HTML5 (`<!DOCTYPE html>`, `<html lang="en">`, ein `<title>` je Seite). Kein JavaScript, keine externen Ressourcen (kein CDN); CSS nur inline im `<style>`-Block.
18. **Escaping:** Alle Benutzerdaten werden mit `html.escape` maskiert, damit der Browser sie als Text zeigt und nicht als HTML ausführt. Das gilt für Beschreibung, Kategorie, zurückgegebene Werte aus Query-Parametern in Formularen und in Fehlermeldungen.
19. Unerwartete Fehler (z. B. eine kaputte JSON-Datei) fängt die App nicht ab. `wsgiref` antwortet dann mit `500` und schreibt den Traceback ins Log.

### Aufbau

20. `web.py` stellt `create_app(storage)` bereit; die Funktion gibt eine WSGI-Anwendung zurück. Die App rechnet nicht selbst: Sie nutzt `filter_transactions`, `monthly_expense_report`, `monthly_balance` und `yearly_report` aus `reports.py` und die Formatierung aus `formatting.py`.
21. `cli.py` bekommt `_serve(storage, args) -> int`. Die Funktion erzeugt nur den Server mit `make_server("127.0.0.1", port, create_app(storage))` und ruft `serve_forever` auf.
22. Zur Laufzeit nur die Standardbibliothek, `[project] dependencies` bleibt leer. HTML, Befehl, Hilfetexte und Meldungen sind englisch.

### Tests (TDD)

23. Jedes Kriterium wird zuerst als fehlschlagender Test geschrieben.
24. `tests/test_web.py` ruft die App direkt auf, ohne Server und Socket: mit einem `environ`-Dict aus `wsgiref.util.setup_testing_defaults` und einem `start_response`, das Status und Header festhält. Die JSON-Datei liegt in `tmp_path`. Zu testen sind:
    - Liste mit und ohne Filter (Monat, Kategorie, beide)
    - leeres Ergebnis
    - ungültiger Monat (`400`)
    - Monats- und Jahresbericht
    - ungültiger und fehlender `period`
    - `404` und `405`
    - `Content-Type`
    - Escaping einer Beschreibung `<script>alert(1)</script>` und `"&'`
25. `tests/test_cli.py` prüft `serve` mit einem per `monkeypatch` ersetzten `make_server`, dessen `serve_forever` `KeyboardInterrupt` wirft:
    - Bindung an `127.0.0.1` mit dem angegebenen Port bzw. Standard `8000`
    - Ausgaben
    - Exit-Code `0`
    - `OSError` beim Start ergibt Exit-Code `1`
    - ungültiger Port
26. Import-Tests (wie `test_storage_imports_only_stdlib_and_models`):
    - `web.py` importiert `cli` nicht.
    - Außer `cli` importiert kein Modul `web`.
    - `formatting.py` importiert nur die Standardbibliothek und `models`.
27. Alle Tests sind grün, `ruff check` meldet keinen Befund.

## Nicht im Umfang

- Buchungen anlegen, ändern, löschen, importieren (Aufgabe 08)
- Login, HTTPS, Zugriff aus dem Netz (andere Adresse als `127.0.0.1`)
- JavaScript, CSS-Frameworks, Template-Engines (z. B. Jinja), Diagramme
- Betrieb mit einem Produktionsserver, `HEAD`-Anfragen

## Offene Fragen

1. **Neues Modul `formatting.py`:** Ohne dieses Modul müsste `web` entweder `cli` importieren (verboten) oder `format_amount` ein zweites Mal enthalten (gegen `.claude/rules/cli.md`). Empfehlung: `formatting.py` wie in Kriterium 1.
2. **Adressen:** Query-Parameter (`/report?period=2026-03`) statt Pfaden (`/report/2026-03`). Empfehlung: Query-Parameter, weil das Navigationsformular sie ohne JavaScript erzeugen kann.
