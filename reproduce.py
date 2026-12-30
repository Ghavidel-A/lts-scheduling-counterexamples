"""Reproduce the LTS analyses in a fresh directory, or verify the stored files."""
from pathlib import Path
import sys, os, shutil, tempfile, hashlib, subprocess, argparse
from concurrent.futures import ThreadPoolExecutor
BASE=Path(__file__).resolve().parent
def check_files():
    names=(BASE/'SHA256SUMS.txt').read_text(encoding='ascii').splitlines()
    for line in names:
        wanted,name=line.split('  ',1)
        if hashlib.sha256((BASE/name).read_bytes()).hexdigest()!=wanted:
            raise ValueError(f'File changed: {name}')
    print(f'{len(names)} files verified.',flush=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['verify','tables','audit','replay','full'],nargs='?',default='verify')
    parser.add_argument('--out',type=Path,help='A new directory to keep the rerun.')
    parser.add_argument('--workers',type=int,choices=range(1,9),default=3)
    args=parser.parse_args()
    check_files()
    if args.mode=='verify':return
    if not __debug__:raise SystemExit('Rerun without -O so the consistency checks are active.')
    if args.out:
        work=args.out.absolute()
        work.mkdir(parents=True,exist_ok=False)
    else:
        work=Path(tempfile.mkdtemp(prefix='lts_replay_'))
    print('Output directory',work,flush=True)
    for name in ['src','source_records','data','results']:
        shutil.copytree(BASE/name,work/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    (work/'figures').mkdir(exist_ok=True)
    def run(*cmd,record=None):
        print('Running',*map(str,cmd),flush=True)
        ans=subprocess.run(list(map(str,cmd)),check=True,cwd=work,text=True,
                           stdout=subprocess.PIPE if record else None)
        if record:
            print(ans.stdout,end='',flush=True)
            (work/record).write_text(ans.stdout,encoding='utf-8')
    def py(file,*args,**kw):
        run(sys.executable,'-B',Path('src')/(file+'.py'),*args,**kw)
    def batch(fn,params):
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(fn,params))
    def compare_files(patterns):
        for pat in patterns:
            for src in BASE.glob(pat):
                dst=work/src.relative_to(BASE)
                a=src.read_bytes().replace(b'\r\n',b'\n')
                b=dst.read_bytes().replace(b'\r\n',b'\n')
                if a!=b:raise ValueError(f'Difference in {src.name}. Compare the rerun in {work}')
    if args.mode=='audit':
        py('validate',record='results/validation.txt')
        py('check_survey',record='results/survey/validation.txt')
        py('examples')
        return
    if args.mode in ['replay','full']:
        exe=lambda s:work/(s+('.exe' if os.name=='nt' else ''))
        def compile_cpp(name):
            run('g++','-O3','-std=c++17',f'src/{name}.cpp','-o',exe(name))
        compile_cpp('simulate')
        if args.mode=='full':
            compile_cpp('generate');compile_cpp('restore')
            for m in [2,4,8]:
                run(exe('restore'),m,'data/survey')
                run(exe('generate'),m,'data')
            py('small')
            compare_files(['data/inputs*.txt','data/survey/inputs*.txt','data/survey/small*.txt'])
            batch(lambda m:py('archive_check',m),[2,4,8])
            batch(lambda m:py('small_check',m),[2,3,4])
        runs=[('examples','example_replay')]
        for folder in ['','survey/']:
            for m in [2,4,8]:runs.append((folder+f'inputs{m}',folder+f'runs{m}'))
        for m in [2,3,4]:runs.append((f'survey/small{m}',f'survey/small{m}'))
        batch(lambda job:run(exe('simulate'),'data/'+job[0]+'.txt','results/'+job[1]+'.csv'),runs)
        compare_files(['results/runs*.csv','results/survey/runs*.csv','results/survey/small?.csv','results/example_replay.csv'])
        for name in ['generate','restore','simulate']:
            if exe(name).exists():exe(name).unlink()
        if args.mode=='full':
            py('validate',record='results/validation.txt')
            py('check_survey',record='results/survey/validation.txt')
    for s in ['original','examples','analyze']:py(s)
    py('analyze','--survey')
    for s in ['compare','failure_examples','plots']:py(s)
    compare_files(['results/diagnostics.csv','results/survey/diagnostics.csv',
                   'results/survey/small_counts.csv','results/failure_breakdown.csv',
                   'results/survey/failure_breakdown.csv'])
    print('Completed. Rebuilt outputs in',work,flush=True)
if __name__=='__main__':main()
