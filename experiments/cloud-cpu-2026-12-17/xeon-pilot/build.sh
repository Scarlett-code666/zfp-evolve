#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
test ! -e upstream && test ! -e candidate
git clone https://github.com/LLNL/zfp.git upstream
git -C upstream checkout --detach f40868a6a1c190c802e7d8b5987064f044bf7812
cp -a upstream candidate
python3 prepare.py candidate
make -C upstream/src -j4 shared OPTFLAGS='-O3 -march=haswell -ffp-contract=off'
for n in 1 2; do
  gcc -O3 -march=haswell -ffp-contract=off -std=c99 -fPIC -pedantic -Wall -Wextra -DZFP_AVX2_PLANE="$n" -I candidate/include -c candidate/src/encode3f.c -o "encode3f-$n.o"
  gcc -shared $(find upstream/src -maxdepth 1 -name '*.o' ! -name encode3f.o) "encode3f-$n.o" -o "libavx2-$n.so"
done
cp upstream/lib/libzfp.so libbaseline.so
