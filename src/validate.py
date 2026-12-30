"""Independent exact-arithmetic replay for selected inputs. Run from any path."""
from pathlib import Path
from fractions import Fraction as Q
from functools import lru_cache
from math import lcm, ceil
from collections import Counter
import csv
root=Path(__file__).resolve().parents[1]
policies="lts cap lag weighted offset gedf edzl pd2".split()
fields='fail stop idle zmax changed pre mig'.split()

@lru_cache(None)
def scores(c,p,s,k):
    u=Q(c,p)
    lag=u*s-k
    # Return exactly comparable rational scores
    return (u+(1-u)*lag,lag,(1-u)*lag,u+lag)

@lru_cache(None)
def pd(c,p,k):
    d=ceil(Q((k+1)*p,c))
    bit=d-((k+1)*p//c)
    # Complementary stream: the next deadline of share (p-c)/p.
    gd=0
    if bit and 2*c>=p:
        holes=(d-1)*(p-c)//p
        gd=ceil(Q((holes+1)*p,p-c))
    return k*p//c,d,bit,gd

def replay(m,tasks,pol):
    H=lcm(*(p for c,p in tasks))
    previous={}
    last={}
    left={}
    pre=mig=zmax=changed=idle=0
    for t in range(H):
        key={}
        saved={}
        z=0
        for i,(c,p) in enumerate(tasks):
            s=t%p
            if s==0:left[i]=c
            a=left[i]
            if not a:continue
            k=c-a
            zero=a==p-s
            z+=zero
            if pol in ("gedf","edzl"):
                key[i]=(0 if zero and pol=="edzl" else 1,t-s+p,i)
            elif pol=="pd2":
                r,d,bit,g=pd(c,p,k)
                if s>=r:
                    key[i]=(t-s+d,-bit,-(t-s+g) if g else 0,i)
            else:
                q,l,w,o=scores(c,p,s,k)
                value=dict(lts=q,cap=q,lag=l,weighted=w,offset=o)[pol]
                tier=0 if zero else (2 if pol=="cap" and l<=-1 else 1)
                key[i]=(tier,0 if not tier else -value,i)
                if pol=="cap":saved[i]=(0 if zero else 1,0 if zero else -q,i)
        zmax=max(zmax,z)
        active=set(sorted(key,key=key.get)[:m])
        if saved and active!=set(sorted(saved,key=saved.get)[:m]):changed+=1
        idle+=m-len(active)
        for i in previous.keys()-active:
            pre+=bool(t%tasks[i][1] and left[i]>0)
        mapping={i:previous[i] for i in active & previous.keys()}
        free=set(range(m))-set(mapping.values())
        for i in sorted(active-mapping.keys()):
            if last.get(i) in free:
                mapping[i]=last[i]
                free.remove(last[i])
        mapping.update(zip(sorted(active-mapping.keys()),sorted(free)))
        for i,pid in mapping.items():
            mig+=int(left[i]<tasks[i][0] and last.get(i)!=pid)
            left[i]-=1
        last.update(mapping);previous=mapping
        code=max((2 if (t+1)%p==0 else 1 for i,(c,p) in enumerate(tasks)
                  if left[i]>p-1-t%p),default=0)
        if code:break
    return (code,t+1,idle,zmax,changed,pre,mig)

def check(inp,res):
    cases=Counter()
    n_audit=0
    n=0
    with open(root/'data'/inp) as a, open(root/'results'/res) as b:
        tab=csv.DictReader(b)
        for string in a:
            n+=1
            r={k:int(v) for k,v in next(tab).items()}
            i,m,g,num,*raw=map(int,string.split())
            tasks=list(zip(raw[::2],raw[1::2]))
            if (i,m,g,num)!=(r['id'],r['m'],r['bin'],len(tasks)):raise ValueError((inp,i))
            cases[g]+=1
            if g>=0 and cases[g]>10 and not (r['lts_fail'] or r['cap_fail']):continue
            n_audit+=1
            for name in policies:
                observed=tuple(r[name+'_'+f] for f in fields)
                expected=replay(m,tasks,name)
                if observed!=expected:raise AssertionError((inp,i,m,g,name,observed,expected))
        if next(tab,None) is not None:raise ValueError("unmatched output")
    print(inp,n_audit,"of",n,"checked, all seven fields match for all eight rules.",flush=True)
    return n_audit
if __name__=="__main__":
    total=check("examples.txt","example_replay.csv")
    for m in (2,4,8):total+=check(f"inputs{m}.txt",f"runs{m}.csv")
    print("Total",total,"inputs,",8*total,"schedules.")

