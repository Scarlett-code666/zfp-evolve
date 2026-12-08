#!/usr/bin/env python3
import csv,pathlib,statistics,sys,math
d=pathlib.Path(sys.argv[1]);out=[]
for f in sorted(d.glob('*_encode_timings.csv')):
 rows=list(csv.DictReader(f.open()));groups={}
 for r in rows:groups.setdefault(r['mode'],[]).append(r)
 med=lambda rs,k:statistics.median(float(r[k]) for r in rs)
 base=groups['separate'];fast=groups['fast_fit'];raw=groups['raw_zfp']
 for v,rs in groups.items():
  enc=med(rs,'encode_s');dec=med(rs,'decode_s');total=med(rs,'total_s')
  out.append(dict(label=rs[0]['label'],mode=v,n=rs[0]['n'],rel_eb=rs[0]['rel_eb'],reps=len(rs),encode_s=enc,encode_min_s=min(float(r['encode_s']) for r in rs),encode_max_s=max(float(r['encode_s']) for r in rs),decode_s=dec,total_s=total,encode_GBps=int(rs[0]['n'])*4/enc/1e9,speedup_vs_separate=med(base,'encode_s')/enc,speedup_vs_fast_fit=med(fast,'encode_s')/enc,overhead_vs_raw=enc/med(raw,'encode_s'),total_speedup_vs_fast_fit=med(fast,'total_s')/total,stats_s=med(rs,'stats_s'),compress_s=med(rs,'compress_s'),decode_fit_s=med(rs,'decode_fit_s'),fit_s=med(rs,'fit_s'),verify_s=med(rs,'verify_s'),pack_s=med(rs,'pack_s'),max_abs_error=max(float(r['max_abs_error']) for r in rs),abs_eb=rs[0]['abs_eb'],violations=sum(int(r['violations']) for r in rs),sum_drift=max(float(r['sum_drift']) for r in rs),squares_drift=max(float(r['squares_drift']) for r in rs),cr=med(rs,'cr'),packet_bytes=rs[0]['packet_bytes'],tries=max(int(r['tries']) for r in rs),same_reference=all(r['same_reference']=='1' for r in rs),payload_equal=all(r['payload_equal']=='1' for r in rs)))
with (d/'encode_summary.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for v in sorted(set(r['mode'] for r in out)):
 rs=[r for r in out if r['mode']==v and r['label'] not in ('tail','stress')]
 if rs:
  g=lambda k:math.prod(r[k] for r in rs)**(1/len(rs))
  print(v,'cases',len(rs),'vs separate',g('speedup_vs_separate'),'vs fast_fit',g('speedup_vs_fast_fit'),'vs raw cost',g('overhead_vs_raw'),'total vs fast_fit',g('total_speedup_vs_fast_fit'))
