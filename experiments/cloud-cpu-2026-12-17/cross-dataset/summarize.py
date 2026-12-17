import csv,statistics as st
from pathlib import Path
D=Path('results')
def read(p):return list(csv.DictReader(p.open()))
def median(v,key):return st.median(float(a[key]) for a in v)
def get(v,x):return [a for a in v if a['variant']==x]
def paired(a,b): return [(float(i['seconds']),float(j['seconds'])) for i,j in zip(a,b,strict=True) if i['round']==j['round']]
for p in sorted(D.glob('*.csv')):
 v=read(p)
 if not v: continue
 print(p.stem,end=' ')
 if p.name.startswith('zfp'):
  a,b=get(v,'phase1_rows'),get(v,'avx2unroll')
  if len(a)!=9 or len(b)!=9 or not all(x['passed']=='1' for x in v):
   print('incomplete/failed:',len(a),len(b));continue
  pairs=paired(a,b); pct=100*(st.median(a/b for a,b in pairs)-1)
  qual=read(Path(str(p)+'.quality'))[0]
  print('b/a=%.6f paired median=%+.3f%% wins=%d/%d'%(median(a,'seconds')/median(b,'seconds'),pct,sum(a>b for a,b in pairs),len(pairs)), 'medms', *(round(1000*median(x,'seconds'),4) for x in (a,b)),qual)
 else:
  names=['stock','geometry','combined'] if 'sperr' in p.name else ['falcon-base','falcon-evolve']
  print()
  for i,n in enumerate(names):
   a=get(v,n)
   if not a:continue
   bytes=set(int(x['bytes']) for x in a);base=int(get(v,names[0])[0]['bytes'])
   fail=sum(int(x.get('violations','0'))>0 or int(x.get('returncode','0'))!=0 for x in a)
   print(' ',n,f'n={len(a)} B={bytes} B_change={100*(int(a[0]["bytes"])/base-1):+.4f}% enc={median(a,"enc_s"):.6f}s dec={median(a,"dec_s"):.6f}s RMSE={a[0]["rmse"]} maxerr={a[0]["maxerr"]}/{a[0]["cap"]} failed_rounds={fail}')
