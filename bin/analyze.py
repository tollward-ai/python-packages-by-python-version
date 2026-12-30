"""For each package and Python version: the newest release pip allows and the newest one with a ready-made file. python bin/analyze.py"""
import os,json,sys,datetime
from collections import Counter
from functools import lru_cache
from packaging import tags
from packaging.version import Version,InvalidVersion
from packaging.specifiers import SpecifierSet,InvalidSpecifier
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); names=json.load(open(R+'/out/names.json'))
LAST={'3.7':'3.7.17','3.8':'3.8.20','3.9':'3.9.25','3.10':'3.10.22','3.11':'3.11.18','3.12':'3.12.16','3.13':'3.13.18','3.14':'3.14.11','3.15':'3.15.3'}; PY=list(LAST)
gl=[f'manylinux_2_{i}_x86_64' for i in range(39,4,-1)]+['manylinux2014_x86_64','manylinux2010_x86_64','manylinux1_x86_64','linux_x86_64']
PLAT={'win':['win_amd64'],'mac':list(tags.mac_platforms((15,0),'arm64')),'linux':gl}
def tagset(py,plat):
    v=tuple(map(int,py.split('.'))); abi=[f'cp3{v[1]}'+('m' if v[1]<8 else '')]
    return {str(t) for t in list(tags.cpython_tags(v,abi,PLAT[plat]))+list(tags.compatible_tags(v,f'cp3{v[1]}',PLAT[plat]))}
T={(p,o):tagset(p,o) for p in PY for o in PLAT}
@lru_cache(None)
def tagsof(end):
    a=end.split('-'); return frozenset(f'{x}-{y}-{z}'.lower() for x in a[0].split('.') for y in a[1].split('.') for z in a[2].split('.'))
@lru_cache(None)
def runs(end): t=tagsof(end); return frozenset(k for k in T if not t.isdisjoint(T[k]))
@lru_cache(None)
def spec(s):
    try: return SpecifierSet(s) if s else None
    except InvalidSpecifier: return None
@lru_cache(None)
def fits(s,p): x=spec(s); return x is None or x.contains(LAST[p],prereleases=True)
facts=[];rules={};odd=set();gone=[]
for i,n in enumerate(names):
    f=f'{R}/out/meta/{n}.json'
    if not os.path.exists(f): continue
    d=json.load(open(f,encoding='utf-8')); vs=[]
    for v,req,date,wh,sd in d['releases']:
        try: V=Version(v)
        except InvalidVersion: continue
        if V.is_prerelease: continue
        if req and spec(req) is None: odd.add((n,req))
        ends=set()
        for w in wh: ends|=runs('-'.join(w[:-4].split('-')[-3:]))
        vs.append((V,v,req or None,date,ends,sd,bool(wh)))
    if not vs: gone.append(n); continue
    vs.sort(key=lambda x:x[0],reverse=True); l=vs[0]
    o=dict(name=d['name'],key=n,rank=i+1,summary=d['summary'],latest=l[1],date=l[3],req=l[2],sdist=l[5],wheels=l[6],pure=any(w.endswith('-none-any.whl') for w in next(r[3] for r in d['releases'] if r[0]==l[1])),n=len(vs),py={})
    for p in PY:
        rule=[x for x in vs if fits(x[2],p)]; ok=[x for x in rule if x[5] or any((p,s) in x[4] for s in PLAT)]
        # pip skips a release with only wheels for other systems; judged per system
        r={'v':None,'rule':rule[0][1] if rule else None}
        if ok:
            a=ok[0]; r=dict(v=a[1],rule=rule[0][1],date=a[3],req=a[2],sdist=a[5])
            for s in PLAT:
                pip=next((x for x in ok if x[5] or (p,s) in x[4]),None); w=next((x for x in ok if (p,s) in x[4]),None)
                r[s]=[pip and pip[1],w and w[1],w and w[3]]
            drop=None
            for x in vs:
                if x is ok[0]: break
                drop=x if not fits(x[2],p) else drop
            r['dropped']=drop and [drop[1],drop[3],drop[2]]
        o['py'][p]=r
    seen=set(); o['lines']=[]
    for x in vs:
        m=(x[0].epoch,(x[0].release+(0,))[:2])
        if m in seen or len(o['lines'])>=14: continue
        seen.add(m); o['lines'].append([x[1],x[3],x[2],x[5],[p for p in PY if fits(x[2],p) and (p,'win') in x[4]],[p for p in PY if fits(x[2],p) and (p,'linux') in x[4]]])
    facts.append(o); rr=[]
    for x in vs:
        k=[x[2] or '']+[''.join('1' if (p,s) in x[4] else '0' for p in PY) for s in PLAT]+[1 if x[5] else 0]; k=[k[0],k[1] if k[1]==k[2]==k[3] else k[1:4],k[4]]
        if rr and rr[-1][:3]==k: rr[-1][4]=x[1]
        else: rr.append(k+[x[1],x[1]])
    rules[n]=rr
json.dump(dict(last=LAST,day=str(datetime.date.today()),packages=facts),open(R+'/out/facts.json','w',encoding='utf-8'),ensure_ascii=False); json.dump(rules,open(R+'/out/rules.json','w'),separators=(',',':'))
print(len(facts),'packages; pure',sum(f['pure'] for f in facts),'; no final release',gone[:9],'; unreadable rules',len(odd),list(odd)[:5],'; rules KB',os.path.getsize(R+'/out/rules.json')//1024)
print('answers differ between Pythons:',sum(len({f['py'][p]['v'] for p in PY})>1 for f in facts))
for p in PY:
    dr=[f for f in facts if f['py'][p]['v']!=f['latest']]; nw=[f for f in facts if f['py'][p]['v'] and f['wheels'] and any(f['py'][p][s][1]!=f['py'][p]['v'] for s in ('win','linux'))]
    print(p,'newest refuses',len(dr),[f"{f['name']} {f['latest']}>{f['py'][p]['v']}" for f in dr[:7]],'| allowed but no file Win/Linux',len(nw),[f"{f['name']} {f['py'][p]['v']}>{f['py'][p]['win'][1]}/{f['py'][p]['linux'][1]}" for f in nw[:6]])
