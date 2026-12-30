"""Releases of each package from PyPI, reduced to what we need. python bin/fetch.py   (out/meta; delete to refresh)"""
import os,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); names=json.load(open(R+'/out/names.json')); bad=[]
def one(n):
    f=f'{R}/out/meta/{n}.json'
    if os.path.exists(f): return
    for i in range(3):
        r=subprocess.run(['curl','-sfL','--compressed','--ssl-no-revoke','-m','90','-A','python-version-tables (hello@tollward.com)',f'https://pypi.org/pypi/{n}/json'],capture_output=True)
        if r.returncode==0: break
        time.sleep(2)
    else: bad.append(n); return
    d=json.loads(r.stdout); i=d['info']; rel=[]
    for v,fs in d['releases'].items():
        ok=[x for x in fs if not x['yanked']]
        if ok: rel.append([v,ok[0]['requires_python'],min(x['upload_time'] for x in ok)[:10],[x['filename'] for x in ok if x['packagetype']=='bdist_wheel'],any(x['packagetype']=='sdist' for x in ok)])
    json.dump(dict(name=i['name'],version=i['version'],summary=(i['summary'] or '')[:300],releases=rel),open(f,'w',encoding='utf-8'),ensure_ascii=False)
t=time.time()
with ThreadPoolExecutor(8) as ex: list(ex.map(one,names))
print('done',round(time.time()-t),'s, failed:',bad)
