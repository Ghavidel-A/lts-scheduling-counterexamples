"""Regenerate the small study from its original Python generator."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'source_records'))
from lts_variants import uunifast_discard, util, random, reduce, lcm
def draw(m):
    target={2:1954,3:1147,4:746}[m]
    rng=random.Random(m+100)
    tested=attempts=0
    with (root/'data'/'survey'/f'small{m}.txt').open('w') as f:
        while tested<target:
            attempts+=1
            n=rng.randint(m+1,3*m+2)
            v=uunifast_discard(n,m*rng.choice([0.97,0.99,1.0]),60,rng)
            if not v or reduce(lcm,(T for _,T in v))>720:continue
            u=util(v)
            if u>m or float(u)/m<.97:continue
            g=2 if u/m<.995 else 3 if u<m else 4
            tested+=1
            print(tested,m,g,n,*(k for pair in v for k in pair),file=f)
    print(m,attempts,tested)
if __name__=='__main__':
    for m in [2,3,4]:draw(m)
