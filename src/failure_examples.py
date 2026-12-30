"""Audit the one demotion-only failure in the fixed-quota sample, plus paired counts."""
from examples import *
import pandas as pd
root=Path(__file__).resolve().parents[1]
dst=root/'results'
d=pd.read_csv(dst/'either_failed.csv')
[z]=d[(d.cap_fail>0)&(d.lts_fail==0)].itertuples()
assert (z.m,z.id)==(4,22740)
i,m,b,n,*v=map(int,(root/'data'/'inputs4.txt').read_text().splitlines()[z.id-1].split())
jobs=list(zip(v[::2],v[1::2]))
rows=[];tr=[]
for tie in TIES:
    for pol in ['LTS','LTS+cap']:
        out,his=simulate('m4_id22740',m,jobs,pol,tie,tr if tie=='index' else None)
        assert out['outcome']==('pass' if pol=='LTS' else 'miss')
        rows.append(out)
dump(dst/'sampled_case.csv',rows)
dump(dst/'sampled_trace.csv',tr)
for folder in [dst,dst/'survey']:
    d=pd.read_csv(folder/'either_failed.csv')
    d['changed']=d.cap_changed>0
    d['zero_idle_lts']=d.lts_idle==0
    d['zero_idle_cap']=d.cap_idle==0
    d['different_stop']=d.lts_stop!=d.cap_stop
    d['LTS']=d.lts_fail>0;d['cap']=d.cap_fail>0
    d.groupby(['LTS','cap']).agg(n=('id','size'),changed=('changed','sum'),zero_idle_lts=('zero_idle_lts','sum'),zero_idle_cap=('zero_idle_cap','sum'),different_stop=('different_stop','sum')).to_csv(folder/'failure_breakdown.csv')
