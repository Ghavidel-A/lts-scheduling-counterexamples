// Use the original generator, seeds and quotas. Replay the recorded number
// of accepted inputs separately for each m, without a wall-clock limit.
#define main archived_bench_main
#include "../source_records/lts_bench.cpp"
#undef main
int main(int argc,char** argv){
 if(argc!=3)throw runtime_error("Usage: restore M out_dir");
 int m=stoi(argv[1]);string dir=argv[2];
 int count=m==2?300000:m==4?181586:m==8?79089:0;
 if(!count)throw runtime_error("M must be 2, 4 or 8");
 int quota=m==8?30000:60000;
 mt19937_64 g(m==2?101:m==4?102:103);
 ofstream out(dir+"/inputs"+to_string(m)+".txt");
 ofstream report(dir+"/sampling"+to_string(m)+".csv");
 if(!out||!report)throw runtime_error("missing output directory");
 int b[5]={},accepted=0,attempts=0,invalid=0,skipped=0;
 while(accepted<count){
  attempts++;
  vector<Task> ts;
  if(!gen(g,m,ts,720)){invalid++;continue;}
  int z=band(ts,m,hyper(ts));
  if(b[z]>=quota){skipped++;continue;}
  b[z]++;out<<++accepted<<" "<<m<<" "<<z<<" "<<ts.size();
  for(auto x:ts)out<<" "<<x.C<<" "<<x.T;
  out<<"\n";
 }
 report<<"m,draws,rejected,closed,accepted,A,B,C,D,E\n"<<m<<","<<attempts<<","<<invalid<<","<<skipped<<","<<accepted;
 for(auto k:b)report<<","<<k;
 report<<"\n";
}
