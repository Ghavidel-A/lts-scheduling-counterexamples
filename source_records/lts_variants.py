#!/usr/bin/env python3
"""Priority variants for LTS-style global scheduling, tested on identical tasksets.
Common state per task: s = t mod T, k = units executed in current job, rem = C-k.
All variants: zero-laxity => top priority (as in LTS). Ties broken by task index.
  orig   : u + (1-u)*lag                 (paper's LTS)
  lag    : lag = u*s - k                 (drop intercept u)
  orig+cap, lag+cap : tasks ahead of fluid by >= 1 unit (k - u*s >= 1) go to a lower class
                      (still run if processors would otherwise idle: work-conserving)
  dens   : rem/(T-s)                     (dynamic remaining density, DARTS-like)
  llf    : -(laxity)                     (least laxity first)
usage: python3 lts_variants.py check | rand M SECONDS SEED
"""
import sys, time, random
from fractions import Fraction as F
from lts_sim import lcm, util, uunifast_discard, reduce

def prio(v, C, T, s, k):
    u = F(C, T); rem = C - k; lax = (T - s) - rem
    if lax == 0: return (0, F(-10**9))          # class 0 = zero laxity
    lag = u*s - k
    cap = (k - u*s) >= 1
    if v == "orig":     p = u + (1-u)*lag
    elif v == "lag":    p = lag
    elif v == "orig+cap": p = u + (1-u)*lag
    elif v == "lag+cap":  p = lag
    elif v == "dens":   p = F(rem, T - s)
    elif v == "llf":    p = F(-lax)
    cls = 2 if (v.endswith("+cap") and cap) else 1
    return (cls, -p)

def sim(tasks, m, v):
    n=len(tasks); H=reduce(lcm,(T for _,T in tasks)); rem=[0]*n; k=[0]*n
    for t in range(H+1):
        for i,(C,T) in enumerate(tasks):
            if t%T==0:
                if rem[i]>0: return (t,i)
                rem[i]=C; k[i]=0
        if t==H: break
        key=[]
        for i,(C,T) in enumerate(tasks):
            if rem[i]==0: continue
            s=t%T
            if (T-s)-rem[i]<0: return (t,i)
            key.append((prio(v,C,T,s,k[i]),i))
        key.sort()
        for _,i in key[:m]: rem[i]-=1; k[i]+=1
    return None

VARS=["orig","lag","orig+cap","lag+cap","dens","llf"]
KNOWN=[([(14,20),(22,48),(11,12),(11,12)],3),
       ([(10,15),(3,5),(33,36),(2,12),(22,40),(3,30)],3),
       ([(3,12),(54,60),(1,8),(13,48),(2,40),(3,9),(1,15)],2),
       ([(43,48),(19,40),(8,20),(3,16),(17,40),(1,6),(3,12),(1,5),(3,3)],4)]

if __name__=="__main__":
    if sys.argv[1]=="check":
        print(f"{'variant':<10}"+"".join(f"cex{i+1:<4}" for i in range(len(KNOWN))))
        for v in VARS:
            print(f"{v:<10}"+"".join(f"{'MISS' if sim(ts,m,v) else 'ok':<7}" for ts,m in KNOWN))
    else:
        m=int(sys.argv[2]); budget=float(sys.argv[3]); rng=random.Random(int(sys.argv[4]))
        tested=0; miss={v:0 for v in VARS}; t0=time.time()
        while time.time()-t0<budget:
            n=rng.randint(m+1,3*m+2)
            ts=uunifast_discard(n,m*rng.choice([0.97,0.99,1.0]),60,rng)
            if not ts or reduce(lcm,(T for _,T in ts))>720: continue
            U=util(ts)
            if U>m or float(U)/m<0.97: continue
            tested+=1
            for v in VARS:
                if sim(ts,m,v): miss[v]+=1
        print(f"m={m} band U/m in [0.97,1.0]: tested={tested}")
        print("  "+"  ".join(f"{v}:{miss[v]}" for v in VARS))
