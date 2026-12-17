import csv, hashlib, itertools, math, os, random, statistics, sys
from contextlib import ExitStack
from pathlib import Path
import numpy as np
from zfp_api import Zfp, Encoder

p=Path(__file__).resolve().parent
data=Path(sys.argv[1])
digests={
'TCf48':'d170a0ce36a3eeb2f86598726d60cb1b5cc84cabdc76e036203eda994b213e31',
'QVAPORf48':'586c88340b2c33407aa45a7f0c63debdf1e34762eb1fa8b7bb41116d7257f14d'
}
labels=('stock','avx2','avx512')
libs=[Zfp(p/'build'/f'lib{name}.so') for name in labels]
def geo(a):return math.exp(statistics.mean(map(math.log,a)))
with (p/'raw.csv').open('w') as file:
 w=csv.writer(file);w.writerow(['field','mode','setting','round','order','stock_ns','avx2_ns','avx512_ns','bytes','max_abs_error','bit_equal'])
 for field,mode,setting in [('TCf48','rate',8),('TCf48','rate',16),('TCf48','accuracy',None),('QVAPORf48','rate',8)]:
  f=data/(field+'.bin.f32')
  with f.open('rb') as src: assert hashlib.file_digest(src,'sha256').hexdigest()==digests[field]
  x=np.ascontiguousarray(np.memmap(f,mode='r',dtype='<f4',shape=(100,500,500)))
  if setting is None:setting=(float(x.max())-float(x.min()))*1e-4
  with ExitStack() as stack:
   es=[stack.enter_context(Encoder(lib,x,mode,setting)) for lib in libs]
   payloads=[e.buffer[:e.compress()[0]] for e in es]
   assert payloads[0]==payloads[1]==payloads[2]
   decoded=es[0].decode(payloads[2])
   for e in es[1:]:assert np.array_equal(decoded.view('u4'),e.decode(payloads[0]).view('u4'))
   err=max(float(np.max(np.abs(a.astype('f8')-b))) for a,b in zip(decoded,x))
   if mode=='accuracy':assert err<=setting
   del decoded
   for e in es:e.compress()
   perms=list(itertools.permutations(range(3)))*2
   random.Random(61217).shuffle(perms)
   times=[]
   for i,order in enumerate(perms):
    t=[0]*3
    for j in order:_,t[j]=es[j].compress()
    times.append(t)
    w.writerow([field,mode,setting,i,''.join('ABC'[j] for j in order),*t,len(payloads[0]),err,True]);file.flush()
   print(field,mode,setting,'MB/s',*[round(x.nbytes*1e3/statistics.median(t[j] for t in times),2) for j in range(3)],'ratios AVX512/AVX2, /stock',round(geo(t[1]/t[2] for t in times),5),round(geo(t[0]/t[2] for t in times),5),'bytes',len(payloads[0]),'err',err,flush=True)
