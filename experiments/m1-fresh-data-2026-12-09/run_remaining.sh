#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")"
result=0
set -o noclobber
bash run_case.sh Isabel_TC24 TCf24.f32 7e0b3fa96c6c42eb097526b1f6e70d74f9c996a60fb66deb505cfd43a86bfd86 500 500 100 > logs/Isabel_TC24.log 2>&1 || result=1
bash run_case.sh Isabel_P36 Pf36.f32 4190d6475461ec0aa43016db1d81a08ead3ec0c17a9d6d41d3c7deac6bc0ad4d 500 500 100 > logs/Isabel_P36.log 2>&1 || result=1

for ((attempt=0;attempt<100;attempt++)); do
  if [[ -e data/baryon_density.f32 ]] || [[ "$(stat -f %z data/baryon_density.f32.partial)" == 536870912 ]]; then
    break
  fi
  sleep 2
done
if python3 -B crop_nyx.py > logs/nyx_input_verified.log 2>&1; then
  read -r sha name < data/nyx_crop.sha256
  bash run_case.sh Nyx_density "$name" "$sha" 512 512 96 > logs/Nyx_density.log 2>&1 || result=1
else
  result=1
fi
exit "$result"
