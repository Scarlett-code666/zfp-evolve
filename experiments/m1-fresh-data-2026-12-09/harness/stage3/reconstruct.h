#pragma once
#include "zfp.h"
#ifdef __cplusplus
extern "C" {
#endif
size_t czfp_encode_reconstruct3f(zfp_stream*, const float*, size_t, size_t, size_t, ptrdiff_t, ptrdiff_t, float*);
#ifdef __cplusplus
}
#endif
