#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run_dir="$PWD"
out="${1:?Supply a new output directory path}"
mkdir "$out"
out="$(cd "$out" && pwd)"

[[ "$(uname -m)" == arm64 && "$(uname -s)" == Darwin ]]
system_profiler SPHardwareDataType | awk '/Chip:/ { print; ok = ($0 ~ /Apple M1/) } END { exit !ok }' > "$out/chip.txt"
python3 harness/stage2/check_data.py "$run_dir/data" > "$out/data_hashes.txt"

export CC=clang CXX=clang++ EXTRA_FLAGS=-mcpu=apple-m1
build_args=(-std=c99 "$EXTRA_FLAGS" -O3 -ffp-contract=off -Iupstream/include -Isrc -Istage2/arm)
(
  cd harness
  bash search/build_candidates.sh "$out" rows neon
  clang "${build_args[@]}" -S "$out/candidates.c" -o "$out/actual_neon.s"
)
file "$out/bench" > "$out/architecture.txt"
awk '/^_decode_neon:/ { in_neon=1 } in_neon { print }' "$out/actual_neon.s" > "$out/neon_function.s"
rg -q 'fmul\.2d' "$out/neon_function.s"
rg -q 'fadd\.2d' "$out/neon_function.s"
if rg -q '\b(fmla|fmls|fmadd|fmsub)\b' "$out/neon_function.s"; then
  echo "Unexpected fused floating-point instruction in decode_neon." >&2
  exit 1
fi

for field in TC P; do
  for bound in 0.001 0.0001; do
    case_name="${field}_${bound}"
    cmd=("$out/bench" "$run_dir/data/${field}f48.bin.f32" 500 500 100 "$bound" 9 "$case_name" "$out/$case_name.csv")
    printf '%q ' "${cmd[@]}"
    printf '\n'
    "${cmd[@]}"
  done
done

# The baseline benchmark also exports the accepted reference's absolute error
# and mass and energy drift. Keep its timings separate from the NEON comparison.
mkdir "$out/reference"
for field in TC P; do
  for bound in 0.001 0.0001; do
    harness/build/bench "$run_dir/data/${field}f48.bin.f32" 500 500 100 "$bound" 3 \
      "${field}_${bound}" "$out/reference"
  done
done
