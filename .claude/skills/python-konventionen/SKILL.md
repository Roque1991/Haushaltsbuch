---
name: python-konventionen
description: Python-Konventionen des Haushaltsbuchs zu Typannotationen, Decimal, Docstrings, Fehlerbehandlung und Bezeichnern. Gilt beim Schreiben oder Ändern von Python-Code in src/ (models.py, storage.py, reports.py, cli.py), auch beim Refactoring und beim Prüfen solchen Codes.
user-invocable: false
---

# Python-Konventionen

Diese Regeln ergänzen `docs/architektur.md`. Bei Widerspruch gilt die Architektur.

## Typannotationen

- Jede Funktion und Methode ist vollständig annotiert: alle Parameter und der Rückgabetyp, auch `-> None`.
- Eingebaute Generics verwenden: `list[Transaction]`, `dict[str, Decimal]`, `tuple[int, int]`. Nicht `typing.List`, `typing.Dict`, `typing.Tuple`.
- `X | None` statt `Optional[X]`, `A | B` statt `Union[A, B]`.
- Abstrakte Typen aus `collections.abc` (`Iterable`, `Sequence`, `Mapping`), nicht aus `typing`.
- Parameter so allgemein wie möglich (`Iterable[Transaction]`), Rückgabe so konkret wie nötig (`tuple[CategoryExpense, ...]`).
- Dataclass-Felder sind annotiert; fachliche Datentypen sind `@dataclass(frozen=True)`.

## Geldbeträge: `Decimal`

- Beträge sind immer `decimal.Decimal`, vom Modell bis zur Ausgabe. Nie `float`, auch nicht zwischendurch.
- Ein `Decimal` entsteht nur aus einem String oder `int`: `Decimal("12.50")`, nie `Decimal(12.5)`.
- Summen starten bei `Decimal("0")`: `sum(values, Decimal("0"))`.
- Runden nur mit `quantize` und ausdrücklichem Rundungsmodus: `value.quantize(Decimal("0.1"), ROUND_HALF_UP)`.
- In JSON steht der Betrag als String (`"amount": "-12.50"`).
- Formatieren nur in `cli.py` über `format_amount`, ohne `locale`.

## Docstrings

- Jedes Modul beginnt mit einem einzeiligen Docstring, der seine Aufgabe nennt.
- Öffentliche Klassen und Funktionen haben einen Docstring: ein Satz im Imperativ oder als Beschreibung, englisch, mit Punkt am Ende.
- Private Hilfsfunktionen (`_name`) brauchen keinen Docstring, wenn Name und Signatur alles sagen.
- Der Docstring sagt, *was* und *warum*, nicht *wie*. Er wiederholt nicht die Typen aus der Signatur.
- Kommentare nur, wo der Code etwas nicht selbst ausdrücken kann. Lieber eine Hilfsfunktion mit sprechendem Namen als ein erklärender Kommentar.

## Fehlerbehandlung

- Ungültige fachliche Daten werfen `InvalidTransaction` (aus `models.py`, abgeleitet von `ValueError`). Die Prüfung steht in `__post_init__`.
- Ungültige Eingaben ohne Bezug zu einer Buchung (z. B. ein Monat) werfen `ValueError`, kein eigener Fehlertyp.
- `models`, `storage` und `reports` fangen keine Fehler ab und geben nichts aus; sie werfen und überlassen die Reaktion dem Aufrufer.
- Nur `cli.py` fängt Fehler aus Benutzereingaben ab, schreibt `Error: <message>` nach `stderr` und gibt `EXIT_INVALID_INPUT` zurück.
- Exceptions so eng wie möglich fangen, nie nacktes `except:` oder `except Exception:`.
- Eine Exception innerhalb von `except` neu werfen mit `raise ... from error` oder `raise ... from None` (ruff `B904`).
- Fehlermeldungen sind englisch und nennen den ungültigen Wert: `f"Invalid month '{text}', expected YYYY-MM"`.
- Unerwartete Fehler (kaputte Datei, Programmfehler) nicht verschlucken.

## Bezeichner

- **Alle Bezeichner sind englisch:** Module, Klassen, Funktionen, Variablen, Konstanten, Parameter. Keine deutschen Bezeichner, auch nicht für Fachbegriffe: `Transaction` statt `Buchung`, `storage` statt `speicher`, `monthly_expense_report` statt `monatsbericht`.
- Namen sind sprechend und ausgeschrieben: `transaction` statt `t`, `month_total` statt `mt`. Kurze Namen nur in sehr kleinen Comprehensions.
- `snake_case` für Funktionen und Variablen, `PascalCase` für Klassen, `UPPER_SNAKE_CASE` für Konstanten.
- Private Hilfsfunktionen beginnen mit `_`.
- CLI-Unterbefehle folgen dem Muster `_<verb>_<objekt>(storage, args) -> int`.
- Keine magischen Zahlen: Spaltenbreiten, Exit-Codes und Genauigkeiten als benannte Konstanten.

## Prüfen

Vor dem Abschluss müssen `.venv/bin/python -m pytest` grün sein und `.venv/bin/ruff check` ohne Befund bleiben.
