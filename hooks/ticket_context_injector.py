#!/usr/bin/env python3
"""ticket_context_injector.py — Claude Code UserPromptSubmit hook.

Detects ticket-related phrasing in the user prompt and injects the current
ticket numbering table into the model context so the model uses the correct
next number instead of guessing.

Contract
--------
- Reads a JSON payload on stdin: `{"prompt": "...", ...}`.
- If the prompt does not look ticket-related, exits 0 silently.
- Otherwise prints a JSON object to stdout:
    {
      "hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": "..."
      }
    }
- On any error, prints nothing (and exits 0), so a failing hook never blocks
  the session.

Where does it look?
-------------------
Under `$CLAUDE_PROJECT_DIR/pm/tickets/`. Claude Code sets `CLAUDE_PROJECT_DIR`
when it launches inside a project. If it is unset, we fall back to `pm/tickets`
relative to the current working directory.

The scan is intentionally shallow:
  - `pm/tickets/*.md`                     (active)
  - `pm/tickets/{PREFIX}-{N}/{PREFIX}-{N}_*.md` (one-level subdir bundle)
  - `pm/tickets/.archive/*.md`            (archived — counted for numbering)

This is a Python port of a hook used in the author's private workflow.
Only stdlib is used.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# The regex is deliberately narrow. See docs/naming-rules.md.
TICKET_NAME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]*)-(\d+)")

# Trigger phrases (JP + EN). If none of these appear in the prompt, we exit.
TRIGGER_RE = re.compile(
    r"(チケット|チケ|起票|起案|採番|発番|ticket|numbering)",
    re.IGNORECASE,
)

# Prefixes that are known-bad (category / language / generic names).
BANNED_PREFIXES = frozenset(
    {
        "GAME", "GAMES", "WEB", "APP", "APPS", "TOOL", "TOOLS",
        "JAVA", "PYTHON", "RUST", "GO", "UNITY",
        "MOBILE", "DESKTOP", "FRONTEND", "BACKEND", "API",
        "DEMO", "TEST", "MISC", "ETC", "PUZZLE",
    }
)

# Prefixes that are pre-registered cross-cutting generics.
ALLOWED_GENERIC = frozenset({"ORG", "DEV", "RES", "MKT", "SAL"})

ARCHIVE_DIRNAME = ".archive"
# stdin is trusted (Claude Code pipes a small JSON payload), so no read timeout.


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _read_stdin_json() -> dict:
    """Read a JSON object from stdin. Returns {} on any failure."""
    try:
        raw = sys.stdin.read()
    except Exception:
        return {}
    if not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _project_root() -> Path:
    """Return the project root Claude Code told us about, else cwd."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    return Path.cwd()


def _tickets_dir() -> Path:
    return _project_root() / "pm" / "tickets"


def _parse_ticket_name(fname: str) -> tuple[str, int] | None:
    m = TICKET_NAME_RE.match(fname)
    if not m:
        return None
    return m.group(1).upper(), int(m.group(2))


def _read_md_names(directory: Path) -> list[str]:
    """Return .md file names in ``directory``. Never raises."""
    try:
        if not directory.is_dir():
            return []
        return sorted(
            entry.name
            for entry in directory.iterdir()
            if entry.is_file() and entry.name.endswith(".md")
        )
    except OSError:
        return []


def _collect_subdir_bundle_tickets(tickets_dir: Path) -> list[tuple[str, Path]]:
    """Look one level down into subdirs shaped like `{PREFIX}-{N}/` and pick up
    only the sibling `{PREFIX}-{N}_*.md` file inside.

    Non-matching folders (`notes`, `artifacts`, `HELLO-1-workspace`, ...)
    are skipped.
    """
    results: list[tuple[str, Path]] = []
    try:
        if not tickets_dir.is_dir():
            return results
        for sub in tickets_dir.iterdir():
            if not sub.is_dir():
                continue
            if sub.name == ARCHIVE_DIRNAME:
                continue
            dir_parsed = _parse_ticket_name(sub.name)
            if not dir_parsed:
                continue
            # Require the folder name to match the strict PREFIX-N shape
            # exactly (rejects `HELLO-1-workspace` which would otherwise parse
            # as prefix=HELLO num=1).
            if not re.fullmatch(r"[A-Z][A-Z0-9]*-\d+", sub.name):
                continue
            for name in _read_md_names(sub):
                file_parsed = _parse_ticket_name(name)
                if not file_parsed:
                    continue
                if file_parsed != dir_parsed:
                    continue
                results.append((name, sub / name))
    except OSError:
        pass
    return results


def _collect_all_ticket_names(tickets_dir: Path) -> tuple[list[str], int, int]:
    """Return (all_names, active_count, archived_count).

    ``all_names`` deduplicates by basename across active + archived directories.
    """
    active_top = [(n, tickets_dir / n) for n in _read_md_names(tickets_dir)]
    active_sub = _collect_subdir_bundle_tickets(tickets_dir)
    archived = [
        (n, tickets_dir / ARCHIVE_DIRNAME / n)
        for n in _read_md_names(tickets_dir / ARCHIVE_DIRNAME)
    ]

    active_count = len(active_top) + len(active_sub)
    archived_count = len(archived)

    seen: set[str] = set()
    all_names: list[str] = []
    for name, _path in active_top + active_sub + archived:
        if name in seen:
            continue
        seen.add(name)
        all_names.append(name)

    return all_names, active_count, archived_count


def _build_prefix_table(all_names: list[str]) -> tuple[dict[str, dict], int]:
    """Return ({prefix: {"max": N, "count": M}}, grandfathered_count)."""
    table: dict[str, dict] = {}
    grandfathered = 0
    for fname in all_names:
        parsed = _parse_ticket_name(fname)
        if not parsed:
            grandfathered += 1
            continue
        prefix, num = parsed
        row = table.setdefault(prefix, {"max": 0, "count": 0})
        row["count"] += 1
        if num > row["max"]:
            row["max"] = num
    return table, grandfathered


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _build_context(tickets_dir: Path) -> str | None:
    """Build the additionalContext string, or None if there's nothing to say."""
    all_names, active_count, archived_count = _collect_all_ticket_names(tickets_dir)
    total = len(all_names)

    table, grandfathered = _build_prefix_table(all_names)

    if total == 0 and not table:
        # Fresh workspace: still helpful to remind about the rules.
        rows_line = "  (no tickets yet)"
    else:
        rows = sorted(table.items(), key=lambda kv: kv[1]["count"], reverse=True)
        rows_line = "\n".join(
            f"  {prefix}: existing {row['count']} / max #{row['max']}"
            f" -> next is {prefix}-{row['max'] + 1}"
            for prefix, row in rows
        ) or "  (no matching prefixes)"

    banned_hint = ", ".join(sorted(BANNED_PREFIXES))
    generic_hint = ", ".join(sorted(ALLOWED_GENERIC))

    lines = [
        "[ticket-context-injector] Ticket-related phrasing detected. Use the real numbering below before filing.",
        "",
        f"Total: {total} files (active {active_count} / archived {archived_count}) across {len(table)} prefixes.",
        (
            f"Note: {grandfathered} files do not match the strict "
            f"{{PREFIX}}-{{N}} shape and are grandfathered (excluded from numbering)."
            if grandfathered
            else ""
        ),
        "",
        "Prefix numbering table (use the 'next' number verbatim; do not guess):",
        rows_line,
        "",
        "Naming rules (see docs/naming-rules.md):",
        "  1) PREFIX is a product / app name. Category / language / generic names are banned:",
        f"     {banned_hint}",
        f"  2) Pre-registered generic prefixes: {generic_hint}",
        "  3) File name format: {PREFIX}-{N}_{title}.md (regex ^[A-Z][A-Z0-9]*-\\d+_)",
        "  4) Numbers never rewind, even after archiving. No infix tokens (ISSUE-N / PHASE2 / etc.).",
        "",
        "The write guard (PreToolUse Write hook) will physically deny colliding numbers and banned prefixes.",
    ]
    return "\n".join(line for line in lines if line != "")


def main() -> int:
    payload = _read_stdin_json()
    prompt = str(payload.get("prompt", ""))

    if not TRIGGER_RE.search(prompt):
        return 0

    try:
        tickets_dir = _tickets_dir()
        context = _build_context(tickets_dir)
        if not context:
            return 0

        sys.stdout.write(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "UserPromptSubmit",
                        "additionalContext": context,
                    }
                }
            )
        )
        return 0
    except Exception as exc:  # noqa: BLE001 — fail open
        sys.stderr.write(f"ticket_context_injector: {exc}\n")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
