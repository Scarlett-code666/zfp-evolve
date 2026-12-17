#!/usr/bin/env bash
set -euo pipefail
src=${1:?clean unbuilt zfp 1.0.1 source}
pilot=${2:?folder with the original pilot prepare.py}
out=${3:?output folder}
mkdir -p "$out"; out=$(realpath "$out")
base="$out/baseline-src"; patched="$out/patched-src"
test ! -e "$base"; test ! -e "$patched"
cp -r "$src" "$base"; cp -r "$src" "$patched"
python3 "$pilot/prepare.py" "$patched"
make -C "$base/src" clean
make -C "$base/src" -j6 shared OPTFLAGS='-O3 -march=native -ffp-contract=off'
cp "$base/lib/libzfp.so" "$out/libbaseline-native.so"
gcc -O3 -march=native -ffp-contract=off -std=c99 -fPIC -pedantic -Wall -Wextra -DZFP_AVX2_PLANE=1 -I "$patched/include" -c "$patched/src/encode3f.c" -o "$out/encode3f-1.o"
gcc -shared $(find "$base/src" -maxdepth 1 -name '*.o' ! -name encode3f.o) "$out/encode3f-1.o" -o "$out/libpatched-native.so"
