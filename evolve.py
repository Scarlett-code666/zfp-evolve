"""Evolve bit-plane packing and unary encoding against a byte-exact zfp baseline."""

import argparse
import csv
import difflib
from functools import partial
import io
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ENCODER = Path("src/template/encode.c")

RATE_RUN = """    for (; bits && n < size; x >>= 1, n++) {
      bits--;
      if (stream_write_bit(&s, !!x)) {
        /* positive group test (x != 0); scan for one-bit */
        for (; bits && n < size - 1; x >>= 1, n++) {
          bits--;
          if (stream_write_bit(&s, x & 1u))
            break;
        }
      }
      else {
        /* negative group test (x == 0); done with bit plane */
        break;
      }
    }"""

PREC_RUN = """    for (; n < size && stream_write_bit(&s, !!x); x >>= 1, n++)
      for (; n < size - 1 && !stream_write_bit(&s, x & 1u); x >>= 1, n++)
        ;"""

RATE_BULK = """    while (bits && n < size) {
      uint zeros, count;
      if (!x) {
        stream_write_bit(&s, 0);
        bits--;
        break;
      }
      zeros = (uint)__builtin_ctzll(x);
      /* The positive group bit is followed by a unary run.
      ** The final coefficient's one-bit is implicit.
      */
      count = MIN(MIN(zeros + 2, size - n), bits);
      stream_write_bits(&s, (x << 1) | 1u, count);
      bits -= count;
      n += zeros + 1;
      /* Split the shift so zeros == 63 is valid. */
      x = (x >> zeros) >> 1;
    }"""

PREC_BULK = """    while (n < size && x) {
      uint zeros = (uint)__builtin_ctzll(x);
      uint count = MIN(zeros + 2, size - n);
      stream_write_bits(&s, (x << 1) | 1u, count);
      n += zeros + 1;
      x = (x >> zeros) >> 1;
    }
    if (n < size)
      stream_write_bit(&s, 0);"""


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("unexpected zfp seed source")
    return source.replace(old, new)


def candidate(seed, width, bulk):
    """Generate C source for one packing width and unary coding strategy."""
    if width != 16:
        start = seed.index("  const int32x4_t s0")
        stop = seed.index("  return plane;", start)
        lines = ["  const int32x4_t s0 = vsubq_s32(lanes, vdupq_n_s32((int32)k));"]
        for i in range(1, width // 4):
            lines.append(f"  const int32x4_t s{i} = vaddq_s32(s0, vdupq_n_s32({4*i}));")
        lines += [f"  for (i = 0; i < 64; i += {width}) {{",
                  "    uint32x4_t group = vandq_u32(_t1(shift_plane_lanes, UInt)(data + i, s0), mask);"]
        for i in range(1, width // 4):
            lines += [f"    uint32x4_t lanes{i} = _t1(shift_plane_lanes, UInt)(data + i + {4*i}, s{i});"]
        for i in range(1, width // 4):
            lines += [f"    group = vorrq_u32(group, vandq_u32(lanes{i}, vshlq_n_u32(mask, {4*i})));"]
        lines += ["    /* Each lane contributes distinct bits, so summation equals bitwise OR. */",
                  "    plane |= (uint64)vaddvq_u32(group) << i;", "  }"]
        seed = seed[:start] + "\n".join(lines) + "\n" + seed[stop:]

    modes = {"none": (), "rate": ((RATE_RUN, RATE_BULK),),
             "precision": ((PREC_RUN, PREC_BULK),),
             "both": ((RATE_RUN, RATE_BULK), (PREC_RUN, PREC_BULK))}
    for old, new in modes[bulk]:
        guard = "#if DIMS == 3 && (defined(__GNUC__) || defined(__clang__))"
        seed = replace_once(seed, old, f"{guard}\n{new}\n#else\n{old}\n#endif")
    return seed


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def build(source, work, jobs):
    run("cmake", "-S", source, "-B", work, "-DCMAKE_BUILD_TYPE=Release",
        "-DBUILD_SHARED_LIBS=ON", "-DZFP_WITH_OPENMP=OFF", "-DBUILD_TESTING=ON",
        stdout=subprocess.DEVNULL)
    run("cmake", "--build", work, "--parallel", str(jobs), stdout=subprocess.DEVNULL)
    search = [*work.glob("*/libzfp.dylib"), *work.glob("*/libzfp.so"),
              *work.glob("*/zfp.dll")]
    if len(search) != 1:
        raise RuntimeError(f"could not locate shared zfp library in {work}")
    return search[0]


def compare(reference, challenger, manifest, split, repeats):
    result = run(sys.executable, ROOT / "benchmark.py", reference, challenger,
                 "--manifest", manifest, "--split", split, "--repeats", str(repeats),
                 capture_output=True)
    rows = list(csv.DictReader(io.StringIO(result.stdout)))
    if not rows:
        raise ValueError(f"no rows in {split} split")
    score = statistics.geometric_mean(float(row["speedup"]) for row in rows)
    return score, result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="pristine zfp 1.0.1 source")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new output directory")
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--repeats", type=int, default=17)
    args = parser.parse_args()
    if args.source.resolve() in args.output.resolve().parents:
        parser.error("--output must be outside --source")
    if args.repeats < 3 or args.jobs < 1:
        parser.error("--repeats must be at least 3 and --jobs must be positive")
    args.output.mkdir(parents=True, exist_ok=False)
    source = args.output / "source"
    shutil.copytree(args.source, source, ignore=shutil.ignore_patterns(".git"))
    encoder = source / ENCODER
    original = encoder.read_text()
    baseline = build(source, args.output / "upstream-build", args.jobs)
    with (ROOT / "seed.patch").open() as seed_patch:
        run("patch", "-p1", "-d", source, stdin=seed_patch)
    seed = encoder.read_text()
    active_build = args.output / "candidate-build"
    active_library = build(source, active_build, args.jobs)
    seed_library = args.output / "seed" / active_library.name
    seed_library.parent.mkdir()
    shutil.copy2(active_library, seed_library)
    score_dev = partial(compare, seed_library, manifest=args.manifest,
                        split="dev", repeats=args.repeats)
    archive = {(16, "none"): 1.0}

    def evaluate(genome):
        if genome in archive:
            return
        width, bulk = genome
        encoder.write_text(candidate(seed, width, bulk))
        try:
            run("cmake", "--build", active_build, "--parallel", str(args.jobs),
                stdout=subprocess.DEVNULL)
            score, _ = score_dev(active_library)
        except subprocess.CalledProcessError as error:
            print(f"{genome} rejected: {error.stderr or error}", flush=True)
            archive[genome] = None
            return
        archive[genome] = score
        print(f"{genome}: {score:.4f}x vs seed", flush=True)

    # Mutate each parent in one way first, then combine the strongest mutations.
    for genome in [(8, "none"), (32, "none"), (16, "both"),
                   (16, "rate"), (16, "precision")]:
        evaluate(genome)
    packing = max((width for width, mode in archive if mode == "none" and archive[width, mode]),
                  key=lambda width: archive[width, "none"])
    bulk_modes = sorted(
        (mode for width, mode in archive if width == 16 and mode != "none" and archive[width, mode]),
        key=lambda mode: archive[16, mode], reverse=True,
    )
    for width in dict.fromkeys((packing, 8, 32)):
        for mode in bulk_modes[:2]:
            evaluate((width, mode))

    top = sorted((g for g in archive if archive[g] and g != (16, "none")),
                 key=archive.get, reverse=True)[:3]
    retest = {(16, "none"): 1.0}
    for genome in top:
        encoder.write_text(candidate(seed, *genome))
        run("cmake", "--build", active_build, "--parallel", str(args.jobs),
            stdout=subprocess.DEVNULL)
        retest[genome], _ = compare(seed_library, active_library, args.manifest, "dev", 51)
    winner = max(retest, key=retest.get)
    # Keep the seed unless the longer development run measures at least a 1% gain.
    if retest[winner] < 1.01:
        winner = (16, "none")
    selected = candidate(seed, *winner)
    encoder.write_text(selected)
    run("cmake", "--build", active_build, "--parallel", str(args.jobs), stdout=subprocess.DEVNULL)
    run("ctest", "--test-dir", active_build, "--output-on-failure")

    if winner != (16, "none"):
        _, rows = compare(seed_library, active_library, args.manifest, "holdout", 51)
        (args.output / "holdout-vs-seed.csv").write_text(rows)
    _, rows = compare(baseline, active_library, args.manifest, "holdout", 51)
    (args.output / "holdout-vs-upstream.csv").write_text(rows)
    patch = difflib.unified_diff(original.splitlines(keepends=True),
                                 selected.splitlines(keepends=True),
                                 f"a/{ENCODER}", f"b/{ENCODER}")
    (args.output / "optimized.patch").write_text("".join(patch))
    summary = {"winner": list(winner),
               "development_scores": {str(g): score for g, score in archive.items()},
               "development_retest": {str(g): score for g, score in retest.items()}}
    (args.output / "search.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Winner: {winner}", flush=True)


if __name__ == "__main__":
    main()
