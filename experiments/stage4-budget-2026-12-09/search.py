"""Run or replay batched four-chain greedy search with a shared measured TC48 oracle."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import time
from measure import BASE, NAMES

HERE = Path(__file__).resolve().parent
SOL, ASTRA, TERRA = "gpt-6.2-sol", "gpt-6.2-astra", "gpt-6.1-terra"
ARMS = {"Sol": [SOL]*3, "Astra": [ASTRA]*3, "Astra-Sol": [ASTRA,SOL,SOL], "Sol-Terra": [SOL,TERRA,TERRA]}
# Relative Standard rate units, normalized to one Terra uncached input token.
RATE = {SOL:2, ASTRA:8, TERRA:1}

def parse_events(path):
    events = [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    assert events[-1]["type"] == "turn.completed", path
    items = [e["item"] for e in events if e["type"]=="item.completed"]
    assert all(i["type"] in ("reasoning","agent_message","error") for i in items)
    answer = next(i["text"] for i in reversed(items) if i["type"]=="agent_message")
    names = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$","",answer.strip()))
    assert len(names)==4 and all(n in NAMES for n in names)
    return names, events[-1]["usage"]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("raw",type=Path)
    ap.add_argument("private",type=Path)
    args=ap.parse_args()
    raw, private=args.raw.resolve(),args.private.resolve()
    (private/"prompt-only").mkdir(parents=True, exist_ok=True)
    score=json.loads((raw/"train.json").read_text())["aggregate"]
    history=(HERE/"history.txt").read_text()
    records={}
    states={a:[BASE]*4 for a in ARMS}
    ledger={a:[] for a in ARMS}
    def call(job):
        key,model,prompt=job
        path=private/(key+".jsonl")
        duration=None
        if not path.exists():
            start=time.perf_counter()
            cmd=["codex","exec","--ephemeral","--skip-git-repo-check","--ignore-user-config","--sandbox","read-only","-C",str(private/"prompt-only"),"-m",model,"-c",'model_reasoning_effort="low"',"--json","-"]
            with path.open("wb") as out,(private/(key+".err")).open("wb") as err:
                subprocess.run(cmd,input=prompt.encode(),stdout=out,stderr=err,timeout=240,check=True)
            duration=time.perf_counter()-start
        names,u=parse_events(path)
        cached=u.get("cached_input_tokens",0)
        writes=u.get("cache_write_input_tokens",0)
        units=RATE[model]*(u["input_tokens"]-cached-writes+0.05*cached+1.25*writes+5*u["output_tokens"])
        return key,dict(model=model,feedback=prompt[len(history):],choices=names,usage=u,
                        tokens=u["input_tokens"]+u["output_tokens"],rate_units=units,seconds=duration)
    for step in range(3):
        jobs={}
        keys={}
        for arm,models in ARMS.items():
            model=models[step]
            key=(("sol1" if model==SOL else "astra1") if step==0 else arm+str(step+1))
            feedback=""
            if step:
                attempted=[[round_data["choices"][i] for round_data in ledger[arm]] for i in range(4)]
                info=[dict(best=p,train=round(score[p],6),attempts=[(n,round(score[n],6)) for n in tried]) for p,tried in zip(states[arm],attempted)]
                feedback="\nOnly your own four chains' measurements (A-D): "+json.dumps(info)
            jobs[key]=(key,model,history+feedback)
            keys[arm]=key
        with ThreadPoolExecutor(max_workers=4) as pool:
            for key,record in pool.map(call,jobs.values()):
                records[key]=record
        for arm,key in keys.items():
            rec=records[key]
            states[arm]=[max((p,n),key=score.get) for p,n in zip(states[arm],rec["choices"])]
            prior=ledger[arm][-1]["best"] if ledger[arm] else BASE
            ledger[arm].append(dict(call=key,choices=rec["choices"],best=max([prior,*states[arm]],key=score.get)))
        (raw/"calls.json").write_text(json.dumps(records,indent=2))
    totals={a:{k:sum(records[r["call"]][k] for r in rounds) for k in ("tokens","rate_units")} for a,rounds in ledger.items()}
    caps={k:min(t[k] for t in totals.values()) for k in ("tokens","rate_units")}
    result={}
    for arm,rounds in ledger.items():
        info=dict(full=rounds[-1]["best"],**totals[arm])
        for k,label in [("tokens","matched"),("rate_units","matched_cost")]:
            used=0
            best=BASE
            count=0
            for r in rounds:
                used+=records[r["call"]][k]
                if used>caps[k]: break
                best=r["best"]
                count+=1
            info[label]=best
            info[label+"_rounds"]=count
        result[arm]=info
    (raw/"frozen.json").write_text(json.dumps(dict(caps=caps,arms=result,chains=ledger),indent=2))

if __name__=="__main__":
    main()
