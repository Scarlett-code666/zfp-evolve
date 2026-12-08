#include "fused_decode.h"
extern "C" {
size_t decode_rows(zfp_stream*,float*,size_t,size_t,size_t,double,double);
size_t decode_neon(zfp_stream*,float*,size_t,size_t,size_t,double,double);
}
static const Variant variants[]={{"rows",decode_rows},{"neon",decode_neon}};
