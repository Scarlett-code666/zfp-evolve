#include "fused_decode.h"
extern "C" {
size_t decode_rowptr(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_plane_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_neon(zfp_stream*,float*,size_t,size_t,size_t,double,double);
}
static const Variant variants[]={{"rowptr",decode_rowptr},{"plane_local",decode_plane_local},{"local",decode_local},{"neon",decode_neon}};
