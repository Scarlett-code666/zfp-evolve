#!/usr/bin/env bash
set -euo pipefail
p=$(dirname "$(realpath "$0")")
src="$p/build/src-copy"
for version in avx512 bulk; do
  g++ -O2 -std=c++11 -I "$src/include" "$src/tests/testzfp.cpp" -L"$p/build" "-l$version" "-Wl,-rpath,$p/build" -o "$p/build/test-$version"
  (cd "$src/tests" && "$p/build/test-$version") > "$p/test-$version.log" 2>&1
done
