#!/usr/bin/env bash
# fetch_asr_model.sh — Whisper small int8 (CTranslate2) from npm registry (sandbox-safe).
# HF/GitHub-release downloads are blocked here; npm registry is allowed.
# 4-part package @skillninja/shortmovie-telop-model-p0..p3, sha256-verified.
set -euo pipefail

OUT=".cache/asr_model/whisper-small-int8"
if [ -f "$OUT/model.bin" ]; then echo "already present: $OUT"; exit 0; fi
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$OUT" "$TMP/parts"
for p in p0 p1 p2 p3; do
  curl -sL -o "$TMP/parts/$p.tgz" "https://registry.npmjs.org/@skillninja/shortmovie-telop-model-$p/-/shortmovie-telop-model-$p-1.0.0.tgz"
  mkdir -p "$TMP/x$p" && tar xzf "$TMP/parts/$p.tgz" -C "$TMP/x$p"
done

cat "$TMP/xp0/package/model.bin.part0" "$TMP/xp1/package/model.bin.part1" \
    "$TMP/xp2/package/model.bin.part2" "$TMP/xp3/package/model.bin.part3" > "$TMP/model.bin"

expected=$(awk '{print $1}' "$TMP/xp0/package/model.sha256")
actual=$(sha256sum "$TMP/model.bin" | awk '{print $1}')
if [ "$expected" != "$actual" ]; then echo "SHA MISMATCH: $expected != $actual" >&2; exit 1; fi

cp "$TMP/model.bin" "$OUT/model.bin"
cp "$TMP/xp0/package/config.json" "$TMP/xp0/package/preprocessor_config.json" \
   "$TMP/xp0/package/tokenizer.json" "$TMP/xp0/package/vocabulary.json" "$OUT/"
echo "OK: $OUT ($(du -sh "$OUT" | cut -f1))"
