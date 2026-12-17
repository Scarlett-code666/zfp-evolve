# Cloud CPU experiments (2026-12-13 to 2026-12-17)
These are research artifacts only; they do not change the default library, NEON path, or GPU code.
- [Xeon AVX2 encoding pilot](xeon-pilot/README.md) and [same-session compiler control](xeon-native/README.md): full QVAPOR, stock versus AVX2.
- [AMD EPYC encoding experiments](epyc-encoder/README.md): AVX512 was effectively tied with earlier AVX2. Adding zero-run bulk writes to AVX2 led to +18.1% geometric-mean throughput over prior AVX2 for three tested fixed-rate cases. The two fields were both Isabel. Bitstreams matched.
- [Frozen cross-dataset replay](cross-dataset/REPORT.md) and [method](cross-dataset/README.md): ZFP Stage 4 corrected decoding (not the encoder changes above), SPERR, and Falcons. Raw measurements, dataset hashes, and a shared reproducer are included. Copy this directory to a fresh parent before executing the reproducer, since it creates neighboring checkout directories.
GPU EXP07 is out of scope.
