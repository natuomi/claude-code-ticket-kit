#!/usr/bin/env python3
"""ticket_write_guard.py — Claude Code PreToolUse(Write) hook.

Denies ticket file writes with:
  1. Number collisions inside the same prefix (existing file with the same
     `{PREFIX}-{N}` already exists somewhere under `pm/tickets/`).
  2. Banned prefixes (category / language / generic names — see
     docs/prefix-strategy.md).
  3. Malformed file names that do not match the strict
     `{PREFIX}-{N}_...` shape.

Warns (but allows) when:
  - A new prefix is used that has no matching `pm/projects/*` file.

Otherwise exits silently and allows the write.

Contract
--------
- Reads a JSON payload on stdin:
    {"tool_name": "Write", "tool_input": {"file_path": "...", "content": "..."}}
- On deny, prints:
    {"hookSpecificOutput":
        {"hookEventName": "PreToolUse",
         "permissionDecision": "deny",
         "permissionDecisionReason": "..."}}
- On warn+allow, prints the same shape with permissionDecision="allow".
- On any error, prints nothing (fail-open — never block the session).

Where does it look?
-------------------
Under `$CLAUDE_PROJECT_DIR/pm/tickets/` and `$CLAUDE_PROJECT_DIR/pm/projects/`.
If `CLAUDE_PROJECT_DIR` is unset, falls back to the current working directory.

Only stdlib is used.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Shared configuration (kept in sync with ticket_context_injector.py)
# ---------------------------------------------------------------------------

TICKET_NAME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]*)-(\d+)")
STRICT_DIR_NAME_RE = re.compile(r"[A-Z][A-Z0-9]*-\d+$")

BANNED_PREFIXES = frozenset(
    {
        "GAME", "GAMES", "WEB", "APP", "APPS", "TOOL", "TOOLS",
        "JAVA", "PYTHON", "RUST", "GO", "UNITY",
        "MOBILE", "DESKTOP", "FRONTEND", "BACKEND", "API",
        "DEMO", "TEST", "MISC", "ETC", "PUZZLE",
    }
)

ALLOWED_GENERIC = frozenset({"ORG", "DEV", "RES", "MKT", "SAL"})

ARCHIVE_DIRNAME = ".archive"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _read_stdin_json() -> dict:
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
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    return Path.cwd()


def _parse_ticket_name(fname: str) -> tuple[str, int] | None:
    m = TICKET_NAME_RE.match(fname)
    if not m:
        return None
    return m.group(1).upper(), int(m.group(2))


def _is_banned_prefix(prefix: str) -> bool:
    return prefix in BANNED_PREFIXES and prefix not in ALLOWED_GENERIC


def _is_generic_prefix(prefix: str) -> bool:
    return prefix in ALLOWED_GENERIC


def _read_md_names(directory: Path) -> list[str]:
    try:
        if not directory.is_dir():
            return []
        return [
            entry.name
            for entry in directory.iterdir()
            if entry.is_file() and entry.name.endswith(".md")
        ]
    except OSError:
        return []


def _collect_ticket_names(tickets_dir: Path) -> list[str]:
    """Return ticket .md basenames across direct dir + PREFIX-N subdir + archive."""
    names: list[str] = []

    for name in _read_md_names(tickets_dir):
        names.append(name)

    try:
        for sub in tickets_dir.iterdir():
            if not sub.is_dir():
                continue
            if sub.name == ARCHIVE_DIRNAME:
                continue
            if not STRICT_DIR_NAME_RE.fullmatch(sub.name):
                continue
            dir_parsed = _parse_ticket_name(sub.name)
            if not dir_parsed:
                continue
            for name in _read_md_names(sub):
                file_parsed = _parse_ticket_name(name)
                if not file_parsed:
                    continue
                if file_parsed != dir_parsed:
                    continue
                names.append(name)
    except OSError:
        pass

    for name in _read_md_names(tickets_dir / ARCHIVE_DIRNAME):
        names.append(name)

    # Deduplicate preserving order.
    seen: set[str] = set()
    unique: list[str] = []
    for n in names:
        if n in seen:
            continue
        seen.add(n)
        unique.append(n)
    return unique


def _emit(decision: str, reason: str) -> None:
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": reason,
                }
            }
        )
    )


def _existing_paths_with_basename(root: Path, target: str) -> bool:
    """True if any file directly under `root`, its PREFIX-N subdirs, or its
    archive has the same basename."""
    if (root / target).exists():
        return True
    try:
        for sub in root.iterdir():
            if sub.is_dir() and sub.name != ARCHIVE_DIRNAME and STRICT_DIR_NAME_RE.fullmatch(sub.name):
                if (sub / target).exists():
                    return True
    except OSError:
        pass
    if (root / ARCHIVE_DIRNAME / target).exists():
        return True
    return False


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> int:
    try:
        payload = _read_stdin_json()

        if payload.get("tool_name") != "Write":
            return 0

        tool_input = payload.get("tool_input") or {}
        file_path = str(tool_input.get("file_path") or "")
        if not file_path:
            return 0

        # Normalize path separators for the "pm/tickets" check.
        norm = file_path.replace("\\", "/")
        if "/pm/tickets/" not in norm:
            return 0

        # Basename
        fname = norm.rsplit("/", 1)[-1]
        if not fname.endswith(".md"):
            return 0

        project_root = _project_root()
        tickets_dir = project_root / "pm" / "tickets"
        projects_dir = project_root / "pm" / "projects"

        # If we can locate the actual pm/tickets root by matching the "/pm/tickets/"
        # prefix in the path, prefer that (handles workspaces where the write is
        # to a different pm/tickets than $CLAUDE_PROJECT_DIR).
        idx = norm.find("/pm/tickets/")
        derived_root = Path(norm[: idx + len("/pm/tickets/")].rstrip("/"))
        if derived_root.exists():
            tickets_dir = derived_root
            projects_dir = derived_root.parent / "projects"

        # Auxiliary files inside PREFIX-N subdirectories are allowed as-is.
        rel = norm.split("/pm/tickets/", 1)[1]
        rel_parts = [p for p in rel.split("/") if p]
        if len(rel_parts) > 1:
            folder = rel_parts[0]
            if STRICT_DIR_NAME_RE.fullmatch(folder) and not _parse_ticket_name(fname):
                return 0

        # Existing ticket file (update, not new file) is allowed.
        if _existing_paths_with_basename(tickets_dir, fname):
            return 0

        # New ticket: enforce name shape.
        parsed = _parse_ticket_name(fname)
        if not parsed:
            _emit(
                "deny",
                (
                    f'File name "{fname}" does not match the required shape. '
                    "Use {PREFIX}-{N}_{title}.md — for example HELLO-1_first-ticket.md. "
                    "Infix tokens like ISSUE-N or PHASE2 are not allowed. "
                    "See docs/naming-rules.md."
                ),
            )
            return 0

        prefix, num = parsed

        # Banned prefix check.
        if _is_banned_prefix(prefix):
            _emit(
                "deny",
                (
                    f'Prefix "{prefix}" is a banned category / language / generic name. '
                    "Use a product-name-based prefix instead (e.g. HELLO, INVOICE, MYAPP). "
                    "See docs/prefix-strategy.md for the full list."
                ),
            )
            return 0

        # Build the numbering table to detect collisions.
        all_names = _collect_ticket_names(tickets_dir)
        prefix_state: dict[str, dict] = {}
        for existing in all_names:
            p_parsed = _parse_ticket_name(existing)
            if not p_parsed:
                continue
            p, n = p_parsed
            row = prefix_state.setdefault(
                p, {"max": 0, "nums": set(), "samples": []}
            )
            row["nums"].add(n)
            if n > row["max"]:
                row["max"] = n
            if n == num:
                row["samples"].append(existing)

        known = prefix_state.get(prefix)
        if known and num in known["nums"]:
            samples = ", ".join(known["samples"])
            nxt = known["max"] + 1
            _emit(
                "deny",
                (
                    f"Number collision: {prefix}-{num} already exists ({samples}). "
                    f"The next number for this prefix is {prefix}-{nxt}. "
                    f"Rename the file to {prefix}-{nxt}_... to proceed."
                ),
            )
            return 0

        # New prefix without a matching projects file: warn, do not block.
        if not known and not _is_generic_prefix(prefix):
            try:
                if projects_dir.is_dir():
                    lower = prefix.lower()
                    project_files = [p.name for p in projects_dir.iterdir() if p.is_file()]
                    has_project = any(lower in f.lower() for f in project_files)
                else:
                    has_project = False
            except OSError:
                has_project = False

            if not has_project:
                _emit(
                    "allow",
                    (
                        f'New prefix "{prefix}" — allowing this write, but there is no matching '
                        f"pm/projects/{prefix.lower()}.md file. "
                        "Consider creating the project file first (see docs/prefix-strategy.md)."
                    ),
                )
                return 0

        # No violations — allow silently.
        return 0
    except Exception as exc:  # noqa: BLE001 — fail open
        sys.stderr.write(f"ticket_write_guard: {exc}\n")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
