"""Exercise adaptive zfp on partial tiles, both float types and native fallback."""

import argparse
from pathlib import Path

import numpy as np

from adaptive import (HEADER, LAYOUTS, MAGIC, Zfp, best_native, compress, decompress,
                      from_layout, max_error, pack_quantized, to_layout)


def verify(zfp):
    rng = np.random.default_rng(2437)
    for scalar, dtype in ((3, np.float32), (4, np.float64)):
        data = np.asfortranarray(rng.uniform(-1, 1, (7, 9, 13)).astype(dtype))
        cap = 0.01
        native, native_error, _ = best_native(zfp, data, cap)
        encoded = compress(zfp, data, native_error, tile_shape=(4, 8, 8), reference=native)
        assert max_error(data, decompress(zfp, encoded)) <= native_error
        assert len(encoded) <= len(native)
        lossless = compress(zfp, data, 0)
        assert lossless.startswith(b"zfp")
        assert data.tobytes() == decompress(zfp, lossless).tobytes()

        for layout in LAYOUTS:
            np.testing.assert_array_equal(from_layout(to_layout(data, layout), data.shape, layout), data)
            record = pack_quantized(zfp, data, cap, dtype(0), (layout,), None)
            frame = HEADER.pack(MAGIC, scalar, *data.shape, *data.shape, cap) + record
            assert max_error(data, decompress(zfp, frame)) <= cap
            try:
                decompress(zfp, frame[:-1])
            except ValueError:
                pass
            else:
                raise AssertionError("truncated tile was accepted")

        ramp = np.indices((9, 13, 17), dtype=dtype)
        data = 1024 + ramp[0] * 0.25 + ramp[1] * 0.125 + ramp[2] * 0.0625
        encoded = compress(zfp, data, 0.0001, tile_shape=(5, 7, 9), affine=True)
        assert max_error(data, decompress(zfp, encoded)) <= 0.0001
        assert encoded.startswith(MAGIC), "expected an adaptive stream for the affine field"
    print("Both float types, six layouts, odd-sized tiles and native fallback passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    verify(Zfp(parser.parse_args().library))
