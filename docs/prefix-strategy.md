# Prefix strategy

## Rule

**Prefix = the product / app / distinct workstream name.**

- Good: `INVOICE`, `HELLO`, `SAMPLE`, a specific product codename you own.
- Also fine (built-in generic prefixes): `ORG`, `DEV`, `RES`, `MKT`, `SAL`.
- Banned outright (the write guard will deny these): `GAME`, `GAMES`, `WEB`, `APP`, `APPS`, `TOOL`, `TOOLS`, `JAVA`, `PYTHON`, `RUST`, `GO`, `UNITY`, `MOBILE`, `DESKTOP`, `FRONTEND`, `BACKEND`, `API`, `DEMO`, `TEST`, `MISC`, `ETC`, `PUZZLE`.

## Why the ban list exists

If you file the first ticket for a new game as `GAME-1`, the next game you start also wants to be `GAME-1`. Within a month you can't tell which ticket belongs to which product. Same story for language names (`JAVA-*` could be any Java project) and generic categories (`WEB-*` could be any web thing).

Product-name prefixes force the disambiguation up front, at the point where the cost is one word of typing.

## The `ORG`/`DEV`/`RES`/`MKT`/`SAL` exception

These five are pre-registered generic prefixes:

| Prefix | Meaning |
|--------|---------|
| `ORG`  | Cross-cutting organizational / process / tooling work |
| `DEV`  | General development tasks not tied to a specific product |
| `RES`  | Research / investigation tasks |
| `MKT`  | Marketing tasks |
| `SAL`  | Sales tasks |

They exist because not every ticket belongs to a shipped product. They pass the write guard and the injector shows them alongside product prefixes.

## Registering a new prefix

1. Add `pm/projects/{project-name}.md` describing the project (goal, milestones, chosen prefix).
2. Only then write your first `{PREFIX}-1_....md` ticket.

The write guard warns (but allows) if it sees a new prefix without a matching `pm/projects/*` file. It denies if the prefix is on the ban list.

## Renaming a prefix

If you rename a product / prefix (e.g. `FOO` → `BAR`):

- Rename ticket files and update cross-references.
- **Do not** rewrite historical decision / learning notes — those are records of what happened at that time.
- Record the rename in the project file so future readers can trace it.
