---
name: commit
description: Schlägt aus dem aktuellen Diff eine englische Commit-Nachricht vor und committet erst nach ausdrücklichem OK des Nutzers.
disable-model-invocation: true
argument-hint: "[optionaler Hinweis zum Inhalt des Commits]"
allowed-tools: Bash(git add:*), Bash(git diff:*), Bash(git commit:*)
---

## Stand

!`git status --short`

## Diff (gestaged und nicht gestaged)

!`git diff HEAD --stat`

!`git diff HEAD`

## Letzte Commits

!`git log --oneline -5`

## Hinweis des Nutzers

$ARGUMENTS

## Ablauf

1. **Vorschlag, noch kein Commit.** Schlage anhand des Diffs vor:
   - welche Dateien in den Commit gehören (Liste mit Pfaden) und welche nicht, mit kurzem Grund;
   - eine Commit-Nachricht auf Englisch: erste Zeile höchstens 60 Zeichen, im Imperativ („Add monthly expense report“), ohne Punkt; nach einer Leerzeile zwei bis vier Zeilen, *was* sich geändert hat und *warum*;
   - als letzte Zeile der Nachricht, nach einer Leerzeile: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
2. **Auf OK warten.** Beende die Antwort mit der Frage, ob du mit diesen Dateien und dieser Nachricht committen sollst. Führe vorher weder `git add` noch `git commit` aus.
3. **Erst nach OK committen.** Ein OK ist nur eine Antwort des Nutzers wie „ja“, „ok“, „passt“. Ändert er Nachricht oder Dateiliste, legst du den geänderten Vorschlag erneut vor und wartest wieder.
   - Vor dem Commit `.venv/bin/python -m pytest` und `.venv/bin/ruff check` ausführen. Ist etwas rot, nicht committen, sondern melden.
   - Dateien einzeln mit `git add <pfad>` hinzufügen.
   - Committen mit `git commit -m "<Betreff>" -m "<Text>" -m "Co-Authored-By: …"`.
   - Danach `git log --oneline -1` zeigen.

## Grenzen

- Nie `git add -A`, `git add .` oder `git commit -a`.
- Nie Dateien mit Geheimnissen committen, z. B. `.env`, `.claude/.env`, `*.local.*`. Liegen sie im Diff, weise darauf hin.
- Nie `git push`, `--amend`, `--no-verify`, `reset` oder `rebase`.
- Gibt es keine Änderungen, sag das und hör auf.
