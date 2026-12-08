#ifndef CONSERVATION_NEON_CANDIDATE_H
#define CONSERVATION_NEON_CANDIDATE_H
#ifdef __aarch64__
#include <arm_neon.h>
/* Explicit two-lane FP64 NEON multiply and add on each four-float row.
 * Build with -ffp-contract=off: do not fuse multiply/add. */
static inline void affine4_neon(const float* q,float* p,double a,double b) {
    float32x4_t v=vld1q_f32(q);
    float64x2_t av=vdupq_n_f64(a),bv=vdupq_n_f64(b);
    float64x2_t lo=vcvt_f64_f32(vget_low_f32(v)),hi=vcvt_f64_f32(vget_high_f32(v));
    lo=vaddq_f64(vmulq_f64(lo,av),bv);
    hi=vaddq_f64(vmulq_f64(hi,av),bv);
    vst1q_f32(p,vcombine_f32(vcvt_f32_f64(lo),vcvt_f32_f64(hi)));
}
#endif
#endif
