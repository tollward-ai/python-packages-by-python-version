"""The checker against pip: random pinned lists, one answer per package. python bin/test-check.py [count]"""
import os,sys,json,random,subprocess
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); random.seed(11); rules=json.load(open(R+'/out/rules.json')); L=json.load(open(R+'/out/facts.json',encoding='utf-8'))['last']; n=int(sys.argv[1]) if len(sys.argv)>1 else 120
P={'win':['win_amd64'],'linux':[f'manylinux_2_{i}_x86_64' for i in range(39,4,-1)]+['manylinux2014_x86_64','manylinux2010_x86_64','manylinux1_x86_64']}
nat=[k for k,v in rules.items() if any(isinstance(r[1],list) for r in v)]; J=[]
for i in range(n):
    k=random.choice(nat if i%3 else list(rules)); vs=[v[0] for v in json.load(open(f'{R}/out/meta/{k}.json',encoding='utf-8'))['releases'] if v[3]][-40:]
    if vs: J.append((k,random.choice(vs),random.choice(list(L)),random.choice(list(P))))
js="const C=require('%s/static/check.js'),r=require('%s/out/rules.json'),L=%s;process.stdout.write(JSON.stringify(JSON.parse(require('fs').readFileSync(0)).map(j=>{const l=C.read(j[0]+'=='+j[1]);return C.judge(l.list[0],r[j[0]],L[j[2]],j[3]).what})))"%(R,R,json.dumps(L))
got=json.loads(subprocess.run(['node','-e',js],input=json.dumps(J).encode(),capture_output=True).stdout)
def pip(j):
    k,v,p,s=j; c=[sys.executable,'-m','pip','download',f'{k}=={v}','--no-deps','--dry-run','--disable-pip-version-check','--only-binary',':all:','--implementation','cp','--python-version',L[p],'--abi','cp3'+p[2:]+('m' if p=='3.7' else ''),'--abi','abi3','--abi','none']
    c=[x for x in c if x!='--dry-run']; c[3]='install'; c+=['--dry-run','--target',R+'/out/none']
    for t in P[s]: c+=['--platform',t]
    r=subprocess.run(c,capture_output=True,text=True); e=r.stderr; return 'yes' if r.returncode==0 else 'no' if 'No matching distribution' in e else e[-300:]
with ThreadPoolExecutor(8) as ex: real=list(ex.map(pip,J))
bad=[(j,g,r) for j,g,r in zip(J,got,real) if g!='unknown' and (g=='ok')!=(r=='yes')]
print(len(J),'cases,',got.count('ok'),'work,',got.count('unknown'),'unknown (preview releases); different from pip:',len(bad)); [print(b) for b in bad[:12]]
