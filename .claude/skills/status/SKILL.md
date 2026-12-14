---
name: status
description: Zeigt den aktuellen Projektstand mit offenen Aufgaben
disable-model-invocation: true
allowed-tools: Bash(git status:*), Bash(git log:*), Bash(ls:*)
---

## Git-Stand

!`git status --short`

## Letzte Commits

!`git log --oneline -5`

## Aufgaben

!`ls docs/aufgaben`

Fasse in höchstens fünf Zeilen zusammen: Was ist offen, was ist uncommittet,
was wäre der sinnvollste nächste Schritt?
