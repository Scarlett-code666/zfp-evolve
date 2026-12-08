#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
native="";if [[ "$(uname -m)" == x86_64 ]];then native="-march=native";fi
"${CXX:-c++}" -std=c++17 ${EXTRA_FLAGS:-$native} -O3 -ffp-contract=off -Iupstream/include stage3/block_parity.cpp upstream/lib/libzfp.a -lm -o build/block_parity
./build/block_parity
