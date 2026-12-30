// C++17. Fixed accepted counts, integer total utilization on a 720-unit grid.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
constexpr int periods[]={2,3,4,5,6,8,9,10,12,15,16,18,20,24,30,36,40,48,60};
constexpr int goal=5000;
int main(int argc,char** argv){
 if(argc!=3)throw runtime_error("Usage: generate M out_dir");
 int m=stoi(argv[1]); string dir=argv[2];
 if(m!=2&&m!=4&&m!=8)throw runtime_error("M must be 2, 4, or 8");
 const uint64_t seed=2026122600ULL+m;
 mt19937_64 rng(seed);
 auto pick=[&](uint64_t n){uint64_t v; do{ v=rng(); }while(v<(-n)%n); return int(v%n);};
 auto uniform=[&](){return double(rng()>>11)*0x1.0p-53;};
 array<int,5> filled{};
 set<vector<int>> seen;
 ofstream out(dir+"/inputs"+to_string(m)+".txt");
 ofstream report(dir+"/sampling"+to_string(m)+".csv");
 if(!out||!report)throw runtime_error("Output directory is missing");
 long long attempts=0,invalid=0,low=0,high=0,full=0,duplicates=0;
 int accepted=0;
 while(accepted<5*goal){
  ++attempts;
  int n=m+1+pick(2*m+2);
  double target=m*(.85+.15*uniform());
  double cuts[28]; cuts[0]=0;cuts[n]=target;
  for(int j=1;j<n;++j) cuts[j]=target*uniform();
  sort(cuts+1,cuts+n);
  bool ok=true;
  for(int j=0;j<n;++j) if(cuts[j+1]-cuts[j]>1){ok=false;break;}
  if(!ok){++invalid;continue;}
  int c[26],p[26],W=0;
  for(int j=0;j<n;++j){
   p[j]=periods[pick(19)]; c[j]=max(1,int((cuts[j+1]-cuts[j])*p[j]+.5));
   W+=c[j]*(720/p[j]);
  }
  int den=720*m;
  if(W*100<85*den){++low;continue;}
  if(W>den){++high;continue;}
  int bin=W*10<9*den?0:W*100<97*den?1:W*200<199*den?2:W<den?3:4;
  if(filled[bin]==goal){++full;continue;}
  vector<int> key(n);
  for(int j=0;j<n;++j)key[j]=c[j]*100+p[j];
  sort(key.begin(),key.end());
  if(!seen.insert(key).second){++duplicates;continue;}
  ++filled[bin];++accepted;
  out<<accepted<<" "<<m<<" "<<bin<<" "<<n;
  for(int j=0;j<n;++j)out<<" "<<c[j]<<" "<<p[j];
  out<<"\n";
 }
 report<<"m,seed,attempts,oversize_share,rounded_below,rounded_above,filled_cell,duplicate_open_cell,accepted\n"
       <<m<<","<<seed<<","<<attempts<<","<<invalid<<","<<low<<","<<high<<","<<full<<","<<duplicates<<","<<accepted<<"\n";
 cout<<"m="<<m<<" accepted "<<accepted<<" of "<<attempts<<endl;
}
