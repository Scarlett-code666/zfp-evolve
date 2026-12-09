"""Build and reproduce the Stage 4 model-proposal comparison with GCC and Ninja."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HARNESS = HERE.parent / "stage4-m1-llm-neon-2026-12-08" / "harness"
sys.path.insert(0, str(HARNESS / "search"))
import generate

KERNELS = {
    "sol": """
    for (size_t k = 0; k < 2; ++k)
        for (size_t row = 0; row < 4; ++row) {
            const float *src = q + 16*k + 4*row;
            float *dst = p + k*plane + row*nx;
            float v0[4], v2[4];
            for (size_t col = 0; col < 4; ++col) {
                v0[col] = (float)(a*(double)src[col] + b);
                v2[col] = (float)(a*(double)src[32+col] + b);
            }
            memcpy(dst, v0, sizeof(v0));
            memcpy(dst + 2*plane, v2, sizeof(v2));
        }""",
    "astra_sol": """
    for (size_t k = 0; k < 4; ++k)
        for (size_t row = 0; row < 4; row += 2) {
            const float *src = q + 16*k + 4*row;
            float *dst = p + k*plane + row*nx;
            float *rows[2] = {dst, dst + nx};
            for (size_t j = 0; j < 8; ++j)
                rows[j >> 2][j & 3] = (float)(a*(double)src[j] + b);
        }""",
    "astra": """
    for (size_t k = 0; k < 4; ++k)
        for (size_t row = 0; row < 4; row += 2) {
            const float *src = q + 16*k + 4*row;
            float *dst = p + k*plane + row*nx;
            for (size_t j = 0; j < 8; ++j)
                dst[(j >> 2)*nx + (j & 3)] = (float)(a*(double)src[j] + b);
        }""",
    "luna": """
    for (size_t k = 0; k < 4; ++k)
        for (size_t row = 0; row < 4; row += 2) {
            const float *src = q + 16*k + 4*row;
            float *first = p + k*plane + row*nx;
            float *second = first + nx;
            for (size_t col = 0; col < 4; ++col) {
                first[col] = (float)(a*(double)src[col] + b);
                second[col] = (float)(a*(double)src[4+col] + b);
            }
        }""",
    "astra_luna": """
    for (size_t k = 0; k < 4; ++k)
        for (size_t row = 0; row < 4; row += 2) {
            const float *src = q + 16*k + 4*row;
            float *first = p + k*plane + row*nx;
            float *second = first + nx;
            for (size_t j = 0; j < 8; ++j) {
                float *dst = j < 4 ? first + j : second + (j-4);
                *dst = (float)(a*(double)src[j] + b);
            }
        }""",
}
BOUNDS = ("0.001", "0.0001")
BASE = "phase1_rows"


def run(*args, cwd=None):
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--wind-confirmation", action="store_true", help="Also evaluate the frozen kernels on U48.")
    for name in ("upstream", "data", "build", "output"):
        ap.add_argument("--" + name, required=True, type=Path)
    args = ap.parse_args()
    src, data, build, out = [getattr(args, n).resolve() for n in ("upstream", "data", "build", "output")]
    build.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=False)
    inputs = (HARNESS / "input_sha256.txt").read_text().splitlines()
    if args.wind_confirmation:
        inputs.append("d60dc2722819be5fb40afd115185de6aeca8b49281129a03dd50f26755285b37 Uf48.bin.f32")
    for line in inputs:
        digest, name = line.split()
        with (data / name).open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == digest
    flags = ["-O3", "-march=native", "-ffp-contract=off"]
    lib = build / "zfp"
    run("cmake", "-S", src, "-B", lib, "-G", "Ninja", "-DCMAKE_C_COMPILER=gcc",
        "-DCMAKE_CXX_COMPILER=g++", "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_SHARED_LIBS=OFF",
        "-DZFP_WITH_OPENMP=OFF", "-DBUILD_TESTING=OFF", "-DCMAKE_C_FLAGS_RELEASE=" + " ".join(flags))
    run("cmake", "--build", lib, "--target", "zfp", "--parallel", "4")
    generate.strategies.update(KERNELS)
    generate.generate(list(KERNELS), build)
    # Relative arguments also work with narrow-character MinGW installations.
    inc = ["-I" + os.path.relpath(p, build) for p in (src / "include", HARNESS / "src", HARNESS / "stage2/arm", build)]
    for c in (HARNESS / "src/fused_decode.c", build / "candidates.c"):
        run("gcc", "-std=c99", *flags, *inc, "-c", os.path.relpath(c, build),
            "-o", c.stem + ".o", cwd=build)
    bench = build / ("bench.exe" if os.name == "nt" else "bench")
    runtime = ["-static"] if os.name == "nt" else []
    run("g++", "-std=c++17", *flags, *runtime, *inc, os.path.relpath(HARNESS / "search/search_bench.cpp", build),
        "candidates.o", "fused_decode.o", "zfp/lib/libzfp.a", "-lm", "-o", bench.name, cwd=build)
    metadata = dict(platform=platform.platform(), cpu=platform.processor(),
                    gcc=subprocess.check_output(["gcc", "-dumpfullversion"], text=True).strip(),
                    flags=flags, zfp_source_sha256={})
    for sub in ("src", "include"):
        digest = hashlib.sha256()
        for f in sorted((src / sub).rglob("*")):
            if f.is_file():
                digest.update(f.relative_to(src).as_posix().encode() + b"\0")
                digest.update(f.read_bytes())
        metadata["zfp_source_sha256"][sub] = digest.hexdigest()
    (out / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n")

    def measure(field, bound, reps):
        label = f"{field}_{bound}"
        filepath = out / (label + ".csv")
        synthetic = field == "tail"
        path = "synthetic" if synthetic else os.path.relpath(data / (field + "f48.bin.f32"), out)
        dims = (67, 65, 33) if synthetic else (500, 500, 100)
        run(bench, path, *dims, bound, reps, label, filepath.name, cwd=out)
        with filepath.open() as f:
            rows = list(csv.DictReader(f))
        names = ["separate", BASE, *KERNELS]
        expected = {(n, str(i)) for n in names for i in range(reps)}
        if (len(rows) != len(expected) or {(r["variant"], r["round"]) for r in rows} != expected
                or any(r["passed"] != "1" or float(r["seconds"]) <= 0 for r in rows)):
            raise RuntimeError(f"Invalid measurement: {label}")
        times = {n: statistics.median(float(r["seconds"]) for r in rows if r["variant"] == n)
                 for n in names}
        print(label, times, flush=True)
        return {n: times[BASE] / seconds for n, seconds in times.items()}

    measure("tail", "0.001", 3)
    train = [measure("TC", bound, 5) for bound in BOUNDS]
    def aggregate(results):
        return {n: statistics.geometric_mean(r[n] for r in results) for n in results[0]}
    scores = aggregate(train)
    eligible = [BASE, *KERNELS]
    frozen = dict(scores=scores, winner=max(eligible, key=scores.get))
    (out / "frozen.json").write_text(json.dumps(frozen, indent=2) + "\n")
    holdout = [measure("P", bound, 9) for bound in BOUNDS]
    (out / "summary.json").write_text(json.dumps(dict(train=scores, holdout=aggregate(holdout),
            holdout_by_bound=dict(zip(BOUNDS, holdout)), frozen_winner=frozen["winner"]), indent=2) + "\n")
    if args.wind_confirmation:
        for bound in BOUNDS:
            measure("U", bound, 11)


if __name__ == "__main__":
    main()
