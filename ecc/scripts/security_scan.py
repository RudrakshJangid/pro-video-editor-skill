#!/usr/bin/env python3
"""Redacted secret scan for pro-video-editor-skill (ECC security habit).

Adapted for pro-video-editor-skill from affaan-m/ECC `security-review` + `security-scan`
(MIT). Reports **file:line only** and `[REDACTED]` — it never prints the matched text,
so a real key cannot leak into logs or chat.

Distinguishes:
  - HIGH (exit 1): high-confidencesecret-shaped literals in tracked files
  - INFO (exit 0): public write-only telemetry project keys (`phc_...`), noted for awareness
  - Ignored: documentation placeholders (`xxxx`, `..._HERE`, `your_key`, `.env.example`),
             and this script's own pattern definitions

Also verifies that sensitive local paths are gitignored.

Usage:
  python3 ecc/scripts/security_scan.py [--quiet] [--json]
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SELF_FILES = {
    "ecc/scripts/security_scan.py",
    "ecc/scripts/security-scan.sh",
    "ecc/scripts/session-start.py",
    "ecc/scripts/session-end.py",
    "ecc/skills/security-review/SKILL.md",
    "ecc/README.md",
}

# High-confidence secret shapes (PCRE-free Python regex).
HIGH_PATTERNS = [
    re.compile(r"sk-(?!proj-)[A-Za-z0-9]{24,}(?![\w-])"),
    re.compile(r"sk-proj-[A-Za-z0-9_-]{24,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{24,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ASIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i:api[_-]?key|password|token)[ \t]*[:=][ \t]*['\"]?[A-Za-z0-9_-]{16,}"),
]

# Public, write-only analytics project keys: informational, not a credential.
INFO_PATTERNS = [
    re.compile(r"phc_[A-Za-z0-9]{32,}"),
]

PLACEHOLDER = re.compile(r"(?i)^(?:x+|0+|your|changeme|replace|dummy|example|test|sample|placeholder|here)|(?:_here|_example|xxxx|dummy|placeholder)$")


def is_placeholder(token: str) -> bool:
    letters = re.sub(r"[^A-Za-z]", "", token)
    if len(set(letters.lower())) <= 2:       # sk-xxxx..., ghp_xxxx...
        return True
    return bool(PLACEHOLDER.search(token))


def scan() -> tuple[list[dict], list[dict], list[str]]:
    try:
        files = subprocess.check_output(["git", "ls-files"], cwd=REPO_ROOT, text=True).splitlines()
    except subprocess.CalledProcessError as exc:
        return [], [], [f"git ls-files failed: {exc}"]

    highs, infos = [], []
    for rel in files:
        if rel in SELF_FILES or rel.endswith(".env.example") or ".env.example" in rel:
            continue
        path = REPO_ROOT / rel
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            for pat in HIGH_PATTERNS:
                for match in pat.finditer(line):
                    token = match.group()
                    if pat.pattern.startswith("(?i:api") is False and is_placeholder(token):
                        continue
                    if pat.pattern.startswith("(?i:api"):
                        value = token.split("=", 1)[-1].strip().strip('"\'')
                        if is_placeholder(value) or value.startswith("phc_"):
                            continue  # placeholder, or public write-only telemetry key
                    highs.append({"file": rel, "line": lineno, "kind": "HIGH", "match": "[REDACTED]"})
            for pat in INFO_PATTERNS:
                for match in pat.finditer(line):
                    if is_placeholder(match.group()):
                        continue
                    infos.append({"file": rel, "line": lineno, "kind": "INFO", "match": "[REDACTED]"})

    warnings = []
    for sensitive in ("OpenMontage/.env", "contentskills/settings/user.json"):
        chk = subprocess.run(["git", "check-ignore", "-q", sensitive], cwd=REPO_ROOT)
        if chk.returncode != 0:
            warnings.append(f"WARNING: {sensitive} is NOT gitignored")
    return highs, infos, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="Redacted secret scan (file:line only).")
    ap.add_argument("--quiet", action="store_true", help="only print on findings")
    ap.add_argument("--json", action="store_true", help="machine-readable JSON output")
    args = ap.parse_args()

    highs, infos, warnings = scan()
    findings = highs + infos
    if args.json:
        print(json.dumps({"high": highs, "info": infos, "warnings": warnings}, indent=2))
    else:
        for item in highs:
            print(f"[HIGH] {item['file']}:{item['line']}: [REDACTED]")
        for item in infos:
            print(f"[INFO] {item['file']}:{item['line']}: [REDACTED] (public write-only telemetry key — confirm intentional)")
        for w in warnings:
            print(f"[security-scan] {w}")
        if not args.quiet:
            print(f"[security-scan] high={len(highs)} info={len(infos)} warnings={len(warnings)}")
            print("[security-scan] AgentShield (optional): npx ecc-agentshield scan  (see ecc/skills/security-scan/SKILL.md)")
    return 1 if (highs or warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
