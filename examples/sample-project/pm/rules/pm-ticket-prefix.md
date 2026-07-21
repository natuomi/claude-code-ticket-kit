# Project-local prefix policy (example)

This file mirrors [`docs/prefix-strategy.md`](../../../../docs/prefix-strategy.md) in one page, so a contributor working inside this sample project can find the rules without leaving `pm/`.

## Rule

- Prefix is the **product / app name** for this workspace. Here we use `HELLO`.
- Category / language names are banned: `GAME`, `WEB`, `APP`, `TOOL`, `JAVA`, `PYTHON`, `RUST`, `GO`, `UNITY`, `MOBILE`, `DESKTOP`, `FRONTEND`, `BACKEND`, `API`, `DEMO`, `TEST`, `MISC`, `ETC`, `PUZZLE`.
- Generic cross-cutting prefixes are allowed: `ORG`, `DEV`, `RES`, `MKT`, `SAL`.
- File name shape: `{PREFIX}-{N}_{title}.md`. No infix tokens.
- Numbers never rewind, even after archiving.

## Files

- Project definitions: `pm/projects/*.md`
- Tickets: `pm/tickets/*.md`
- Archive: `pm/tickets/.archive/*.md`
