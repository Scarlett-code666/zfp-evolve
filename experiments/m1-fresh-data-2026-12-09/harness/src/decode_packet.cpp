#include "fused_decode.h"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
template<class T> void get(std::ifstream& f,T& value){f.read((char*)&value,sizeof(T));if(!f)throw std::runtime_error("truncated header");}
int main(int argc,char**argv)try{
    if(argc!=4){std::cerr<<"usage: decode_packet FILE.czfp OUTPUT.f32 separate|generic|rows\n";return 1;}
    // Trusted experimental packets only. The format uses little-endian host IEEE-754 values.
    std::ifstream f(argv[1],std::ios::binary|std::ios::ate);if(!f)throw std::runtime_error("cannot open packet");
    auto file_size=f.tellg();f.seekg(0);
    char magic[8]; f.read(magic,8);
    if(!f||std::memcmp(magic,"CZFP0001",8))throw std::runtime_error("bad magic");
    uint64_t nx,ny,nz,nb; double acc,a,b;
    get(f,nx);get(f,ny);get(f,nz);get(f,nb);get(f,acc);get(f,a);get(f,b);
    if(!nx||!ny||!nz||nx>SIZE_MAX/ny||nx*ny>SIZE_MAX/nz||
       nx*ny*nz>SIZE_MAX/sizeof(float)||nb>SIZE_MAX-64||!nb||
       file_size!=std::streamoff(nb+64)||!(acc>0)||!std::isfinite(acc)||!std::isfinite(a)||!std::isfinite(b))
        throw std::runtime_error("bad packet metadata");
    std::vector<uint64_t> payload((nb+7)/8);f.read((char*)payload.data(),nb);
    if(!f)throw std::runtime_error("bad payload");
    std::vector<float> out(nx*ny*nz);
    auto s=zfp_stream_open(nullptr);auto bs=stream_open(payload.data(),payload.size()*8);
    zfp_stream_set_accuracy(s,acc);zfp_stream_set_bit_stream(s,bs);zfp_stream_rewind(s);
    size_t done=0;std::string mode=argv[3];
    if(mode=="separate"){
        auto field=zfp_field_3d(out.data(),zfp_type_float,nx,ny,nz);
        done=zfp_decompress(s,field);zfp_field_free(field);
        for(float& v:out)v=(float)(a*(double)v+b);
    }else if(mode=="generic")done=decode_affine_generic(s,out.data(),nx,ny,nz,a,b);
    else if(mode=="rows")done=decode_affine_rows(s,out.data(),nx,ny,nz,a,b);
    else throw std::runtime_error("unknown mode");
    zfp_stream_close(s);stream_close(bs);
    if(done!=nb)throw std::runtime_error("size mismatch");
    std::ofstream o(argv[2],std::ios::binary);o.write((const char*)out.data(),out.size()*4);
    if(!o)throw std::runtime_error("output failed");
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}
