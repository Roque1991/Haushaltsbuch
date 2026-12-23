# Review: Aufgabe 09 – CSV-Export

## Ergebnis
kritisch: 0, sollte: 1, Kleinigkeit: 3
pytest: 422/422, ruff: keine Befunde

Die Umsetzung kann so bleiben. Sie folgt dem Plan Schritt für Schritt. Die Änderung an `docs/architektur.md` (Zeile zu `storage.py`) stimmt wörtlich mit dem Plan überein.

Zu den Schwerpunkten:
- **Atomares Schreiben:** Geschrieben wird nur über `write_text_atomically` (`src/haushaltsbuch/cli.py:298`).
- **Überschreiben:** Ohne `--force` wird nichts überschrieben (`cli.py:294`).
- **Eigene JSON-Datei:** Der Abgleich über `resolve()` kommt vor der Prüfung auf `--force` (`cli.py:290`) und greift damit auch mit `--force`.
- **Fehlerbehandlung:** `storage.all()` steht außerhalb jedes `try` (`cli.py:296`). `except OSError` umschließt nur das Schreiben, `except ValueError` nur `parse_month`.
- **Betrag:** `f"{amount:.2f}"` rechnet direkt auf dem `Decimal`, ohne `float` (`src/haushaltsbuch/storage.py:61`).
- **Kopfzeile:** kommt aus `CSV_HEADER` und ist nicht doppelt definiert.
- **Schichten:** `storage` importiert nur `models` und die Standardbibliothek, `cli` nur Schichten links von sich.

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| sollte | src/haushaltsbuch/cli.py:263 (Zusammenspiel mit storage.py:61) | Der Roundtrip verliert ein `\r` in einer Beschreibung. Der Export schreibt `"a\rb"` korrekt in Anführungszeichen. `import` liest die Datei aber mit `read_text()` und damit mit Umwandlung der Zeilenenden: Aus `\r` bzw. `\r\n` wird `\n`. `Transaction` lässt `\r` in der Beschreibung zu, z. B. über `new --description`. Das ist ein Randfall: Kriterium 6 nennt „Zeilenumbruch“, und `\n` wird korrekt hin und zurück übertragen. Die Ursache liegt im bestehenden Import, nicht im neuen Code. | In einer Folgeaufgabe die Datei beim Import mit `newline=""` lesen (`open(..., newline="")` statt `read_text`). Dazu einen Roundtrip-Test mit `\r` schreiben. Beim Schreiben ist `newline=""` in `write_text_atomically` sinnvoll (Windows-Risiko, im Plan schon genannt). |
| Kleinigkeit | src/haushaltsbuch/cli.py:119 | Unbeteiligte Umformatierung in `_edit_transaction` (drei Zeilen zu einer, genau 100 Zeichen). Sie gehört nicht zur Aufgabe und bläht den Diff auf. | Zurücknehmen oder bewusst so lassen. |
| Kleinigkeit | src/haushaltsbuch/cli.py:1 | Der Modul-Docstring zählt die Befehle nur noch beispielhaft auf („e.g.“). Vorher waren alle genannt, jetzt fehlen `edit`/`delete`. | Geschmackssache. Es kann so bleiben oder wieder vollständig werden. |
| Kleinigkeit | tests/test_cli.py:842 | `test_export_without_month_writes_all_sorted_by_date_then_id` prüft zwei Szenarien in einem Test: alle Buchungen ohne `--month` und dazu die Reihenfolge nach ID bei gleichem Datum. | Bei Gelegenheit in zwei Tests teilen. |

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 alle / `--month`, gleiche Monatsprüfung | cli.py:284-296 | test_cli.py:831, 842, 889 |
| 2 Format (Kopfzeile, Komma, UTF-8 ohne BOM, `\n`, `csv`, Anführungszeichen nur bei Bedarf) | storage.py:61-75 | test_storage.py:573, 599, 609; test_cli.py:837 (Bytevergleich) |
| 3 Datum ISO, Betrag mit zwei Stellen ohne float, leere Beschreibung | storage.py:61-75 | test_storage.py:578, 604; test_cli.py:837 |
| 4 keine ID | storage.py:61-75 | test_storage.py:583 |
| 5 Reihenfolge nach Datum, dann ID | cli.py:296 (`filter_transactions`) | test_cli.py:842 |
| 6 Roundtrip inkl. Komma, `"`, `\n`, Umlaute | storage.py:61 + Import | test_storage.py:614; test_cli.py:959 (Grenze bei `\r`, siehe Befund) |
| 7 Meldung mit Singular/Plural, Exit 0 | cli.py:279-282, 301 | test_cli.py:831, 870 |
| 8 leeres Ergebnis nur mit Kopfzeile | cli.py:296-301 | test_cli.py:878 (ohne JSON-Datei, kein Treffer für den Monat) |
| 9 vorhandene Datei, `--force` | cli.py:294-295 | test_cli.py:899, 910 |
| 10 nicht schreibbar, keine halbe Datei | cli.py:292-293, 297-300 | test_cli.py:919, 932 |
| 11 Ziel ist die eigene JSON-Datei, auch mit `--force` | cli.py:290-291 | test_cli.py:947 |
| 12 atomar über `write_text_atomically` | cli.py:298 | test_cli.py:932 |
| 13 fehlendes Argument ergibt Exit 2 | cli.py (Parser `export`) | test_cli.py:979 |
| 14 reine Funktion in `storage`, nutzt `CSV_HEADER` | storage.py:61 | test_storage.py:573-614 |
| 15 `filter_transactions` wiederverwendet | cli.py:296 | test_cli.py:842 |
| 16 `_export_transactions(storage, args) -> int` | cli.py:284 | test_cli.py:831-985 |
| 17 nur Standardbibliothek, Texte englisch | storage.py / cli.py | Review: erfüllt |
| 18 TDD | Ablauf tester → entwickler | nicht am Code prüfbar |
| 19 Tests der reinen Funktion | – | test_storage.py:573-614, alle sechs geforderten Punkte |
| 20 CLI-Tests in `tmp_path` mit `--file` | – | test_cli.py:831-985, alle acht geforderten Punkte |
| 21 grün, ruff ohne Befund | – | 422 bestanden, ruff: All checks passed |

Aus „Nicht im Umfang“ ist nichts hineingeraten. Kein `float`, keine Laufzeitabhängigkeit, keine Ausgabe außerhalb von `cli.py`.
