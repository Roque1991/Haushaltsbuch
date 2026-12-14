---
name: feature
description: Setzt eine Aufgabe aus docs/aufgaben/ mit dem Agententeam automatisch bis zum offenen Pull Request um
disable-model-invocation: true
argument-hint: "[aufgabe, z. B. 03-sicheres-speichern]"
allowed-tools: Bash(ls:*), Bash(git status:*), Bash(git diff:*), Bash(git log:*), Bash(git branch:*), Bash(git switch:*), Bash(git fetch:*), Bash(git pull:*), Bash(git add:*), Bash(git commit:*), Bash(git push -u origin feat/*), Bash(git push origin feat/*), Bash(git push origin --delete feat/*), Bash(.venv/bin/python -m pytest:*), Bash(.venv/bin/ruff check:*), Bash(~/.local/bin/gh pr create:*), Bash(~/.local/bin/gh pr view:*), Bash(~/.local/bin/gh pr list:*)
---

Du orchestrierst das Agententeam für die Aufgabe `docs/aufgaben/$0.md`, **vollautomatisch bis zum
offenen Pull Request**. Du schreibst selbst keinen Produktions- oder Testcode.

## Stand

!`git branch --show-current`

!`git status --short`

!`ls docs/aufgaben docs/plaene docs/reviews`

## Grundregeln

- **Keine Rückfragen, kein Anhalten.** Du stellst dem Nutzer keine Fragen und wartest auf nichts.
  Wo eine Entscheidung nötig ist, entscheidest du nach der Empfehlung des Architekten oder,
  wenn es keine gibt, nach der Variante, die die Projektregeln am wenigsten berührt.
- **Führe zwei Listen** während des ganzen Laufs:
  - **Entscheidungen:** jede automatisch getroffene Entscheidung, ein Satz mit Begründung.
  - **Probleme:** alles, was nicht wie vorgesehen geklappt hat (rote Tests, offene `kritisch`,
    vom Plan abweichende Tests, fremde Änderungen im Arbeitsverzeichnis).
  Beide Listen kommen in den PR-Text und in den Abschlussbericht.
- **Probleme halten den Ablauf nicht an.** Jeder Problemfall bekommt höchstens eine Korrekturrunde
  (siehe Schritte). Bleibt das Problem, kommt es auf die Liste und der Ablauf geht weiter.
  Gibt es am Ende mindestens ein Problem, wird der PR als **Entwurf** (`--draft`) geöffnet.
- **Jeder Agent sieht den Chat nicht.** Jeder Auftrag nennt vollständig: Projektwurzel, Eingabedateien,
  erwartetes Ergebnis, Ablageort und was der Agent nicht tun darf. Ergebnisse früherer Schritte
  gibst du als Pfad oder wörtliches Zitat weiter.
- **Rufe jeden Agenten im Vordergrund auf** und warte auf sein Ergebnis, bevor du weitergehst.
- **Prüfe selbst nach**, statt Meldungen zu glauben: `.venv/bin/python -m pytest -q` und
  `.venv/bin/ruff check --no-cache`.
- **Git:** Dateien nur einzeln mit `git add <pfad>`; nie `-A`, `.`, `commit -a`, `--amend`, `--force`,
  `reset`, `rebase`, nie nach `main` pushen. `git push` und `gh` stehen immer in eigenen Aufrufen.
  Kein Merge: den macht der Nutzer auf GitHub.
- Kurze Statuszeile nach jedem Schritt, z. B. `Schritt 3 fertig: 6 neue Tests, alle rot.`

## Schritt 0: Vorbereitung

1. Gibt es `docs/aufgaben/$0.md` nicht: Melde das mit der Liste aus „Stand“ und beende den Lauf
   (ohne Branch, ohne PR).
2. `git fetch --prune origin`. Lösche lokale `feat/`-Branches, die vollständig in `origin/main`
   enthalten sind, mit `git branch -d` (nie `-D`), und ihre Gegenstücke auf GitHub, falls noch
   vorhanden, mit `git push origin --delete feat/<name>`.
3. **Basis-Branch bestimmen:**
   - Gibt es einen Branch der vorherigen Aufgabe (nächstkleinere Nummer, `feat/<nr>-…`, lokal oder
     auf `origin`), der noch nicht in `origin/main` enthalten ist: Er ist die Basis
     (gestapelter PR). Notiere seinen PR (`~/.local/bin/gh pr list --head <branch>`).
   - Sonst ist `origin/main` die Basis.
4. **Branch `feat/$0`:** Existiert er schon, wechsle hinein und setze die Aufgabe fort.
   Sonst `git switch -c feat/$0 <basis>`.
5. **Arbeitsverzeichnis:** Nicht verfolgte Dateien unter `docs/aufgaben/` sind erlaubt und wandern mit.
   Andere uncommittete Änderungen: nicht anfassen, nie stagen, als Problem notieren.
6. Führe pytest und ruff einmal aus. Ist schon vorher etwas rot: als Problem notieren.

## Schritt 1: Planen

Gibt es `docs/plaene/$0.md` schon, nimm ihn (Entscheidung notieren) und geh zu Schritt 3.

Sonst rufe den Agenten `architekt` auf. Auftrag:

> Erstelle einen Umsetzungsplan für die Aufgabe `docs/aufgaben/$0.md` im Ausgabeformat deiner
> Agent-Definition. **Automatischer Ablauf:** Der Nutzer wird nicht gefragt. Entscheide jede offene
> Frage (auch die unter „Offene Fragen“ in der Aufgabendatei) selbst nach deiner Empfehlung und
> liste jede Entscheidung mit einem Satz Begründung unter `## Automatisch getroffene Entscheidungen`.
> Unter „Risiken und offene Fragen“ bleibt nur, was die Umsetzung nicht blockiert.
> Erfordert die Aufgabe eine Änderung an `docs/architektur.md` oder an einer Regeldatei unter
> `.claude/rules/`, gib die neuen Zeilen wörtlich in einem Abschnitt `## Änderung an docs/architektur.md`
> bzw. `## Änderung an .claude/rules/<datei>` an. Du änderst keine Dateien; gib nur den
> Plan zurück, beginnend mit `# Plan: …`.

Speichere die Antwort unverändert unter `docs/plaene/$0.md`.

## Schritt 2: Entscheidungen übernehmen (kein Halt)

Übernimm alle Punkte aus `## Automatisch getroffene Entscheidungen` in deine Liste **Entscheidungen**.
Kein Warten auf eine Freigabe.

## Schritt 3: Tests zuerst

Rufe den Agenten `tester` auf. Auftrag:

> Schreibe die Tests nach dem Plan `docs/plaene/$0.md` zur Aufgabe `docs/aufgaben/$0.md`,
> genau mit den Testnamen aus dem Plan. Du änderst nichts unter `src/` und nichts unter `docs/`.
> Führe danach `.venv/bin/python -m pytest` aus und bestätige, dass die neuen Tests rot sind und die
> bestehenden grün bleiben. Antworte im Ausgabeformat deiner Agent-Definition.

Prüfe danach selbst:

- Die neuen Tests sind rot wegen fehlender oder falscher Funktion (`ImportError`, `AttributeError`,
  falscher Wert, `SystemExit: 2` bei fehlendem Unterbefehl), nicht wegen eines Fehlers im Test.
- Alle Tests, die es vorher gab, sind grün. `git status` zeigt keine Änderung unter `src/`.

Ist ein neuer Test aus dem falschen Grund rot oder ein alter Test rot: **eine Korrekturrunde** mit dem
`tester`, die Befunde wörtlich im Auftrag. Bleibt es, als Problem notieren und weiter.
Ein neuer Test, der schon grün ist, ist nur dann in Ordnung, wenn der Plan ihn als Absicherung
vorsieht; sonst als Problem notieren und weiter.

## Schritt 4: Umsetzen

Rufe den Agenten `entwickler` auf. Auftrag:

> Setze den Plan `docs/plaene/$0.md` zur Aufgabe `docs/aufgaben/$0.md` um, bis
> `.venv/bin/python -m pytest` vollständig grün ist und `.venv/bin/ruff check --no-cache` keinen Befund
> meldet. Du änderst nichts unter `tests/` und nichts unter `docs/`; hältst du einen Test für falsch,
> meldest du ihn. Antworte im Ausgabeformat deiner Agent-Definition.

In einer Runde aus Schritt 5 hängst du an: „Behebe diese Befunde der Stufe `kritisch`
aus `docs/reviews/$0.md`:“ und zitierst die kritischen Befunde mit `src/` wörtlich.

Prüfe danach selbst: pytest vollständig grün, `ruff check --no-cache` ohne Befund, keine Änderung
unter `tests/` durch den Entwickler.

Ist etwas rot oder meldet der Entwickler „Vermutlich falsche Tests“: **eine Korrekturrunde**.
Gemeldete Tests prüft der `tester` gegen Plan und Aufgabe (Auftrag mit der Meldung wörtlich; er ändert
einen Test nur, wenn er dem Plan widerspricht). Danach noch einmal der `entwickler`.
Bleibt etwas rot, als Problem notieren und weiter.

## Schritt 5: Review

Rufe den Agenten `reviewer` auf. Auftrag:

> Prüfe die Änderungen für die Aufgabe `docs/aufgaben/$0.md` nach dem Plan `docs/plaene/$0.md`.
> Vergleiche gegen den Basis-Branch `<basis>` (`git diff <basis>...HEAD`) und das Arbeitsverzeichnis,
> einschließlich neuer, nicht verfolgter Dateien. Verwende `.venv/bin/ruff check --no-cache`.
> Gibt es `docs/reviews/$0.md` schon, nenne für jeden früheren Befund den Status (behoben / offen).
> Eine im Plan vorgesehene Änderung an `docs/architektur.md`, die noch fehlt, ist kein Befund; der
> Aufrufer überträgt sie danach. Antworte im Ausgabeformat deiner Agent-Definition, beginnend mit
> `# Review: …`; du änderst keine Dateien.

Speichere den Befund unter `docs/reviews/$0.md`. Gibt es die Datei schon, hänge ihn als neue Runde an
(`---`, Überschrift `## Runde <n>`).

Werte die Zeile `kritisch: <n>, …` aus:

- **0 × `kritisch`:** weiter mit Schritt 6.
- **Mindestens ein `kritisch` in Runde 1:** zweite Runde. Befunde in `tests/` gehen an den `tester`
  (Auftrag wie Schritt 3, plus die Befunde wörtlich; er ändert nur die genannten Tests),
  Befunde in `src/` an den `entwickler` (Schritt 4). Danach erneut Schritt 5.
- **Mindestens ein `kritisch` in Runde 2:** Es gibt keine dritte Runde. Jeder offene `kritisch`-Befund
  kommt wörtlich auf die Problemliste; weiter mit Schritt 6.

## Schritt 6: Doku

1. Enthält der Plan `## Änderung an docs/architektur.md` oder `## Änderung an .claude/rules/<datei>`,
   überträgst du diese Zeilen selbst wörtlich. Andere Dateien unter `.claude/` änderst du nie.
2. Rufe den Agenten `doku-schreiber` auf. Auftrag:

   > Die Aufgabe `docs/aufgaben/$0.md` ist umgesetzt (Review: `docs/reviews/$0.md`). Ziehe `README.md`
   > und `CHANGELOG.md` nach; Befehle und Ausgaben übernimmst du genau aus `src/haushaltsbuch/cli.py`
   > (und, falls vorhanden, `src/haushaltsbuch/web.py`). Du änderst nur diese zwei Dateien.

3. Prüfe mit `git status`, dass er nur `README.md` und `CHANGELOG.md` geändert hat.

## Schritt 7: Commit

1. Führe pytest und `ruff check --no-cache` ein letztes Mal aus; das Ergebnis kommt in den PR-Text.
   Ist etwas rot, als Problem notieren (falls noch nicht geschehen).
2. Status in `docs/aufgaben/$0.md`: ohne Probleme `**Status:** erledigt`, sonst
   `**Status:** in Arbeit (Entwurfs-PR, offene Probleme)`. Gibt es keine Status-Zeile, füge sie direkt
   unter der ersten Überschrift ein.
3. Stage einzeln genau die Dateien, die dieser Lauf geändert oder angelegt hat: unter `src/`, `tests/`,
   `docs/aufgaben/$0.md`, `docs/plaene/$0.md`, `docs/reviews/$0.md`, `docs/architektur.md`,
   `.claude/rules/*.md` (nur aus Schritt 6.1), `README.md`, `CHANGELOG.md`. Nie Dateien mit Geheimnissen (`.env`, `*.local.*`), nie fremde
   Änderungen aus Schritt 0, nie andere Aufgabendateien.
4. Commit mit englischer Nachricht: Betreff im Imperativ, höchstens 60 Zeichen, ohne Punkt, endet auf
   `(task <nr>)`; nach einer Leerzeile zwei bis vier Zeilen *was* und *warum*; als letzte Zeile nach
   einer Leerzeile `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
   Commit mit `git commit -m "<Betreff>" -m "<Text>" -m "Co-Authored-By: …"`.

## Schritt 8: Push und Pull Request

1. `git push -u origin feat/$0` (eigener Aufruf).
2. Gibt es für `feat/$0` schon einen PR (`~/.local/bin/gh pr list --head feat/$0`), reicht der Push.
3. Sonst `~/.local/bin/gh pr create --base main --head feat/$0 --title "<Betreff>" --body "<Text>"`,
   mit `--draft`, wenn die Problemliste nicht leer ist. Der Text ist englisch:
   - `## Summary`: was die Aufgabe bringt, in Stichpunkten.
   - `## Decisions made automatically`: die Liste **Entscheidungen**.
   - `## Problems`: die Liste **Probleme** (nur wenn nicht leer).
   - `## Review`: Anzahl Runden und `kritisch` / `sollte` / `Kleinigkeit`, Verweis auf `docs/reviews/$0.md`.
   - `## Merge order`: nur bei gestapeltem PR: „Builds on #<n>. Merge #<n> first.“
   - `## Test plan`: pytest- und ruff-Ergebnis.
   - Als letzte Zeile: `🤖 Generated with [Claude Code](https://claude.com/claude-code)`

## Schritt 9: Abschlussbericht

Antworte auf Deutsch, knapp:

- PR-Link, ob Entwurf oder bereit, Basis-Branch (bei gestapeltem PR: welcher PR zuerst gemergt werden muss).
- **Entscheidungen** und **Probleme** als Listen.
- Offene Befunde `sollte` / `Kleinigkeit` aus dem Review in einem Satz.
- Hinweis: Der Merge nach `main` ist Sache des Nutzers; danach räumt der nächste Lauf von `/feature`
  den gemergten Branch auf.
