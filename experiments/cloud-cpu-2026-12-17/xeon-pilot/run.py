from pathlib import Path
from contextlib import ExitStack
from zfp_api import Zfp, Encoder
import csv, json, sys, hashlib, math, statistics as st, random
import numpy as np
P=Path(__file__).resolve().parent
DATA=Path(sys.argv[1])
PHASE=sys.argv[2]
SHA={
'QVAPORf48.bin.f32':'586c88340b2c33407aa45a7f0c63debdf1e34762eb1fa8b7bb41116d7257f14d',
'Pf48.bin.f32':'aeab396bf9c565544880ddeb665a4d98f9aeb65619a869adfea3936b46c2aff3',
}
MODES=('accuracy','rate','precision','reversible')
def data_field(name):
    p=DATA/name
    with p.open('rb') as f: got=hashlib.file_digest(f,'sha256').hexdigest()
    assert got==SHA[name], (p,got)
    return np.memmap(p,mode='r',dtype='<f4',shape=(100,500,500))
def run(baseline,candidate,data,label,mode,setting,reps,seed,writer):
    with Encoder(baseline,data,mode,setting) as a, Encoder(candidate,data,mode,setting) as b:
        chunks=[]
        for c in (a,b):
            size,_=c.compress()
            chunks.append(c.buffer[:size])
        assert chunks[0]==chunks[1],(label,mode,'byte mismatch')
        x=a.decode(chunks[1]);y=b.decode(chunks[0])
        assert np.array_equal(x.view(np.uint32),y.view(np.uint32)),(label,mode,'cross decode mismatch')
        if mode=='reversible': assert np.array_equal(x.view(np.uint32),data.view(np.uint32))
        err=max(float(np.max(np.abs(x[i].astype('f8')-data[i]))) for i in range(len(data)))
        if mode=='accuracy': assert err<=setting, (label,err,setting)
        eff=None
        if mode=='accuracy':
            f=a.lib.zfp_stream_accuracy
            f.argtypes=a.lib.zfp_stream_set_accuracy.argtypes[:1];f.restype=a.lib.zfp_stream_set_accuracy.restype
            eff=f(a.stream)
        del x,y,chunks
        a.compress();b.compress()
        order=[0]*(reps//2)+[1]*(reps//2);random.Random(seed).shuffle(order)
        paired=[]
        for i,first in enumerate(order):
            ns=[0,0]
            for j in (first,1-first):
                _,ns[j]=(a,b)[j].compress()
            paired.append(ns)
            writer.writerow([PHASE,label,str(data.shape),mode,setting,eff,i,'AB' if first==0 else 'BA',*ns,size,err,True])
        return {'mode':mode,'setting':setting,'effective_accuracy':eff,'size':size,'max_error':err,
          'base_mbs':data.nbytes*1000/st.median(a for a,b in paired),
          'candidate_mbs':data.nbytes*1000/st.median(b for a,b in paired),
          'paired_geo':math.exp(st.mean(math.log(a/b) for a,b in paired)),
          'by_order':{q:math.exp(st.mean(math.log(a/b) for (a,b),x in zip(paired,order) if x==v)) for q,v in [('AB',0),('BA',1)]}}
base=Zfp(P/'libbaseline.so')
if PHASE=='dev':
    pp=data_field('Pf48.bin.f32')
    rng=np.random.default_rng(20261213)
    z,y,x=np.ogrid[:35,:61,:67]
    synthetic=np.ascontiguousarray((np.sin(x/13.)+np.cos(y/9.)+z/31.+.02*rng.normal(size=(35,61,67))).astype('f4'))
    datasets=[('pressure_dev',np.ascontiguousarray(pp[5:57,128:300,32:224])),('odd_synthetic',synthetic)]
    candidates=[1,2]; reps=8
else:
    frozen=json.loads((P/'dev_summary.json').read_text())
    candidates=[frozen['winner']];reps=12
    qq=data_field('QVAPORf48.bin.f32')
    datasets=[('qvapor_full_holdout',np.ascontiguousarray(qq))]
s={}
for c in candidates:
    choice=Zfp(P/f'libavx2-{c}.so')
    out=[]
    with (P/f'{PHASE}-{c}.csv').open('w',newline='') as fh:
        w=csv.writer(fh);w.writerow('split label shape mode setting effective_accuracy pair order baseline_ns candidate_ns bytes max_abs_error cross_decode_and_stream_match'.split())
        for di,(name,d) in enumerate(datasets):
            settings=((float(d.max())-float(d.min()))*1e-3,8,16,None)
            for mi,(mode,setting) in enumerate(zip(MODES,settings)):
                row=run(base,choice,d,name,mode,setting,reps,20261213+10*di+mi,w)
                row['dataset']=name;out.append(row);fh.flush()
                print(c,name,mode,round(row['paired_geo'],4),flush=True)
    s[c]={'results':out,'score':math.exp(st.mean(math.log(x['paired_geo']) for x in out))}
winner=max(s,key=lambda x:s[x]['score'])
(P/f'{PHASE}_summary.json').write_text(json.dumps({'winner':winner,'candidates':s},indent=2)+'\n')
