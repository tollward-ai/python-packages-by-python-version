"""Known security holes (OSV, no key needed) of the releases we name. python bin/holes.py"""
import os,json,subprocess
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); D=json.load(open(R+'/out/facts.json',encoding='utf-8'))['packages']
q=sorted({(f['key'],v) for f in D for x in f['py'].values() if x['v'] for v in [x['v'],x['win'][1],x['linux'][1]] if v}|{(f['key'],f['latest']) for f in D}); print(len(q),'releases')
def post(url,body=None):
    c=['curl','-sfL','--ssl-no-revoke','--retry','3','-m','90',url]; r=subprocess.run(c+(['-d','@-'] if body else []),input=json.dumps(body).encode() if body else None,capture_output=True); return json.loads(r.stdout)
def part(i):
    b=q[i:i+500]; r=post('https://api.osv.dev/v1/querybatch',{'queries':[{'package':{'name':n,'ecosystem':'PyPI'},'version':v} for n,v in b]})['results']; assert len(r)==len(b)
    if any('next_page_token' in x for x in r): print('more pages, incomplete!')
    return [(n,v,[y['id'] for y in x.get('vulns',[])]) for (n,v),x in zip(b,r)]
with ThreadPoolExecutor(4) as ex: got=[y for p in ex.map(part,range(0,len(q),500)) for y in p]
ids=sorted({i for _,_,l in got for i in l}); print(len(ids),'notices'); os.makedirs(R+'/out/osv',exist_ok=True)
def det(i):
    f=f'{R}/out/osv/{i}.json'
    if not os.path.exists(f): json.dump(post('https://api.osv.dev/v1/vulns/'+i),open(f,'w'))
    return json.load(open(f))
with ThreadPoolExecutor(8) as ex: V=dict(zip(ids,ex.map(det,ids)))
H={}
for n,v,l in got:
    seen=set(); o=[]
    for i in sorted(l,key=lambda i:(not i.startswith('GHSA'),i)):
        d=V[i]; al={i,*d.get('aliases',[])}
        if al&seen or 'withdrawn' in d: continue
        seen|=al; fix=sorted({e['fixed'] for a in d.get('affected',[]) if a['package']['name'].lower()==n.lower() for r in a.get('ranges',[]) if r['type']=='ECOSYSTEM' for e in r['events'] if 'fixed' in e})
        o.append(dict(id=next((a for a in sorted(al) if a.startswith('CVE')),i),osv=i,title=(d.get('summary') or d.get('details','')).strip().split('\n')[0][:160],sev=(d.get('database_specific') or {}).get('severity','').lower(),fix=fix))
    if o: H.setdefault(n,{})[v]=o
json.dump(H,open(R+'/out/holes.json','w')); print(len(H),'packages with holes in a release we name')
