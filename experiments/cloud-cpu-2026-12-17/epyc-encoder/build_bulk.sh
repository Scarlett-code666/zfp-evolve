#!/usr/bin/env bash
set -euo pipefail
p=$(dirname "$(realpath "$0")")
cd "$p/build/src-copy"
patch -p1 < "$p/bulk_delta.patch"
gcc -O3 -march=native -ffp-contract=off -std=c99 -fPIC -DZFP_AVX2_PLANE=1 -DZFP_BULK_RUNS=1 -I include -c src/encode3f.c -o "$p/build/encode-bulk.o"
gcc -shared $(find src -maxdepth 1 -name '*.o' ! -name encode3f.o) "$p/build/encode-bulk.o" -o "$p/build/libbulk.so"
