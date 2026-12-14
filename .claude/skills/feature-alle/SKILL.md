---
name: feature-alle
description: Arbeitet alle offenen Aufgaben aus docs/aufgaben/ nacheinander automatisch ab, je Aufgabe ein Branch und ein Pull Request
disable-model-invocation: true
allowed-tools: Bash(ls:*), Bash(grep:*), Bash(git status:*), Bash(git diff:*), Bash(git log:*), Bash(git branch:*), Bash(git switch:*), Bash(git fetch:*), Bash(git pull:*), Bash(git add:*), Bash(git commit:*), Bash(git push -u origin feat/*), Bash(git push origin feat/*), Bash(git push origin --delete feat/*), Bash(.venv/bin/python -m pytest:*), Bash(.venv/bin/ruff check:*), Bash(~/.local/bin/gh pr create:*), Bash(~/.local/bin/gh pr view:*), Bash(~/.local/bin/gh pr list:*)
---

Du arbeitest alle offenen Aufgaben aus `docs/aufgaben/` nacheinander ab, vollautomatisch,
ohne Rückfragen und ohne anzuhalten.

## Status der Aufgaben

!`grep -H "^\*\*Status:\*\*" docs/aufgaben/*.md`

!`ls docs/aufgaben`

## Offene Aufgaben bestimmen

Offen ist eine Aufgabe, wenn ihre Datei keine Zeile `**Status:** erledigt` und keine Zeile
`**Status:** in Arbeit …` hat und es für ihren Branch `feat/<aufgabe>` noch keinen PR gibt
(`~/.local/bin/gh pr list --head feat/<aufgabe> --state all`).
Arbeite sie in aufsteigender Nummernreihenfolge ab. Gibt es keine, sag das und hör auf.

## Ablauf je Aufgabe

1. Lies `.claude/skills/feature/SKILL.md` und führe alle Schritte 0 bis 9 genau so aus, wobei `$0` der
   Dateiname der Aufgabe ohne `.md` ist (z. B. `03-sicheres-speichern`). Alle Grundregeln von dort
   gelten, insbesondere: keine Rückfragen, kein Merge, Probleme führen zu einem Entwurfs-PR.
2. Die nächste Aufgabe baut auf dem Branch der vorherigen auf, solange deren PR nicht gemergt ist
   (Schritt 0.3 in `/feature`). So entsteht eine Kette gestapelter PRs, die in Nummernreihenfolge
   gemergt werden.
3. Hat eine Aufgabe Probleme, mach trotzdem mit der nächsten weiter. Die nächste Aufgabe baut dann auf
   dem Entwurfs-Branch auf; vermerke das in ihrer Problemliste („builds on draft #<n>“).
4. Nach jeder Aufgabe eine Statuszeile, z. B. `Aufgabe 03 fertig: PR #4 bereit.`

## Abschlussbericht

Antworte auf Deutsch mit einer Tabelle über alle bearbeiteten Aufgaben:

| Aufgabe | PR | Status (bereit / Entwurf) | Basis | Probleme |

Darunter:

- die Reihenfolge, in der die PRs gemergt werden müssen;
- alle automatisch getroffenen Entscheidungen, nach Aufgabe gruppiert, je ein Satz;
- der Hinweis, dass Entwurfs-PRs vor dem Merge nachgearbeitet werden müssen.
