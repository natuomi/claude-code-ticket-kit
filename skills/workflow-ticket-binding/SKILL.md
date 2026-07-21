---
name: workflow-ticket-binding
description: Preflight recipe to keep the Claude Code Workflow tool anchored to a real ticket ID. Applies whenever a Workflow is about to launch.
auto_trigger:
  - workflow
  - Workflow
  - orchestration
applies_to:
  - "*"
---

# workflow-ticket-binding

Claude Code's `Workflow` tool is powerful and expensive. It also amplifies whatever premise it starts with — if the premise is off (wrong file, wrong subsystem, wrong scope), sub-agents can spend a large token budget confidently going the wrong direction.

This skill is a small preflight discipline: **before** you launch a Workflow, anchor it to a real ticket ID and re-state the target in one line.

## Preconditions (all three required)

### 1. Ticket ID must appear in the Workflow input

The `script`, `scriptPath`, `name`, or `args` you pass to `Workflow` must contain a real ticket ID matching `[A-Z][A-Z0-9]*-\d+` at least once.

- Good: `script: "await agent('HELLO-3: implement the feature described in the DoD…');"`
- Good: `args: { ticketId: "HELLO-3", … }`
- Bad: `script` with no ticket ID anywhere

### 2. Paste the ticket skeleton into every agent prompt

Each `agent()` call must start with the four fields below, pasted directly into the prompt string (not "see the ticket file" — sub-agents have their own context, links don't cross):

```
Ticket: {TICKET-ID}
Goal: {one line from the "## Goal" section of the ticket}
DoD: {the DoD items this agent is responsible for}
Do not: {one line from the "## Do not" section}
```

### 3. Scope-creep escape hatch

If a sub-agent notices during execution that its task requires something outside the DoD (or that "Do not" list), it must stop and return an escalation object rather than expanding scope:

```
{
  escalation: {
    type: "scope-creep",
    reason: "…what was needed but wasn't in scope…",
    suggestedNewTicketId: "…"
  }
}
```

The Workflow caller then decides whether to file a new ticket.

## Preflight readback (do this before launching)

Before you actually run the Workflow, put the following three lines somewhere the human owner can see them and confirm:

| Field | Content |
|-------|---------|
| WHERE | The actual place / subsystem being changed. Must be confirmed by direct observation (read the file, run the thing) — not an educated guess. |
| WHAT  | The one-line goal from the ticket. |
| Not doing | The one-line "Do not" from the ticket. |

If WHERE isn't confirmed by direct observation, fix that **before** launching the Workflow. A wrong WHERE spends the whole Workflow budget in the wrong place, and no amount of clever sub-agent design can recover from that.

## Why this exists

Workflows fail expensively when they're launched against the wrong premise. The three checks above are cheap to run (seconds), catch the failure at the point where it costs least, and can be reinforced with a `PreToolUse` hook that denies `Workflow` calls when no ticket ID is present in the input.

## Related

- Ticket templates: `templates/ticket.md` in this kit
- Bug-response discipline: read data before you speculate — same principle applied to bugs
