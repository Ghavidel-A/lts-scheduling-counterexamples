"""Paired and marginal summaries. Use --survey for the seed replay."""
import sys
survey="--survey" in sys.argv
branch="survey" if survey else ""
from pathlib import Path
from math import lcm
import numpy as np
import pandas as pd
from original import wilson
root=Path(__file__).resolve().parents[1]
res=root/'results'/branch
rng=np.random.default_rng(20261227)
pols="lts cap lag weighted offset gedf edzl pd2".split()
def paired(a,b):
    # Positive difference means that the second policy failed less often.
    n=len(a)
    A=int((a&~b).sum()); B=int((b&~a).sum())
    val=[A,B,int((a&b).sum()),int((~a&~b).sum()),100*(A-B)/n]
    if not A+B:return val+[np.nan,np.nan]
    # The counts of the discordant and concordant outcomes are multinomial
    # under resampling tasksets with replacement.
    d=rng.multinomial(n,[A/n,B/n,1-(A+B)/n],size=20000)
    return val+list(np.quantile(100*(d[:,0]-d[:,1])/n,[.025,.975]))
def get_runs(m):
    tab=pd.read_csv(res/f'runs{m}.csv')
    assert len(tab)==({2:300000,4:181586,8:79089}[m] if survey else 25000)
    seen=set()
    meta=[]
    for row,line in zip(tab.itertuples(),(root/'data'/branch/f'inputs{m}.txt').read_text().splitlines(),strict=True):
        idx,cores,bin_id,n,*params=map(int,line.split())
        pairs=list(zip(params[::2],params[1::2]))
        assert (idx,cores,bin_id,n)==(row.id,m,row.bin,row.n)
        key=tuple(sorted(pairs))
        first=key not in seen
        if not survey: assert first
        seen.add(key)
        ps=params[1::2]
        assert len(pairs)==n and row.H==lcm(*ps) and row.work==sum(c*(row.H//p) for c,p in pairs)
        assert row.jobs==sum(row.H//p for p in ps)
        den=row.H*m
        assert [x for x in range(5) if [0 if survey else 85,90,97,99.5,100][x]*den<=100*row.work<[90,97,99.5,100,101][x]*den]==[bin_id]
        assert row.work<=den
        meta.append([max(c/p for c,p in pairs),int(any(c==p for c,p in pairs)),len(set(ps)),int(first)])
    tab[['umax','unit','periods','first_multiset']]=np.array(meta)
    return tab
def write(rows,f):
    pd.DataFrame(rows).to_csv(res/f,index=False,float_format='%.9g')
def main():
    data=pd.concat([get_runs(m) for m in (2,4,8)],ignore_index=True)
    stats=[]; overhead=[]; deltas=[]; diagnostic=[];composition=[]
    for (m,g),t in data.groupby(['m','bin']):
        n=len(t)
        if not survey: assert n==5000
        base=dict(m=m,bin=g)
        f={p:t[p+'_fail']>0 for p in pols}
        for p,a in f.items():
            k=int(a.sum());lo,hi=wilson(k,n)
            stats.append(dict(**base,policy=p,n=n,fail=k,rate_pct=100*k/n,lo_pct=100*lo,hi_pct=100*hi))
        for p,q in [('lts','cap'),('weighted','lts'),('lag','offset'),('lts','offset'),('weighted','lag')]:
            A,B,both,neither,d,lo,hi=paired(f[p],f[q])
            deltas.append(dict(**base,first=p,second=q,n=n,first_only=A,second_only=B,both=both,neither=neither,diff_pp=d,lo_pp=lo,hi_pp=hi))
        for p in ['lts','cap']:
            j=t.loc[f[p]]
            assert (j[p+'_zmax']>m).all()
            diagnostic.append(dict(**base,policy=p,n=n,fail=len(j),
             direct=int((j[p+'_fail']==2).sum()),zero_idle=int((j[p+'_idle']==0).sum()),
             idle_beyond_S=int((j[p+'_idle']>m*j.H-j.work).sum()),
             demotion_changes_input=int((t[p+'_changed']>0).sum()),
             changed_slots=int(t[p+'_changed'].sum()),observed_slots=int(t[p+'_stop'].sum())))
        assert not f['pd2'].any()
        assert (t.loc[f['lts']^f['cap'],'cap_changed']>0).all()
        composition.append(dict(**base,mean_n=t.n.mean(),mean_n_per_cpu=(t.n/m).mean(),
            mean_max_share=t.umax.mean(),pct_with_unit=100*t.unit.mean(),
            mean_distinct_periods=t.periods.mean(),mean_H=t.H.mean(),unique_multisets=t.first_multiset.sum()))
        for v in [('lts','cap','pd2'),('lts','cap','pd2','edzl')]:
            keep=~np.logical_or.reduce([f[p] for p in v])
            sub=t.loc[keep]
            for metric in ('pre','mig'):
                for p in v:
                    a=sub[p+'_'+metric]/sub.jobs
                    overhead.append(dict(**base,cohort=len(v),metric=metric,policy=p,n=len(a),mean=a.mean(),sd=a.std(ddof=1),median=a.median()))
    write(stats,'rates.csv');write(deltas,'paired.csv');write(overhead,'overhead.csv')
    write(diagnostic,'diagnostics.csv');write(composition,'composition.csv')
    data.loc[(data.lts_fail>0)|(data.cap_fail>0)].to_csv(res/'either_failed.csv',index=False)
    if survey:
        sub=data[data.first_multiset==1]
        sub.groupby(['m','bin']).agg(n=('id','size'),lts=('lts_fail',lambda x:(x>0).sum()),cap=('cap_fail',lambda x:(x>0).sum())).to_csv(res/'deduplicated.csv')
    print(len(data),"inputs, eight policies. Checks complete.")
if __name__=="__main__":main()

