#include "reconstruct.h"
#include "zfp/bitstream.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <random>
#include <stdexcept>
int main(){
  // Independent block API comparison; varied exponents, sign, zero blocks, partial shapes, tolerances.
  std::mt19937 rng(20261208);
  std::uniform_real_distribution<float> v(-1.0f,1.0f);
  std::array<uint64_t,256> b0{},b1{};
  bitstream *s0=stream_open(b0.data(),sizeof(b0)),*s1=stream_open(b1.data(),sizeof(b1));
  zfp_stream *z0=zfp_stream_open(s0),*z1=zfp_stream_open(s1);
  unsigned nt=10000;
  for(unsigned trial=0;trial<nt;trial++){
    unsigned nx=1+rng()%4,ny=1+rng()%4,nz=1+rng()%4;
    int e=int(rng()%81)-40;
    std::array<float,64> x{},q{},ref{};
    for(float &f:x)f=trial%13?std::ldexp(v(rng),e):0.0f;
    double tol=std::ldexp(1.0,e-int(rng()%27));
    zfp_stream_set_accuracy(z0,tol);zfp_stream_set_accuracy(z1,tol);
    stream_rewind(s0);stream_rewind(s1);b0.fill(0);b1.fill(0);
    size_t w0=zfp_encode_partial_block_strided_float_3(z0,x.data(),nx,ny,nz,1,4,16);
    size_t w1=czfp_encode_reconstruct3f(z1,x.data(),nx,ny,nz,4,16,q.data());
    stream_flush(s0);stream_flush(s1);
    if(w0!=w1||stream_size(s0)!=stream_size(s1)||std::memcmp(b0.data(),b1.data(),stream_size(s0)))throw std::runtime_error("bitstream parity fail");
    stream_rewind(s0);
    size_t rd=zfp_decode_block_float_3(z0,ref.data());
    if(rd!=w0||std::memcmp(q.data(),ref.data(),sizeof(q)))throw std::runtime_error("reconstruction parity fail");
  }
  // Explicit reject fixed-rate limited bit planes before writing unsupported data.
  float q[64],x[64];for(int i=0;i<64;i++)x[i]=(float)i;
  stream_rewind(s1);zfp_stream_set_rate(z1,2.0,zfp_type_float,3,0);
  if(czfp_encode_reconstruct3f(z1,x,4,4,4,4,16,q)!=0)throw std::runtime_error("rate-limited configuration not rejected");
  zfp_stream_close(z0);zfp_stream_close(z1);stream_close(s0);stream_close(s1);
  std::cout<<"PASS "<<nt<<" block parity cases, bitwise payload AND every decoded float (including padded cells); unsupported fixed-rate rejected\n";
}
