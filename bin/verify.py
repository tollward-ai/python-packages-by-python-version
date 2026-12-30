"""Asks pip itself which release it would take, for random packages, Pythons and systems, and compares with out/facts.json. python bin/verify.py [count] [seed]"""
import sys,os,json,random,subprocess
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); D=json.load(open(R+'/out/facts.json',encoding='utf-8')); random.seed(int(sys.argv[2]) if len(sys.argv)>2 else 1)
F=D['packages']; nat=[f for f in F if not f['pure']]; P={'win':['win_amd64'],'linux':[f'manylinux_2_{i}_x86_64' for i in range(39,4,-1)]+['manylinux2014_x86_64','manylinux2010_x86_64','manylinux1_x86_64'],'mac':['macosx_15_0_arm64']}
n=int(sys.argv[1]) if len(sys.argv)>1 else 120; jobs=[]
while len(jobs)<n:
    f=random.choice(nat if len(jobs)%2 else F); p=random.choice(list(D['last'])); s=random.choice(['win','linux','mac']); b=random.random()<.5
    if not (p=='3.7' and s=='mac'): jobs.append((f,p,s,b))
def run(j):
    f,p,s,b=j; x=f['py'][p]; want=x['v'] and x[s][1 if b else 0]
    c=[sys.executable,'-m','pip','index','versions',f['name'],'--disable-pip-version-check','--python-version',D['last'][p],'--implementation','cp','--abi','cp3'+p[2:]+('m' if p=='3.7' else ''),'--abi','abi3','--abi','none']
    for t in P[s]: c+=['--platform',t]
    if b: c+=['--only-binary',':all:']
    r=subprocess.run(c,capture_output=True,text=True); got=r.stdout.split('(')[1].split(')')[0] if '(' in r.stdout else None
    return got==want,f['name'],p,s,'files only' if b else 'any',want,got,'' if got else r.stderr.strip()[-160:]
with ThreadPoolExecutor(8) as ex: out=list(ex.map(run,jobs))
print(sum(o[0] for o in out),'of',len(out),'the same as pip'); [print(o[1:]) for o in out if not o[0]]
