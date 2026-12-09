#!/usr/bin/env python3
"""Search adaptive zfp policies on development data, then score on holdout."""

import argparse
import csv
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
import statistics
import time

import numpy as np

from adaptive import MAGIC, Zfp, best_native, compress, decompress, max_error

RELATIVE_BOUNDS = (1e-3, 1e-4, 1e-5)
LAYOUT_SETS = {
    "volume": ("3d",),
    "axes": ("3d", "reverse"),
    "planes": ("3d", "xy", "xz", "yz"),
    "all": ("3d", "reverse", "xy", "xz", "yz", "1d"),
}


@dataclass(frozen=True)
class Policy:
    tile: tuple = (16, 48, 48)
    layouts: str = "volume"
    center: bool = False
    max_level: int = 3
    quant: bool = False
    affine: bool = False


def cases(zfp, manifest, split):
    for entry in json.loads(manifest.read_text()):
        if entry["split"] != split:
            continue
        source = np.memmap(manifest.parent / entry["file"], mode="r",
                           dtype=entry["dtype"], shape=tuple(entry["shape"]))
        data = np.ascontiguousarray(source[tuple(slice(lo, hi) for lo, hi in entry["roi"])],
                                    dtype=source.dtype.newbyteorder("="))
        value_range = float(data.max()) - float(data.min())
        for relative in RELATIVE_BOUNDS:
            requested = value_range * relative
            reference, measured, configured = best_native(zfp, data, requested)
            yield entry["id"], data, relative, requested, measured, configured, reference


def evaluate(zfp, batch, policy):
    rows = []
    for name, data, relative, requested, cap, native_setting, reference in batch:
        start = time.perf_counter()
        encoded = compress(zfp, data, cap, policy.tile, LAYOUT_SETS[policy.layouts],
                           policy.center, policy.max_level, policy.quant, policy.affine,
                           reference=reference)
        encode_seconds = time.perf_counter() - start
        start = time.perf_counter()
        error = max_error(data, decompress(zfp, encoded))
        decode_seconds = time.perf_counter() - start
        if not error <= cap <= requested or len(encoded) > len(reference):
            raise AssertionError(f"failed the matched-error check for {name} at {relative:g}")
        rows.append(dict(dataset=name, dtype=data.dtype.name, shape_zyx="x".join(map(str, data.shape)),
                         relative_bound=relative, requested_bound=requested,
                         native_setting=native_setting, native_max_error=cap,
                         adaptive_max_error=error, native_bytes=len(reference),
                         adaptive_bytes=len(encoded), format="adaptive" if encoded.startswith(MAGIC)
                         else "native", adaptive_encode_seconds=round(encode_seconds, 6),
                         adaptive_decode_check_seconds=round(decode_seconds, 6)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    zfp = Zfp(args.library)
    development = list(cases(zfp, args.manifest, "dev"))
    if not development:
        parser.error("the manifest contains no development data")
    archive = {}
    seed = Policy()

    def score(policy):
        if policy not in archive:
            rows = evaluate(zfp, development, policy)
            ratios = [r["adaptive_bytes"] / r["native_bytes"] for r in rows]
            archive[policy] = statistics.geometric_mean(ratios)
            print(f"{policy}  saved {1 - archive[policy]:.2%}", flush=True)
        return archive[policy]

    mutations = [
        {"tile": (4, 24, 24)}, {"tile": (8, 32, 32)}, {"tile": (32, 64, 96)},
        {"layouts": "axes"}, {"layouts": "planes"}, {"layouts": "all"},
        {"center": True}, {"max_level": 4}, {"quant": True}, {"affine": True},
    ]
    population = [seed] + [replace(seed, **mutation) for mutation in mutations]
    parents = sorted(population, key=score)[:2]
    for parent in parents:
        for mutation in mutations:
            score(replace(parent, **mutation))
    for _ in range(3):
        parent = min(archive, key=archive.get)
        for mutation in mutations:
            score(replace(parent, **mutation))
        if parent == min(archive, key=archive.get):
            break
    parent = min(archive, key=archive.get)
    for tile in ((4, 16, 16), (4, 16, 32), (4, 32, 48), (8, 24, 24), (1, 32, 48)):
        score(replace(parent, tile=tile))
    winner = min(archive, key=archive.get)
    holdout = list(cases(zfp, args.manifest, "holdout"))
    if not holdout:
        parser.error("the manifest contains no holdout data")
    rows = evaluate(zfp, holdout, winner)
    with (args.output / "holdout.csv").open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    history = {"winner": asdict(winner), "relative_bounds": RELATIVE_BOUNDS,
               "development": [{"policy": asdict(policy), "byte_ratio": ratio}
                               for policy, ratio in archive.items()]}
    (args.output / "search.json").write_text(json.dumps(history, indent=2) + "\n")
    print(f"Winner {winner}", flush=True)


if __name__ == "__main__":
    main()
