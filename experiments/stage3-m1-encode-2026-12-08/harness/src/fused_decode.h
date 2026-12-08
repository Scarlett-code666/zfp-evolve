#ifndef CONSERVATION_FUSED_DECODE_H
#define CONSERVATION_FUSED_DECODE_H
#include "zfp.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Serial, contiguous FP32 3-D arrays only; existing ZFP block decoder.
 * Coefficients must have been validated at encode time. */
size_t decode_affine_generic(zfp_stream*, float*, size_t, size_t, size_t, double, double);
size_t decode_affine_rows(zfp_stream*, float*, size_t, size_t, size_t, double, double);
#ifdef __cplusplus
}
#endif
#endif
