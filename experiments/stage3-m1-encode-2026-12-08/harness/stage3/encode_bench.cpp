// Phase 3: directly reconstruct from complete truncated negabinary planes.
#include "reconstruct.h"
#define main stage1_benchmark_main
#include "../src/benchmark.cpp"
#undef main
#include <functional>
struct Timing {double stats=0,compress=0,decode_fit=0,fit=0,verify=0,pack=0,encode=0,decode=0;};
static double elapsed(Clock::time_point s){return std::chrono::duration<double>(Clock::now()-s).count();}
static Stats range_only(const Vec& x) {
    Stats s; s.lo=s.hi=x[0];
    for(float f:x){if(!std::isfinite(f))throw std::runtime_error("nonfinite data");s.lo=std::min(s.lo,(double)f);s.hi=std::max(s.hi,(double)f);}
    return s;
}
// Only the decoded statistics for fitting use this faster candidate.
// Independent exact-ish reference stats remain the gate for original data.
static Stats fast_fit_stats(const Vec& x) {
    Stats s;
    constexpr size_t B=4096;
    for(size_t off=0;off<x.size();off+=B) {
        size_t end=std::min(x.size(),off+B);
        double a=0,b=0,c=0,d=0;
        size_t i=off;
        for(;i+3<end;i+=4){a+=(double)x[i];b+=(double)x[i+1];c+=(double)x[i+2];d+=(double)x[i+3];}
        for(;i<end;i++)a+=x[i];
        s.sum+=(long double)((a+b)+(c+d));
    }
    s.mean=s.sum/x.size();
    double m=(double)s.mean;
    for(size_t off=0;off<x.size();off+=B) {
        size_t end=std::min(x.size(),off+B);
        double a=0,b=0,c=0,d=0;size_t i=off;
        for(;i+3<end;i+=4){
            double p=(double)x[i]-m,q=(double)x[i+1]-m,r=(double)x[i+2]-m,t=(double)x[i+3]-m;
            a+=p*p;b+=q*q;c+=r*r;d+=t*t;
        }
        for(;i<end;i++){double p=(double)x[i]-m;a+=p*p;}
        s.var+=(long double)((a+b)+(c+d));
    }
    s.var/=x.size();
    // Nonfinite output is caught by verification. Invalid fit cannot pass.
    return s;
}
static Error check_fused(const Vec& x,const Vec& y,const Stats& sx,double eps,double a,double b) {
    double maxabs=0;size_t bad=0;long double sum=0,energy=0;
    for(size_t i=0;i<x.size();++i){
        float v=(float)(a*(double)y[i]+b);
        if(!std::isfinite(v))throw std::runtime_error("nonfinite corrected value");
        double err=std::abs((double)x[i]-(double)v);maxabs=std::max(maxabs,err);bad+=err>eps;
        long double d=v;sum+=d;energy+=d*d;
    }
    return {maxabs,(double)(std::abs(sum-sx.sum)/(sx.sumabs>0?sx.sumabs:1)),(double)(std::abs(energy-sx.energy)/(sx.energy>0?sx.energy:1)),bad};
}

// One pass using fixed shift c, with block-local accumulators. For y use c=mean(x).
// Unlike raw E[y^2]-E[y]^2, the shifted variance avoids cancellation near large offsets.
// If variance is numerically suspect fall back to two-pass reference stats.
struct Accum {
    long double dsum=0,d2=0;
    double center; size_t count=0;
    explicit Accum(double c):center(c){}
    void add(const float* q,size_t nx,size_t ny,size_t nz){
        double s[4]={},v[4]={};
        if(nx==4){
            for(size_t k=0;k<nz;k++)for(size_t j=0;j<ny;j++){
                const float* row=q+16*k+4*j;
                for(int i=0;i<4;i++){ double d=(double)row[i]-center;s[i]+=d;v[i]+=d*d;}
            }
        }else {
            for(size_t k=0;k<nz;k++)for(size_t j=0;j<ny;j++)for(size_t i=0;i<nx;i++){
                double d=(double)q[16*k+4*j+i]-center;s[i]+=d;v[i]+=d*d;
            }
        }
        dsum+=(s[0]+s[1])+(s[2]+s[3]); d2+=(v[0]+v[1])+(v[2]+v[3]);
        count+=nx*ny*nz;
    }
    Stats result()const{
        Stats s; long double delta=dsum/count;
        s.mean=(long double)center+delta;s.sum=s.mean*count;
        s.var=d2/count-delta*delta;
        return s;
    }
};
static Stats fast_original(const Vec& x){
    // Stable blockwise parallel sums, centered second pass for variance.
    Stats s; s.lo=s.hi=x[0];
    constexpr size_t B=4096;
    for(size_t off=0;off<x.size();off+=B){
        size_t end=std::min(x.size(),off+B);
        double sum[4]={},ab[4]={},e[4]={};
        for(size_t i=off;i<end;i++){
            double d=x[i];if(!std::isfinite(d))throw std::runtime_error("nonfinite");
            size_t k=i%4;sum[k]+=d;ab[k]+=std::abs(d);e[k]+=d*d;
            s.lo=std::min(s.lo,d);s.hi=std::max(s.hi,d);
        }
        for(int k=0;k<4;k++){s.sum+=sum[k];s.sumabs+=ab[k];s.energy+=e[k];}
    }
    s.mean=s.sum/x.size();
    double m=(double)s.mean;
    for(size_t off=0;off<x.size();off+=B){
        size_t end=std::min(x.size(),off+B);double sum[4]={};
        for(size_t i=off;i<end;i++){double d=(double)x[i]-m;sum[i%4]+=d*d;}
        for(int k=0;k<4;k++)s.var+=sum[k];
    }
    s.var/=x.size(); return s;
}
static Stats encode_reconstruct(Zfp& z,const Vec& x,Vec& y,double tol,double center,bool collect){
    if(z.bs){stream_close(z.bs);z.bs=nullptr;}
    z.acc=zfp_stream_set_accuracy(z.z,tol);
    size_t cap=zfp_stream_maximum_size(z.z,z.in);
    z.bytes.assign((cap+7)/8,0);
    z.bs=stream_open(z.bytes.data(),z.bytes.size()*8);
    zfp_stream_set_bit_stream(z.z,z.bs);zfp_stream_rewind(z.z);
    Accum stats(center);size_t plane=z.nx*z.ny;
    for(size_t k=0;k<z.nz;k+=4)for(size_t j=0;j<z.ny;j+=4)for(size_t i=0;i<z.nx;i+=4){
        float q[64];size_t bx=std::min(size_t(4),z.nx-i),by=std::min(size_t(4),z.ny-j),bz=std::min(size_t(4),z.nz-k);
        size_t off=k*plane+j*z.nx+i;
        if(!czfp_encode_reconstruct3f(z.z,x.data()+off,bx,by,bz,z.nx,plane,q))
            throw std::runtime_error("unsupported direct reconstruction mode");
        if(collect)stats.add(q,bx,by,bz);
        for(size_t kk=0;kk<bz;kk++)for(size_t jj=0;jj<by;jj++)
            std::memcpy(y.data()+off+kk*plane+jj*z.nx,q+16*kk+4*jj,bx*sizeof(float));
    }
    stream_flush(z.bs); z.nbytes=stream_size(z.bs);
    return collect?stats.result():Stats{};
}
struct Result {Timing t;Error err{};size_t bytes=0,tries=0;double a=1,b=0,eps=0,acc=0;bool same_ref=false,payload_equal=false;};
static void pack_mem(std::vector<uint8_t>& p,const Zfp& z,double a,double b) {
    p.resize(64+z.nbytes);const char magic[8]={'C','Z','F','P','0','0','0','1'};
    std::memcpy(p.data(),magic,8);
    uint64_t fields[4]={z.nx,z.ny,z.nz,z.nbytes};
    double vals[3]={z.acc,a,b};
    std::memcpy(p.data()+8,fields,32); std::memcpy(p.data()+40,vals,24);
    std::memcpy(p.data()+64,z.bytes.data(),z.nbytes);
}
int main(int argc,char**argv)try{
    if(argc!=9){std::cerr<<"encode_bench RAW_OR_synthetic NX NY NZ REL_EB REPS LABEL OUTDIR\n";return 1;}
    std::string raw=argv[1],label=argv[7],dir=argv[8];
    size_t nx=std::stoull(argv[2]),ny=std::stoull(argv[3]),nz=std::stoull(argv[4]);
    if(!nx||!ny||!nz||nx>SIZE_MAX/ny||nx*ny>SIZE_MAX/nz||nx*ny*nz>SIZE_MAX/4)throw std::runtime_error("bad shape");
    size_t n=nx*ny*nz;double rel=std::stod(argv[5]);int reps=std::stoi(argv[6]);
    if(!(rel>0)||reps<3)throw std::runtime_error("bad EB/reps");
    Vec x(n),y(n),ref(n),dec(n),canonical(n);
    if(raw=="synthetic"||raw=="stress"){
        for(size_t k=0;k<nz;k++)for(size_t j=0;j<ny;j++)for(size_t i=0;i<nx;i++)
          x[(k*ny+j)*nx+i]=(float)(10+std::sin(i*.17)+.4*std::cos(j*.12)+.6*std::sin(k*.08+i*.05));
        if(raw=="stress"){
            for(size_t i=0;i<n;i++){
                size_t xx=i%nx, yy=(i/nx)%ny, zz=i/(nx*ny);
                if((xx/4+yy/4+zz/4)%5==0)x[i]=0;
                else x[i]=(float)(-1000+400*(std::sin(xx*.9)+std::cos(yy*.6)) + (zz%8)*15);
            }
        }
    }else{
        std::ifstream f(raw,std::ios::binary|std::ios::ate);
        if(!f||f.tellg()!=std::streamoff(n*4))throw std::runtime_error("wrong raw size");
        f.seekg(0);f.read((char*)x.data(),n*4);if(!f)throw std::runtime_error("read failed");
    }
    Zfp z(x,y,nx,ny,nz); std::vector<uint8_t> packet,canonical_packet;
    auto run=[&](int mode)->Result {
        Result r; auto total=Clock::now();auto t=Clock::now();
        // Baseline raw codec uses range only; all conservation modes use same original reference statistics.
        Stats sx=mode==0?range_only(x):mode==6?fast_original(x):stats(x);
        r.eps=rel*(sx.hi-sx.lo); r.t.stats=elapsed(t);
        if(!(r.eps>0))throw std::runtime_error("constant-range input not supported");
        double tol=mode==0?r.eps:.9*r.eps;
        bool passed=false;
        for(size_t tries=1;tries<=12;tries++,tol*=.5){
            r.tries=tries;t=Clock::now();Stats sy;
            if(mode>=4)sy=encode_reconstruct(z,x,y,tol,(double)sx.mean,mode>=5);
            else z.encode(tol);
            r.t.compress+=elapsed(t);
            if(mode==0){passed=true;break;}
            if(mode<4){t=Clock::now();z.decode(y,0,1,0);r.t.decode_fit+=elapsed(t);}
            t=Clock::now();
            if(mode<5)sy=mode>=3?fast_fit_stats(y):stats(y);
            if(mode>=5&&(!(sy.var>0)||!std::isfinite(sy.var)))sy=stats(y);
            if(!(sy.var>0)||!std::isfinite(sy.var)){r.t.fit+=elapsed(t);continue;}
            r.a=(double)std::sqrt(sx.var/sy.var);r.b=(double)(sx.mean-(long double)r.a*sy.mean);
            r.t.fit+=elapsed(t);
            t=Clock::now();
            if(mode==1){ref=y;affine(ref,r.a,r.b);r.err=check(x,ref,sx,r.eps);}
            else r.err=check_fused(x,y,sx,r.eps,r.a,r.b);
            r.t.verify+=elapsed(t);
            if(r.err.violations==0&&r.err.mass<=1e-7&&r.err.energy<=1e-7){passed=true;break;}
        }
        if(!passed)throw std::runtime_error("encoder gate rejected all retries");
        t=Clock::now();pack_mem(packet,z,r.a,r.b);r.t.pack=elapsed(t);
        r.t.encode=elapsed(total);r.bytes=packet.size();r.acc=z.acc;
        t=Clock::now();z.decode(dec,mode==0?0:mode==1?1:3,r.a,r.b);r.t.decode=elapsed(t);
        return r;
    };
    // Outside all timing: independent reference validates actual decoder output.
    Stats truth=stats(x);
    auto validate=[&](int mode,Result& r){
        r.err=check(x,dec,truth,r.eps);
        if(r.err.violations || (mode!=0&&(r.err.mass>1e-7||r.err.energy>1e-7)))throw std::runtime_error("independent gate failed");
        if(mode==1){canonical=dec;canonical_packet=packet;r.same_ref=true;}
        if(mode>=4){
            // Outside timing: byte-level parity with upstream encode at the effective tolerance.
            // Compare directly reconstructed y to stock decoder before touching y.
            Vec stock_payload_output(n);
            z.decode(stock_payload_output,0,1,0);
            if(std::memcmp(y.data(),stock_payload_output.data(),n*4))throw std::runtime_error("direct reconstruction mismatch");
            z.encode(r.acc);
            std::vector<uint8_t> stock_packet;pack_mem(stock_packet,z,r.a,r.b);
            if(stock_packet!=packet)throw std::runtime_error("direct codec payload mismatch");
            r.payload_equal=true;
        }
        if(mode>=2){
            r.same_ref=dec.size()==canonical.size()&&!std::memcmp(dec.data(),canonical.data(),n*4);
            if(mode==2 && (!r.same_ref || packet!=canonical_packet))throw std::runtime_error("fused_verify changed packet or output");
            // Every candidate's fused decoder output must equal its own standalone affine result.
            z.decode(ref,1,r.a,r.b);
            if(std::memcmp(dec.data(),ref.data(),n*4))throw std::runtime_error("decoder mismatch");
        }
    };
    for(int m:{0,1,2,3,4,5,6}){auto r=run(m);validate(m,r);}
    std::filesystem::create_directories(dir);
    std::array<const char*,7> names={"raw_zfp","separate","fused_verify","fast_fit","direct_recon","direct_stats","direct_fast_orig"};
    std::ofstream o(dir+"/"+label+"_encode_timings.csv");
    o<<"label,round,order,mode,n,rel_eb,abs_eb,inner_effective,packet_bytes,tries,stats_s,compress_s,decode_fit_s,fit_s,verify_s,pack_s,encode_s,decode_s,total_s,cr,max_abs_error,violations,sum_drift,squares_drift,same_reference,payload_equal\n"<<std::setprecision(12);
    std::mt19937 rng(20261208);
    for(int round=0;round<reps;round++){
        std::array<int,7> order{0,1,2,3,4,5,6};std::shuffle(order.begin(),order.end(),rng);
        for(int j=0;j<7;j++){
            int m=order[j];auto r=run(m);validate(m,r);const auto& t=r.t;
            o<<label<<","<<round<<","<<j<<","<<names[m]<<","<<n<<","<<rel<<","<<r.eps<<","<<r.acc<<","<<r.bytes<<","<<r.tries<<","<<t.stats<<","<<t.compress<<","<<t.decode_fit<<","<<t.fit<<","<<t.verify<<","<<t.pack<<","<<t.encode<<","<<t.decode<<","<<(t.encode+t.decode)<<","<<(double)(4*n)/r.bytes<<","<<r.err.maxabs<<","<<r.err.violations<<","<<r.err.mass<<","<<r.err.energy<<","<<r.same_ref<<","<<r.payload_equal<<"\n";o.flush();
        }
        std::cerr<<label<<" round "<<round+1<<"/"<<reps<<" passed\n";
    }
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}
