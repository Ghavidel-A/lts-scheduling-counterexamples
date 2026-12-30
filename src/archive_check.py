"""Reproduce the original CSVs by replacing only the time cutoff in main()."""
from pathlib import Path
import tempfile, subprocess, sys, os, csv
root=Path(__file__).resolve().parents[1]
orig=root/'source_records'
def check(m):
    n,quota,seed={2:(300000,60000,101),4:(181586,60000,102),8:(79089,30000,103)}[m]
    src=(orig/'lts_bench.cpp').read_text()
    old='if (chrono::duration<double>(chrono::steady_clock::now() - t0).count() > secs) break;'
    assert src.count(old)==1
    src=src.replace(old,'if (B[0].tested+B[1].tested+B[2].tested+B[3].tested+B[4].tested >= '+str(n)+') break;')
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/'recheck.cpp';p.write_text(src)
        exe=Path(temp)/('check.exe' if os.name=='nt' else 'check')
        subprocess.run(['g++','-O3','-std=c++17',str(p),'-o',str(exe)],check=True)
        a=subprocess.run([str(exe),'gen',str(m),str(quota),'0',str(seed)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,text=True)
    b=(orig/f'r_m{m}.csv').read_text()
    path=root/'results'/'survey'/f'reproduced_m{m}.csv'
    path.write_text(a.stdout)
    assert a.stdout.splitlines()==b.splitlines(),f'Inspect differences for m={m}'
    print(f'm={m}. All five rows agree with archived CSV including sums to six decimals.')
if __name__=='__main__':
    for m in ([int(sys.argv[1])] if len(sys.argv)>1 else [2,4,8]):check(m)
