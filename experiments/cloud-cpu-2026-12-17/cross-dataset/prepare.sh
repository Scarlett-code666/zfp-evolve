#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
fetch() {
  local url="$1" dir="$2" ref="$3"
  if [[ ! -d "$dir/.git" ]]; then git clone "$url" "$dir"; fi
  git -C "$dir" checkout --detach "$ref"
}
fetch https://github.com/Scarlett-code666/zfp-evolve zfp-evolve b40695de931c2699c4c9352b1cb7926ca19c8673
fetch https://github.com/Scarlett-code666/zfp-evolve zfp-prev 5eb60f53b66b36fb23685acb3e2fe4400fd662d2
fetch https://github.com/Scarlett-code666/falcon-evolve falcon-evolve 12ff00f656a539e7907de2827796f80237055ef3
fetch https://github.com/Scarlett-code666/falcon-evolve falcon-base c107f20463a157a2cc6024058108f6f592e58ea5
fetch https://github.com/Scarlett-code666/sperr-evolve sperr-combined 783b9ba60972f490905f2d05aaa37d33737f4a29
fetch https://github.com/NCAR/SPERR ../sperr_cloud_dev 9a16ab0ea3af8f4d534634a51d51d65acb9fcb37
fetch https://github.com/LLNL/zfp ../zfp-src f40868a6a1c190c802e7d8b5987064f044bf7812
mkdir -p build/{falcon-base,falcon-evolve,sperr-combined,zfp} build/sperr-stock ../zfp_avx512/build ../data
bash build_sperr_stock.sh ../sperr_cloud_dev build/sperr-stock
make -C ../zfp-src/src -j4 shared OPTFLAGS='-O3 -march=native -ffp-contract=off'
cp ../zfp-src/lib/libzfp.so ../zfp_avx512/build/libstock.so
bash build.sh sperr
bash build.sh zfp
bash build.sh falcon falcon-base
bash build.sh falcon falcon-evolve
python3 download.py
if [[ ! -f ../data/TCf48.bin.f32 ]]; then
 curl -fsSL 'https://huggingface.co/datasets/sdrbench/hurricane-isabel/resolve/212031b7dc82258bc10890ee35fa66b29ab01071/100x500x500/TCf48.bin.f32' -o ../data/TCf48.bin.f32
fi
echo 'd170a0ce36a3eeb2f86598726d60cb1b5cc84cabdc76e036203eda994b213e31  ../data/TCf48.bin.f32' | sha256sum -c -
