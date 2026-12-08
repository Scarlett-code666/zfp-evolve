#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
data="${1:?Supply the validated input directory}"
out="${2:?Supply a new output directory}"
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]]
system_profiler SPHardwareDataType | awk '/Chip:/ { good = ($0 ~ /Apple M1/); print } END { exit !good }'
sw_vers
date +'%Y-%m-%dT%H:%M:%S%z'
pmset -g batt | head -n 1

cd "$here/harness"
export CC=clang CXX=clang++ EXTRA_FLAGS=-mcpu=apple-m1
unset PIN_CPU
printf 'Compiler flags: %s\n' "$EXTRA_FLAGS -O3 -ffp-contract=off"
bash -x stage3/run_encode.sh "$data" "$out" 5
file build/encode_stage3
bash -x stage3/test_blocks.sh
date +'%Y-%m-%dT%H:%M:%S%z'
