#define main stage1_benchmark_main
#include "../src/benchmark.cpp"
#undef main
struct Variant{const char*name;size_t(*run)(zfp_stream*,float*,size_t,size_t,size_t,double,double);};
#include "registry.h"
int main(int argc,char**argv)try{
 if(argc!=9)throw std::runtime_error("search_bench raw/synthetic nx ny nz rel reps label output.csv");
 std::string raw=argv[1],label=argv[7];size_t nx=std::stoull(argv[2]),ny=std::stoull(argv[3]),nz=std::stoull(argv[4]);
 size_t n=nx*ny*nz;double rel=std::stod(argv[5]);int reps=std::stoi(argv[6]);
 Vec x(n),out(n),ref(n);
 if(raw=="synthetic"){for(size_t k=0;k<nz;k++)for(size_t j=0;j<ny;j++)for(size_t i=0;i<nx;i++)x[(k*ny+j)*nx+i]=(float)(10+std::sin(i*.17)+.4*std::cos(j*.12)+.6*std::sin(k*.08+i*.05));}
 else{std::ifstream f(raw,std::ios::binary|std::ios::ate);if(!f||f.tellg()!=std::streamoff(n*4))throw std::runtime_error("wrong size");f.seekg(0);f.read((char*)x.data(),n*4);if(!f)throw std::runtime_error("read failed");}
 Stats sx=stats(x);double eps=rel*(sx.hi-sx.lo);Zfp z(x,out,nx,ny,nz);
 double a=0,b=0;bool ok=false;
 for(int trial=0;trial<12;trial++){
  z.encode(.9*eps*std::pow(.5,trial));z.decode(out,0,1,0);Stats sy=stats(out);if(sy.var<=0)continue;
  a=(double)std::sqrt(sx.var/sy.var);b=(double)(sx.mean-(long double)a*sy.mean);
  ref=out;affine(ref,a,b);auto e=check(x,ref,sx,eps);
  if(!e.violations&&e.mass<=1e-7&&e.energy<=1e-7){ok=true;break;}
 }
 if(!ok)throw std::runtime_error("reference invalid");
 constexpr size_t nv=sizeof(variants)/sizeof(variants[0]);
 std::vector<std::string> names={"separate","phase1_rows"};
 for(auto&v:variants)names.push_back(v.name);
 auto run=[&](size_t i){
  if(i==0)z.decode(out,1,a,b);
  else if(i==1)z.decode(out,3,a,b);
  else{zfp_stream_rewind(z.z);size_t got=variants[i-2].run(z.z,out.data(),nx,ny,nz,a,b);if(got!=z.nbytes)throw std::runtime_error("bytes mismatch");}
 };
 std::vector<size_t> good;std::ofstream f(argv[8]);f<<"label,round,order,variant,n,rel_eb,seconds,passed\n"<<std::setprecision(12);
 for(size_t i=0;i<names.size();i++){
  try{run(i);if(!std::memcmp(out.data(),ref.data(),n*4))good.push_back(i);
      else f<<label<<",-1,-1,"<<names[i]<<","<<n<<","<<rel<<",0,0\n";}
  catch(...){f<<label<<",-1,-1,"<<names[i]<<","<<n<<","<<rel<<",0,0\n";}
 }
 if(good.size()<2)throw std::runtime_error("reference failed");
 std::mt19937 rng(20261209);
 for(int r=0;r<reps;r++){
  auto order=good;std::shuffle(order.begin(),order.end(),rng);
  for(size_t j=0;j<order.size();j++){size_t i=order[j];auto t=Clock::now();run(i);double dt=std::chrono::duration<double>(Clock::now()-t).count();
   bool passed=!std::memcmp(out.data(),ref.data(),n*4);
   f<<label<<","<<r<<","<<j<<","<<names[i]<<","<<n<<","<<rel<<","<<dt<<","<<passed<<"\n";
   if(!passed)throw std::runtime_error("timed output mismatch");
  }f.flush();
 }
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 2;}
