#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
data="${1:-$PWD/data}"
mkdir -p "$data"
base="https://huggingface.co/datasets/sdrbench/hurricane-isabel/resolve/main/100x500x500"
for f in TCf48.bin.f32 Pf48.bin.f32;do
 if [[ -e "$data/$f" ]];then
   echo "Using existing $data/$f; will validate checksum."
 else
   tmp="$data/$f.partial"
   curl --fail --location --retry 2 "$base/$f" -o "$tmp"
   mv "$tmp" "$data/$f"
 fi
done
python3 stage2/check_data.py "$data"
