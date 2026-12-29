#!/usr/bin/env python3
"""locate.py — turn a track name (or any substring of it) into a LOCAL file path.

Reads skills/drive-library/library.json and prefers the git-tracked preview
(skills/drive-library/music/*.m4a) over the full-quality Drive download, so an edit
never stalls on a download. Exit 1 + no output means "not on disk".

  python3 skills/drive-library/scripts/locate.py "purple js"        # -> path
  python3 skills/drive-library/scripts/locate.py --full "Humbot"    # -> require original
  python3 skills/drive-library/scripts/locate.py --drive "Humbot"   # -> Drive id to fetch
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LIB = json.load(open(os.path.join(HERE, "..", "library.json")))
TRACKS = LIB["background_music"]["tracks"] + LIB["music_sfx_folder"]["tracks"]


def exists(p):
    return bool(p) and os.path.exists(os.path.join(ROOT, p))


def absolute(p):
    """callers may run from any cwd — always hand back an absolute path"""
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    mode = "full" if "--full" in sys.argv else ("drive" if "--drive" in sys.argv else "local")
    if not args:
        print("usage: locate.py [--full|--drive] <name or substring>", file=sys.stderr)
        return 2
    want = " ".join(args).lower()
    cands = [t for t in TRACKS if want in t["file"].lower()] or \
            [t for t in TRACKS if all(w in t["file"].lower() for w in want.split())]
    if not cands:
        print(f"no track matching '{' '.join(args)}' in the index. Try: pick.py --list", file=sys.stderr)
        return 1
    if len(cands) > 1:
        print("ambiguous, {} matches:".format(len(cands)), file=sys.stderr)
        for t in cands:
            print("  " + t["file"], file=sys.stderr)
        return 1
    t = cands[0]
    if mode == "drive":
        print(t["id"])
        return 0
    if mode == "full":
        if exists(t.get("local_path")):
            print(absolute(t["local_path"]))
            return 0
        print(f"'{t['file']}' is not downloaded locally; fetch id {t['id']}", file=sys.stderr)
        return 1
    for key in ("local_preview", "local_path"):
        if exists(t.get(key)):
            print(absolute(t[key]))
            return 0
    print(f"'{t['file']}' has no local copy; fetch id {t['id']} (tier {t.get('tier')})", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
