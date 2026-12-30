// C++17. Replay an ordered stream of synchronous periodic tasksets.
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
using namespace std;
constexpr int MAXN=64;
enum Rule {LTS, CAP, LAG, WEIGHTED, OFFSET, GEDF, EDZL, PD2};
const string names[]={"lts","cap","lag","weighted","offset","gedf","edzl","pd2"};
struct Window{int r,d,bit,group;};
struct Task{
 int c,p;
 Window sub[61];
 void init(){
  if(c<1||c>p||p>60)throw runtime_error("invalid task");
  bool occupied[60]={};
  for(int j=0;j<c;j++)occupied[j*p/c]=true;
  for(int j=0;j<c;j++){
   int r=j*p/c, d=((j+1)*p+c-1)/c, bit=d-(j+1)*p/c;
   int gd=0;
   if(2*c>=p&&bit){
    gd=d;
    while(gd<=p&&occupied[gd-1])++gd;
    if(gd>p)throw runtime_error("invalid group");
   }
   sub[j]={r,d,bit,gd};
  }
 }
};
struct Key{
 int tier; long long a,b; int bit,group,id;
 // Higher a/b first within tier. PD2 uses bit and then group.
 bool operator<(const Key& q)const{
  if(tier!=q.tier)return tier<q.tier;
  if(a*q.b!=q.a*b)return a*q.b>q.a*b;
  if(bit!=q.bit)return bit>q.bit;
  if(group!=q.group)return group>q.group;
  return id<q.id;
 }
};
struct Counter{
 int fail=0,stop=0,idle=0,zmax=0,changed=0,pre=0,mig=0;
};
Counter simulate(const vector<Task>& v,int m,int H,Rule rule){
 int n=int(v.size());
 int s[MAXN]={},k[MAXN]={},last[MAXN],prev[MAXN];
 fill_n(last,n,-1);fill_n(prev,n,-1);
 Counter out;
 for(int t=0;t<H;t++){
  Key key[MAXN]; int rank[MAXN],r=0,z=0;
  bool demoted=false;
  for(int i=0;i<n;++i){
   const auto& item=v[i];int c=item.c,p=item.p;
   if(k[i]==c)continue;
   int remain=c-k[i],time=p-s[i],L=c*s[i]-p*k[i];
   bool urgent=(remain==time); z+=urgent;
   Key x={1,0,1,0,0,i};
   if(rule==PD2){
    auto w=item.sub[k[i]];
    if(s[i]<w.r)continue;
    if(s[i]>=w.d)throw runtime_error("PD2 window missed");
    x.a=-(t-s[i]+w.d);x.bit=w.bit;x.group=w.group? t-s[i]+w.group:0;
   }else if(rule==GEDF||rule==EDZL){
    x.a=-time;
    if(rule==EDZL&&urgent)x.tier=0;
   }else if(urgent)x.tier=0;
   else{
    if(rule==LTS||rule==CAP){
     x.a=c*p+(p-c)*L;x.b=p*p;
     if(rule==CAP&&L<=-p){x.tier=2;demoted=true;}
    }else if(rule==LAG){x.a=L;x.b=p;}
    else if(rule==WEIGHTED){x.a=(p-c)*L;x.b=p*p;}
    else if(rule==OFFSET){x.a=c+L;x.b=p;}
   }
   key[i]=x;
   int j=r++;
   while(j>0&&x<key[rank[j-1]]){rank[j]=rank[j-1];--j;}
   rank[j]=i;
  }
  out.zmax=max(z,out.zmax); out.idle+=max(0,m-r);
  int take=min(m,r);
  if(demoted&&r>m){
   // Compare the best excluded demoted job to the last selected
   // ordinary job under the base rule, even when some demoted jobs run.
   int j=m-1;
   while(j>=0&&key[rank[j]].tier==2)--j;
   if(j>=0&&key[rank[j]].tier==1){
    for(int h=m;h<r;++h)if(key[rank[h]].tier==2){
     auto x=key[rank[h]]; x.tier=1;
     if(x<key[rank[j]])++out.changed;
     break;
    }
   }
  }
  bool runs[MAXN]={},busy[MAXN]={};int cpu[MAXN];
  fill_n(cpu,n,-1);
  for(int j=0;j<take;++j){
   int i=rank[j]; runs[i]=true;
   if(prev[i]!=-1){cpu[i]=prev[i];busy[cpu[i]]=true;}
  }
  for(int i=0;i<n;i++)if(runs[i]&&cpu[i]==-1&&last[i]!=-1&&!busy[last[i]]){
   cpu[i]=last[i];busy[cpu[i]]=true;
  }
  int free=0;
  for(int i=0;i<n;i++)if(runs[i]&&cpu[i]==-1){
   while(free<m&&busy[free])free++;
   if(free==m)throw runtime_error("no cpu");
   cpu[i]=free;busy[free]=true;
  }
  for(int i=0;i<n;i++){
   const int c=v[i].c,p=v[i].p;
   if(!runs[i]&&prev[i]!=-1&&s[i]!=0&&k[i]<c)out.pre++;
   if(runs[i]){
    if(k[i]>0&&last[i]!=cpu[i])out.mig++;
    last[i]=cpu[i];++k[i];
   }
   prev[i]=cpu[i];++s[i];
   if(p-s[i]<c-k[i])out.fail=max(out.fail,(s[i]==p)?2:1);
   if(s[i]==p){s[i]=0;k[i]=0;}
  }
  out.stop=t+1;
  if(out.fail)break;
 }
 return out;
}
int main(int argc,char** argv){
 if(argc!=3)throw runtime_error("Usage: simulate input.txt output.csv");
 ifstream in(argv[1]);ofstream out(argv[2]);if(!in||!out)throw runtime_error("file error");
 out<<"id,m,bin,n,H,jobs,work";
 for(string name:names)for(string field:{"fail","stop","idle","zmax","changed","pre","mig"})out<<","<<name<<"_"<<field;
 out<<"\n";
 int id,m,bin,n;
 while(in>>id>>m>>bin>>n){
  if(n>MAXN||n<1||m<1||m>MAXN)throw runtime_error("invalid dimensions");
  vector<Task> v(n); int H=1;
  for(auto& task:v){
   if(!(in>>task.c>>task.p))throw runtime_error("truncated line");
   task.init();H=lcm(H,task.p); if(H>720)throw runtime_error("hyperperiod >720");
  }
  int work=0,jobs=0;
  for(auto &x:v){jobs+=H/x.p;work+=H/x.p*x.c;}
  if(work>m*H)throw runtime_error("input overload");
  out<<id<<","<<m<<","<<bin<<","<<n<<","<<H<<","<<jobs<<","<<work;
  for(int i=0;i<8;i++){
   auto o=simulate(v,m,H,Rule(i));
   if(!o.fail&&o.idle!=m*H-work)throw runtime_error("work imbalance");
   if(i==PD2&&o.fail)throw runtime_error("PD2 failed");
   out<<","<<o.fail<<","<<o.stop<<","<<o.idle<<","<<o.zmax<<","<<o.changed<<","<<o.pre<<","<<o.mig;
  }
  out<<"\n";
 }
 if(!in.eof())throw runtime_error("input format");
}
