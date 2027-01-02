#!/usr/bin/env python3
"""SessionStart — load bounded prior context for pro-video-editor-skill.

Adapted for pro-video-editor-skill from affaan-m/ECC (MIT) session-start hook concept.
Arena does not run Claude Code hooks, so this script is invoked manually at session
start (see AGENTS.md). It prints, in one bounded pass:

  0. Permanent context ledger MEMORY.md (everything saved so far — user instruction 2027-01-02)
  1. Project identity (repo root + git remote, credentials stripped)
  2. Recent session summaries from ecc/memory/sessions/ (newest first)
  3. Top instincts (confidence >= threshold, max N) from ecc/memory/instincts/
  4. Recent handoffs from ecc/memory/handoffs/

Usage:
  python3 ecc/scripts/session-start.py          # default bounded boot (one pass)
  python3 ecc/scripts/session-start.py --full   # lift all caps for a deep read

Env:
  ECC_SESSION_START_CONTEXT=off   disable context loading (prints identity only)
  ECC_SESSION_START_MAX_CHARS=N   cap total output (default 24000)
  ECC_MEMORY_LEDGER_MAX_CHARS=N   cap MEMORY.md section (default 14000)
  ECC_INSTINCT_CONFIDENCE_MIN=F   min instinct confidence to show (default 0.7)
  ECC_INSTINCTS_MAX=N             max instincts to show (default 12)

Exit codes: 0 always (a memory problem must never block a session); diagnostics go to
stderr. Never prints secrets: summaries are user-written and scanned for known secret
shapes before printing; a hit is redacted, not printed.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LEDGER_FILE = REPO_ROOT / "MEMORY.md"
MEMORY_DIR = REPO_ROOT / "ecc" / "memory"
SESSIONS_DIR = MEMORY_DIR / "sessions"
HANDOFFS_DIR = MEMORY_DIR / "handoffs"
INSTINCTS_DIR = MEMORY_DIR / "instincts"

DEFAULT_MAX_CHARS = 24000
DEFAULT_LEDGER_MAX_CHARS = 14000
DEFAULT_CONFIDENCE_MIN = 0.7
DEFAULT_INSTINCTS_MAX = 12
MAX_SESSIONS_SHOWN = 3
MAX_HANDOFFS_SHOWN = 2
PER_FILE_CHARS = 3000

# Known secret shapes — a match is redacted, never printed (backstop, not a classifier).
SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"sk-proj-[A-Za-z0-9_-]{10,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{16,}"),
]


def redact(text: str) -> str:
    for pat in SECRET_PATTERNS:
        text = pat.sub("[REDACTED]", text)
    return text


def git_remote() -> str:
    try:
        out = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=REPO_ROOT, capture_output=True, text=True, timeout=10,
        )
        url = (out.stdout or "").strip()
        if out.returncode != 0 or not url:
            return "(no origin)"
        return re.sub(r"://[^@]+@", "://", url)
    except Exception:
        return "(unknown)"


def read_bounded(path: Path, limit: int) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return f"(unreadable: {exc})"
    text = redact(text).strip()
    if len(text) > limit:
        text = text[:limit].rstrip() + "\n… (truncated)"
    return text


def parse_instinct(path: Path):
    """Return (id, confidence, trigger, title) or None."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    front, body = parts[1], parts[2]
    meta = {}
    for line in front.splitlines():
        if ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip().strip('"').strip("'")
    try:
        confidence = float(meta.get("confidence", "0"))
    except ValueError:
        confidence = 0.0
    title = ""
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("# "):
            title = line[2:].strip()
            break
    return (meta.get("id", path.stem), confidence, meta.get("trigger", ""), title)


def collect_instincts():
    found = []
    if not INSTINCTS_DIR.is_dir():
        return found
    for path in sorted(INSTINCTS_DIR.rglob("*.md")):
        parsed = parse_instinct(path)
        if parsed:
            found.append(parsed)
    found.sort(key=lambda item: item[1], reverse=True)
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description="Load permanent + session memory in one pass.")
    ap.add_argument("--full", action="store_true", help="lift output caps (deep read)")
    args = ap.parse_args()

    cap = lambda env, default: (10 ** 9 if args.full else int(os.environ.get(env, default)))
    max_chars = cap("ECC_SESSION_START_MAX_CHARS", DEFAULT_MAX_CHARS)
    ledger_max = cap("ECC_MEMORY_LEDGER_MAX_CHARS", DEFAULT_LEDGER_MAX_CHARS)
    per_file = cap("ECC_SESSION_START_PER_FILE_CHARS", PER_FILE_CHARS)
    try:
        confidence_min = float(os.environ.get("ECC_INSTINCT_CONFIDENCE_MIN", DEFAULT_CONFIDENCE_MIN))
    except ValueError:
        confidence_min = DEFAULT_CONFIDENCE_MIN
    instincts_max = 10 ** 9 if args.full else int(os.environ.get("ECC_INSTINCTS_MAX", DEFAULT_INSTINCTS_MAX))
    max_sessions = 10 ** 9 if args.full else MAX_SESSIONS_SHOWN
    max_handoffs = 10 ** 9 if args.full else MAX_HANDOFFS_SHOWN

    sections = []
    sections.append(
        f"# Session context — pro-video-editor-skill\n"
        f"repo: {REPO_ROOT}\norigin: {git_remote()}\n"
        "protocol: this output is read ONCE at the start of every new chat, BEFORE any command.\n"
    )

    if os.environ.get("ECC_SESSION_START_CONTEXT", "").lower() in ("off", "0", "false"):
        sections.append("(context loading disabled via ECC_SESSION_START_CONTEXT=off)")
    else:
        # 0. Permanent ledger — everything the user has saved so far.
        if LEDGER_FILE.is_file():
            sections.append(
                "## Permanent ledger (MEMORY.md — read completely first)\n\n"
                + read_bounded(LEDGER_FILE, ledger_max)
            )
        else:
            sections.append("## Permanent ledger (MEMORY.md)\nMISSING — create it before proceeding.")

        # Recent session summaries, newest first.
        sessions = sorted(SESSIONS_DIR.glob("*.md"), reverse=True)[:max_sessions] \
            if SESSIONS_DIR.is_dir() else []
        if sessions:
            blocks = ["## Recent sessions"]
            for path in sessions:
                blocks.append(f"### {path.name}\n{read_bounded(path, per_file)}")
            sections.append("\n\n".join(blocks))

        # Top instincts.
        instincts = [i for i in collect_instincts() if i[1] >= confidence_min][:instincts_max]
        if instincts:
            lines = ["## Instincts (confidence ≥ %.1f)" % confidence_min]
            for inst_id, confidence, trigger, title in instincts:
                label = title or inst_id
                line = f"- **{label}** (id: {inst_id}, confidence: {confidence:.1f})"
                if trigger:
                    line += f" — trigger: {trigger}"
                lines.append(line)
            sections.append("\n".join(lines))

        # Recent handoffs.
        handoffs = sorted(HANDOFFS_DIR.glob("*.md"), reverse=True)[:max_handoffs] \
            if HANDOFFS_DIR.is_dir() else []
        if handoffs:
            blocks = ["## Recent handoffs"]
            for path in handoffs:
                blocks.append(f"### {path.name}\n{read_bounded(path, per_file)}")
            sections.append("\n\n".join(blocks))

        if not sessions and not instincts and not handoffs:
            sections.append("(no session memory yet)")

    output = "\n\n".join(sections)
    if len(output) > max_chars:
        output = output[:max_chars].rstrip() + "\n… (output capped — run with --full to read everything)"
    sys.stdout.write(output + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
