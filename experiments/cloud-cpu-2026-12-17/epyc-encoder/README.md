# ZFP 1.0.1 cloud x86 follow-up (2026-12-17)

This experiment compares three/four configurations using the same LLNL/ZFP source
commit f40868a6a1c190c802e7d8b5987064f044bf7812 and GCC 14.2 on one AMD EPYC
9V74 cloud virtual CPU, with the same `-O3 -march=native -ffp-contract=off`.
This machine is not the Xeon from earlier runs, not the user's i9, and not a GPU.
Only the 3-D FP32 encoding translation unit changes. Stock contains no extra
patch; AVX2 is the earlier shift+movemask; AVX-512 uses four 16-lane tests
and concatenates masks; BULK retains AVX2 and batches the unary scan after a
positive group test using ctz. The compiler may emit native instructions in
unmodified code in all builds. The BULK name is not meant to imply a general
bitstream writer change. The final coefficient remains implicit when the
format calls for it; partial budget is handled without adding bits.

There are two independent benchmark sessions. In each case, 12 rounds contain
all six permutations of the three builds twice; times are wall time for the
single-threaded compression API alone. Reported speedups are the geometric
mean of within-round time ratios. Do not compare absolute throughputs from
different sessions as though timing was paired. Max error, exact stream
equality, and both directions of cross-decode are checked before each case;
the recorded error is not a bound for fixed-rate cases. The 1,024 narrow-rate
checks per candidate use deterministic normal, sparse, constant, and odd/edge
blocks from check_rates.py. Stock and candidate bitstreams and cross-decoded
float bits are identical in the timed rows. Data not redistributed.

## Reproduction

Fetch the two arrays (little-endian FP32, shape z/y/x = 100/500/500) from
SDRBench's Hurricane Isabel mirror:

  https://huggingface.co/datasets/sdrbench/hurricane-isabel/resolve/212031b7dc82258bc10890ee35fa66b29ab01071/100x500x500/

Pinned names and SHA-256 hashes are in bench.py. Use the same compiler and an
AVX-512F/AVX2-capable test system. Check logical CPU affinity; substitute 0
below if it is not allowed. The script is Linux-specific.

```sh
mkdir build
bash build.sh /path/to/clean-zfp-1.0.1 build
bash build_bulk.sh
taskset -c 0 python check_rates.py build/libstock.so build/libavx512.so
taskset -c 0 python check_rates.py build/libstock.so build/libbulk.so
taskset -c 0 python bench.py /path/to/data
taskset -c 0 python bench_bulk.py /path/to/data
bash test_upstream.sh
```

CSV and text summaries are the recorded results. TCf48 is a new input relative
to the earlier Xeon CPU pilot, but was used in the user's GPU baseline; QVAPOR
was used earlier and is not a new cross-simulation validation set. No source
was pushed to user repositories.
