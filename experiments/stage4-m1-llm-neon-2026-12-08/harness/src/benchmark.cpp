#include "fused_decode.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
using Vec=std::vector<float>;
using Clock=std::chrono::steady_clock;
struct Stats {long double sum=0,sumabs=0,energy=0,var=0,mean=0; double lo=0,hi=0;};
Stats stats(const Vec& x) {
    Stats s; s.lo=s.hi=x.at(0);
    for(float f:x) {
        if(!std::isfinite(f)) throw std::runtime_error("nonfinite input or reconstruction");
        long double v=f;
        s.sum+=v; s.sumabs+=std::abs(v); s.energy+=v*v;
        s.lo=std::min(s.lo,(double)f); s.hi=std::max(s.hi,(double)f);
    }
    s.mean=s.sum/x.size();
    for(float f:x) {long double d=(long double)f-s.mean; s.var+=d*d;}
    s.var/=x.size();
    return s;
}
struct Error { double maxabs, mass, energy; size_t violations; };
Error check(const Vec& x,const Vec& y,const Stats& sx,double eps) {
    double maxabs=0; size_t bad=0;
    long double sum=0, energy=0;
    for(size_t i=0;i<x.size();++i) {
        const double e=std::abs((double)x[i]-(double)y[i]);
        if(!std::isfinite(y[i])) throw std::runtime_error("nonfinite reconstruction");
        maxabs=std::max(maxabs,e); bad+=e>eps;
        long double v=y[i]; sum+=v; energy+=v*v;
    }
    return {maxabs, (double)(std::abs(sum-sx.sum)/(sx.sumabs>0?sx.sumabs:1)),
        (double)(std::abs(energy-sx.energy)/(sx.energy>0?sx.energy:1)),bad};
}
void affine(Vec& v,double a,double b) {
    for(float& f:v) f=(float)(a*(double)f+b);
}
struct Zfp {
    zfp_stream* z=nullptr; zfp_field* in=nullptr; zfp_field* dst=nullptr;
    bitstream* bs=nullptr; std::vector<uint64_t> bytes; size_t nbytes=0;
    size_t nx,ny,nz; double acc=0;
    Zfp(Vec& x,Vec& out,size_t nx_,size_t ny_,size_t nz_):nx(nx_),ny(ny_),nz(nz_) {
        in=zfp_field_3d(x.data(),zfp_type_float,nx,ny,nz);
        dst=zfp_field_3d(out.data(),zfp_type_float,nx,ny,nz);
        z=zfp_stream_open(nullptr);
        if(!in||!dst||!z) throw std::runtime_error("ZFP allocation failed");
    }
    ~Zfp(){if(bs) stream_close(bs); if(z) zfp_stream_close(z); if(in) zfp_field_free(in); if(dst) zfp_field_free(dst);}
    void encode(double tol) {
        if(bs){stream_close(bs);bs=nullptr;}
        acc=zfp_stream_set_accuracy(z,tol);
        size_t cap=zfp_stream_maximum_size(z,in);
        bytes.assign((cap+7)/8,0);
        bs=stream_open(bytes.data(),bytes.size()*8);
        zfp_stream_set_bit_stream(z,bs);zfp_stream_rewind(z);
        nbytes=zfp_compress(z,in);
        if(!nbytes) throw std::runtime_error("compression failed");
    }
    void decode(Vec& dstv,int mode,double a,double b) {
        zfp_field_set_pointer(dst,dstv.data());zfp_stream_rewind(z);
        size_t got=0;
        if(mode==0||mode==1) {got=zfp_decompress(z,dst);if(mode==1)affine(dstv,a,b);}
        else if(mode==2)got=decode_affine_generic(z,dstv.data(),nx,ny,nz,a,b);
        else got=decode_affine_rows(z,dstv.data(),nx,ny,nz,a,b);
        if(got!=nbytes) throw std::runtime_error("stream byte count mismatch");
    }
};
template<class T> void put(std::ofstream& o,const T& x){o.write(reinterpret_cast<const char*>(&x),sizeof(T));}
void save_packet(const std::string& path,const Zfp& z,double a,double b){
    std::ofstream o(path,std::ios::binary);
    const char magic[8]={'C','Z','F','P','0','0','0','1'}; o.write(magic,8);
    put(o,(uint64_t)z.nx);put(o,(uint64_t)z.ny);put(o,(uint64_t)z.nz);
    put(o,(uint64_t)z.nbytes);put(o,z.acc);put(o,a);put(o,b);
    o.write((const char*)z.bytes.data(),z.nbytes);
    if(!o)throw std::runtime_error("packet write failed");
}
double median(std::vector<double> v){std::sort(v.begin(),v.end());auto n=v.size();return (n%2)?v[n/2]:(v[n/2-1]+v[n/2])*0.5;}
int main(int argc,char**argv)try{
    if(argc<9) {std::cerr<<"usage: bench RAW_OR_synthetic NX NY NZ REL_EB REPS LABEL OUTDIR [save]\n";return 1;}
    std::string raw=argv[1], label=argv[7], dir=argv[8];size_t nx=std::stoull(argv[2]),ny=std::stoull(argv[3]),nz=std::stoull(argv[4]);
    if(!nx||!ny||!nz||nx>SIZE_MAX/ny||nx*ny>SIZE_MAX/nz)throw std::runtime_error("bad shape");
    size_t n=nx*ny*nz;double rel=std::stod(argv[5]);int reps=std::stoi(argv[6]);
    if(!(rel>0)||reps<3)throw std::runtime_error("invalid error or reps");
    Vec x(n), out(n), ref(n);
    if(raw=="synthetic"){
        for(size_t k=0;k<nz;k++)for(size_t j=0;j<ny;j++)for(size_t i=0;i<nx;i++)
            x[(k*ny+j)*nx+i]=(float)(10+std::sin(i*.17)+.4*std::cos(j*.12)+.6*std::sin(k*.08+i*.05));
    }else{
        std::ifstream f(raw,std::ios::binary|std::ios::ate);
        if(!f||f.tellg()!=std::streamoff(n*4))throw std::runtime_error("raw file length mismatch");
        f.seekg(0);f.read((char*)x.data(),n*4);if(!f)throw std::runtime_error("read failed");
    }
    Stats sx=stats(x);double eps=rel*(sx.hi-sx.lo); if(!(eps>0))throw std::runtime_error("constant data unsupported for this relative-bound pilot");
    Zfp z(x,out,nx,ny,nz);
    // Compare original compressor at full user tolerance, before tightening.
    z.encode(eps);size_t full_bytes=z.nbytes;
    z.decode(out,0,1,0);Error full_e=check(x,out,sx,eps);
    double a=0,b=0,tol=.9*eps;Error raw_e{},corrected{};bool accepted=false;int trials=0;
    // Fixed acceptance criteria, evaluated on actual FP32 values.
    const double drift_limit=1e-7;
    for(trials=1;trials<=12;trials++,tol*=.5) {
        z.encode(tol); z.decode(out,0,1,0);raw_e=check(x,out,sx,eps);
        Stats sy=stats(out);
        if(sy.var==0 && sx.var>0) continue;
        a=sx.var==0?0:(double)std::sqrt(sx.var/sy.var);
        b=(double)(sx.mean-(long double)a*sy.mean);
        ref=out;affine(ref,a,b);corrected=check(x,ref,sx,eps);
        if(corrected.violations==0 && corrected.mass<=drift_limit && corrected.energy<=drift_limit){accepted=true;break;}
    }
    if(!accepted)throw std::runtime_error("encode gate failed; not emitting a packet");
    // Bitwise equality to the corrected reference, including partial blocks.
    for(int mode=1;mode<4;mode++){
        z.decode(out,mode,a,b);
        if(std::memcmp(ref.data(),out.data(),n*4)!=0)throw std::runtime_error("candidate differs from reference: "+std::to_string(mode));
    }
    std::filesystem::create_directories(dir);
    if(argc>9&&std::string(argv[9])=="save")save_packet(dir+"/"+label+".czfp",z,a,b);
    std::array<std::vector<double>,4> times;
    const std::array<const char*,4> names={"raw_decode","separate","fused_generic","fused_rows"};
    for(int m=0;m<4;m++)z.decode(out,m,a,b); // warm-up every implementation
    std::mt19937 rng(20261208);
    std::ofstream timing(dir+"/"+label+"_timings.csv");
    timing<<"label,round,order,mode,seconds,GBps\n"<<std::setprecision(12);
    for(int r=0;r<reps;r++){
        std::array<int,4> order={0,1,2,3};std::shuffle(order.begin(),order.end(),rng);
        for(int j=0;j<4;j++){int m=order[j];auto t0=Clock::now();z.decode(out,m,a,b);auto t1=Clock::now();
            double seconds=std::chrono::duration<double>(t1-t0).count();times[m].push_back(seconds);
            timing<<label<<","<<r<<","<<j<<","<<names[m]<<","<<seconds<<","<<n*4/seconds/1e9<<"\n";
        }
    }
    // Revalidate after timing (independently of the timed region).
    z.decode(out,3,a,b);if(std::memcmp(ref.data(),out.data(),n*4)!=0)throw std::runtime_error("post-timing mismatch");
    std::ofstream summary(dir+"/"+label+"_summary.csv");
    summary<<"label,nx,ny,nz,N,rel_eb,abs_eb,inner_requested,inner_effective,trials,full_payload_bytes,corrected_payload_bytes,packet_bytes,cr_full_raw,cr_packet,full_max_err,full_violations,full_mass_drift,full_energy_drift,uncorrected_max_err,uncorrected_mass_drift,uncorrected_energy_drift,corrected_max_err,corrected_violations,corrected_mass_drift,corrected_energy_drift,a,b,raw_decode_s,separate_s,fused_generic_s,fused_rows_s,bitwise_equal\n";
    summary<<std::setprecision(12)<<label<<","<<nx<<","<<ny<<","<<nz<<","<<n<<","<<rel<<","<<eps<<","<<tol<<","<<z.acc<<","<<trials<<","<<full_bytes<<","<<z.nbytes<<","<<z.nbytes+64<<","<<(double)(n*4)/full_bytes<<","<<(double)(n*4)/(z.nbytes+64)<<","<<full_e.maxabs<<","<<full_e.violations<<","<<full_e.mass<<","<<full_e.energy<<","<<raw_e.maxabs<<","<<raw_e.mass<<","<<raw_e.energy<<","<<corrected.maxabs<<","<<corrected.violations<<","<<corrected.mass<<","<<corrected.energy<<","<<a<<","<<b;
    for(auto& v:times)summary<<","<<median(v);
    summary<<",true\n";
    std::cout<<std::setprecision(6)<<label<<" n="<<n<<" max_err="<<corrected.maxabs<<" / "<<eps<<" drift="<<corrected.mass<<","<<corrected.energy<<" retries="<<trials-1<<" CR="<<(double)(n*4)/(z.nbytes+64)<<"\n";
    for(int m=0;m<4;m++)std::cout<<names[m]<<" "<<median(times[m])*1000<<" ms "<<(n*4/median(times[m])/1e9)<<" GB/s, speedup "<<median(times[1])/median(times[m])<<"x\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}
