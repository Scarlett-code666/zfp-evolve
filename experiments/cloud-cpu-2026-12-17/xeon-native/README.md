# ZFP AVX2: native compiler target control (2026-12-14)

Same upstream ZFP 1.0.1 pin f40868a and same frozen shift+movemask patch as the original pilot. The only intended build difference is GCC 14.2's -march=haswell versus -march=native, which resolved to sapphirerapids on this cloud Intel Xeon Platinum 8573C. Single-threaded, pinned to one vCPU, -O3 and -ffp-contract=off on all four arms. Full Isabel QVAPOR [100,500,500] FP32, pinned SHA verified, at fixed rate 8 bit/value. All four produced 25,000,000 byte-identical output bytes and bitwise-identical decoded values on the common stream.

| Compiler target | Upstream MB/s | Patch MB/s | Paired geometric mean | Baseline first | Patch first |
| --- | ---: | ---: | ---: | ---: | ---: |
| Haswell | 178.65 | 397.48 | 2.1258× | 2.1443× | 2.1075× |
| native | 177.06 | 384.65 | 2.1638× | 2.1761× | 2.1515× |

Throughput uses median per-arm time; the speedup averages log time ratios within pairs (so need not equal the quotient of the two throughput columns). After warmup, 12 rounds compare both targets, with six rounds per within-target order and six orderings per target-first position. The schedule is balanced on both dimensions and shuffled with seed 20261214. Timing covers complete zfp_compress calls, excluding data I/O, harness allocations and decoded-output audits. The small 2.13× vs 2.16× difference is not a claim that native improves the patch. The prior 2.25× number spans four modes; this diagnostic covers one mode and one field only. No Windows, GPU or second-simulation result.

## Replay

Use the previously delivered ZFP_AVX2_QVAPOR_pilot.zip and run its build.sh first; keep its original Haswell libraries. Export a clean checkout of the same upstream pin without build artifacts to SOURCE. From an unpacked copy of this supplement:
```bash
bash build_native.sh SOURCE /path/to/original-pilot ./native-libraries
taskset -c 2 python3 compare.py /path/to/QVAPORf48.bin.f32 /path/to/original-pilot ./native-libraries ./replay.csv
```
Choose an available physical or logical CPU in place of 2. The old and new archives contain scripts, not dataset or compiled libraries. Original pilot README has the data URL. This supplement ships the paired CSV, summary, environment and build log.
