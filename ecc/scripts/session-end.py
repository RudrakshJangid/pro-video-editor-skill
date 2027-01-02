#!/usr/bin/env python3
"""SessionEnd — persist a bounded session summary for the next session.

Adapted for pro-video-editor-skill from affaan-m/ECC (MIT) session-end hook concept.
Arena does not run Claude Code hooks, so this is invoked manually (see AGENTS.md).

Writes ecc/memory/sessions/<date>-<short-id>.md containing: objective and current
state, evidence gathered and gates run, files involved, remaining work, and the
next concrete action. Never writes secrets; known secret shapes are redacted before
the file is created. Also appends a compact event line to ecc/memory/sessions/log.jsonl
for instinct-cli-compatible history.

Usage:
  python3 ecc/scripts/session-end.py --summary "what was done, what was learned"
  python3 ecc/scripts/session-end.py --summary "..." --title "reference-match pass"
  python3 ecc/scripts/session-end.py --summary "..." --instinct "id|trigger|action|0.8"

All arguments are optional; --summary defaults to a short "session ended" marker.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MEMORY_DIR = REPO_ROOT / "ecc" / "memory"
SESSIONS_DIR = MEMORY_DIR / "sessions"
INSTINCTS_DIR = MEMORY_DIR / "instincts"
MAX_SUMMARY_CHARS = 6000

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


def short_id(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:6]


def _project_instincts_dir() -> Path | None:
    """Ask the upstream instincts CLI's detect_project() for this repo's project dir."""
    code = (
        "import importlib.util, os, sys; "
        "p = sys.argv[1]; "
        "os.environ['CLV2_HOMUNCULUS_DIR'] = sys.argv[2]; "
        "os.environ['CLV2_SKIP_PYTHON_EOL_NOTICE'] = '1'; "
        "spec = importlib.util.spec_from_file_location('instinct_cli', p); "
        "mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); "
        "print(mod.detect_project()['instincts_personal'])"
    )
    try:
        out = subprocess.run(
            [sys.executable, "-c", code, str(REPO_ROOT / "ecc/scripts/instinct-cli.py"),
             str(INSTINCTS_DIR)],
            cwd=REPO_ROOT, capture_output=True, text=True, timeout=30,
        )
        path = Path(out.stdout.strip())
        if out.returncode == 0 and path.is_absolute():
            return path
    except Exception as exc:
        print(f"[session-end] project instinct dir lookup failed: {exc}", file=sys.stderr)
    return None


def write_instinct(spec: str) -> Path | None:
    """Write an atomic project-scoped instinct from 'id|trigger|action|confidence'."""
    try:
        inst_id, trigger, action, conf = spec.split("|", 3)
        confidence = max(0.3, min(0.9, float(conf)))
    except (ValueError, TypeError):
        print("[session-end] ignoring malformed --instinct (expected id|trigger|action|0.3-0.9)", file=sys.stderr)
        return None
    safe_id = re.sub(r"[^a-z0-9-]+", "-", inst_id.strip().lower()).strip("-")
    if not safe_id:
        return None
    target_dir = _project_instincts_dir() or (INSTINCTS_DIR / "instincts" / "personal")
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{safe_id}.md"
    content = (
        "---\n"
        f"id: {safe_id}\n"
        f"trigger: \"{redact(trigger.strip())}\"\n"
        f"confidence: {confidence:.1f}\n"
        "domain: \"video-editing\"\n"
        "source: \"session-learning\"\n"
        "scope: project\n"
        "---\n\n"
        f"# {safe_id}\n\n"
        "## Action\n"
        f"{redact(action.strip())}\n\n"
        "## Evidence\n"
        "- Captured from a session summary; verify against RULES.md and the gates before relying on it.\n"
    )
    path.write_text(content, encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Persist a bounded session summary.")
    parser.add_argument("--summary", default="Session ended (no summary supplied).")
    parser.add_argument("--title", default="")
    parser.add_argument("--instinct", action="append", default=[],
                        help="Atomic instinct: id|trigger|action|confidence (repeatable)")
    args = parser.parse_args()

    summary = redact(args.summary.strip())[:MAX_SUMMARY_CHARS]
    if not summary:
        summary = "Session ended (empty summary)."
    title = redact(args.title.strip()) if args.title else "Session summary"
    now = dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    date = now.strftime("%Y-%m-%d")
    tag = short_id(stamp, summary[:200])
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    path = SESSIONS_DIR / f"{date}-{tag}.md"

    body = (
        f"# {title}\n\n"
        f"- recorded: {stamp}\n"
        f"- workspace: pro-video-editor-skill\n\n"
        "## Summary\n\n"
        f"{summary}\n\n"
        "## Verification / evidence\n"
        "- Gates run and their exact results (if any): see summary above.\n"
        "- Verified results and intents are kept separate; never write secrets here.\n"
    )
    path.write_text(body, encoding="utf-8")

    # Compact JSONL event for instinct tooling / history.
    event = {
        "type": "session-end",
        "timestamp": stamp,
        "summary_file": str(path.relative_to(REPO_ROOT)),
        "chars": len(summary),
    }
    with (SESSIONS_DIR / "events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    for spec in args.instinct:
        written = write_instinct(spec)
        if written:
            print(f"[session-end] instinct saved: {written.relative_to(REPO_ROOT)}")

    print(f"[session-end] saved: {path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
