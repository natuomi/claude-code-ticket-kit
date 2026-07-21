# Naming rules

## File name

```
{PREFIX}-{N}_{title}.md
```

Regex the write guard enforces:

```
^[A-Z][A-Z0-9]*-\d+_
```

- `PREFIX`: uppercase letters (may include digits after the first char). See [`prefix-strategy.md`](prefix-strategy.md).
- `N`: positive integer, unique within `PREFIX`.
- `title`: kebab-case-ish free text describing the ticket. Not enforced.

Examples:

- OK: `HELLO-1_first-ticket.md`
- OK: `INVOICE-42_add-pdf-export.md`
- NG: `hello-1_...md` (prefix must be uppercase)
- NG: `HELLO-ISSUE-3_...md` (infix token `ISSUE` is banned)
- NG: `HELLO-PHASE2_...md` (infix token `PHASE2` is banned)

## Numbering

- Each prefix gets its own counter starting at 1.
- Numbers are monotonically increasing and **never reused**, even if a ticket is archived.
- If you move a done ticket into `pm/tickets/.archive/`, the number is still occupied — the injector hook sums directory + archive so `max` never rewinds.

## Status field

Tickets carry a status line in the first ~10 lines:

```
- ステータス: open（YYYY-MM-DD）
```

Or in English:

```
- Status: open (YYYY-MM-DD)
```

Only three values: `open`, `in-progress`, `done`. See [`ticket-lifecycle.md`](ticket-lifecycle.md).

## Why these constraints

- Fixed regex means you can grep, sort, and index tickets without a parser.
- No infix tokens means one canonical order per prefix — no arguing over whether `MYAPP-3` or `MYAPP-ISSUE-3` is next.
- Product-name prefixes mean you can tell what a ticket is about at a glance and cross-project searches don't collide.
