#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
CC="${CC:-cc}"; CXX="${CXX:-c++}"
if [[ "$(uname -m)" == x86_64 ]]; then native="-march=native"; else native=""; fi
FLAGS="${EXTRA_FLAGS:-$native} -O3 -ffp-contract=off"
make -C upstream/src clean >/dev/null
make -C upstream/src -j4 static CC="$CC" CFLAGS="-std=c99 -fPIC $FLAGS" ZFP_WITH_OPENMP=0 >build.log 2>&1
mkdir -p build
"$CC" -std=c99 $FLAGS -Iupstream/include -Isrc -c src/fused_decode.c -o build/fused_decode.o
"$CXX" -std=c++17 $FLAGS -Iupstream/include -Isrc src/benchmark.cpp build/fused_decode.o upstream/lib/libzfp.a -lm -o build/bench
"$CXX" -std=c++17 $FLAGS -Iupstream/include -Isrc src/decode_packet.cpp build/fused_decode.o upstream/lib/libzfp.a -lm -o build/decode_packet
