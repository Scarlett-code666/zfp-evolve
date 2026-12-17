import csv, statistics as st
from pathlib import Path

P=Path('results')
def read(f):return list(csv.DictReader((P/f).open()))
def fs(v,k):return [float(x[k]) for x in v]
def variants(v,k):return sorted((r for r in v if r['variant']==k),key=lambda r:int(r['round']))
def sizes(a,b):return 100*(int(b[0]['bytes'])/int(a[0]['bytes'])-1)
def med(a,k):return st.median(fs(a,k))
def ratio(a,b,k):return 100*(med(b,k)/med(a,k)-1)
def gate(v):return '通过' if all(float(x['maxerr'])<=float(x['cap']) and not int(x.get('violations',0)) and not int(x.get('returncode',0)) for x in v) else '超界/失败'
def render():
 yield "# 三个 evolve 仓库：完整字段复测\n"
 yield "## ZFP：校正解码时间（同一压缩包、逐位一致）"
 yield "| 完整场 | 相对误差上限 | 配对吞吐变化中位数 | 候选较快轮数 | 基线 → 候选各自中位时间（ms） |"
 yield "|---|---:|---:|---:|---:|"
 for tag,field in [('TCf48','原开发场 Isabel 温度'),('miranda','Miranda 压力（转 FP32）'),('nyx','Nyx x 速度'),('cesm','CESM-ATM CLOUD')]:
  for eb in (['0.001','0.0001'] if tag=='TCf48' else ['0.001']):
   v=read(f'zfp_{tag}_{eb}.csv')
   a,b=variants(v,'phase1_rows'),variants(v,'avx2unroll')
   z=[float(x['seconds'])/float(y['seconds']) for x,y in zip(a,b,strict=True)]
   yield f"| {field} | {eb} | {100*(st.median(z)-1):+.2f}% | {sum(x>1 for x in z)}/{len(z)} | {med(a,'seconds')*1000:.2f} → {med(b,'seconds')*1000:.2f} |"
 yield "\n## SPERR：完整码流大小（若任一方超界，原始字节差不能作达标收益）"
 yield "| 完整场 | 64³ 原版（字节） | 新分块 / 原量化 | 新分块 / 新量化 | 组合 vs 原版 | 组合 vs 同分块 | 组合 vs 原版编码时间 | 误差门槛（原版 / 同分块 / 组合） |"
 yield "|---|---:|---:|---:|---:|---:|---:|---|"
 for tag,field in [('miranda','Miranda 压力'),('nyx','Nyx x 速度'),('cesm','CESM-ATM CLOUD')]:
  v=read(f'sperr_{tag}.csv');a,b,c=(variants(v,k) for k in ('stock','geometry','combined'))
  yield f"| {field} | {a[0]['bytes']} | {b[0]['bytes']} | {c[0]['bytes']} | {sizes(a,c):+.2f}% | {sizes(b,c):+.2f}% | {ratio(a,c,'enc_s'):+.2f}% | {' / '.join(map(gate,(a,b,c)))} |"

 if (P/'sperr_cesm_guard.csv').exists():
  v=read('sperr_cesm_guard.csv');a,b,c=(variants(v,k) for k in ('stock','geometry','combined'))
  yield f"\nCESM 补充复核：三臂共同将编码目标设为原误差门槛的 99.99%，仍按原门槛验收。原版 / 同分块 / 组合分别 {a[0]['bytes']} / {b[0]['bytes']} / {c[0]['bytes']} 字节；逐点门槛：{' / '.join(map(gate,(a,b,c)))}。组合相对原版 {sizes(a,c):+.2f}%，相对同分块 {sizes(b,c):+.2f}%。本补充只有一轮，不比较时间。"
 yield "\n## Falcons：完整码流与重建误差"
 yield "| 完整场 | 原版 → 候选（字节） | 码流变化 | RMSE 变化 | 编码时间变化 | 误差门槛（原版 / 候选） |"
 yield "|---|---:|---:|---:|---:|---|"
 for tag,field in [('miranda','Miranda 压力'),('nyx','Nyx x 速度'),('cesm','CESM-ATM CLOUD')]:
  v=read(f'falcon_{tag}.csv');a,b=(variants(v,k) for k in ('falcon-base','falcon-evolve'))
  yield f"| {field} | {a[0]['bytes']} → {b[0]['bytes']} | {sizes(a,b):+.2f}% | {ratio(a,b,'rmse'):+.2f}% | {ratio(a,b,'enc_s'):+.2f}% | {gate(a)} / {gate(b)} |"
 yield "\n除 ZFP 原开发场追加 0.0001 工况外，统一用各字段全值域的 0.001 倍作为逐点误差上限。三个仓库的比较目标不同。计时结果只代表同一台云 CPU 的本次运行，不能替代 Windows / M1 / GPU 验证。详细协议见 README。"
if __name__=='__main__':print('\n'.join(render()))
