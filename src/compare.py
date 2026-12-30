"""Cross-check marginal outcomes and quantify the effect of counting job boundaries."""
import csv
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parents[1]
src=root/'source_records';d=root/'results'/'survey'
reference=pd.read_csv(root/'results'/'original_wilson.csv')
over=pd.read_csv(d/'overhead.csv'); rates=pd.read_csv(d/'rates.csv')
records=[]
for m in (2,4,8):
    lines=list(csv.reader((src/f'r_m{m}.csv').open()))
    for b,a in enumerate(lines):
        orig=reference[reference.m==m].iloc[b]
        assert int(a[3])==orig.n
        for j,(p,old) in enumerate(zip(['gedf','edzl','lts','cap','pd2'],['GEDF','EDZL','LTS','LTS_cap','PD2'])):
            expected=int(a[4+j]);r=rates[(rates.m==m)&(rates.bin==b)&(rates.policy==p)].iloc[0]
            assert expected==int(orig[old+'_count'])==r.fail and r.n==int(a[3])
            if not j:continue
            n=int(a[9]);idx=10+3*j
            assert int(a[idx])==n
            for k,metric in enumerate(['pre','mig']):
                first=float(a[idx+1+k])/n
                row=over[(over.m==m)&(over.bin==b)&(over.metric==metric)&(over.cohort==4)&(over.policy==p)].iloc[0]
                assert row.n==n
                if metric=='pre' and p!='pd2':assert first+1e-6>=row['mean']
                records.append([m,b,n,p,metric,first,row['mean'],first-row['mean']])
pd.DataFrame(records,columns=['m','bin','n','policy','metric','archived','revised','archive_minus_revised']).to_csv(d/'bridge.csv',index=False)
out=[]
for m in (2,3,4):
    a=pd.read_csv(d/f'check_small{m}.csv');r=pd.read_csv(d/f'small{m}.csv')
    for col in ['m','id']:assert (a[col]==r[col]).all()
    for col,col2 in [('orig','lts'),('orig+cap','cap'),('lag','lag')]:
        assert (a[col]==(r[col2+'_fail']>0)).all()
    assert (a.lag==a['lag+cap']).all()
    s=dict(m=m,n=len(r))
    for col in ['lag','weighted','offset','lts','cap']:s[col]=int((r[col+'_fail']>0).sum())
    for col in ['dens','llf']:s[col]=int(a[col].sum())
    out.append(s)
pd.DataFrame(out).to_csv(d/'small_counts.csv',index=False)
print('All 75 failure counts and 15 common-success counts agree. Original variants verified.')
