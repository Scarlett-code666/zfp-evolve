#!/usr/bin/env python3
"""Audit the saved comparison and NEON timings and summarize NEON speed."""

import argparse
import csv
import json
import math
import statistics
from collections import Counter
from pathlib import Path

from run_comparison import BASELINES, BOUNDS, HOLDOUT_REPS, SEEDS, TRAIN_REPS, validate


def read_json(path):
    return json.loads(path.read_text())


def check_comparison(out):
    counts = Counter()
    ids = set()
    trials = read_json(out / "frozen_selections.json")
    if [trial["seed"] for trial in trials] != list(SEEDS):
        raise ValueError("Incomplete trial sequence")
    for result in trials:
        seed = result["seed"]
        trial = out / f"seed_{seed}"
        scores1 = read_json(trial / "round1_scores.json")["scores"]
        if result != read_json(trial / "frozen_selection.json"):
            raise ValueError(f"Frozen selection changed for seed {seed}")
        recorded = {}
        for label in ("round1_model", "no_feedback_model", "feedback_model"):
            folder = trial / label
            proposal = read_json(folder / "selection.json")
            events = [json.loads(line) for line in
                      (folder / proposal.get("events", "events.jsonl")).read_text().splitlines()]
            thread_ids = [event["thread_id"] for event in events if event["type"] == "thread.started"]
            if thread_ids != [proposal["thread_id"]] or events[-1]["type"] != "turn.completed":
                raise ValueError(f"Unverified successful model session: {folder}")
            if any(event.get("item", {}).get("type") not in (None, "agent_message", "reasoning", "error")
                   for event in events):
                raise ValueError(f"Unexpected CLI tool activity: {folder}")
            recorded[label] = proposal["candidates"]
            if proposal["thread_id"] in ids:
                raise ValueError("Reused Codex CLI thread")
            ids.add(proposal["thread_id"])
        blind_prompt = (trial / "no_feedback_model" / "prompt.txt").read_text()
        feedback_prompt = (trial / "feedback_model" / "prompt.txt").read_text()
        payload = json.dumps({key: round(value, 6) for key, value in scores1.items()})
        if blind_prompt.replace("speedups vs separate: null.", f"speedups vs separate: {payload}.") != feedback_prompt:
            raise ValueError(f"Unexpected prompt difference for seed {seed}")
        if recorded["round1_model"] != result["round1"]:
            raise ValueError(f"Round-one candidates changed for seed {seed}")
        round2_names = set()
        for arm, eligible in result["arms"].items():
            if eligible[1:] != recorded[f"{arm}_model"]:
                raise ValueError(f"Selected candidates diverged from {arm} proposal for seed {seed}")
            scores2 = result["round2_scores"]
            if result["winners"][arm] != max(eligible, key=scores2.__getitem__):
                raise ValueError(f"Frozen winner does not match training scores for seed {seed}")
            round2_names.update(eligible)
        for folder, names in (("round1", result["round1"]), ("round2", tuple(round2_names))):
            counts["comparison_tail_rows"] += len(validate(trial / folder / "tail.csv", names, 3))
            for bound in BOUNDS:
                counts["comparison_training_rows"] += len(
                    validate(trial / folder / f"TC_{bound}.csv", names, TRAIN_REPS))
    finalists = tuple({winner for trial in trials for winner in trial["winners"].values()})
    for bound in BOUNDS:
        counts["comparison_holdout_rows"] += len(
            validate(out / "paired_holdout" / f"P_{bound}.csv", finalists, HOLDOUT_REPS))
    counts["independent_cli_sessions"] = len(ids)
    return counts


def neon_summary(real, tail):
    summary = []
    cases = [(data, bound, real / f"{data}_{bound}.csv") for data in ("TC", "P") for bound in BOUNDS]
    cases += [("synthetic_tail", bound, tail / f"tail_{bound}.csv") for bound in BOUNDS]
    for data, bound, path in cases:
        rows = validate(path, ("rows", "neon"), 9)
        groups = {name: {} for name in (*BASELINES, "rows", "neon")}
        for row in rows:
            groups[row["variant"]][int(row["round"])] = float(row["seconds"])
        medians = {name: statistics.median(group.values()) for name, group in groups.items()}
        row = {"case": data, "rel_eb": bound, "reps": 9, "passed_rows": len(rows)}
        row.update({f"{name}_median_seconds": value for name, value in medians.items()})
        for base in (*BASELINES, "rows"):
            paired = [value / groups["neon"][rep] for rep, value in groups[base].items()]
            row[f"speedup_vs_{base}"] = medians[base] / medians["neon"]
            row[f"min_paired_vs_{base}"] = min(paired)
            row[f"max_paired_vs_{base}"] = max(paired)
        summary.append(row)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--neon", type=Path, required=True)
    parser.add_argument("--tail", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    counts = check_comparison(args.comparison)
    rows = neon_summary(args.neon, args.tail)
    counts["neon_real_rows"] = sum(row["passed_rows"] for row in rows if row["case"] != "synthetic_tail")
    counts["neon_tail_rows"] = sum(row["passed_rows"] for row in rows if row["case"] == "synthetic_tail")
    print(json.dumps(counts, indent=2))
    for base in (*BASELINES, "rows"):
        geometric_mean = math.prod(row[f"speedup_vs_{base}"] for row in rows if row["case"] != "synthetic_tail") ** 0.25
        print(f"NEON vs {base} geometric mean (real inputs): {geometric_mean:.6f}")
    with args.summary.open("x") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
