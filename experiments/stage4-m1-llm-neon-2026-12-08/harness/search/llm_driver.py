#!/usr/bin/env python3
"""Bounded LLM-guided search: the model may choose allowlisted kernel transformations.
No model-supplied shell commands or C code are executed. Replay is explicitly labeled.
Requires a locally working codex exec login for provider=codex.
"""
import argparse,csv,json,math,os,pathlib,random,statistics,subprocess
from generate import strategies
ROOT=pathlib.Path(__file__).resolve().parent.parent
def run(args,**kw):
 return subprocess.run(args,cwd=ROOT,check=True,**kw)
def read_scores(files):
 scores={}; accepted={}
 for f in files:
  x=list(csv.DictReader(open(f))); groups={}
  for r in x:
   v=r['variant'];accepted[v]=accepted.get(v,True) and r['passed']=='1'
   if int(r['round'])>=0 and r['passed']=='1':groups.setdefault(v,[]).append(float(r['seconds']))
  m={v:statistics.median(ts) for v,ts in groups.items()}
  for v,t in m.items(): scores.setdefault(v,[]).append(m['separate']/t)
 return {v:math.prod(a)**(1/len(a)) for v,a in scores.items() if accepted[v] and len(a)==len(files)}
def choose_model(prompt,folder):
 p=folder/'model_prompt.txt';p.write_text(prompt)
 outfile=folder/'model_output.txt';log=folder/'codex_cli.log'
 sandbox=folder/'prompt_only';sandbox.mkdir(exist_ok=True)
 cmd=['codex','exec','--sandbox','read-only','--skip-git-repo-check','--ephemeral','-C',str(sandbox),'-o',str(outfile),'-']
 try:
  with log.open('w') as f:
   subprocess.run(cmd,input=prompt,text=True,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=90)
 except (OSError,subprocess.SubprocessError) as e:
  raise SystemExit(f'LLM provider failed; no fake results or silent fallback. See {log}: {e}')
 ans=outfile.read_text().strip()
 if ans.startswith('```'):
  ans='\n'.join(ans.splitlines()[1:-1])
 obj=json.loads(ans)
 names=obj['candidates']
 if not isinstance(names,list) or not all(isinstance(s,str) for s in names):
  raise ValueError("bad model response")
 return names
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--data',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path)
 p.add_argument('--provider',required=True,choices=['codex','codex_no_feedback','replay','random','heuristic'])
 p.add_argument('--smoke',action='store_true',help='Run entire workflow on synthetic tail blocks only, not a research result')
 p.add_argument('--dry-run',action='store_true');p.add_argument('--seed',type=int,default=22)
 p.add_argument('--train-reps',type=int,default=7);p.add_argument('--holdout-reps',type=int,default=9)
 p.add_argument('--budgets',nargs=2,type=int,default=None,metavar=('ROUND1','ROUND2'),help='Defaults to 5 4 for historical replay and 3 3 for controlled search')

 a=p.parse_args()
 budgets=a.budgets or ([5,4] if a.provider=='replay' else [3,3])
 if min(budgets)<1 or min(a.train_reps,a.holdout_reps)<3:raise SystemExit('positive budgets and at least 3 repeats required')
 data=a.data.resolve();out=a.out.resolve()
 if out.exists():raise SystemExit("choose a new output directory")
 out.mkdir(parents=True);rng=random.Random(a.seed)
 # Neon must be evaluated on ARM; x86-only variants on x86.
 import platform
 arch=platform.machine()
 allowed=[n for n in strategies if (n!='neon' or arch in ('arm64','aarch64')) and (not n.startswith('avx') or arch=='x86_64')]
 if arch=='x86_64' and pathlib.Path('/proc/cpuinfo').exists():
  flags=pathlib.Path('/proc/cpuinfo').read_text()
  if ' avx2 ' not in flags:allowed=[n for n in allowed if not n.startswith('avx2')]
  if ' avx512f ' not in flags:allowed=[n for n in allowed if n!='avx512pair']
 (out/'protocol.json').write_text(json.dumps({'provider':a.provider,'seed':a.seed,'budgets':budgets,'train_reps':a.train_reps,'holdout_reps':a.holdout_reps,'allowed':allowed,'smoke':a.smoke},indent=2))
 log=[];scores={};seen=[];winner='rows';winners=[]
 if not a.dry_run and not a.smoke:run(['python3','stage2/check_data.py',str(data)])
 if not a.dry_run and not (ROOT/'build/bench').exists():run(['bash','build.sh'])
 runner=['taskset','-c',os.environ['PIN_CPU']] if os.getenv('PIN_CPU') and arch=='x86_64' and pathlib.Path('/usr/bin/taskset').exists() else []
 for ri in (1,2):
  folder=out/f'round{ri}';folder.mkdir()
  remaining=[n for n in allowed if n not in seen]
  budget=min(budgets[ri-1],len(remaining))
  if budget<1:raise SystemExit('candidate space exhausted; use smaller budget')
  prompt=f"""Select exactly {budget} new kernel transformations for round {ri}. Do not read or modify files, call tools or run commands.
Allowed new names: {json.dumps(remaining)}.
Goal: maximize ZFP corrected decode throughput; preserve bit-identical FP32 output using separate FP64 multiply/add. Only prevalidated C templates are executable.
Strategy descriptions: rows=4-value row scalar unroll; flat=flatten row index; local=transform 64 contiguous values before copying; rowptr=pointer progression; scalar_unroll2=two-row unroll; plane_local=transform 16 values then copy; avx2=4-lane explicit; avx2unroll=two vectors; avx512pair=8-lane; neon=two FP64 NEON lanes.
Previous measured speedups vs separate: {json.dumps(scores) if a.provider!='codex_no_feedback' else 'withheld (no-feedback control)'}. A prior retained variant will be included as control; do not propose old variants. Return only JSON {{"candidates":["name",...]}}. """
  (folder/'model_prompt.txt').write_text(prompt)
  if a.provider=='replay':
   plan={1:['rows','flat','local','avx2','rowptr'],2:['scalar_unroll2','plane_local','avx512pair','avx2unroll']}[ri]
   new=[n for n in plan if n in remaining][:budget]
   new+=( [n for n in remaining if n not in new][:budget-len(new)] )
  elif a.provider=='random':new=rng.sample(remaining,min(budget,len(remaining)))
  elif a.provider=='heuristic':
   # Fixed non-feedback plan; no claim this is a blind or independent LLM baseline.
   ranked=['rows','local','rowptr','scalar_unroll2','plane_local','flat','avx2','avx2unroll','avx512pair','neon']
   new=[n for n in ranked if n in remaining][:budget]
  else:
   new=choose_model(prompt,folder)
  if len(new)!=min(budget,len(remaining)) or len(set(new))!=len(new) or set(new)-set(remaining):raise ValueError("proposal not in allowlist or wrong budget")
  names=new if ri==1 else list(dict.fromkeys([winner]+new))
  (folder/'proposal.json').write_text(json.dumps({'provider':a.provider,'new':new,'carry':None if ri==1 else winner},indent=2))
  seen+=new
  if a.dry_run:
   winner=names[0] if ri==1 else names[-1]
   scores={}
  else:
   run(['bash','search/build_candidates.sh',str(folder),*names])
   bench=str(folder/'bench')
   run([*runner,bench,'synthetic','67','65','33','0.001','3','tail',str(folder/'tail.csv')])
   files=[]
   for eb in (['0.001'] if ri==1 and a.provider=='replay' else ['0.001','0.0001']):
    f=folder/f'TC_{eb}.csv';files.append(f)
    case=['synthetic','67','65','33',eb,'3'] if a.smoke else [str(data/'TCf48.bin.f32'),'500','500','100',eb,str(a.train_reps)]
    run([*runner,bench,*case,f'TC_{eb}',str(f)])
   scores=read_scores(files)
   winner=max((v for v in names if v in scores),key=scores.get)
  winners.append(winner);log.append(dict(round=ri,names=names,scores=scores,winner=winner))
  (out/'history.json').write_text(json.dumps(log,indent=2))
 final=out/'holdout';final.mkdir()
 (out/'frozen_selection.json').write_text(json.dumps({'provider':a.provider,'selected':winners,'observed_training':not a.dry_run,'synthetic_smoke':a.smoke},indent=2))
 if a.dry_run:return
 names=list(dict.fromkeys(winners))
 run(['bash','search/build_candidates.sh',str(final),*names])
 for eb in ['0.001','0.0001']:
  case=['synthetic','71','63','35',eb,'3'] if a.smoke else [str(data/'Pf48.bin.f32'),'500','500','100',eb,str(a.holdout_reps)]
  run([*runner,str(final/'bench'),*case,f'P_holdout_{eb}',str(final/f'P_{eb}.csv')])
 print(json.dumps(read_scores(sorted(final.glob('P_*.csv'))),indent=2))
if __name__=='__main__':main()
