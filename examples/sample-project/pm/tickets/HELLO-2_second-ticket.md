# HELLO-2: second ticket

- Status: open (2026-07-21 example content)
- Priority: normal
- Owner: (example)

## Goal

Show that the numbering table increments per prefix: `HELLO-1` already exists, so the injector will report "next is HELLO-3" when you ask about tickets.

## Quality contract

- Quality bar: PoC.

## DoD

- [ ] The injector hook produces a numbering table that lists `HELLO: existing 2 / max #2 -> next is HELLO-3` in the additionalContext block.

## Do not

- Renumber this file. It exists to occupy slot 2.
