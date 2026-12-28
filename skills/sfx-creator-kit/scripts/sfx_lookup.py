#!/usr/bin/env python3
"""Search, verify, or restore the local SFX Creator Kit (188 stereo 48kHz/24-bit WAVs).

Stdlib only — zero external dependencies.
"""
import argparse
import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
KIT_DIR = SKILL_DIR / "kit"
CATALOG_PATH = KIT_DIR / "Catalog.json"

SKIP_DEMO_WAVS = {
    "SFX-Creator-Kit/Example/New-Floors-FX.wav",
    "SFX-Creator-Kit/Example/New-Floors-Talking-SFX.wav",
}


def restore_zip(zip_path: Path, include_examples: bool = False) -> int:
    if not zip_path.is_file():
        sys.exit(f"Zip not found: {zip_path}")
    KIT_DIR.mkdir(parents=True, exist_ok=True)
    extracted = 0
    with zipfile.ZipFile(zip_path, "r") as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            if not include_examples and info.filename in SKIP_DEMO_WAVS:
                continue
            parts = info.filename.split("/")
            if info.filename.startswith("/") or ".." in parts:
                sys.exit(f"Refusing unsafe zip entry: {info.filename}")
            rel = info.filename
            if rel.startswith("SFX-Creator-Kit/"):
                rel = rel[len("SFX-Creator-Kit/"):]
            out_path = (KIT_DIR / rel).resolve()
            if KIT_DIR.resolve() not in out_path.parents and out_path != KIT_DIR.resolve():
                sys.exit(f"Refusing path outside kit dir: {info.filename}")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info, "r") as src, open(out_path, "wb") as dst:
                dst.write(src.read())
            extracted += 1
    print(f"Extracted {extracted} files into {KIT_DIR}")
    return verify_catalog()


def load_catalog():
    if not CATALOG_PATH.is_file():
        sys.exit(
            f"Kit not found at {KIT_DIR}.\n"
            "Download Drive file 1ZdIFu-DanxP7xWODvMaRGAgk2J1iXuYp and run:\n"
            f"  python3 {Path(__file__).name} --restore-zip <downloaded_zip_path>"
        )
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def verify_catalog() -> int:
    cat = load_catalog()
    ok = 0
    failed = []
    for item in cat:
        wav_path = KIT_DIR / item["file"]
        if not wav_path.is_file():
            failed.append((item["id"], "missing"))
            continue
        digest = hashlib.sha256(wav_path.read_bytes()).hexdigest()
        if digest != item.get("sha256"):
            failed.append((item["id"], "sha256 mismatch"))
        else:
            ok += 1
    counts = Counter(item.get("category", "Unknown") for item in cat)
    print(f"Verified {ok}/{len(cat)} WAV files ({len(failed)} failed)")
    print("Categories:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    if failed:
        for fid, reason in failed[:10]:
            print(f"  FAIL {fid}: {reason}", file=sys.stderr)
        return 1
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stats", action="store_true", help="Verify all 188 WAVs and print category counts")
    p.add_argument("--restore-zip", type=Path, help="Extract downloaded zip into kit/ and verify SHA-256")
    p.add_argument("--include-examples", action="store_true", help="Also extract large pre-rendered Example WAVs")
    p.add_argument("--category", help="Filter by category: Hooks, Hits, Moves, Risers, Type, UI, Foley")
    p.add_argument("--collection", help="Filter by collection substring (e.g. 'Reel SFX 01', 'Hook stacks')")
    p.add_argument("--query", "-q", help="Case-insensitive substring across id, name, place, note, kind")
    p.add_argument("--max-ms", type=float, default=0, help="Max duration in ms")
    p.add_argument("--min-ms", type=float, default=0, help="Min duration in ms")
    p.add_argument("--limit", type=int, default=25, help="Max rows to print")
    p.add_argument("--json", action="store_true", help="Emit JSON array instead of table")
    args = p.parse_args()

    if args.restore_zip:
        sys.exit(restore_zip(args.restore_zip, include_examples=args.include_examples))

    if args.stats:
        sys.exit(verify_catalog())

    cat = load_catalog()
    matches = []
    for item in cat:
        if args.category and item.get("category", "").lower() != args.category.lower():
            continue
        if args.collection and args.collection.lower() not in item.get("collection", "").lower():
            continue
        dur = float(item.get("duration_ms") or 0)
        if args.max_ms and dur > args.max_ms:
            continue
        if args.min_ms and dur < args.min_ms:
            continue
        if args.query:
            hay = " ".join(
                str(item.get(k, "")) for k in ("id", "name", "category", "kind", "collection", "place", "note")
            ).lower()
            if args.query.lower() not in hay:
                continue
        matches.append(item)

    shown = matches[: args.limit]
    if args.json:
        print(json.dumps(shown, indent=2))
        return

    print(f"Matches: {len(matches)} (showing {len(shown)})")
    for m in shown:
        print(
            f"  {m['id']:22s} | {m['category']:6s} | dur={float(m['duration_ms']):6.0f}ms "
            f"| sync={float(m['sync_ms']):4.0f}ms | {m['name']} — {m['place']}"
        )


if __name__ == "__main__":
    main()
