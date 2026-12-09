#!/usr/bin/env python3
"""Audit each trial and summarize paired duration ratios."""

import csv
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = ("fast_fit", "direct_recon", "direct_stats")
BOUNDS = ("0.001", "0.0001")
DATASETS = {"Isabel_P12": 25_000_000, "Isabel_TC24": 25_000_000,
            "Isabel_P36": 25_000_000, "Nyx_density": 512 * 512 * 96}
REPS = 3


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit(path, n, bound):
    with path.open(newline="") as file:
        rows = list(csv.DictReader(file))
    expected = {(str(r), mode) for r in range(REPS) for mode in MODES}
    check(len(rows) == len(expected) and {(r["round"], r["mode"]) for r in rows} == expected,
          f"{path}: incomplete paired timings")
    check({(r["round"], r["order"]) for r in rows} ==
          {(str(r), str(i)) for r in range(REPS) for i in range(len(MODES))}, f"{path}: invalid run order")
    grouped = {mode: {} for mode in MODES}
    for row in rows:
        case = f"{path.name}/{row['round']}/{row['mode']}"
        check(int(row["n"]) == n and float(row["rel_eb"]) == float(bound), f"{case}: wrong input")
        check(int(row["violations"]) == 0 and 0 <= float(row["max_abs_error"]) <= float(row["abs_eb"]),
              f"{case}: pointwise error exceeded bound")
        check(all(0 <= float(row[key]) <= 1e-7 for key in ("sum_drift", "squares_drift")),
              f"{case}: conservation threshold failed")
        check(row["mode"] == "fast_fit" or row["payload_equal"] == "1",
              f"{case}: stock-codec parity failed")
        check(row["mode"] != "fast_fit" or row["fast_fit_bitwise"] == "1",
              f"{case}: reference changed between runs")
        changed = int(row["fast_fit_changed_values"])
        check(0 <= changed <= n and (row["fast_fit_bitwise"] == "1") == (changed == 0),
              f"{case}: invalid bitwise result")
        check(all(math.isfinite(float(row[key])) and float(row[key]) > 0
                  for key in ("encode_s", "decode_s", "total_s")), f"{case}: invalid timing")
        grouped[row["mode"]][int(row["round"])] = row
    return grouped


def summarize(dataset, bound, groups):
    def med(rows, field):
        return statistics.median(float(r[field]) for r in rows.values())

    rows = []
    for mode, timed in groups.items():
        reference = groups["fast_fit"]
        encode = med(timed, "encode_s")
        paired = [float(reference[r]["encode_s"]) / float(timed[r]["encode_s"]) for r in range(REPS)]
        rows.append(dict(
            dataset=dataset, rel_eb=bound, mode=mode, reps=REPS,
            encode_median_s=encode, roundtrip_median_s=med(timed, "total_s"),
            encode_speedup=med(reference, "encode_s") / encode,
            total_speedup=med(reference, "total_s") / med(timed, "total_s"),
            min_paired_encode_speedup=min(paired), max_paired_encode_speedup=max(paired),
            faster_rounds=sum(s > 1 for s in paired),
            pointwise_violations=sum(int(r["violations"]) for r in timed.values()),
            max_abs_error=max(float(r["max_abs_error"]) for r in timed.values()),
            abs_eb=timed[0]["abs_eb"],
            max_sum_drift=max(float(r["sum_drift"]) for r in timed.values()),
            max_squares_drift=max(float(r["squares_drift"]) for r in timed.values()),
            bitwise_matches=sum(r["fast_fit_bitwise"] == "1" for r in timed.values()),
            separate_bitwise_matches=sum(r["same_reference"] == "1" for r in timed.values()),
            max_changed_values_vs_fast_fit=max(int(r["fast_fit_changed_values"]) for r in timed.values()),
            max_abs_delta_vs_fast_fit=max(float(r["fast_fit_max_delta"]) for r in timed.values()),
        ))
    return rows


def main():
    results = []
    for dataset, size in DATASETS.items():
        for bound in BOUNDS:
            source = ROOT / "runs" / dataset / f"{dataset}_{bound}_encode_timings.csv"
            results.extend(summarize(dataset, bound, audit(source, size, bound)))
    for label, size, bound in (("tail", 67 * 65 * 33, "0.001"), ("stress", 17 * 19 * 21, "0.0001")):
        source = ROOT / "screening" / f"{label}_encode_timings.csv"
        results.extend(summarize(label, bound, audit(source, size, bound)))
    with (ROOT / "summary.csv").open("x", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"PASS timing and correctness audit for {sum(r['reps'] for r in results)} rows")
    for mode in MODES[1:]:
        rows = [r for r in results if r["dataset"] in DATASETS and r["mode"] == mode]
        summarize_metric = lambda field: math.prod(r[field] for r in rows) ** (1 / len(rows))
        print(mode, f"real {len(rows)} cases", "encode speedup", summarize_metric("encode_speedup"),
              "roundtrip speedup", summarize_metric("total_speedup"),
              f"paired wins {sum(r['faster_rounds'] for r in rows)}/{REPS * len(rows)}",
              f"fast_fit bitwise matches {sum(r['bitwise_matches'] for r in rows)}/{REPS * len(rows)}")
        for row in rows:
            print(row["dataset"], row["rel_eb"], f"encode {row['encode_speedup']:.4f}×",
                  f"roundtrip {row['total_speedup']:.4f}×", f"parity {row['bitwise_matches']}/{REPS}")


if __name__ == "__main__":
    main()
