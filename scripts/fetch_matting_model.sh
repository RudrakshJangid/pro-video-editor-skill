#!/usr/bin/env bash
# fetch_matting_model.sh — imgly ISNet matting ONNX from npm registry (sandbox-safe).
# Reassembles content-addressed chunks per dist/resources.json of
# @imgly/background-removal-node 1.4.5 (unpacked 132MB; models bundled in package).
set -euo pipefail

DEST="/home/user/.cache/models"
if [ -f "$DEST/models_medium.bin" ]; then echo "already present: $DEST/models_*.bin"; exit 0; fi
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

curl -sL -o "$TMP/imgly.tgz" "https://registry.npmjs.org/@imgly/background-removal-node/-/background-removal-node-1.4.5.tgz"
mkdir -p "$TMP/x" "$DEST" && tar xzf "$TMP/imgly.tgz" -C "$TMP/x"

python3 - "$TMP/x" "$DEST" <<'EOF'
import json, os, sys
pkg, dest = sys.argv[1], sys.argv[2]
d = json.load(open(os.path.join(pkg, "package/dist/resources.json")))
for key, entry in d.items():
    name = key.strip("/").replace("/", "_")
    out = os.path.join(dest, f"{name}.bin")
    chunks = sorted(entry["chunks"], key=lambda c: c["offsets"][0])
    with open(out, "wb") as f:
        for c in chunks:
            f.write(open(os.path.join(pkg, f"package/dist/{c['hash']}"), "rb").read())
    got = os.path.getsize(out)
    assert got == entry["size"], f"size mismatch {key}: {got} != {entry['size']}"
    print("OK", out, got)
EOF
echo "matting models ready: $DEST/models_small.bin models_medium.bin"
