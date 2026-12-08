#!/usr/bin/env python3
"""Audit raw Stage 3 timings and compare within-host ablation speedups."""

import argparse
import csv
import math
import statistics
from pathlib import Path

MODES = ("raw_zfp", "separate", "fused_verify", "fast_fit",
         "direct_recon", "direct_stats", "direct_fast_orig")
CASES = {
    "TC_0.001": (25_000_000, 0.001, 5),
    "TC_0.0001": (25_000_000, 0.0001, 5),
    "P_0.001": (25_000_000, 0.001, 5),
    "P_0.0001": (25_000_000, 0.0001, 5),
    "tail": (67 * 65 * 33, 0.001, 3),
    "stress": (17 * 19 * 21, 0.0001, 3),
}
PHASES = ("stats_s", "compress_s", "decode_fit_s", "fit_s", "verify_s", "pack_s")
SPEEDUPS = ("encode_vs_separate", "encode_vs_fast_fit", "roundtrip_vs_fast_fit",
            "encode_overhead_vs_raw", "encode_vs_predecessor")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_case(folder, label, spec):
    size, relative_bound, reps = spec
    path = folder / f"{label}_encode_timings.csv"
    with path.open(newline="") as file:
        rows = list(csv.DictReader(file))
    expected_modes = {(r, m) for r in range(reps) for m in MODES}
    expected_order = {(r, o) for r in range(reps) for o in range(len(MODES))}
    require(len(rows) == len(expected_modes), f"{path}: wrong row count")
    require({(int(row["round"]), row["mode"]) for row in rows} == expected_modes,
            f"{path}: incomplete mode/round coverage")
    require({(int(row["round"]), int(row["order"])) for row in rows} == expected_order,
            f"{path}: incomplete round/order coverage")

    variants = {mode: [] for mode in MODES}
    for row in rows:
        mode = row["mode"]
        loc = f"{path} round {row['round']} mode {mode}"
        require(row["label"] == label and int(row["n"]) == size
                and float(row["rel_eb"]) == relative_bound, f"{loc}: unexpected input")
        require(all(math.isfinite(float(row[key])) and float(row[key]) >= 0
                    for key in (*PHASES, "sum_drift", "squares_drift")), f"{loc}: invalid value")
        require(all(math.isfinite(float(row[key])) and float(row[key]) > 0
                    for key in ("encode_s", "decode_s", "total_s")), f"{loc}: invalid timing")
        require(int(row["violations"]) == 0 and 0 <= float(row["max_abs_error"]) <= float(row["abs_eb"]),
                f"{loc}: pointwise error gate failed")
        if mode != "raw_zfp":
            require(max(float(row["sum_drift"]), float(row["squares_drift"])) <= 1e-7,
                    f"{loc}: conservation gate failed")
        if mode.startswith("direct_"):
            require(row["payload_equal"] == "1", f"{loc}: stock payload mismatch")
        if mode in ("separate", "fused_verify"):
            require(row["same_reference"] == "1", f"{loc}: canonical FP32 output mismatch")
        variants[mode].append(row)
    return variants


def summarize(label, groups):
    med = {
        mode: {key: statistics.median(float(row[key]) for row in rows)
               for key in ("encode_s", "decode_s", "total_s", "cr", *PHASES)}
        for mode, rows in groups.items()
    }
    output = {}
    for index, (mode, rows) in enumerate(groups.items()):
        result = med[mode]
        encode = result["encode_s"]
        previous = None if index == 0 else MODES[index - 1]
        output[mode] = {
            **result, "encode_gbps": int(rows[0]["n"]) * 4 / encode / 1e9,
            "encode_vs_separate": med["separate"]["encode_s"] / encode,
            "encode_vs_fast_fit": med["fast_fit"]["encode_s"] / encode,
            "roundtrip_vs_fast_fit": med["fast_fit"]["total_s"] / result["total_s"],
            "encode_overhead_vs_raw": encode / med["raw_zfp"]["encode_s"],
            "encode_vs_predecessor": med[previous]["encode_s"] / encode if previous else None,
            "packet_bytes": rows[0]["packet_bytes"],
        }
        require(len({row["packet_bytes"] for row in rows}) == 1, f"{label}/{mode}: variable packet size")
    return output


def write_csv(path, rows):
    with path.open("x", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(m1, x86, out):
    require((m1 / "data_hashes.txt").read_bytes() == (x86 / "data_hashes.txt").read_bytes(),
            "Input SHA-256 records differ")
    comparison, correctness = [], []
    for label, spec in CASES.items():
        platforms = {"m1": read_case(m1, label, spec), "x86": read_case(x86, label, spec)}
        values = {platform: summarize(label, groups) for platform, groups in platforms.items()}
        for mode in MODES:
            arm, intel = values["m1"][mode], values["x86"][mode]
            comparison.append({
                "case": label, "n": spec[0], "rel_eb": spec[1], "reps_per_platform": spec[2], "mode": mode,
                **{f"m1_{key}": value for key, value in arm.items()},
                **{f"x86_{key}": value for key, value in intel.items()},
                "x86_over_m1_encode_time": intel["encode_s"] / arm["encode_s"],
            })
            for platform, groups in platforms.items():
                rows = groups[mode]
                correctness.append({
                    "platform": platform, "case": label, "mode": mode,
                    "rows": len(rows), "violations": sum(int(row["violations"]) for row in rows),
                    "max_abs_error": max(float(row["max_abs_error"]) for row in rows),
                    "abs_eb": float(rows[0]["abs_eb"]),
                    "max_sum_drift": max(float(row["sum_drift"]) for row in rows),
                    "max_squares_drift": max(float(row["squares_drift"]) for row in rows),
                    "same_reference_rows": sum(row["same_reference"] == "1" for row in rows),
                    "stock_payload_match_rows": (sum(row["payload_equal"] == "1" for row in rows)
                                                 if mode.startswith("direct_") else ""),
                    "conservation_gate": "pass" if mode != "raw_zfp" else "not_applicable",
                })

    geomeans = []
    for mode in MODES:
        rows = [row for row in comparison if row["mode"] == mode
                and row["case"] not in ("tail", "stress")]
        summary = {"mode": mode, "real_cases": len(rows)}
        for platform in ("m1", "x86"):
            for key in SPEEDUPS:
                col = f"{platform}_{key}"
                summary[col] = math.prod(row[col] for row in rows) ** (1 / len(rows)) if rows[0][col] else None
        geomeans.append(summary)
    out.mkdir()
    write_csv(out / "comparison.csv", comparison)
    write_csv(out / "mode_geomeans.csv", geomeans)
    write_csv(out / "correctness.csv", correctness)
    print(f"PASS: {sum(r['rows'] for r in correctness)} raw timing records on two platforms.")
    print("PASS: all seven modes, four real and two synthetic cases per platform.")
    print("PASS: input checksums, finite timings, pointwise bounds, conservation and direct payload flags.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m1", type=Path, required=True)
    parser.add_argument("--x86", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.m1, args.x86, args.out)
