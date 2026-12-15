# Review: Aufgabe 08 – Web-Oberfläche bearbeiten

## Ergebnis
kritisch: 0, sollte: 3, Kleinigkeit: 5
pytest: 393/393, ruff: keine Befunde

Alle 25 Akzeptanzkriterien sind umgesetzt. 24 davon sind direkt getestet, nur Kriterium 25 (Englisch) nicht. Die Punkte, auf die ich besonders achten sollte, sind alle in Ordnung:

- **HTML-Escaping (XSS):** Formularwerte, Meldungen und Dateinamen laufen durch `html.escape`.
- **Origin-Prüfung (CSRF):** Sie kommt vor dem Lesen des Rumpfs (Body).
- **413 bei zu großer Anfrage:** Die Grenze wird geprüft, bevor `wsgi.input` gelesen wird.
- **GET schreibt nie:** Getestet für alle GET-Routen.
- **Schreiben nur über `JsonStorage`:** Ein AST-Test sichert das ab.
- **Fehlerbehandlung:** `storage.get` und `storage.delete` stehen nur in einem `try` für `UnknownTransactionId`. `ValueError` wird nur um `parse_transaction` und `parse_csv_transactions` abgefangen, wie in der Architektur festgehalten.
- **Post/Redirect/Get:** Jeder erfolgreiche POST antwortet mit 303 und `Location`, außer dem Import mit Fehlern (200).
- **Schichten:** Eingehalten, `web` importiert `cli` nicht.

Die Änderungen an `docs/architektur.md` und `.claude/rules/cli.md` stimmen wörtlich mit dem Plan überein.

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| sollte | src/haushaltsbuch/web.py:126, :227, :229 | Bei einer Zahl mit mehr als 4300 Stellen (Grenze von Pythons `int()`) wirft `int()` einen `ValueError`. Ausprobiert mit `?saved=999…` und `/transactions/999…/edit`: Beides ergibt einen Traceback (500), statt den Wert zu ignorieren (Kriterium 19) bzw. 404 zu melden. Das geht nur über eine von Hand gebaute URL, daher nicht kritisch. | Die Stellenzahl im Muster begrenzen, z. B. `[0-9]{1,18}`. |
| sollte | src/haushaltsbuch/web.py:431, :442 | Ein Teil `file`, der selbst `multipart/mixed` ist, liefert bei `get_payload(decode=True)` den Wert `None`. Danach bricht `content.decode` mit `AttributeError` ab (500, ausprobiert). Das gibt es nur bei einer manipulierten Anfrage. | `None` wie „No file selected“ oder „Cannot read file“ behandeln. |
| sollte | tests/test_web.py:834 | Kein Test zeigt, dass der Rumpf bei 413 bzw. 403 wirklich nicht gelesen wird. Der Code tut es richtig (`web.py:94-98`). Auch die Meldung `Request too large` für andere Pfade als `/import` ist nicht getestet. | `wsgi.input` durch ein Objekt ersetzen, dessen `read` fehlschlägt. Dazu ein Test für einen zu großen POST auf `/transactions/new`. |
| Kleinigkeit | src/haushaltsbuch/web.py:198-199, :211 | `_message_page` maskiert die Meldung nicht selbst, sondern verlässt sich darauf, dass der Aufrufer es tut (`_unknown_id_page`). Das ist im Moment korrekt, bricht aber leicht bei der nächsten Änderung. | In `_message_page` maskieren statt beim Aufrufer. |
| Kleinigkeit | tests/test_web.py:926 | Die 405-Antwort mit `Allow: GET, POST` ist nur für `/transactions/new` getestet, nicht für `/import`, `edit` und `delete`. | Die Parametrisierung erweitern. |
| Kleinigkeit | src/haushaltsbuch/cli.py:264 | `_print_error(...)` wird nur wegen des Ausdrucks aufgerufen, sein Rückgabewert wird verworfen. Das liest sich missverständlich. | Direkt `print(f"Error: …", file=sys.stderr)` schreiben oder eine Hilfsfunktion ohne Rückgabewert nutzen. |
| Kleinigkeit | tests/test_cli.py:507 | Eine Zeile wurde ohne Bezug zur Aufgabe nur umformatiert. | Kann bleiben. |
| Kleinigkeit | src/haushaltsbuch/formatting.py:61 | `Decimal("1_000")` wird angenommen, weil `Decimal` Unterstriche zulässt (ausprobiert: 303). Das verhielt sich in der CLI schon vorher so. | Kann bleiben, eventuell in der Doku erwähnen. |

Ein Fehlalarm aus meiner Prüfung: Der Test `tests/test_web.py:651` erwartet `Edit</a><a`, der Code erzeugt `Edit</a> <a` mit Leerzeichen. Das ist kein Fehler, weil `call_app` (`tests/test_web.py:74`) Leerzeichen zwischen Tags entfernt.

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 Formular für neue Buchung | web.py:339-346, :318-327 | test_new_form_has_all_fields_and_save_button, test_new_form_offers_all_categories |
| 2 POST neu, 303 | web.py:349-356 | test_post_new_saves_transaction_and_redirects |
| 3 ungültige Eingabe 400 | web.py:351-354, formatting.py:52-65 | test_post_new_invalid_amount_…, test_post_new_invalid_input_saves_nothing, test_post_new_keeps_selected_category_after_error, test_new_invalid_amount_prints_invalid_amount_message |
| 4 Link „Edit“, vorbelegtes Formular | web.py:291-302, :359-365 | test_list_rows_link_to_edit_and_delete, test_edit_form_is_prefilled_with_current_values |
| 5 POST bearbeiten mit `replace`/`update` | web.py:368-380 | test_post_edit_updates_transaction_keeping_id_and_redirects |
| 6 ungültig beim Bearbeiten | web.py:374-378 | test_post_edit_invalid_input_returns_400_and_keeps_file, test_edit_invalid_amount_prints_invalid_amount_message |
| 7 unbekannte bzw. nicht numerische ID 404 | web.py:119-121, :210-211 | test_unknown_id_returns_404, test_non_numeric_id_returns_404_not_found |
| 8 Löschen mit Bestätigung | web.py:383-403 | test_get_delete_shows_transaction_and_post_form, test_post_delete_removes_transaction_and_redirects, test_unknown_id_returns_404 |
| 9 GET ändert nie | Routing web.py:110-126 | test_get_requests_never_change_file |
| 10 Importformular | web.py:406-415 | test_import_form_uses_multipart_with_file_field |
| 11 `utf-8-sig`, `parse_csv_transactions` | web.py:441-446 | test_import_all_valid_saves_and_redirects, test_import_with_utf8_bom_succeeds |
| 12 Meldungen wortgleich | web.py:457-464, formatting.py:73-86 | test_import_example_…, test_import_whole_file_error_…, test_format_csv_line_error, test_format_cannot_read_file, test_format_import_summary |
| 13 alles gültig, 303 | web.py:451-453 | test_import_all_valid_saves_and_redirects |
| 14 mit Fehlern, 200 | web.py:454 | test_import_example_shows_line_errors_and_summary |
| 15 Fehler in der ganzen Datei bzw. keine Datei, 400 | web.py:436-450 | test_import_whole_file_error_…, test_import_without_file_returns_400_no_file_selected |
| 16 413 | web.py:132-137 | test_import_too_large_returns_413_and_saves_nothing |
| 17 ohne `cgi` | web.py:9-10, :423-432 | test_web_does_not_import_cgi |
| 18 Post/Redirect/Get | web.py:174-175 | Tests zu den Weiterleitungen (new, edit, delete, import) |
| 19 Erfolgsmeldungen | web.py:223-234 | test_success_message_is_shown, test_non_integer_success_parameter_is_ignored (Lücke bei sehr langen Zahlen, siehe `sollte`) |
| 20 Origin, 403 | web.py:129-143 | test_post_with_foreign_origin_…, test_post_with_matching_origin_is_accepted |
| 21 Escaping | web.py:202-207, :322-325 | test_form_values_are_escaped_*, test_import_file_name_is_escaped_in_error |
| 22 404 und 405 mit `Allow` | web.py:85-92 | test_unknown_transactions_path_returns_404, test_disallowed_method_returns_405_with_allow_header |
| 23 gemeinsame Funktionen in `formatting` | formatting.py:52-86, cli.py:96-131, :252-267 | test_cli_uses_shared_functions_from_formatting, test_parse_transaction_* |
| 24 nur `JsonStorage` schreibt | web.py:355, :379, :400, :451 | test_web_does_not_write_files_directly, test_post_does_not_catch_corrupt_file_error |
| 25 nur Standardbibliothek, Englisch | web.py:3-15 | test_web_does_not_import_cgi, bestehende Import-Tests (Englisch: nur durch Lesen geprüft) |
| 26-29 TDD, Tests umgezogen, grün | tests/test_formatting.py, tests/test_web.py | pytest 393/393, ruff ohne Befund |
