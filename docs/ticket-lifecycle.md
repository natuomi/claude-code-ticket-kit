# Ticket lifecycle

## States

Only three states. No aliases, no emoji-only variants.

```
open  →  in-progress  →  done
```

`archived` is a physical move, not a state — see below.

## Status line format

Put the status line in the first ~10 lines of the ticket:

```
- ステータス: {state}（YYYY-MM-DD {optional note}）
```

Or in English:

```
- Status: {state} (YYYY-MM-DD {optional note})
```

## Transitions

| Trigger | Transition | Who | What to do |
|---------|------------|-----|------------|
| Ticket is filed | (new) → `open` | Whoever files it | Copy from `templates/ticket.md`. Default status is `open`. |
| Work is about to start | `open` → `in-progress` | The person or agent about to start | Edit the status line **before** you announce "I'll start". If you delegate to a sub-agent, update it before you send the delegation prompt. |
| DoD is fully checked + verified on the real thing | `in-progress` → `done` | Whoever completes | Tick every DoD box, then set the status to `done` with the completion date. |

## Physical archive

Once a ticket is `done` and you want it out of the active list, move the file into `pm/tickets/.archive/`. The injector and the write guard still count archived tickets for the numbering table — moving a done ticket **never rewinds `max`** or frees up a number.

## Anti-patterns

- Adding new status values ("blocked", "waiting", "review"). Use notes in the ticket body instead — the three-state machine is intentional.
- Silently changing the status without updating the date in the parenthesis.
- Announcing you've started work but leaving the status at `open`. That's the mode the write guard can't help with — it's on you (or your agent's rules) to update the line first.
- Rewriting historical status lines to "clean up" the record. Don't. The line is a fact of what was believed on that date.
