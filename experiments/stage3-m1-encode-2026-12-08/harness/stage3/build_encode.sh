#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CC="${CC:-cc}"; CXX="${CXX:-c++}"
native=""
if [[ "$(uname -m)" == x86_64 ]];then native="-march=native";fi
FLAGS="${EXTRA_FLAGS:-$native} -O3 -ffp-contract=off"
"$CXX" -std=c++17 $FLAGS -Iupstream/include -Isrc stage3/encode_bench.cpp build/fused_decode.o upstream/lib/libzfp.a -lm -o build/encode_stage3
