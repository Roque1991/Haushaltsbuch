# Review: Aufgabe 07 – Web-Ansicht (nur lesen)

## Ergebnis
kritisch: 0, sollte: 3, Kleinigkeit: 4
pytest: 316/316 bestanden, ruff: keine Befunde

Kurz: Die Änderung ist sauber umgesetzt und braucht keine weitere Runde. Besonders geprüft habe ich vier Punkte:
- **Escaping (Maskieren von Sonderzeichen gegen eingeschleustes Skript, XSS):** Jeder Wert vom Benutzer läuft durch `html.escape`, also Beschreibung, Kategorie, `month`, `period` und Fehlermeldungen.
- **Bindung:** Der Server bindet fest an `127.0.0.1`, eine Option für den Host gibt es nicht.
- **Fehlerbehandlung:** `storage.all()` steht in `src/haushaltsbuch/web.py` (Zeilen 113 und 172) und in `cli.py` nie in einem `try`, der `ValueError` abfängt.
- **Schichten:** `web` importiert nur `models`, `storage`, `reports`, `formatting` und die Standardbibliothek. `formatting` importiert nur die Standardbibliothek. `pyproject.toml` ist unverändert.

Die Änderungen an `docs/architektur.md` und `.claude/rules/cli.md` stimmen wörtlich mit dem Plan überein. In `.claude/rules/cli.md` steht der Halbsatz zur Importrichtung in der korrigierten Fassung.

## Befunde
| Stufe | Datei:Zeile | Befund | Vorschlag |
|---|---|---|---|
| sollte | src/haushaltsbuch/web.py:164-186 | `_report_page` baut über `_yearly_report_builder` und `_monthly_report_builder` ein Lambda, damit `storage.all()` außerhalb des `try` bleibt. Das ist korrekt, aber schwer zu lesen (Clean Code). | `period` im `try` nur parsen (Jahr oder Monat), danach außerhalb des `try` `storage.all()` aufrufen und direkt `_yearly_report_html` bzw. `_monthly_report_html` rufen, so wie in `cli._show_report`. |
| sollte | tests/test_web.py:421 | `test_app_does_not_catch_corrupt_file_error` prüft nur `/`. Dass eine kaputte Datei auf `/report` nicht als 400 endet (Kriterium 19), sichert kein Test ab. | Den Test über `/` sowie `/report?period=2026-03` und `period=2026` parametrisieren. |
| sollte | tests/test_cli.py:796 | Die Port-Prüfung testet nur `0` und `65536`. Dass die Grenzwerte `1` und `65535` angenommen werden, ist nicht getestet. | Einen Test ergänzen, der mit `1` und `65535` `make_server` aufruft und 0 zurückgibt. |
| Kleinigkeit | src/haushaltsbuch/web.py:135 | Bei `category=all` bekommt keine Option `selected`. Das Verhalten stimmt, weil `all` die erste Option ist, weicht aber vom Plan ab („die gewählte Option trägt `selected`“). | Die Sonderbehandlung `value != ALL_CATEGORIES` entfernen, oder so lassen. |
| Kleinigkeit | src/haushaltsbuch/web.py:49 | `environ["QUERY_STRING"]`: Nach PEP 3333 darf der Schlüssel fehlen. `wsgiref` setzt ihn zwar immer, robuster wäre aber `environ.get("QUERY_STRING", "")`. | `.get` mit leerem Standardwert. |
| Kleinigkeit | tests/test_web.py:211 | Kriterium 10 verlangt bei 400 auch das Formular. Der Test zur unbekannten Kategorie prüft das nicht, nur der Monatstest (Zeile 208). | `'<form method="get" action="/">' in body` ergänzen. |
| Kleinigkeit | tests/test_formatting.py:76-80 | `allowed` enthält `"haushaltsbuch.models"`, verglichen wird aber nur der erste Namensteil. Die zusätzliche Bedingung `module != "haushaltsbuch.models"` macht die Prüfung doppelt und unklar. | `allowed = sys.stdlib_module_names` und nur die zweite Bedingung behalten. |

## Abdeckung der Akzeptanzkriterien
| Kriterium | umgesetzt in | getestet in |
|---|---|---|
| 1 Architektur zuerst | docs/architektur.md (Schichten, Fehler, Abschnitt Web-Ansicht, Begründung) | test_web.py:434, :456, :466 |
| 2 rules/cli.md | .claude/rules/cli.md:4, :12, :26, :33 | – (Doku) |
| 3 Umzug nach formatting | src/haushaltsbuch/formatting.py, cli.py (Imports, Kopien gelöscht) | test_formatting.py, test_cli.py:713 und die bestehenden CLI-Tests |
| 4 `serve --port`, nur 127.0.0.1 | cli.py `_build_parser`, `HOST` | test_cli.py:746, :752, :762 |
| 5 Start-/Stoppmeldung, Exit 0 | cli.py `_serve` | test_cli.py:768, :775, :779 |
| 6 Portfehler | cli.py `_serve` | test_cli.py:784, :796, :804 |
| 7 wsgiref, Buchungen je Anfrage neu lesen | cli.py `make_server`, web.py:113/172 | test_web.py:413 |
| 8 Liste, Filter, Formular | web.py:106-157 | test_web.py:114-187 |
| 9 Keine Treffer | web.py:141 | test_web.py:190, :196 |
| 10 Ungültiger Filter: 400 | web.py:109-118 | test_web.py:203, :211 |
| 11 Monatsbericht | web.py:193-223 | test_web.py:217, :235, :241 |
| 12 Jahresbericht mit Links | web.py:226-248 | test_web.py:254, :271, :278 |
| 13 period ungültig oder fehlt | web.py:164-176 | test_web.py:284, :298 |
| 14 Navigation | web.py:89-95 | test_web.py:305 |
| 15 Rechtsbündig, format_* | web.py:160, :215-223 | test_web.py:131, :313 |
| 16 404/405 | web.py:44-48 | test_web.py:321, :327 |
| 17 Content-Type, HTML5, kein JS | web.py:31, :80-86 | test_web.py:334, :351, :364, :375 |
| 18 Escaping | web.py:93, :103, :128, :154, :156 | test_web.py:382, :390, :398, :404 |
| 19 Unerwartete Fehler nicht abfangen | web.py (kein umschließendes `try`) | test_web.py:421 (nur `/`, siehe sollte) |
| 20 `create_app`, nutzt reports | web.py:39 | test_web.py (alle) |
| 21 `_serve` mit make_server | cli.py `_serve` | test_cli.py:746, :757 |
| 22 Nur Standardbibliothek, englisch | web.py, formatting.py; pyproject.toml unverändert | test_web.py:466, test_formatting.py:69 |
| 24/25 Testvorgaben | – | test_web.py `call_app` mit `setup_testing_defaults`, test_cli.py `FakeServer` |
| 26 Import-Tests | – | test_web.py:475, :481; test_formatting.py:69 |
| 27 grün, ruff sauber | – | 316 bestanden, ruff ohne Befund |

Nicht im Umfang ist nichts hineingeraten: keine Schreibzugriffe, kein JavaScript, keine Template-Engine, keine Option für den Host.
