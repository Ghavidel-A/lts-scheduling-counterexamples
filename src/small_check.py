"""Replay all six original rules with the coauthor's Fraction simulator."""
import sys,csv
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'source_records'))
from lts_variants import sim,VARS
def main(m):
    count=Counter()
    expect={2:[2,12,1,12,201,556],3:[2,12,0,12,102,503],4:[0,9,0,9,60,331]}[m]
    with (root/'data'/'survey'/f'small{m}.txt').open() as f, (root/'results'/'survey'/f'check_small{m}.csv').open('w',newline='') as h:
        w=csv.writer(h);w.writerow(['id','m']+VARS)
        for line in f:
            i,ncore,b,n,*v=map(int,line.split())
            tasks=list(zip(v[::2],v[1::2]))
            assert m==ncore and n==len(tasks)
            outcome=[int(sim(tasks,m,p) is not None) for p in VARS]
            w.writerow([i,m]+outcome)
            count.update(dict(zip(VARS,outcome)))
    print(m,count)
    assert [count[p] for p in VARS]==expect
if __name__=='__main__':
    for m in ([int(sys.argv[1])] if len(sys.argv)>1 else [2,3,4]):main(m)
