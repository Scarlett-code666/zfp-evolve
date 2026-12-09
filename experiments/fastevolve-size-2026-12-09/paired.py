"""Select one extra tile shape on development data and evaluate the two-encoder policy."""
import argparse
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from trial import SEED, Zfp, cases
from adaptive import compress, decompress, max_error


def encode_pair(pool, zfp, data, cap, reference, tiles):
    if cap == 0 or len(tiles) == 1:
        return compress(zfp, data, cap, tile_shape=tiles[0], reference=reference)
    jobs = [pool.submit(compress, zfp, data, cap, tile_shape=tile, reference=reference)
            for tile in tiles]
    return min((job.result() for job in jobs), key=len)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pilot", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--library", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    history = json.loads((args.pilot / "history.json").read_text())
    base, candidates = history[0], history[1:]
    def pair_cost(candidate):
        return sum(map(min, zip(base["cases"], candidate["cases"])))
    extra = min(candidates, key=pair_cost)
    tiles = [tuple(base["tile"]), tuple(extra["tile"])]
    assert tiles[0] == SEED.tile
    spec = dict(tiles=tiles, baseline_dev=base["bytes"], pair_dev=pair_cost(extra))
    (args.output / "frozen.json").write_text(json.dumps(spec, indent=2))
    original = json.loads((args.pilot / "manifest.json").read_text())
    entries = []
    for entry in original:
        if entry["split"] == "holdout":
            entries.append(entry)
            # Same ROI extents, disjoint from both archived ROIs along x.
            roi = [[a, b] for a, b in entry["roi"]]
            roi[2] = [0, roi[2][1] - roi[2][0]]
            assert all(roi[2][1] <= e["roi"][2][0] for e in original if e["file"] == entry["file"])
            entries.append(dict(entry, id=entry["id"].replace("holdout", "fresh_x0"),
                                split="fresh", roi=roi))
    manifest = args.output / "manifest.json"
    manifest.write_text(json.dumps(entries, indent=2))
    zfp = Zfp(args.library)
    with ThreadPoolExecutor(max_workers=2) as pool, (args.output / "timings.csv").open("w", newline="") as f:
        writer = None
        for split in ("holdout", "fresh"):
            for name, data, rel, requested, cap, setting, reference in cases(zfp, manifest, split):
                for rep in range(3):
                    for paired in ([False, True] if rep % 2 == 0 else [True, False]):
                        start = time.perf_counter()
                        payload = encode_pair(pool, zfp, data, cap, reference, tiles if paired else tiles[:1])
                        seconds = time.perf_counter() - start
                        decoded = decompress(zfp, payload)
                        error = max_error(data, decoded)
                        if not error <= cap <= requested or len(payload) > len(reference):
                            raise ValueError(name)
                        row = dict(split=split, case=name, rel=rel, rep=rep, paired=paired,
                                   size=len(payload), native=len(reference), seconds=seconds, error=error, cap=cap)
                        if writer is None:
                            writer = csv.DictWriter(f, fieldnames=row)
                            writer.writeheader()
                        writer.writerow(row)
                f.flush()
                print(name, rel, flush=True)


if __name__ == "__main__":
    main()
