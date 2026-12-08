#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
data="${1:?absolute input directory}"; out="${2:?new output dir}"; reps="${3:-5}"
test ! -e "$out" || { echo "output exists"; exit 2; }
mkdir -p "$out"
python3 stage2/check_data.py "$data" > "$out/data_hashes.txt"
bash build.sh
bash stage3/build_encode.sh
runner=(/usr/bin/env)
if command -v taskset >/dev/null && [[ -n "${PIN_CPU:-}" ]];then runner=(taskset -c "$PIN_CPU");fi
{ uname -a; "${CC:-cc}" --version; cat UPSTREAM_COMMIT; if [[ "$(uname -s)" == Linux ]]; then grep -m1 "model name" /proc/cpuinfo || true; grep Cpus_allowed_list /proc/self/status || true; else system_profiler SPHardwareDataType | awk "/Chip:/ { print }"; fi; } > "$out/environment.txt"
"${runner[@]}" ./build/encode_stage3 synthetic 67 65 33 0.001 3 tail "$out"
"${runner[@]}" ./build/encode_stage3 stress 17 19 21 0.0001 3 stress "$out"
for d in TC P;do
 for eb in 0.001 0.0001;do
  "${runner[@]}" ./build/encode_stage3 "$data/${d}f48.bin.f32" 500 500 100 "$eb" "$reps" "${d}_${eb}" "$out"
 done
done
python3 stage3/summarize.py "$out"
