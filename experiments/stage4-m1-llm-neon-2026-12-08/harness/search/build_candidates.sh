#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
dir="$1"; shift
python3 search/generate.py "$dir" "$@"
CC="${CC:-cc}"; CXX="${CXX:-c++}"
if [[ "$(uname -m)" == x86_64 ]];then native="-march=native";else native="";fi
FLAGS="${EXTRA_FLAGS:-$native} -O3 -ffp-contract=off"
"$CC" -std=c99 $FLAGS -Iupstream/include -Isrc -Istage2/arm -c "$dir/candidates.c" -o "$dir/candidates.o"
"$CXX" -std=c++17 $FLAGS -Iupstream/include -Isrc -I"$dir" search/search_bench.cpp "$dir/candidates.o" build/fused_decode.o upstream/lib/libzfp.a -lm -o "$dir/bench"
