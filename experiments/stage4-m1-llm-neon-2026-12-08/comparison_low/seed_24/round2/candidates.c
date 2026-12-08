#include "fused_decode.h"
#include "zfp/bitstream.h"
#include <string.h>
#if defined(__AVX2__) || defined(__AVX512F__)
#include <immintrin.h>
#endif
#include "neon_candidate.h"
static inline void full_local(const float *restrict q,float *restrict p,size_t nx,size_t plane,double a,double b){
 float t[64];
 for(size_t i=0;i<64;i++)t[i]=(float)(a*(double)q[i]+b);
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j++)
   memcpy(p+k*plane+j*nx,t+k*16+j*4,16);
}
size_t decode_local(zfp_stream*s,float*out,size_t nx,size_t ny,size_t nz,double a,double b){
    size_t plane=nx*ny;
    for(size_t z=0;z<nz;z+=4)for(size_t y=0;y<ny;y+=4)for(size_t x=0;x<nx;x+=4){
      float q[64];float*p=out+z*plane+y*nx+x;zfp_decode_block_float_3(s,q);
      if(nx-x>=4&&ny-y>=4&&nz-z>=4)full_local(q,p,nx,plane,a,b);
      else for(size_t k=0;k<4&&z+k<nz;k++)for(size_t j=0;j<4&&y+j<ny;j++)for(size_t i=0;i<4&&x+i<nx;i++)
       p[k*plane+j*nx+i]=(float)(a*(double)q[k*16+j*4+i]+b);
    }
    stream_align(zfp_stream_bit_stream(s));return stream_size(zfp_stream_bit_stream(s));
  }
static inline void full_flat(const float *restrict q,float *restrict p,size_t nx,size_t plane,double a,double b){
 for(size_t row=0;row<16;row++){
 const float *r=q+4*row;float *d=p+(row>>2)*plane+(row&3)*nx;
 for(size_t i=0;i<4;i++)d[i]=(float)(a*(double)r[i]+b);}
}
size_t decode_flat(zfp_stream*s,float*out,size_t nx,size_t ny,size_t nz,double a,double b){
    size_t plane=nx*ny;
    for(size_t z=0;z<nz;z+=4)for(size_t y=0;y<ny;y+=4)for(size_t x=0;x<nx;x+=4){
      float q[64];float*p=out+z*plane+y*nx+x;zfp_decode_block_float_3(s,q);
      if(nx-x>=4&&ny-y>=4&&nz-z>=4)full_flat(q,p,nx,plane,a,b);
      else for(size_t k=0;k<4&&z+k<nz;k++)for(size_t j=0;j<4&&y+j<ny;j++)for(size_t i=0;i<4&&x+i<nx;i++)
       p[k*plane+j*nx+i]=(float)(a*(double)q[k*16+j*4+i]+b);
    }
    stream_align(zfp_stream_bit_stream(s));return stream_size(zfp_stream_bit_stream(s));
  }
static inline void full_scalar_unroll2(const float *restrict q,float *restrict p,size_t nx,size_t plane,double a,double b){
 for(size_t k=0;k<4;k++)for(size_t j=0;j<4;j+=2){
 const float *r=q+16*k+4*j;float*d=p+k*plane+j*nx;
 for(size_t i=0;i<4;i++)d[i]=(float)(a*(double)r[i]+b);
 for(size_t i=0;i<4;i++)d[nx+i]=(float)(a*(double)r[4+i]+b);}
}
size_t decode_scalar_unroll2(zfp_stream*s,float*out,size_t nx,size_t ny,size_t nz,double a,double b){
    size_t plane=nx*ny;
    for(size_t z=0;z<nz;z+=4)for(size_t y=0;y<ny;y+=4)for(size_t x=0;x<nx;x+=4){
      float q[64];float*p=out+z*plane+y*nx+x;zfp_decode_block_float_3(s,q);
      if(nx-x>=4&&ny-y>=4&&nz-z>=4)full_scalar_unroll2(q,p,nx,plane,a,b);
      else for(size_t k=0;k<4&&z+k<nz;k++)for(size_t j=0;j<4&&y+j<ny;j++)for(size_t i=0;i<4&&x+i<nx;i++)
       p[k*plane+j*nx+i]=(float)(a*(double)q[k*16+j*4+i]+b);
    }
    stream_align(zfp_stream_bit_stream(s));return stream_size(zfp_stream_bit_stream(s));
  }
static inline void full_rowptr(const float *restrict q,float *restrict p,size_t nx,size_t plane,double a,double b){
 const float *r=q;
 for(size_t k=0;k<4;k++){float *d=p+k*plane;
 for(size_t j=0;j<4;j++,r+=4,d+=nx){
 d[0]=(float)(a*(double)r[0]+b);d[1]=(float)(a*(double)r[1]+b);
 d[2]=(float)(a*(double)r[2]+b);d[3]=(float)(a*(double)r[3]+b);}}
}
size_t decode_rowptr(zfp_stream*s,float*out,size_t nx,size_t ny,size_t nz,double a,double b){
    size_t plane=nx*ny;
    for(size_t z=0;z<nz;z+=4)for(size_t y=0;y<ny;y+=4)for(size_t x=0;x<nx;x+=4){
      float q[64];float*p=out+z*plane+y*nx+x;zfp_decode_block_float_3(s,q);
      if(nx-x>=4&&ny-y>=4&&nz-z>=4)full_rowptr(q,p,nx,plane,a,b);
      else for(size_t k=0;k<4&&z+k<nz;k++)for(size_t j=0;j<4&&y+j<ny;j++)for(size_t i=0;i<4&&x+i<nx;i++)
       p[k*plane+j*nx+i]=(float)(a*(double)q[k*16+j*4+i]+b);
    }
    stream_align(zfp_stream_bit_stream(s));return stream_size(zfp_stream_bit_stream(s));
  }
static inline void full_plane_local(const float *restrict q,float *restrict p,size_t nx,size_t plane,double a,double b){
 for(size_t k=0;k<4;k++){
 float t[16];
 for(size_t i=0;i<16;i++)t[i]=(float)(a*(double)q[k*16+i]+b);
 for(size_t j=0;j<4;j++)memcpy(p+k*plane+j*nx,t+4*j,16);
 }
}
size_t decode_plane_local(zfp_stream*s,float*out,size_t nx,size_t ny,size_t nz,double a,double b){
    size_t plane=nx*ny;
    for(size_t z=0;z<nz;z+=4)for(size_t y=0;y<ny;y+=4)for(size_t x=0;x<nx;x+=4){
      float q[64];float*p=out+z*plane+y*nx+x;zfp_decode_block_float_3(s,q);
      if(nx-x>=4&&ny-y>=4&&nz-z>=4)full_plane_local(q,p,nx,plane,a,b);
      else for(size_t k=0;k<4&&z+k<nz;k++)for(size_t j=0;j<4&&y+j<ny;j++)for(size_t i=0;i<4&&x+i<nx;i++)
       p[k*plane+j*nx+i]=(float)(a*(double)q[k*16+j*4+i]+b);
    }
    stream_align(zfp_stream_bit_stream(s));return stream_size(zfp_stream_bit_stream(s));
  }
