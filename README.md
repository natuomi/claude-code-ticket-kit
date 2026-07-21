# claude-code-ticket-kit

Ticket ops kit for [Claude Code](https://docs.anthropic.com/en/docs/claude-code) — naming rules, hooks, templates, and a workflow skill.

If you run several projects through Claude Code and want to keep tickets consistent (no duplicate numbers, no `GAME-1` / `WEB-3` catch-all prefixes, no phase tokens sneaking into filenames), this kit gives you a small opinionated ruleset plus two physical guards implemented as Claude Code hooks.

## What you get

- **Naming rules** — product-name prefixes, simple `{PREFIX}-{N}` numbering, no infix tokens
- **A `UserPromptSubmit` hook** that injects the current numbering table into the model context whenever you say "ticket", so the model uses the correct next number instead of guessing
- **A `PreToolUse` Write hook** that denies ticket file writes with number collisions or banned prefixes
- **Markdown templates** for tickets, project files, and per-project STATUS
- **A workflow-ticket-binding skill** — a preflight recipe to keep Claude Code's `Workflow` tool anchored to a real ticket ID
- **A sample project** demonstrating the whole thing end-to-end

Nothing here talks to the network. Everything is local files and stdio hooks.

## Quickstart

1. Copy `hooks/`, `templates/`, `skills/` into your project (or a parent workspace).
2. Wire the two hooks in your `.claude/settings.json` — see [`settings.example.json`](settings.example.json).
3. Set `CLAUDE_PROJECT_DIR` to your workspace root (Claude Code sets this automatically when you launch it inside a project).
4. Create `pm/projects/` and `pm/tickets/` in your workspace.
5. Start Claude Code and say something like "起票して" or "add a ticket for X". The injector hook will show the current numbering table.

For a full walkthrough see [`examples/sample-project/`](examples/sample-project/).

## The rules (short version)

- Prefix is the **product / app name** (e.g. `INVOICE`, `MYAPP`, `HELLO`). Not `GAME`, `WEB`, `JAVA`, `PYTHON`, `RUST`, `UNITY`, `MOBILE`, `APP`, `TOOL` — those are banned and the write guard will deny them.
- Format is strictly `{PREFIX}-{N}_{title}.md`. No infix tokens like `MYAPP-ISSUE-31_...` or `MYAPP-PHASE3_...`.
- Numbers are simple monotonic counters per prefix, starting at 1. No gaps: archived tickets keep their number.
- One project = one `pm/projects/{name}.md`. Create it **before** you write the first ticket for that prefix.

See [`docs/naming-rules.md`](docs/naming-rules.md), [`docs/prefix-strategy.md`](docs/prefix-strategy.md), and [`docs/ticket-lifecycle.md`](docs/ticket-lifecycle.md) for detail.

## Requirements

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI
- Python 3.9+ (for the two hooks — they use stdlib only)

## Layout

```
claude-code-ticket-kit/
├── README.md
├── LICENSE                # MIT
├── SECURITY.md
├── .gitignore
├── settings.example.json  # .claude/settings.json snippet for hook wiring
├── docs/
│   ├── naming-rules.md
│   ├── prefix-strategy.md
│   └── ticket-lifecycle.md
├── hooks/
│   ├── ticket_context_injector.py   # UserPromptSubmit hook
│   └── ticket_write_guard.py        # PreToolUse Write hook
├── templates/
│   ├── ticket.md
│   ├── STATUS.md
│   └── project.md
├── skills/
│   └── workflow-ticket-binding/
│       └── SKILL.md
└── examples/
    └── sample-project/
        ├── .claude/settings.example.json
        └── pm/
            ├── projects/hello.md
            ├── tickets/HELLO-1_first-ticket.md
            ├── tickets/HELLO-2_second-ticket.md
            └── rules/pm-ticket-prefix.md
```

## License

MIT. See [`LICENSE`](LICENSE).

## References

Public projects and docs consulted while shaping this kit:

- [Claude Code hooks documentation](https://docs.anthropic.com/en/docs/claude-code/hooks)
- [awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code)
- [phuryn/pm-skills](https://github.com/phuryn/pm-skills)
