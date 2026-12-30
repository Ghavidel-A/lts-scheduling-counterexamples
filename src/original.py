"""Recalculate the printed counts. This check needs no task-level data."""
from csv import DictWriter
from math import sqrt
from pathlib import Path
from statistics import NormalDist

# Rows within each m are in the same order as in the original experiment. PD2 counts are zero.
# Each tuple gives m, total tasksets, GEDF misses, EDZL misses, LTS misses, cap misses.
rows = [(2,60000,8875,51,0,0), (2,60000,24115,2826,0,0),
        (2,60000,47381,23915,16,11), (2,60000,55053,40949,117,74),
        (2,60000,52849,36293,181,91), (4,15087,7201,5,0,0),
        (4,37012,28502,1435,0,0), (4,41150,40166,21050,4,0),
        (4,60000,59917,54664,173,11), (4,28337,28186,25778,391,45),
        (8,5575,4080,0,0,0), (8,17443,16100,146,0,0),
        (8,15966,15941,7278,0,0), (8,30000,30000,29716,58,0),
        (8,10105,10105,10098,232,7)]
strata=['[0,0.90)','[0.90,0.97)','[0.97,0.995)','[0.995,1)','full']
z=NormalDist().inv_cdf(.975)

def wilson(x,n):
    center=x+z*z/2
    radius=z*sqrt(x*(1-x/n)+z*z/4)
    return (max(0,(center-radius)/(n+z*z)),min(1,(center+radius)/(n+z*z)))

def main():
    out=[]
    for i,(m,n,g,e,l,c) in enumerate(rows):
        item=dict(m=m,stratum=strata[i%5],n=n)
        for pol,x in zip(['GEDF','EDZL','LTS','LTS_cap','PD2'],[g,e,l,c,0]):
            lo,hi=wilson(x,n)
            item[pol+'_count']=x
            item[pol+'_percent']=round(100*x/n,7)
            item[pol+'_low95_percent']=round(100*lo,7)
            item[pol+'_high95_percent']=round(100*hi,7)
        item['EDZL_passes_upper_bound_for_common_set']=n-e
        item['net_difference_LTS_minus_cap']=l-c
        out.append(item)
    counts=[sum(row[j] for row in rows) for j in range(1,6)]
    below=sum(row[1] for i,row in enumerate(rows) if i%5<2)
    if counts!=[560675,428471,254204,1172,239] or below!=195117:
        raise ValueError((counts,below))
    print("Sample, GEDF, EDZL, LTS and cap:", counts, "Below 97%:",below)
    with Path(__file__).resolve().parent.parent.joinpath('results','original_wilson.csv').open('w',newline='',encoding='utf-8-sig') as file:
        w=DictWriter(file,fieldnames=out[0].keys())
        w.writeheader()
        w.writerows(out)
if __name__=="__main__":
    main()
