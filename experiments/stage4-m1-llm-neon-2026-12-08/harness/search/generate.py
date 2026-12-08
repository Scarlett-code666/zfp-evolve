"""Generate only allowlisted C99 kernels. No model-supplied executable code."""
import pathlib,sys
root=pathlib.Path(__file__).resolve().parent
strategies={
'rows': '''
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j++){
 const float *r=q+16*k+4*j;float *d=p+k*plane+j*nx;
 d[0]=(float)(a*(double)r[0]+b);d[1]=(float)(a*(double)r[1]+b);
 d[2]=(float)(a*(double)r[2]+b);d[3]=(float)(a*(double)r[3]+b);}
''',
'flat': '''
 for(size_t row=0;row<16;row++){
 const float *r=q+4*row;float *d=p+(row>>2)*plane+(row&3)*nx;
 for(size_t i=0;i<4;i++)d[i]=(float)(a*(double)r[i]+b);}
''',
'local': '''
 float t[64];
 for(size_t i=0;i<64;i++)t[i]=(float)(a*(double)q[i]+b);
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j++)
   memcpy(p+k*plane+j*nx,t+k*16+j*4,16);
''',
'avx2': '''
#if defined(__AVX2__)
 const __m256d av=_mm256_set1_pd(a),bv=_mm256_set1_pd(b);
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j++){
  __m256d u=_mm256_cvtps_pd(_mm_loadu_ps(q+k*16+j*4));
  __m256d v=_mm256_add_pd(_mm256_mul_pd(u,av),bv);
  _mm_storeu_ps(p+k*plane+j*nx,_mm256_cvtpd_ps(v));}
#else
 FULL_ROWS
#endif
''',
'neon': '''
#if defined(__aarch64__)
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j++)
   affine4_neon(q+k*16+j*4,p+k*plane+j*nx,a,b);
#else
 FULL_ROWS
#endif
''',
'rowptr': '''
 const float *r=q;
 for(size_t k=0;k<4;k++){float *d=p+k*plane;
 for(size_t j=0;j<4;j++,r+=4,d+=nx){
 d[0]=(float)(a*(double)r[0]+b);d[1]=(float)(a*(double)r[1]+b);
 d[2]=(float)(a*(double)r[2]+b);d[3]=(float)(a*(double)r[3]+b);}}
''',
'avx512pair': '''
#if defined(__AVX512F__)
 const __m512d av=_mm512_set1_pd(a),bv=_mm512_set1_pd(b);
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j+=2){
  __m512d u=_mm512_cvtps_pd(_mm256_loadu_ps(q+k*16+j*4));
  __m256 v=_mm512_cvtpd_ps(_mm512_add_pd(_mm512_mul_pd(u,av),bv));
  float *d=p+k*plane+j*nx;
  _mm_storeu_ps(d,_mm256_castps256_ps128(v));
  _mm_storeu_ps(d+nx,_mm256_extractf128_ps(v,1));}
#else
 FULL_ROWS
#endif
''',
'scalar_unroll2': '''
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j+=2){
 const float *r=q+16*k+4*j;float*d=p+k*plane+j*nx;
 for(size_t i=0;i<4;i++)d[i]=(float)(a*(double)r[i]+b);
 for(size_t i=0;i<4;i++)d[nx+i]=(float)(a*(double)r[4+i]+b);}
''',
'plane_local': '''
 for(size_t k=0;k<4;k++){
 float t[16];
 for(size_t i=0;i<16;i++)t[i]=(float)(a*(double)q[k*16+i]+b);
 for(size_t j=0;j<4;j++)memcpy(p+k*plane+j*nx,t+4*j,16);
 }
''',
'avx2unroll': '''
#if defined(__AVX2__)
 const __m256d av=_mm256_set1_pd(a),bv=_mm256_set1_pd(b);
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j+=2){
  const float*r=q+k*16+j*4;float*d=p+k*plane+j*nx;
  __m256d u=_mm256_cvtps_pd(_mm_loadu_ps(r)),v=_mm256_cvtps_pd(_mm_loadu_ps(r+4));
  _mm_storeu_ps(d,_mm256_cvtpd_ps(_mm256_add_pd(_mm256_mul_pd(u,av),bv)));
  _mm_storeu_ps(d+nx,_mm256_cvtpd_ps(_mm256_add_pd(_mm256_mul_pd(v,av),bv)));}
#else
 FULL_ROWS
#endif
''',
}
def generate(names, dest):
 assert len(names)==len(set(names)) and all(n in strategies for n in names)
 dest=pathlib.Path(dest);dest.mkdir(parents=True,exist_ok=True)
 c=['#include "fused_decode.h"','#include "zfp/bitstream.h"','#include <string.h>','#if defined(__AVX2__) || defined(__AVX512F__)','#include <immintrin.h>','#endif','#include "neon_candidate.h"']
 h=['#include "fused_decode.h"','extern "C" {']
 registry=[]
 for name in names:
  body=strategies[name].replace('FULL_ROWS',strategies['rows'])
  c.append('static inline void full_'+name+'(const float *restrict q,float *restrict p,size_t nx,size_t plane,double a,double b){'+body+'}')
  c.append('''size_t decode_'''+name+'''(zfp_stream*s,float*out,size_t nx,size_t ny,size_t nz,double a,double b){
    size_t plane=nx*ny;
    for(size_t z=0;z<nz;z+=4)for(size_t y=0;y<ny;y+=4)for(size_t x=0;x<nx;x+=4){
      float q[64];float*p=out+z*plane+y*nx+x;zfp_decode_block_float_3(s,q);
      if(nx-x>=4&&ny-y>=4&&nz-z>=4)full_'''+name+'''(q,p,nx,plane,a,b);
      else for(size_t k=0;k<4&&z+k<nz;k++)for(size_t j=0;j<4&&y+j<ny;j++)for(size_t i=0;i<4&&x+i<nx;i++)
       p[k*plane+j*nx+i]=(float)(a*(double)q[k*16+j*4+i]+b);
    }
    stream_align(zfp_stream_bit_stream(s));return stream_size(zfp_stream_bit_stream(s));
  }''')
  h.append('size_t decode_'+name+'(zfp_stream*,float*,size_t,size_t,size_t,double,double);')
  registry.append('{"'+name+'",decode_'+name+'}')
 h+=['}','static const Variant variants[]={'+','.join(registry)+'};']
 (dest/'candidates.c').write_text('\n'.join(c)+'\n')
 (dest/'registry.h').write_text('\n'.join(h)+'\n')
if __name__=='__main__':generate(sys.argv[2:],sys.argv[1])
