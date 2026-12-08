#include "fused_decode.h"
extern "C" {
size_t decode_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_flat(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_scalar_unroll2(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_rowptr(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_plane_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
}
static const Variant variants[]={{"local",decode_local},{"flat",decode_flat},{"scalar_unroll2",decode_scalar_unroll2},{"rowptr",decode_rowptr},{"plane_local",decode_plane_local}};
