"""Verify bit-exact FP32 streams at narrow rate budgets and odd edges."""
from pathlib import Path
import sys
import numpy as np
from zfp_api import Encoder, Zfp
rng=np.random.default_rng(20261213)
odd=rng.normal(size=(7,9,13)).astype('f4')
sparse=np.zeros_like(odd);sparse[::3,::3,::3]=odd[::3,::3,::3]
full=rng.uniform(-1,1,(8,12,16)).astype('f4')
ref,fast=[Zfp(Path(p)) for p in sys.argv[1:]]
count=0
for x in [odd,sparse,full,np.full((5,7,9),0.125,dtype='f4')]:
    for budget in range(1,257):
        with Encoder(ref,x,'rate',budget/64) as a, Encoder(fast,x,'rate',budget/64) as b:
            na,_=a.compress();nb,_=b.compress()
            pa=a.buffer[:na]; pb=b.buffer[:nb]
            assert pa==pb,(x.shape,budget,na,nb)
            assert np.array_equal(a.decode(pb).view(np.uint32),b.decode(pa).view(np.uint32)),(x.shape,budget)
            count+=1
print(count,'byte-exact FP32 fixed-rate cases, including partial blocks')
