#include "fused_decode.h"
extern "C" {
size_t decode_neon(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_plane_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
}
static const Variant variants[]={{"neon",decode_neon},{"plane_local",decode_plane_local},{"local",decode_local}};
