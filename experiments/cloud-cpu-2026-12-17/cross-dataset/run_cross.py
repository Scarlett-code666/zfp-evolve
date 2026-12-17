import argparse,csv,ctypes as c,itertools,json,os,subprocess,time
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
os.chdir(HERE)
P=Path('results');P.mkdir(exist_ok=True)
manifest=json.load(open('datasets.json'))
s=c.c_size_t;p=c.c_void_p;i=c.c_int;ps=c.POINTER(s)
def library(path):
 lib=c.CDLL(str(Path(path).resolve()), mode=c.RTLD_LOCAL)
 lib.sperr_comp_3d.argtypes=[p,i,*[s]*6,i,c.c_double,s,c.POINTER(p),ps]
 lib.sperr_decomp_3d.argtypes=[p,s,i,s,ps,ps,ps,c.POINTER(p)]
 lib.sperr_comp_3d.restype=lib.sperr_decomp_3d.restype=i
 return lib
def sperr(r, guard=False):
 stock=library('build/sperr-stock/libSPERR.so')
 cand=library('build/sperr-combined/libSPERR.so')
 free=c.CDLL(None).free
 free.argtypes=[p];free.restype=None
 shape=tuple(r['shape']);xyz=shape[::-1];d=r['dtype'];is_float=d=='<f4'
 x=np.memmap('data/'+r['name']+'.raw',dtype=d,mode='r',shape=shape)
 cap=(float(x.max())-float(x.min()))*1e-3
 configs=[('stock',(64,64,64),stock,None),('geometry',(128,96,32),stock,None),('combined',(128,96,32),cand,'6:0.75')]
 def one(a,eb):
  name,g,lib,policy=a
  os.environ.pop('SPERR_COEFFICIENT_POLICY',None)
  if policy:os.environ['SPERR_COEFFICIENT_POLICY']=policy
  z=p();out=p();n=s(); dims=[s() for _ in range(3)]
  try:
   t=time.perf_counter_ns()
   rc=lib.sperr_comp_3d(x.ctypes.data,is_float,*xyz,*g,3,eb,1,c.byref(z),c.byref(n))
   enc=time.perf_counter_ns()-t
   if rc: raise RuntimeError(('encode',r['name'],name,rc))
   t=time.perf_counter_ns()
   rc=stock.sperr_decomp_3d(z,n.value,is_float,1,*(c.byref(v) for v in dims),c.byref(out))
   dec=time.perf_counter_ns()-t
   if rc or tuple(v.value for v in dims)!=xyz: raise RuntimeError(('decode',r['name'],name,rc))
   y=np.ctypeslib.as_array(c.cast(out,c.POINTER(c.c_float if is_float else c.c_double)),shape=(x.size,)).reshape(shape)
   mae=ss=0.; violations=0
   # Bounded scratch space for full-size fields. Convert before subtracting.
   rows=x.reshape(-1); reconstructed=y.reshape(-1)
   for j in range(0,x.size,1048576):
    err=np.abs(rows[j:j+1048576].astype('f8')-reconstructed[j:j+1048576])
    if not np.isfinite(err).all(): raise RuntimeError("nonfinite error")
    mae=max(mae,float(err.max()))
    ss+=float((err**2).sum());violations+=int((err>cap).sum())
   return [n.value,enc/1e9,dec/1e9,mae,(ss/x.size)**.5,violations]
  finally:
   free(out);free(z)
   os.environ.pop('SPERR_COEFFICIENT_POLICY',None)
 tag = "_guard" if guard else ""
 with (P/f"sperr_{r['name']}{tag}.csv").open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('field','round','order','variant','cap','target','bytes','enc_s','dec_s','maxerr','rmse','violations'))
  for k,order in enumerate([configs] if guard else [configs,configs[1:]+configs[:1],configs[2:]+configs[:2]]):
   for j,a in enumerate(order):
    target=cap*(0.9999 if guard else 1)
    row=one(a,target)
    w.writerow([r['name'],k,j,a[0],cap,target,*row]);f.flush()
    print('sperr',r['name'],k,a[0],row[0],row[-1],flush=True)
def falcon(r):
 modes=['falcon-base','falcon-evolve']
 with (P/f"falcon_{r['name']}.csv").open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('field','round','order','variant','bytes','cap','maxerr','rmse','enc_s','dec_s','returncode'))
  for k,order in enumerate([modes,modes[::-1],modes,modes[::-1]]):
   for j,a in enumerate(order):
    result=subprocess.run([f'build/{a}/evaluate','f32' if r['dtype']=='<f4' else 'f64',f"data/{r['name']}.raw",*map(str,r['shape']),'0.001'],capture_output=True,text=True)
    rows=[line.split(',')[1:] for line in result.stdout.splitlines() if line.startswith('RESULT,')]
    if not rows:
     print(r['name'],a,result.returncode,result.stderr,flush=True);raise RuntimeError('Falcons result unavailable')
    w.writerow([r['name'],k,j,a,*rows[-1],result.returncode]);f.flush()
    print('falcon',r['name'],k,a,rows[-1][0],result.returncode,flush=True)
def zfp(r,tc=False):
 name=r['name'];path=Path(r.get('local',f'data/{name}.raw'))
 if r['dtype']=='<f8':
  np.memmap(path,dtype='<f8',mode='r',shape=tuple(r['shape'])).astype('<f4').tofile('data/miranda.f32')
  path=Path('data/miranda.f32')
 for eb in (['0.001','0.0001'] if tc else ['0.001']):
  label=name+'_'+eb
  rr=subprocess.run(['build/zfp/meter',str(path),*map(str,r['shape'][::-1]),eb,'9',label,str(P/f"zfp_{label}.csv")])
  if rr.returncode: print('zfp failed',label,rr.returncode,flush=True)
  else: print('zfp complete',label,flush=True)
def main():
 q=argparse.ArgumentParser()
 q.add_argument('--guard',action='store_true');q.add_argument('arm',choices=['zfp','sperr','falcon']);q.add_argument('fields',nargs='*');args=q.parse_args()
 if args.arm=='zfp' and (not args.fields or 'TCf48' in args.fields):
  zfp(dict(name='TCf48',local='../data/TCf48.bin.f32',dtype='<f4',shape=[100,500,500]),True)
 for r in manifest:
  if not args.fields or r['name'] in args.fields:
   sperr(r,args.guard) if args.arm=='sperr' else globals()[args.arm](r)
if __name__=='__main__':main()
