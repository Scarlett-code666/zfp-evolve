#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
label="${1:?dataset label}"
filename="${2:?input basename}"
expected="${3:?published SHA-256}"
nx="${4:?nx}"
ny="${5:?ny}"
nz="${6:?nz}"
input="data/$filename"
if [[ ! -e "$input" ]]; then
  input="$input.partial"
fi
printf '%s  %s\n' "$expected" "$input" | shasum -a 256 -c
if [[ "$input" == *.partial ]]; then
  mv -n "$input" "data/$filename"
  input="data/$filename"
fi
out="runs/$label"
mkdir "$out"
for bound in 0.001 0.0001; do
  date +'%Y-%m-%dT%H:%M:%S%z'
  harness/build/fresh_encode "$input" "$nx" "$ny" "$nz" "$bound" 3 "${label}_$bound" "$out"
done
