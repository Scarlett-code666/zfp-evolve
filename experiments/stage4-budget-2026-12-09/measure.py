import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
NAMES = "rows flat local rowptr scalar_unroll2 plane_local avx2 avx2unroll sol astra luna astra_sol astra_luna".split()
BASE = "phase1_rows"

def main():
    parser = argparse.ArgumentParser()
    for arg in ("previous", "source", "build", "data", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("phase", choices=["train", "test"])
    args = parser.parse_args()
    previous, src, build, data, out = [getattr(args, n).resolve() for n in ("previous","source","build","data","out")]
    out.mkdir(exist_ok=True, parents=True)
    h = previous / "experiments/stage4-m1-llm-neon-2026-12-08/harness"
    spec = importlib.util.spec_from_file_location("previous_run", previous / "experiments/stage4-astra-luna-x86-2026-12-09/run.py")
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    old.generate.strategies.update(old.KERNELS)
    names = NAMES
    if args.phase == "test":
        winners = json.loads((out / "frozen.json").read_text())["arms"]
        names = sorted({arm[key] for arm in winners.values() for key in ("full","matched","matched_cost")} - {BASE})
        if not names:
            names = ["rows"]
    old.generate.generate(names, build)
    code = (h / "search/search_bench.cpp").read_text().replace('../src/benchmark.cpp', 'benchmark.cpp')
    point = 'constexpr size_t nv='
    metric = '''auto err=check(x,ref,sx,eps);
    std::ofstream quality(std::string(argv[8])+".quality");
    quality<<std::setprecision(17)<<"payload,packet,ratio,cap,error,violations,sum_drift,energy_drift\\n"
      <<z.nbytes<<","<<z.nbytes+64<<","<<double(n*4)/(z.nbytes+64)<<","<<eps<<","<<err.maxabs<<","<<err.violations<<","<<err.mass<<","<<err.energy<<"\\n";
    '''
    (build / "meter.cpp").write_text(code.replace(point,metric+point))
    inc = ["-I"+os.path.relpath(p,build) for p in (src/"include",h/"src",h/"stage2/arm",build)]
    flags = ["-O3","-march=native","-ffp-contract=off"]
    start = time.perf_counter()
    for f in [build/"candidates.c", h/"src/fused_decode.c"]:
        subprocess.run(["gcc","-std=c99",*flags,*inc,"-c",os.path.relpath(f,build),"-o",f.stem+".o"],cwd=build,check=True)
    subprocess.run(["g++","-std=c++17",*flags,*inc,"-static","meter.cpp","candidates.o","fused_decode.o","zfp/lib/libzfp.a","-o","meter.exe"],cwd=build,check=True)
    build_s = time.perf_counter()-start
    scores = {}
    wall = {}
    hashes = {}
    for field in (["tail","TC"] if args.phase=="train" else ["V","W"]):
        path = data/(field+"f48.bin.f32")
        if field!="tail":
            with path.open("rb") as f:
                hashes[field]=hashlib.file_digest(f,"sha256").hexdigest()
        for bound in (["0.001"] if field=="tail" else ["0.001","0.0001"]):
            label = field+"_"+bound
            reps = 3 if field=="tail" else 5 if field=="TC" else 9
            dims = ["67","65","33"] if field=="tail" else ["500","500","100"]
            start=time.perf_counter()
            subprocess.run([build/"meter.exe","synthetic" if field=="tail" else os.path.relpath(path,out),*dims,bound,str(reps),label,label+".csv"],cwd=out,check=True)
            wall[label]=time.perf_counter()-start
            with (out/(label+".csv")).open() as f: rows=list(csv.DictReader(f))
            allnames=[BASE,"separate",*names]
            expected={(n,str(i)) for n in allnames for i in range(reps)}
            assert len(rows)==len(expected) and {(r["variant"],r["round"]) for r in rows}==expected
            assert all(r["passed"]=="1" and float(r["seconds"])>0 for r in rows)
            med={n:statistics.median(float(r["seconds"]) for r in rows if r["variant"]==n) for n in allnames}
            if field!="tail": scores[label]={n:med[BASE]/v for n,v in med.items()}
    aggregate={n:statistics.geometric_mean(s[n] for s in scores.values()) for n in allnames}
    (out/(args.phase+".json")).write_text(json.dumps(dict(scores=scores,aggregate=aggregate,build_s=build_s,wall_s=wall,sha256=hashes),indent=2))

if __name__=="__main__":
    main()
