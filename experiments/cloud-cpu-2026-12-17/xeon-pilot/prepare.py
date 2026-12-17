"""Run on a clean LLNL zfp f40868a checkout to add two AVX2 candidates."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'src/encode3f.c'
s=p.read_text()
s='''#if defined(ZFP_AVX2_PLANE) && defined(__AVX2__)
#include <immintrin.h>
/* Only used for FP32 4^3 blocks; lane 0 maps to the low output bit. */
static inline unsigned long long
avx2_plane64(const unsigned int* data, unsigned int k)
{
  unsigned long long plane = 0;
#if ZFP_AVX2_PLANE == 1
  const __m128i count = _mm_cvtsi32_si128((int)(31u - k));
#else
  const __m256i mask = _mm256_set1_epi32((int)(1u << k));
#endif
  for (unsigned group = 0; group < 8; group++) {
    const __m256i v = _mm256_loadu_si256((const __m256i*)(data + 8 * group));
#if ZFP_AVX2_PLANE == 1
    const unsigned bits = (unsigned)_mm256_movemask_ps(_mm256_castsi256_ps(_mm256_sll_epi32(v, count)));
#else
    const __m256i zero = _mm256_cmpeq_epi32(_mm256_and_si256(v, mask), _mm256_setzero_si256());
    const unsigned bits = 255u ^ (unsigned)_mm256_movemask_ps(_mm256_castsi256_ps(zero));
#endif
    plane |= (unsigned long long)bits << (8 * group);
  }
  return plane;
}
#define ZFP_PLANE64(data, k) avx2_plane64(data, k)
#endif
''' + s
p.write_text(s)
p=root/'src/template/encode.c'
s=p.read_text()
q='''    for (i = 0; i < size; i++)
      x += (uint64)((data[i] >> k) & 1u) << i;'''
assert s.count(q)==2
s=s.replace(q,'''#ifdef ZFP_PLANE64
    if (size == 64)
      x = ZFP_PLANE64(data, k);
    else
#endif
''' + q.replace('    for','      for').replace('      x +=','        x +='))
p.write_text(s)
