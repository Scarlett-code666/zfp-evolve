#include "fused_decode.h"
extern "C" {
size_t decode_neon(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_local(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_rows(zfp_stream*,float*,size_t,size_t,size_t,double,double);
}
static const Variant variants[]={{"neon",decode_neon},{"local",decode_local},{"rows",decode_rows}};
