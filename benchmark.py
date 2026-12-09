#!/usr/bin/env python3
"""Compare two zfp builds on the local SDRBench 3D regions."""

import argparse
import csv
import ctypes as ct
import json
from pathlib import Path
import statistics
import sys
import time

import numpy as np


_PTR = ct.c_void_p
_SIZE = ct.c_size_t
_DOUBLE = ct.c_double
_UINT = ct.c_uint
_INT = ct.c_int


class Zfp:
    def __init__(self, path):
        self.lib = ct.CDLL(str(path.resolve(strict=True)))
        signatures = {
            "zfp_field_1d": (_PTR, _PTR, _INT, _SIZE),
            "zfp_field_2d": (_PTR, _PTR, _INT, _SIZE, _SIZE),
            "zfp_field_3d": (_PTR, _PTR, _INT, _SIZE, _SIZE, _SIZE),
            "zfp_field_alloc": (_PTR,),
            "zfp_field_type": (_INT, _PTR),
            "zfp_field_dimensionality": (_UINT, _PTR),
            "zfp_field_size": (_SIZE, _PTR, ct.POINTER(_SIZE)),
            "zfp_field_set_pointer": (None, _PTR, _PTR),
            "zfp_field_free": (None, _PTR),
            "zfp_stream_open": (_PTR, _PTR),
            "zfp_stream_close": (None, _PTR),
            "zfp_stream_set_bit_stream": (None, _PTR, _PTR),
            "zfp_stream_set_rate": (_DOUBLE, _PTR, _DOUBLE, _INT, _UINT, _INT),
            "zfp_stream_set_accuracy": (_DOUBLE, _PTR, _DOUBLE),
            "zfp_stream_set_precision": (_UINT, _PTR, _UINT),
            "zfp_stream_set_reversible": (None, _PTR),
            "zfp_stream_maximum_size": (_SIZE, _PTR, _PTR),
            "zfp_stream_rewind": (None, _PTR),
            "zfp_compress": (_SIZE, _PTR, _PTR),
            "zfp_decompress": (_SIZE, _PTR, _PTR),
            "zfp_write_header": (_SIZE, _PTR, _PTR, _UINT),
            "zfp_read_header": (_SIZE, _PTR, _PTR, _UINT),
            "stream_open": (_PTR, _PTR, _SIZE),
            "stream_close": (None, _PTR),
        }
        for name, (result, *args) in signatures.items():
            func = getattr(self.lib, name)
            func.restype = result
            func.argtypes = args


class Encoder:
    def __init__(self, zfp, data, mode, setting):
        self.lib = zfp.lib
        self.data = data
        scalar_type = {"int32": 1, "int64": 2, "float32": 3, "float64": 4}[data.dtype.name]
        make_field = getattr(self.lib, f"zfp_field_{data.ndim}d")
        self.field = make_field(data.ctypes.data, scalar_type, *data.shape[::-1])
        self.stream = self.lib.zfp_stream_open(None)
        if mode == "accuracy":
            self.lib.zfp_stream_set_accuracy(self.stream, setting)
        elif mode == "rate":
            self.lib.zfp_stream_set_rate(self.stream, setting, scalar_type, data.ndim, 0)
        elif mode == "precision":
            self.lib.zfp_stream_set_precision(self.stream, setting)
        else:
            self.lib.zfp_stream_set_reversible(self.stream)
        capacity = self.lib.zfp_stream_maximum_size(self.stream, self.field)
        self.buffer = ct.create_string_buffer(capacity)
        self.bits = self.lib.stream_open(self.buffer, capacity)
        self.lib.zfp_stream_set_bit_stream(self.stream, self.bits)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.lib.stream_close(self.bits)
        self.lib.zfp_stream_close(self.stream)
        self.lib.zfp_field_free(self.field)

    def compress(self, header=False):
        self.lib.zfp_stream_rewind(self.stream)
        if header and not self.lib.zfp_write_header(self.stream, self.field, 7):
            raise ValueError("array shape cannot be stored in a native zfp header")
        start = time.perf_counter_ns()
        size = self.lib.zfp_compress(self.stream, self.field)
        elapsed = time.perf_counter_ns() - start
        if not size:
            raise RuntimeError("zfp_compress failed")
        return size, elapsed

    def decode(self, payload):
        if len(payload) > len(self.buffer):
            raise ValueError("payload exceeds zfp's maximum size for this field")
        restored = np.empty_like(self.data)
        ct.memmove(self.buffer, payload, len(payload))
        self.lib.zfp_field_set_pointer(self.field, restored.ctypes.data)
        self.lib.zfp_stream_rewind(self.stream)
        size = self.lib.zfp_decompress(self.stream, self.field)
        self.lib.zfp_field_set_pointer(self.field, self.data.ctypes.data)
        if size != len(payload):
            raise RuntimeError("zfp_decompress did not consume the compressed stream")
        return restored


def benchmark(baseline, optimized, data, mode, setting, repeats):
    with Encoder(baseline, data, mode, setting) as ref, Encoder(
        optimized, data, mode, setting
    ) as fast:
        times = [[], []]
        for coder in (ref, fast):
            coder.compress()
        for rep in range(repeats):
            for index in (0, 1) if rep % 2 == 0 else (1, 0):
                coder = (ref, fast)[index]
                _, elapsed = coder.compress()
                times[index].append(elapsed)

        ref_size, _ = ref.compress()
        fast_size, _ = fast.compress()
        ref_payload, fast_payload = ref.buffer[:ref_size], fast.buffer[:fast_size]
        if ref_payload != fast_payload:
            raise AssertionError(f"{mode} produced a different byte stream")
        decoded_ref = ref.decode(fast_payload)
        decoded_fast = fast.decode(ref_payload)
        if decoded_ref.tobytes() != decoded_fast.tobytes():
            raise AssertionError("cross-decoded arrays differ")
        if mode == "reversible" and decoded_ref.tobytes() != data.tobytes():
            raise AssertionError("reversible mode changed the original bytes")
        error = np.max(np.abs(decoded_ref.astype(np.float64) - data))
        if mode == "accuracy" and error > setting:
            raise AssertionError(f"maximum error {error} exceeds {setting}")
        base_mbs, opt_mbs = [data.nbytes * 1e3 / statistics.median(t) for t in times]
        return {
            "bytes": ref_size,
            "max_abs_error": f"{error:.9g}",
            "baseline_mb_s": f"{base_mbs:.2f}",
            "optimized_mb_s": f"{opt_mbs:.2f}",
            "speedup": f"{opt_mbs / base_mbs:.4f}",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("optimized", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=11)
    parser.add_argument("--split", choices=("dev", "holdout", "full", "all"), default="holdout")
    args = parser.parse_args()
    if args.repeats < 3:
        parser.error("--repeats must be at least 3")
    ref, fast = Zfp(args.baseline), Zfp(args.optimized)
    if ct.cast(ref.lib.zfp_compress, _PTR).value == ct.cast(fast.lib.zfp_compress, _PTR).value:
        parser.error("baseline and optimized paths loaded the same zfp library")
    fields = ["dataset", "dtype", "shape_zyx", "mode", "setting", "bytes", "max_abs_error",
              "baseline_mb_s", "optimized_mb_s", "speedup"]
    writer = csv.DictWriter(sys.stdout, fieldnames=fields)
    writer.writeheader()
    for entry in json.loads(args.manifest.read_text()):
        if args.split != "all" and entry["split"] != args.split:
            continue
        source = np.memmap(args.manifest.parent / entry["file"], mode="r",
                           dtype=entry["dtype"], shape=tuple(entry["shape"]))
        data = np.ascontiguousarray(source[tuple(slice(lo, hi) for lo, hi in entry["roi"])],
                                    dtype=source.dtype.newbyteorder("="))
        tolerance = (float(data.max()) - float(data.min())) * 1e-3
        for mode, setting in (("accuracy", tolerance), ("rate", 8),
                              ("precision", 16), ("reversible", None)):
            result = benchmark(ref, fast, data, mode, setting, args.repeats)
            writer.writerow(dict(result, dataset=entry["id"], dtype=data.dtype.name,
                                 shape_zyx="x".join(map(str, data.shape)), mode=mode,
                                 setting=setting))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
