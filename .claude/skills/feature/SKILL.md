---
name: feature
description: Setzt eine Aufgabe aus docs/aufgaben/ mit dem Agententeam um
disable-model-invocation: true
argument-hint: "[aufgabe, z. B. 01-monatsbericht]"
allowed-tools: Bash(ls:*), Bash(git status:*), Bash(git diff:*), Bash(git branch:*), Bash(git switch:*), Bash(.venv/bin/python -m pytest:*), Bash(.venv/bin/ruff check:*)
---

Du orchestrierst das Agententeam für die Aufgabe `docs/aufgaben/$0.md`.
Du schreibst selbst keinen Produktions- oder Testcode. Du rufst Agenten auf, speicherst
ihre Ergebnisse, prüfst sie mit pytest und ruff und hältst an, wo ich entscheiden soll.

## Stand

!`git branch --show-current`

!`git status --short`

!`ls docs/aufgaben docs/plaene docs/reviews`

## Grundregeln

- **Jeder Agent sieht den Chat nicht.** Jeder Auftrag nennt deshalb vollständig:
  Eingabedateien (Pfade), erwartetes Ergebnis, Ablageort, und was der Agent nicht tun darf.
  Ergebnisse früherer Schritte gibst du als Pfad oder als wörtliches Zitat weiter, nie als „siehe oben“.
- **Rufe jeden Agenten im Vordergrund auf** und warte auf sein Ergebnis, bevor du weitergehst.
- **Prüfe selbst nach**, statt der Meldung eines Agenten zu glauben:
  `.venv/bin/python -m pytest -q` und `.venv/bin/ruff check --no-cache`.
- **Halte an und frag mich**, wenn etwas nicht nach Plan läuft
  (siehe „Halt“ in den Schritten). Rate nicht, und repariere nichts selbst.
- Kurze Statuszeile nach jedem Schritt, z. B. `Schritt 3 fertig: 6 neue Tests, alle rot.`

## Schritt 0: Vorbereitung

1. Ist `$0` leer oder gibt es `docs/aufgaben/$0.md` nicht: Liste die Aufgaben aus „Stand“ auf,
   frag, welche gemeint ist, und hör auf.
2. Branch: Laut `.claude/CLAUDE.md` gehört jede Aufgabe auf einen eigenen Branch `feat/$0`
   (Kurzname aus dem Dateinamen). „Sauber“ heißt: `git status` zeigt keine Änderung außer
   der Aufgabendatei `docs/aufgaben/$0.md` selbst (neu oder geändert); sie wandert mit auf den Branch.
   - Auf `main` und sauber: lege den Branch mit `git switch -c feat/$0` an.
   - Schon auf `feat/$0`: bleib dort; die Aufgabe wird fortgesetzt.
   - Sonst (anderer Branch oder weitere Änderungen): **Halt**, nenne Branch und Änderungen,
     frag, wie es weitergeht.
3. Führe pytest und ruff einmal aus. Ist schon vorher etwas rot: **Halt** und melde es.

## Schritt 1: Planen

Gibt es `docs/plaene/$0.md` schon: **Halt**, frag, ob der vorhandene Plan gilt oder neu geplant wird.

Rufe den Agenten `architekt` auf. Auftrag:

> Erstelle einen Umsetzungsplan für die Aufgabe `docs/aufgaben/$0.md` im Ausgabeformat
> deiner Agent-Definition. Du änderst keine Dateien; gib den Plan als Antwort zurück.

Speichere die Antwort unverändert unter `docs/plaene/$0.md`.

## Schritt 2: Freigabe (Halt für Menschen)

Fasse den Plan in höchstens acht Zeilen zusammen: betroffene Dateien, neue Funktionen,
Anzahl Testfälle, und **alle Punkte aus „Risiken und offene Fragen“ wörtlich**.

Dann **WARTE auf mein OK**. Beende die Antwort mit der Frage, ob der Plan so umgesetzt werden soll.
Rufe vorher keinen weiteren Agenten auf.

- Ein OK ist nur eine Antwort von mir wie „ja“, „ok“, „passt“.
- Will ich Änderungen: rufe den `architekt` erneut auf, mit dem Pfad zum alten Plan und
  meinen Änderungswünschen wörtlich; speichere den neuen Plan unter demselben Pfad und frag erneut.

## Schritt 3: Tests zuerst

Rufe den Agenten `tester` auf. Auftrag:

> Schreibe die Tests nach dem Plan `docs/plaene/$0.md` zur Aufgabe `docs/aufgaben/$0.md`,
> genau mit den Testnamen aus dem Plan. Du änderst nichts unter `src/`. Führe danach
> `.venv/bin/python -m pytest` aus und bestätige, dass die neuen Tests rot sind und die
> bestehenden grün bleiben. Antworte im Ausgabeformat deiner Agent-Definition.

Prüfe danach selbst mit `.venv/bin/python -m pytest -q`:

- Die neuen Tests sind rot, und zwar wegen fehlender oder falscher Funktion
  (`ImportError`, `AttributeError`, falscher Wert), nicht wegen eines Fehlers im Test selbst.
- Alle Tests, die es vorher schon gab, sind grün.
- `git status` zeigt keine Änderung unter `src/`.

**Halt**, wenn ein neuer Test schon grün ist, aus dem falschen Grund rot ist, ein alter Test rot ist
oder der Tester Abweichungen vom Plan meldet.

## Schritt 4: Umsetzen

Rufe den Agenten `entwickler` auf. Auftrag:

> Setze den Plan `docs/plaene/$0.md` zur Aufgabe `docs/aufgaben/$0.md` um, bis
> `.venv/bin/python -m pytest` vollständig grün ist und `.venv/bin/ruff check` keinen Befund meldet.
> Du änderst nichts unter `tests/`; hältst du einen Test für falsch, meldest du ihn.
> Antworte im Ausgabeformat deiner Agent-Definition.

In einer zweiten Runde (aus Schritt 5) hängst du an: „Behebe diese Befunde der Stufe `kritisch`
aus `docs/reviews/$0.md`:“ und zitierst nur die kritischen Befunde mit `src/` wörtlich.

Prüfe danach selbst: pytest vollständig grün, `ruff check --no-cache` ohne Befund,
`git status` ohne Änderung unter `tests/`.

**Halt**, wenn etwas davon nicht stimmt oder der Entwickler „Vermutlich falsche Tests“ meldet.

## Schritt 5: Review

Rufe den Agenten `reviewer` auf. Auftrag:

> Prüfe die Änderungen für die Aufgabe `docs/aufgaben/$0.md` nach dem Plan `docs/plaene/$0.md`
> gegen `main` und das Arbeitsverzeichnis, einschließlich neuer, nicht verfolgter Dateien.
> Verwende `.venv/bin/ruff check --no-cache`. Gibt es `docs/reviews/$0.md` schon, nenne für jeden
> früheren Befund den Status (behoben / offen). Antworte im Ausgabeformat deiner Agent-Definition;
> du änderst keine Dateien.

Speichere den Befund unter `docs/reviews/$0.md`. Gibt es die Datei schon, hänge ihn als neue Runde an
(`---`, Überschrift `## Runde <n>`).

Werte die Zeile `kritisch: <n>, …` aus:

- **0 × `kritisch`:** weiter mit Schritt 6.
- **Mindestens ein `kritisch` in Runde 1:** zweite Runde. Befunde in `tests/` gehen an den `tester`
  (Auftrag wie Schritt 3, plus die Befunde wörtlich; er ändert nur die genannten Tests),
  Befunde in `src/` an den `entwickler` (Schritt 4). Danach erneut Schritt 5.
- **Mindestens ein `kritisch` in Runde 2:** **Halt.** Es gibt höchstens zwei Review-Runden.
  Liste die offenen kritischen Befunde auf und frag mich, wie es weitergeht.

`sollte` und `Kleinigkeit` lösen keine weitere Runde aus; sie kommen in die Zusammenfassung.

## Schritt 6: Doku

Rufe den Agenten `doku-schreiber` auf. Auftrag:

> Die Aufgabe `docs/aufgaben/$0.md` ist umgesetzt und vom Reviewer freigegeben
> (Befund: `docs/reviews/$0.md`). Ziehe `README.md` und `CHANGELOG.md` nach; Befehle und Ausgaben
> übernimmst du genau aus `src/haushaltsbuch/cli.py`. Du änderst nur diese zwei Dateien.

Prüfe mit `git status`, dass er nur `README.md` und `CHANGELOG.md` geändert hat.

## Schritt 7: Abschluss

1. Führe pytest und `ruff check --no-cache` ein letztes Mal aus.
2. Setze den Status in `docs/aufgaben/$0.md` auf „erledigt“: Gibt es eine Zeile `**Status:** …`,
   ändere sie; sonst füge `**Status:** erledigt` direkt unter der ersten Überschrift ein.
3. Fasse zusammen:
   - geänderte und neue Dateien (aus `git status`),
   - Tests: neue Tests, pytest gesamt, ruff,
   - Review-Runden und offene Befunde `sollte` / `Kleinigkeit`,
   - offene Punkte, z. B. Fragen aus dem Plan, die noch nicht geklärt sind.
4. Schlage `/commit` vor, führe es aber nicht aus. Kein `git add`, kein `git commit`, kein Push.
