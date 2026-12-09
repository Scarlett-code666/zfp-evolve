"""FastEvolve size-policy pilot for zfp-evolve. Run from any directory."""
import argparse
import csv
import hashlib
import json
import random
import sys
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch

from fastevolve import Config, Controller

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from evolve_size import Policy, cases, evaluate
from benchmark import Zfp

SEED = Policy(tile=(4, 24, 24), layouts="all", center=True, max_level=4, affine=True)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True,
                        help="Directory containing the three input files or their SDRBENCH-* subdirectories")
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--iterations", type=int, default=6)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(exist_ok=False, parents=True)
    random.seed(20261209)
    zfp = Zfp(args.library)
    entries = json.loads((HERE / "pilot-01/manifest.json").read_text())
    available = {}
    for entry in entries:
        name = entry["file"]
        if name in available:
            continue
        root = args.data.resolve()
        paths = [root / name, *root.glob("SDRBENCH-*/*/" + name)]
        for path in paths:
            if path.is_file():
                with path.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() == entry["sha256"]:
                        available[name] = path
                        break
        if name not in available:
            raise ValueError(f"Expected {name} with SHA-256 {entry['sha256']} under {root}")
    manifest = out / "manifest.json"
    manifest.write_text(json.dumps([dict(e, file=str(available[e["file"]])) for e in entries], indent=2))
    dev = list(cases(zfp, manifest, "dev"))
    if not dev:
        raise RuntimeError("No verified development fields")
    history = []
    replay = iter(json.loads(args.replay.read_text()) if args.replay else [])
    print("Verified fields:", list(available), flush=True)

    class ChatProposer:
        def __init__(self, *_args, **_kwargs):
            pass

        def generate(self, prompt):
            print(prompt, flush=True)
            proposed = next(replay) if args.replay else json.loads(input("tile [z,y,x]> "))
            if len(proposed) != 3 or any(type(v) is not int or not 1 <= v <= 256 for v in proposed):
                raise ValueError("Expected 3 positive tile dimensions <= 256")
            return json.dumps(proposed)

        def feedback(self, success):
            print("Improved on parent:", success, flush=True)

    def size_score(program):
        tile = tuple(json.loads(program.code))
        rows = evaluate(zfp, dev, replace(SEED, tile=tile))
        size = sum(r["adaptive_bytes"] for r in rows)
        native = sum(r["native_bytes"] for r in rows)
        history.append(dict(tile=tile, bytes=size, parent=program.parent_id,
                            cases=[r["adaptive_bytes"] for r in rows]))
        print("DEV", tile, size, flush=True)
        (out / "history.json").write_text(json.dumps(history, indent=2))
        return 1 - size / native

    cfg = Config(iterations=args.iterations)
    cfg.evaluator.cascade = [(size_score, 0.0)]
    with patch("fastevolve.controller.LLMEnsemble", ChatProposer):
        controller = Controller(cfg, initial_program=json.dumps(SEED.tile))
        controller.run()
    if len(history) != args.iterations + 1:
        raise RuntimeError("Incomplete or duplicate evaluations")
    best = min(history, key=lambda r: r["bytes"])["tile"]
    (out / "frozen.json").write_text(json.dumps(asdict(replace(SEED, tile=best)), indent=2))
    (out / "proposals.json").write_text(json.dumps([r["tile"] for r in history[1:]]))
    holdout = list(cases(zfp, manifest, "holdout"))
    rows = []
    for name, tile in (("seed", SEED.tile), ("selected", best)):
        for row in evaluate(zfp, holdout, replace(SEED, tile=tile)):
            rows.append(dict(policy=name, **row))
    with (out / "holdout.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for group in ("seed", "selected"):
        print(group, sum(r["adaptive_bytes"] for r in rows if r["policy"] == group))
    print("Winner", best)


if __name__ == "__main__":
    main()
