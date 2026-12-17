from pathlib import Path
import csv,math,json
p=Path('results')
new=['miranda','nyx','cesm']
def rows(path):
 return list(csv.DictReader(path.open()))
for fld,eb in [(x,'0.001') for x in new]+[('TCf48','0.001'),('TCf48','0.0001')]:
 f=p/f'zfp_{fld}_{eb}.csv'
 a=rows(f);q,=rows(Path(str(f)+'.quality'))
 assert len(a)==27 and len({(r['round'],r['variant']) for r in a})==27
 assert {r['variant'] for r in a}=={'phase1_rows','avx2unroll','separate'}
 assert all(r['passed']=='1' and float(r['seconds'])>0 for r in a)
 assert int(q['violations'])==0 and float(q['error'])<=float(q['cap'])
 assert max(float(q[x]) for x in ['sum_drift','energy_drift'])<=1e-7
for tag,vs,n in [('sperr',('stock','geometry','combined'),3),('falcon',('falcon-base','falcon-evolve'),4)]:
 for fld in new:
  a=rows(p/f'{tag}_{fld}.csv')
  assert len(a)==n*len(vs) and {r['variant'] for r in a}==set(vs)
  assert len({(r['round'],r['variant']) for r in a})==len(a)
  for v in vs:
   b=[r for r in a if r['variant']==v]
   assert len({(r['bytes'],r['cap'],r['maxerr'],r['rmse']) for r in b})==1
   assert all(math.isfinite(float(r['rmse'])) and float(r['enc_s'])>0 and float(r['dec_s'])>0 for r in b)
   print(tag,fld,v,'PASS' if all(float(r['maxerr'])<=float(r['cap']) and not int(r.get('violations','0')) and not int(r.get('returncode','0')) for r in b) else 'FAIL (not counted as an eligible result)')
a=rows(p/'sperr_cesm_guard.csv')
assert len(a)==3 and {r['variant'] for r in a}=={'stock','geometry','combined'}
assert all(float(r['target'])==float(r['cap'])*0.9999 and math.isfinite(float(r['rmse'])) for r in a)
for r in a:
 print('sperr cesm guard',r['variant'],'PASS' if not int(r['violations']) and float(r['maxerr'])<=float(r['cap']) else 'FAIL')
