---
name: review
description: Prüft die aktuellen Änderungen mit dem reviewer-Agenten
disable-model-invocation: true
argument-hint: "<aufgabe>, z. B. 01-monatsbericht"
context: fork
agent: reviewer
---

Prüfe diese Änderungen für die Aufgabe `$ARGUMENTS`.

- Aufgabe: `docs/aufgaben/$ARGUMENTS.md`
- Plan: `docs/plaene/$ARGUMENTS.md`
- Früherer Befund, falls vorhanden: `docs/reviews/$ARGUMENTS.md`

Ist `$ARGUMENTS` leer, leite die Aufgabe aus den geänderten Dateien unter `docs/plaene/` oder `docs/aufgaben/` ab und nenne sie in der ersten Zeile. Gelingt das nicht, prüfe nur gegen die Projektregeln und schreib das dazu.

## Stand

!`git status --short`

## Diff

!`git diff HEAD`

Neue, noch nicht von git verfolgte Dateien (`??` im Stand) fehlen im Diff: lies sie vollständig.

## Was du lieferst

Deinen Befund im Ausgabeformat aus deiner Agent-Definition:

1. **Ergebnis** in genau dieser Form, damit der Aufrufer es auswerten kann:
   ```
   kritisch: <n>, sollte: <n>, Kleinigkeit: <n>
   pytest: <bestanden/gesamt>, ruff: <keine Befunde | n>
   ```
   Für ruff `.venv/bin/ruff check --no-cache` verwenden.
2. **Befunde** als Tabelle mit Stufe (`kritisch` / `sollte` / `Kleinigkeit`), `Datei:Zeile`, Befund und Vorschlag.
3. **Abdeckung der Akzeptanzkriterien** als Tabelle.
4. Gibt es einen früheren Befund: **Status der Befunde aus der letzten Runde** (behoben / offen / bewusst offen gelassen).
5. Als letzte Zeile: `Speichern unter: docs/reviews/<aufgabe>.md`

## Wo es gespeichert wird

Du speicherst nichts selbst, du hast kein Schreibwerkzeug. Der Aufrufer legt deinen Befund unter `docs/reviews/<aufgabe>.md` ab. Gibt es die Datei schon, hängt er ihn als neue Runde an (`---`, Überschrift „Runde n“).
