#!/usr/bin/env python3
"""Paired, fresh-session Codex proposals with a shared round-one benchmark."""

import argparse
import csv
import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RUN = Path(__file__).resolve().parent
HARNESS = RUN / "harness"
sys.path.insert(0, str(HARNESS / "search"))
from llm_driver import read_scores

MODEL = "gpt-6.2-sol"
EFFORT = "low"
SEEDS = (22, 23, 24)
BOUNDS = ("0.001", "0.0001")
TRAIN_REPS, HOLDOUT_REPS = 5, 9
BASELINES = ("separate", "phase1_rows")
FLAGS = "-mcpu=apple-m1"
DESCRIPTIONS = {
    "rows": "4-value scalar row unroll",
    "flat": "flatten the row index",
    "local": "transform 64 contiguous values before copying",
    "rowptr": "advance row pointers incrementally",
    "scalar_unroll2": "two-row scalar unroll",
    "plane_local": "transform 16 values before copying",
    "neon": "explicit two-lane FP64 ARM NEON",
}


def write_json(path, value):
    with path.open("x") as file:
        json.dump(value, file, indent=2)
        file.write("\n")


def announce(message):
    print(datetime.now().astimezone().isoformat(timespec="seconds"), message, flush=True)


def check_input(data, name):
    expected = {name: digest for digest, name in
                (line.split() for line in (HARNESS / "input_sha256.txt").read_text().splitlines())}
    digest = hashlib.sha256()
    with (data / name).open("rb") as input_file:
        for chunk in iter(lambda: input_file.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected[name]:
        raise ValueError(f"SHA-256 mismatch for {name}")
    announce(f"SHA-256 verified for {name}: {digest.hexdigest()}")


def propose(folder, round_number, allowed, scores):
    folder.mkdir(exist_ok=True)
    selection = folder / "selection.json"
    if selection.exists():
        announce(f"Reusing saved proposal {folder.parent.name}/{folder.name}")
        return json.loads(selection.read_text())["candidates"]
    attempt = folder
    if (folder / "prompt.txt").exists():
        attempt_number = 2
        while (folder / f"attempt_{attempt_number}").exists():
            attempt_number += 1
        attempt = folder / f"attempt_{attempt_number}"
        attempt.mkdir()
    workdir = attempt / "prompt_only"
    workdir.mkdir()
    result = attempt / "model_output.json"
    description = {name: DESCRIPTIONS[name] for name in allowed}
    prompt = (
        f"Select exactly 3 new kernel transformations for round {round_number}. "
        "Do not read or modify files, call tools, or run commands.\n"
        "Target: Apple M1, Apple clang 17, -mcpu=apple-m1 -O3 -ffp-contract=off. "
        "Maximize end-to-end ZFP corrected decode throughput while preserving "
        "bit-identical FP32 output via separate FP64 multiply and add. "
        "Candidates only change the affine correction inside the decode loop.\n"
        f"Allowed new names and descriptions: {json.dumps(description)}.\n"
        f"Previous training speedups vs separate: {json.dumps(scores)}.\n"
        'Return only JSON in the form {"candidates":["name","name","name"]}.\n'
    )
    (attempt / "prompt.txt").write_text(prompt)
    if (folder / "prompt.txt").read_text() != prompt:
        raise ValueError(f"Resume changed the original prompt in {folder}")
    cmd = [
        "codex", "exec", "--sandbox", "read-only", "--skip-git-repo-check",
        "--ephemeral", "--ignore-user-config", "-m", MODEL,
        "-c", f'model_reasoning_effort="{EFFORT}"', "--json",
        "-C", str(workdir), "-o", str(result), "-",
    ]
    write_json(attempt / "command.json", cmd)
    announce(f"Codex {folder.parent.name}/{folder.name}")
    with (attempt / "events.jsonl").open("x") as events, (attempt / "cli.stderr.log").open("x") as stderr:
        subprocess.run(cmd, input=prompt, text=True, stdout=events, stderr=stderr, check=True, timeout=120)
    events = [json.loads(line) for line in (attempt / "events.jsonl").read_text().splitlines()]
    thread_ids = [event["thread_id"] for event in events if event["type"] == "thread.started"]
    if len(thread_ids) != 1 or not any(event["type"] == "turn.completed" for event in events):
        raise ValueError(f"Missing completed CLI turn in {folder}")
    for event in events:
        if event.get("item", {}).get("type") not in (None, "agent_message", "reasoning", "error"):
            raise ValueError(f"Unexpected CLI tool activity in {folder}: {event['item']['type']}")
    answer = result.read_text().strip()
    if answer.startswith("```") and answer.endswith("```"):
        answer = "\n".join(answer.splitlines()[1:-1])
    names = json.loads(answer)["candidates"]
    if not isinstance(names, list) or len(names) != 3 or not all(isinstance(name, str) for name in names):
        raise ValueError(f"Wrong proposal budget or response format in {folder}")
    if len(set(names)) != 3 or set(names) - set(allowed):
        raise ValueError(f"Proposal outside the allowlist in {folder}")
    write_json(selection, {"thread_id": thread_ids[0], "candidates": names,
                           "events": str((attempt / "events.jsonl").relative_to(folder))})
    announce(f"{folder.name} {names}")
    return names


def validate(csv_path, names, reps):
    with csv_path.open() as file:
        rows = list(csv.DictReader(file))
    expected = {(str(rep), name) for rep in range(reps) for name in (*BASELINES, *names)}
    observed = {(row["round"], row["variant"]) for row in rows}
    if observed != expected or len(rows) != len(expected) or any(row["passed"] != "1" for row in rows):
        raise ValueError(f"Incorrect output or incomplete raw data in {csv_path}")
    return rows


def measure(folder, names, data, field, reps, tail=True):
    if folder.exists():
        real_csvs = [folder / f"{field}_{bound}.csv" for bound in BOUNDS]
        if tail:
            validate(folder / "tail.csv", names, 3)
        for csv_path in real_csvs:
            validate(csv_path, names, reps)
        announce(f"Reusing validated raw timings in {folder}")
        return read_scores(real_csvs)
    folder.mkdir()
    env = dict(os.environ, CC="clang", CXX="clang++", EXTRA_FLAGS=FLAGS)
    with (folder / "build.log").open("x") as log:
        subprocess.run(["bash", "search/build_candidates.sh", str(folder), *names],
                       cwd=HARNESS, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    cases = [(bound, str(data / f"{field}f48.bin.f32"), ("500", "500", "100"),
              reps, f"{field}_{bound}") for bound in BOUNDS]
    if tail:
        cases.insert(0, ("0.001", "synthetic", ("67", "65", "33"), 3, "tail"))
    real_csvs = []
    with (folder / "benchmark.log").open("x") as log:
        for bound, input_path, shape, repeats, label in cases:
            announce(f"{folder.parent.name}/{folder.name} {label}")
            destination = folder / f"{label}.csv"
            cmd = [str(folder / "bench"), input_path, *shape, bound, str(repeats), label, str(destination)]
            print(json.dumps(cmd), file=log, flush=True)
            subprocess.run(cmd, cwd=HARNESS, stdout=log, stderr=subprocess.STDOUT, check=True)
            validate(destination, names, repeats)
            if label != "tail":
                real_csvs.append(destination)
    return read_scores(real_csvs)


def paired_table(out, trials):
    rows = []
    for bound in BOUNDS:
        with (out / "paired_holdout" / f"P_{bound}.csv").open() as file:
            raw = list(csv.DictReader(file))
        variants = {row["variant"] for row in raw}
        times = {}
        for variant in variants:
            timed = sorted((int(row["round"]), float(row["seconds"])) for row in raw if row["variant"] == variant)
            times[variant] = [seconds for _, seconds in timed]
        for trial in trials:
            for arm in ("feedback", "no_feedback"):
                variant = trial["winners"][arm]
                median = statistics.median(times[variant])
                phase1 = statistics.median(times["phase1_rows"])
                ratios = [a / b for a, b in zip(times["phase1_rows"], times[variant])]
                rows.append({
                    "seed": trial["seed"], "arm": arm, "variant": variant, "rel_eb": bound,
                    "reps": len(ratios), "median_seconds": median,
                    "speedup_vs_separate": statistics.median(times["separate"]) / median,
                    "speedup_vs_phase1": phase1 / median,
                    "paired_min_vs_phase1": min(ratios), "paired_max_vs_phase1": max(ratios),
                })
    with (out / "paired_summary.csv").open("x") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true", help="Reuse TCs and proposals already saved in --out")
    args = parser.parse_args()
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise SystemExit("Run on native arm64 macOS")
    data, out = args.data.resolve(), args.out.resolve()
    check_input(data, "TCf48.bin.f32")
    out.mkdir(exist_ok=args.resume)
    protocol = {
        "provider": "OpenAI Codex CLI", "model": MODEL, "model_reasoning_effort": EFFORT,
        "allowlist_order_seeds": SEEDS, "budgets_per_arm": [3, 3], "bounds": BOUNDS,
        "train": "Isabel TC48", "holdout": "Isabel P48", "train_reps": TRAIN_REPS,
        "holdout_reps": HOLDOUT_REPS, "flags": f"{FLAGS} -O3 -ffp-contract=off",
        "design": "Within each trial share round 1; commit a fresh no-feedback proposal before any "
                  "training measurement; then give measured round-one scores to a different fresh "
                  "session. Time the union of round-two candidates together and rank each arm's "
                  "own candidates plus the retained winner. Freeze all winners before shared P48 timing.",
        "winner_rule": "Maximize geometric mean of median separate/candidate time across TC bounds.",
    }
    protocol_file = out / "protocol.json"
    if protocol_file.exists():
        if json.loads(protocol_file.read_text()) != json.loads(json.dumps(protocol)):
            raise ValueError("Resume changed the experiment protocol")
    else:
        write_json(protocol_file, protocol)
    trials = []
    for seed in SEEDS:
        trial = out / f"seed_{seed}"
        trial.mkdir(exist_ok=args.resume)
        frozen = trial / "frozen_selection.json"
        if frozen.exists():
            trials.append(json.loads(frozen.read_text()))
            announce(f"Reusing frozen selection for trial {seed}")
            continue
        order = list(DESCRIPTIONS)
        random.Random(seed).shuffle(order)
        first = propose(trial / "round1_model", 1, order, None)
        remaining = [name for name in order if name not in first]
        blind = propose(trial / "no_feedback_model", 2, remaining, None)
        scores1 = measure(trial / "round1", first, data, "TC", TRAIN_REPS)
        incumbent = max(first, key=scores1.__getitem__)
        scores_file = trial / "round1_scores.json"
        round1_result = {"winner": incumbent, "scores": scores1}
        if scores_file.exists():
            if json.loads(scores_file.read_text()) != round1_result:
                raise ValueError(f"Saved round-one scores diverged for trial {seed}")
        else:
            write_json(scores_file, round1_result)
        feedback = propose(trial / "feedback_model", 2, remaining,
                           {key: round(value, 6) for key, value in scores1.items()})
        eligible = {"feedback": [incumbent, *feedback], "no_feedback": [incumbent, *blind]}
        union = [name for name in order if name in {*eligible["feedback"], *eligible["no_feedback"]}]
        scores2 = measure(trial / "round2", union, data, "TC", TRAIN_REPS)
        winners = {arm: max(names, key=scores2.__getitem__) for arm, names in eligible.items()}
        result = {"seed": seed, "round1": first, "arms": eligible, "round2_scores": scores2, "winners": winners}
        write_json(frozen, result)
        trials.append(result)
        announce(f"Frozen trial {seed}: {winners}")
    all_frozen = out / "frozen_selections.json"
    if all_frozen.exists():
        if json.loads(all_frozen.read_text()) != trials:
            raise ValueError("Saved frozen selections diverged")
    else:
        write_json(all_frozen, trials)
    check_input(data, "Pf48.bin.f32")
    finalists = list(dict.fromkeys(variant for trial in trials for variant in trial["winners"].values()))
    measure(out / "paired_holdout", finalists, data, "P", HOLDOUT_REPS, tail=False)
    paired_table(out, trials)
    announce("All proposals and timed cases validated")


if __name__ == "__main__":
    main()
