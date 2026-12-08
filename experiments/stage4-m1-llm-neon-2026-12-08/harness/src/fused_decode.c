#include "fused_decode.h"
#include "zfp/bitstream.h"
static size_t min4(size_t v) { return v < 4 ? v : 4; }

static inline void scatter_partial(const float *restrict q, float *restrict p,
    size_t bx, size_t by, size_t bz, size_t nx, size_t plane, double a, double b) {
    for (size_t k = 0; k < bz; ++k)
        for (size_t j = 0; j < by; ++j)
            for (size_t i = 0; i < bx; ++i)
                p[k*plane+j*nx+i] = (float)(a*(double)q[k*16+j*4+i]+b);
}

/* B: fusion alone; bounds checked per block. */
size_t decode_affine_generic(zfp_stream *s, float *out, size_t nx, size_t ny, size_t nz, double a, double b) {
    size_t plane = nx*ny;
    for (size_t z=0; z<nz; z+=4)
        for (size_t y=0; y<ny; y+=4)
            for (size_t x=0; x<nx; x+=4) {
                float q[64];
                zfp_decode_block_float_3(s, q);
                scatter_partial(q,out+z*plane+y*nx+x,min4(nx-x),min4(ny-y),min4(nz-z),nx,plane,a,b);
            }
    stream_align(zfp_stream_bit_stream(s));
    return stream_size(zfp_stream_bit_stream(s));
}

/* C: specialized four-value row scatter (encourages compiler SIMD).
 * Partial boundary blocks fall back to the same bounded scatter. */
size_t decode_affine_rows(zfp_stream *s, float *out, size_t nx, size_t ny, size_t nz, double a, double b) {
    size_t plane=nx*ny;
    for (size_t z=0; z<nz; z+=4)
        for (size_t y=0; y<ny; y+=4)
            for (size_t x=0; x<nx; x+=4) {
                float q[64];
                float *p=out+z*plane+y*nx+x;
                zfp_decode_block_float_3(s,q);
                if (nx-x>=4 && ny-y>=4 && nz-z>=4) {
                    for (size_t k=0; k<4; ++k)
                        for (size_t j=0; j<4; ++j) {
                            const float *r=q+16*k+4*j;
                            float *d=p+k*plane+j*nx;
                            d[0]=(float)(a*(double)r[0]+b);
                            d[1]=(float)(a*(double)r[1]+b);
                            d[2]=(float)(a*(double)r[2]+b);
                            d[3]=(float)(a*(double)r[3]+b);
                        }
                } else {
                    scatter_partial(q,p,min4(nx-x),min4(ny-y),min4(nz-z),nx,plane,a,b);
                }
            }
    stream_align(zfp_stream_bit_stream(s));
    return stream_size(zfp_stream_bit_stream(s));
}
