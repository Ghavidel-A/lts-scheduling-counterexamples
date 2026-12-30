"""Audit the main survey and the smaller study, using the Fraction simulator."""
from validate import check
import sys
def verify(name,m):
    src=f'{name}{m}.txt'
    f=f'runs{m}.csv' if name=='inputs' else f'small{m}.csv'
    return check('survey/'+src,'survey/'+f)
if __name__=='__main__':
    jobs=[(name,m) for name,ms in [('inputs',[2,4,8]),('small',[2,3,4])] for m in ms]
    if len(sys.argv)>1:jobs=[(sys.argv[1],int(sys.argv[2]))]
    for name,m in jobs:verify(name,m)
