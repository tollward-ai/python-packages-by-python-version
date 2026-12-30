"""Compares static/pep440.js with Python's own packaging library. python bin/test-pep440.py"""
import os,json,random,subprocess
from packaging.version import Version,InvalidVersion
from packaging.specifiers import SpecifierSet,InvalidSpecifier
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); random.seed(3); reqs=set(); vers=[]
for n in json.load(open(R+'/out/names.json')):
    for v,q,*_ in json.load(open(f'{R}/out/meta/{n}.json',encoding='utf-8'))['releases']: reqs.add(q or ''); vers.append(v)
vers=random.sample(sorted(set(vers)),4000)+['1.0a1','1.0.dev1','1.0a1.dev2','1.0.post1','1.0.post1.dev3','1!0.5','1.0+abc.1','1.0+1','1.0-1','1.0rc1','1.0c1','1','1.0.0','1.1.0b2.post3','garbage']
def sat(v,s):
    try: V=Version(v); return SpecifierSet(s).contains(V,prereleases=True)
    except (InvalidVersion,InvalidSpecifier): return None
def cmp(a,b):
    try: a,b=Version(a),Version(b); return (a>b)-(a<b)
    except InvalidVersion: return None
pys=[f'3.{m}.{p}' for m in range(6,16) for p in (0,1,9,17)]+['2.7.18']; A=[(p,q) for q in sorted(reqs) for p in pys]
sp=[random.choice(['==','!=','>=','<=','<','>','~='])+random.choice(vers) for _ in range(6000)]+[random.choice(['==','!='])+'.'.join(random.choice(vers).split('.')[:2])+'.*' for _ in range(1500)]
A+=[(v,s) for s in sp for v in random.sample(vers,6)+[s.lstrip('=!<>~').replace('.*','')]]+[(v,o+w) for v in vers[-15:] for w in vers[-15:] for o in ('==','!=','>=','<=','<','>','~=')]
B=[random.sample(vers,2) for _ in range(20000)]+[[a,b] for a in vers[-15:] for b in vers[-15:]]
js="const P=require('%s/static/pep440.js');const d=JSON.parse(require('fs').readFileSync(0,'utf8'));process.stdout.write(JSON.stringify([d[0].map(x=>P.satisfies(x[0],x[1])),d[1].map(x=>P.parse(x[0])&&P.parse(x[1])?P.compare(x[0],x[1]):null)]))"%R
r=subprocess.run(['node','-e',js],input=json.dumps([A,B]).encode(),capture_output=True); a,b=json.loads(r.stdout)
w=[(x,g,sat(*x)) for x,g in zip(A,a) if g!=sat(*x)]; u=[(x,g,cmp(*x)) for x,g in zip(B,b) if g!=cmp(*x)]
print(len(reqs),'rules found;',len(A),'rule checks, wrong',len(w),w[:12]); print(len(B),'comparisons, wrong',len(u),u[:8])
