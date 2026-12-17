from pathlib import Path
import sys
d=Path('zfp-prev/experiments/stage4-m1-llm-neon-2026-12-08/harness').resolve()
out=Path('build/zfp').resolve()
sys.path.insert(0,str(d/'search'))
import generate
generate.generate(['avx2unroll'],out)
code=(d/'search/search_bench.cpp').read_text().replace('../src/benchmark.cpp','benchmark.cpp')
quality='''auto err=check(x,ref,sx,eps);
    std::ofstream quality(std::string(argv[8])+".quality");
    quality<<std::setprecision(17)<<"payload,packet,ratio,cap,error,violations,sum_drift,energy_drift\\n"
      <<z.nbytes<<","<<z.nbytes+64<<","<<double(n*4)/(z.nbytes+64)<<","<<eps<<","<<err.maxabs<<","<<err.violations<<","<<err.mass<<","<<err.energy<<"\\n";'''
(out/'meter.cpp').write_text(code.replace('constexpr size_t nv=',quality+'\n constexpr size_t nv='))
