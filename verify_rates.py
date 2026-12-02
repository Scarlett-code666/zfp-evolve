"""Check fixed-rate truncation across block and stream word boundaries."""

import argparse
from pathlib import Path

import numpy as np

from benchmark import Encoder, Zfp


def verify(baseline, candidate):
    rng = np.random.default_rng(10938)
    counts = 0
    for dtype in (np.int32, np.int64):
        hi = 2 ** (np.iinfo(dtype).bits - 4)
        data = rng.integers(-hi, hi, size=(7, 9, 13), dtype=dtype)
        sparse = np.zeros_like(data)
        sparse[::3, ::3, ::3] = data[::3, ::3, ::3]
        # One through 130 bits per block includes sub-word budgets and unaligned
        # block starts. The final three dimensions all have partial blocks.
        for field in (data, sparse):
            for budget in range(1, 131):
                with Encoder(baseline, field, "rate", budget / 64) as ref, Encoder(
                    candidate, field, "rate", budget / 64
                ) as fast:
                    ref_size, _ = ref.compress()
                    fast_size, _ = fast.compress()
                    payload = fast.buffer[:fast_size]
                    if ref.buffer[:ref_size] != payload:
                        raise AssertionError(f"{field.dtype}, {budget} bits per block")
                    if ref.decode(payload).tobytes() != fast.decode(payload).tobytes():
                        raise AssertionError(f"cross-decode failed for {field.dtype}, {budget} bits")
                    counts += 1
    print(f"{counts} byte-exact integer fixed-rate cases passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("optimized", type=Path)
    args = parser.parse_args()
    verify(Zfp(args.baseline), Zfp(args.optimized))
