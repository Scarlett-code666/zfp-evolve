#!/usr/bin/env bash
set -euo pipefail
src=$(realpath "${1:?clean zfp 1.0.1 source}"); out=$(realpath "${2:?output directory}")
here=$(dirname "$(realpath "$0")")
mkdir -p "$out"
cp -r "$src" "$out/src-copy"
cd "$out/src-copy"
make -C src clean
flags='-O3 -march=native -ffp-contract=off'
make -C src -j6 shared OPTFLAGS="$flags"
cp lib/libzfp.so "$out/libstock.so"
patch -p1 < "$here/avx2_planes.patch"
objs=$(find src -maxdepth 1 -name '*.o' ! -name encode3f.o)
gcc $flags -std=c99 -fPIC -DZFP_AVX2_PLANE=1 -I include -c src/encode3f.c -o "$out/encode-avx2.o"
gcc -shared $objs "$out/encode-avx2.o" -o "$out/libavx2.so"
patch -p1 < "$here/avx512_delta.patch"
gcc $flags -std=c99 -fPIC -DZFP_AVX2_PLANE=1 -DZFP_AVX512_PLANE=1 -I include -c src/encode3f.c -o "$out/encode-avx512.o"
gcc -shared $objs "$out/encode-avx512.o" -o "$out/libavx512.so"
