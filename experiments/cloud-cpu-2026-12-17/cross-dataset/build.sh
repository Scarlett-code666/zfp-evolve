#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
flags=(-O3 -DNDEBUG -march=native -ffp-contract=off)
falcon() {
  local src="$1" out="build/$1"
  mkdir -p "$out/include/Falcons"
  sed -e 's/@PROJECT_NAME@/Falcons/g' -e 's/@PROJECT_VERSION@/1.1.0/g' -e 's/@PROJECT_VERSION_MAJOR@/1/g' -e 's/@PROJECT_VERSION_MINOR@/1/g' -e 's/@PROJECT_VERSION_PATCH@/0/g' -e 's/@PROJECT_VERSION_TWEAK@/0/g' -e 's/@Falcons_DATA_VERSION@/1.1.0/g' "$src/include/Falcons/version.hpp.in" >"$out/include/Falcons/version.hpp"
  for f in "$src"/include/Falcons/encoder/zfse/*.c; do gcc "${flags[@]}" -c "$f" -o "$out/$(basename "$f").o"; done
  g++ "${flags[@]}" -std=c++17 -DFalcons_DEBUG_TIMINGS=0 -DFalcons_USE_SKA_HASH=1 -I"$src/include" -I"$out/include" falcon-evolve/evaluations/three_dimensional/evaluate.cpp "$out"/*.o -lzstd -lgomp -o "$out/evaluate"
}
sperr() {
  local pin=$(git -C sperr-combined rev-parse HEAD)
  sed -e 's/@SPERR_VERSION_MAJOR@/0/g' -e 's/@SPERR_VERSION_MINOR@/8/g' -e 's/@SPERR_VERSION_PATCH@/5/g' -e "s/@GIT_SHA1@/$pin/g" -e 's/@GIT_BRANCH@/combined/g' -e '/^#cmakedefine USE_OMP/d' sperr-combined/SperrConfig.h.in >build/sperr-combined/SperrConfig.h
  g++ "${flags[@]}" -std=c++20 -fPIC -shared -Ibuild/sperr-combined -Isperr-combined/include sperr-combined/src/*.cpp -o build/sperr-combined/libSPERR.so
}
zfp() {
  python3 gen_zfp.py
  local h=zfp-prev/experiments/stage4-m1-llm-neon-2026-12-08/harness
  local inc=(-I../zfp-src/include -I"$h/src" -I"$h/stage2/arm" -Ibuild/zfp)
  gcc "${flags[@]}" "${inc[@]}" -std=c99 -c "$h/src/fused_decode.c" -o build/zfp/fused_decode.o
  gcc "${flags[@]}" "${inc[@]}" -std=c99 -c build/zfp/candidates.c -o build/zfp/candidates.o
  g++ "${flags[@]}" "${inc[@]}" -std=c++17 build/zfp/meter.cpp build/zfp/*.o ../zfp_avx512/build/libstock.so -Wl,-rpath,"$(realpath ../zfp_avx512/build)" -o build/zfp/meter
}
"$@"
