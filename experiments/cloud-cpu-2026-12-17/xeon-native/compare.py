"""Fixed-rate benchmark on QVAPOR: both builds at both compiler targets."""
from pathlib import Path
from contextlib import ExitStack
import collections, sys, csv, hashlib, math, random, statistics as st
import numpy as np
data,pilot,native,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(pilot.resolve()))
from zfp_api import Encoder,Zfp
with data.open('rb') as f:
 assert hashlib.file_digest(f,'sha256').hexdigest()=='586c88340b2c33407aa45a7f0c63debdf1e34762eb1fa8b7bb41116d7257f14d'
x=np.memmap(data,mode='r',dtype='<f4',shape=(100,500,500))
paths=[[pilot/'libbaseline.so',pilot/'libavx2-1.so'],[native/'libbaseline-native.so',native/'libpatched-native.so']]
vals=[[],[]]
with ExitStack() as stack, out.open('w',newline='') as f:
 arms=[[stack.enter_context(Encoder(Zfp(lib),x,'rate',8)) for lib in pair] for pair in paths]
 payload=None; reference=None
 for pair in arms:
  for enc in pair:
   n,_=enc.compress()
   actual=enc.buffer[:n]
   if payload is None:
    payload=actual
    reference=enc.decode(actual).view(np.uint32)
   assert len(actual)==25000000 and actual==payload
   assert np.array_equal(enc.decode(payload).view(np.uint32),reference)
   enc.compress()
 del payload,reference
 writer=csv.writer(f);writer.writerow(('round','target','target_position','order','baseline_ns','patched_ns','bytes','streams_and_decode_equal'))
 schedule=[(a,b) for a in (0,1) for b in (0,1)]*3
 random.Random(20261214).shuffle(schedule)
 for rnd,(targetfirst,armfirst) in enumerate(schedule):
  for pos,target in enumerate((targetfirst,1-targetfirst)):
   ns=[0,0];first=armfirst if target==0 else 1-armfirst
   for j in (first,1-first):
    n,ns[j]=arms[target][j].compress(); assert n==25000000
   vals[target].append((first,*ns))
   writer.writerow((rnd,('haswell','native')[target],pos,'AB' if first==0 else 'BA',*ns,n,True))
   f.flush()
for target,rows in zip(('haswell','native'),vals):
 a=[a for _,a,b in rows];b=[b for _,a,b in rows]
 speed=lambda x:math.exp(st.mean(math.log(a/b) for _,a,b in x))
 print(target, 'baseline_MBps=', x.nbytes*1e3/st.median(a),'patch_MBps=',x.nbytes*1e3/st.median(b), 'paired_geomean=',speed(rows),'AB=',speed([r for r in rows if r[0]==0]),'BA=',speed([r for r in rows if r[0]==1]),'range=',min(a/b for _,a,b in rows),max(a/b for _,a,b in rows))
