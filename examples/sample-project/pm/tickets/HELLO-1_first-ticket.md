# HELLO-1: first ticket

- Status: done (2026-07-21 example content)
- Priority: normal
- Owner: (example)

## Goal

Show that a ticket file with a product-name prefix and a plain numeric ID is exactly what the write guard is happy to see.

## Quality contract

- Quality bar: PoC (this ticket is demonstration content).

## DoD (Definition of Done)

- [x] File exists at `pm/tickets/HELLO-1_first-ticket.md`.
- [x] Status line uses one of `open` / `in-progress` / `done`.

## Do not

- Rewrite historical demo tickets to change what this example shows.

## Notes

If you try to `Write` another file at this path, the write guard will short-circuit and allow it (same basename = update). If you try to `Write` `HELLO-1_something-else.md`, the guard denies it as a number collision and suggests `HELLO-3`.
