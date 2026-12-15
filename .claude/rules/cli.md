---
paths:
  - "src/haushaltsbuch/cli.py"
  - "src/haushaltsbuch/formatting.py"
---

# Regeln für die Kommandozeile (`cli.py`)

## Ausgabe

- Beträge immer im Format `12,50 €` ausgeben: genau zwei Nachkommastellen, Komma als Dezimaltrenner, Punkt als Tausendertrenner, Leerzeichen vor `€`, Minus vorn (`-1.234,50 €`).
- Diese Formatierung steht in genau einer Funktion (`format_amount(amount: Decimal) -> str`) in `formatting.py` und wird von `cli` und `web` überall verwendet, nie ein `f"{amount}"` direkt in der Ausgabe. Dasselbe gilt für `format_percentage`, das Lesen von Monat und Jahr (`parse_month`, `is_year`, `parse_year`), das Umwandeln von Eingaben in eine `Transaction` (`parse_transaction`) und die Meldungen `format_transaction_action`, `format_import_summary`, `format_csv_line_error` und `format_cannot_read_file`; `cli.py` enthält davon keine eigene Kopie.
- Zum Formatieren nicht `locale` verwenden (hängt vom System ab) und den Betrag nie in `float` umwandeln.
- Normale Ausgabe geht nach `stdout`, Fehlermeldungen gehen nach `stderr` (`print(..., file=sys.stderr)`).

## Fehler und Exit-Codes

- Fehler aus Benutzereingaben (`ValueError` aus `parse_transaction`, darunter `InvalidTransaction`, ungültiges Datum und nicht lesbarer Betrag, sowie `UnknownTransactionId`) abfangen und als eine Zeile `Error: <message>` nach `stderr` schreiben, ohne Traceback.
- Aufrufe von `storage` nie in einen `try`-Block legen, der `ValueError` abfängt; Fehler einer kaputten Datei müssen als Traceback durchkommen.
- Danach `EXIT_INVALID_INPUT` (1) zurückgeben, bei Erfolg `EXIT_OK` (0). Exit-Codes nur über diese Konstanten, keine nackten Zahlen.
- `main(argv)` gibt den Exit-Code zurück und ruft nicht selbst `sys.exit` auf; das passiert nur im `if __name__ == "__main__"`-Block.
- Unerwartete Fehler (z. B. kaputte JSON-Datei) nicht abfangen.

## Aufbau

- `cli.py` parst nur Argumente, ruft `storage`/`reports`/`formatting` auf und formatiert die Ausgabe. Keine Fachlogik und keine Validierung, die `Transaction` schon macht. `cli.py` importiert `web` nur für `serve` (`create_app`); `web` importiert nie `cli`.
- Jeder Unterbefehl bekommt eine eigene Funktion `_<verb>_...(storage, args) -> int` und wird in `_build_parser()` registriert; `main` verteilt nur.
- Befehle, Optionen, Hilfetexte und Meldungen auf Englisch.

## Tests

- Jeder Unterbefehl und jeder Fehlerpfad hat einen Test in `tests/test_cli.py`, der `main([...])` mit `--file` in `tmp_path` aufruft und `stdout`/`stderr` über `capsys` prüft.
- `serve` wird ohne echten Socket getestet: `make_server` wird in `cli` per `monkeypatch` ersetzt; dessen `serve_forever` wirft `KeyboardInterrupt`.
