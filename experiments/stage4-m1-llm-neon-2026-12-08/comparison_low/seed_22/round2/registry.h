#include "fused_decode.h"
extern "C" {
size_t decode_plane_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_scalar_unroll2(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_rowptr(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_neon(zfp_stream*,float*,size_t,size_t,size_t,double,double);
}
static const Variant variants[]={{"plane_local",decode_plane_local},{"scalar_unroll2",decode_scalar_unroll2},{"rowptr",decode_rowptr},{"neon",decode_neon}};
