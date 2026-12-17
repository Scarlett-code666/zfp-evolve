# ZFP 1.0.1: AVX2 bit-plane extraction on Linux/x86-64

2026-12-13. Initial implementation benchmark, not an LLM-vs-human comparison.

## What changed

Only the 3-D FP32 encoder translation unit activates this path. For a 64-coefficient block, variant 1 shifts eight 32-bit lanes per AVX2 register and uses movemask to gather a bit from each lane; variant 2 uses mask/compare/movemask. Both keep scalar fallback and the upstream bitstream writer, transforms, and decoder. No run-length or format changes. The patch is opt-in: compile with -march=haswell or equivalent and -DZFP_AVX2_PLANE=1 (variant 2 uses =2). No runtime AVX2 dispatch; do not deploy this build to CPUs without AVX2. Baseline is upstream LLNL/zfp commit f40868a6a1c190c802e7d8b5987064f044bf7812 at the same -O3 -march=haswell -ffp-contract=off, single-threaded, standard 64-bit stream words.

## Development and holdout

Variants 1 and 2 were screened on an Isabel P48 pressure ROI (z[5:57], y[128:300], x[32:224]) and a deterministic 35×61×67 odd-edged synthetic field across the four modes (8 pairs per condition). Variant 1 scored 2.3705× against upstream, variant 2 2.2666×. Selection was frozen before timing full Isabel QVAPOR at the same simulation time (z,y,x = 100×500×500, FP32, 100,000,000 bytes). This is a new variable for this trial, not a new simulation. No candidate was retuned on QVAPOR.

Machine: Intel Xeon Platinum 8573C, cloud Linux x86_64, GCC 14.2, one virtual CPU selected with taskset. On holdout, each mode used 12 paired rounds, with six baseline-first and six candidate-first in reproducibly shuffled order. Timing covers the complete zfp_compress call only (no I/O, allocations by the harness, or decode audits). Table speedups are geometric means of paired baseline/candidate time ratios.

| Mode | Paired speedup | Baseline MB/s (median time) | AVX2 MB/s (median time) | Output bytes |
| --- | ---: | ---: | ---: | ---: |
| Fixed accuracy | 2.0547× | 266.98 | 555.57 | 10,979,568 |
| Fixed rate 8 b/value | 2.1811× | 178.53 | 389.06 | 25,000,000 |
| Fixed precision 16 | 2.0586× | 209.72 | 436.56 | 16,562,480 |
| Reversible | 2.7785× | 158.28 | 452.53 | 62,813,008 |

Geometric mean across modes: 2.2501×. Fixed-accuracy requested 2.0420718938e-5, effective 1.52587890625e-5, maximum error 4.081055522e-6. All streams byte-identical and cross-decode bit-identical; reversible also matched the input bit-for-bit. The 1,024 FP32 fixed-rate tests, including small rate budgets and partial blocks, passed with byte-exact streams and bit-identical cross-decodes. The upstream testzfp executable linked against variant 1 reported all tests passed. Only one cloud CPU and one new-variable full field were measured. No claims about Windows i9, Apple M1, GPU, other compilers, or comparison to a separately optimized x86 implementation.

## Reproduce

Requires git, GCC, make, Python 3.11+ with numpy, and an x86 machine with AVX2. For the run on Linux:

1. Put the two SDRBench files, Pf48.bin.f32 and QVAPORf48.bin.f32, from `https://huggingface.co/datasets/sdrbench/hurricane-isabel/tree/212031b7dc82258bc10890ee35fa66b29ab01071/100x500x500` into a data directory. SHA-256 is checked before use and encoded in run.py. Data are not part of this archive.
2. Run `bash build.sh` in a fresh extraction; it builds a clean pinned upstream and the two candidates. Alternatively avx2_planes.patch can be applied to the pinned clean upstream checkout (same changes as prepare.py).
3. Use a single locally available CPU, for example `taskset -c 2 python3 run.py /absolute/path/to/data dev`, then `taskset -c 2 python3 run.py /absolute/path/to/data holdout`. Save existing CSVs separately before replay. For an exact patch replay, use archived dev_summary.json to keep variant 1 frozen.
4. Run `python3 check_rates.py libbaseline.so libavx2-1.so`.

The archive includes the standalone build/benchmark scripts, patch, raw paired CSVs, summary JSON and upstream unit test log. The ctypes wrapper zfp_api.py follows Scarlett-code666/zfp-evolve b40695de931c2699c4c9352b1cb7926ca19c8673. See LICENSE and NOTICE. No repository was modified or pushed.
