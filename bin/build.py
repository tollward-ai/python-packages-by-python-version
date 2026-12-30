"""Builds site/ from out/. python bin/build.py"""
import os,json,html,glob,shutil,datetime,csv,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); S=R+'/site'; HOST='https://wheels.tollward.com'
e=lambda x:html.escape(str(x),quote=True); D=json.load(open(R+'/out/facts.json',encoding='utf-8')); F=D['packages']; L=D['last']; PY=list(L); H=json.load(open(R+'/out/holes.json')); DAY=datetime.date.fromisoformat(D['day'])
END={'3.7':'2023-06-27','3.8':'2024-10-07','3.9':'2025-10-31','3.10':'2026-10-01','3.11':'2027-10-31','3.12':'2028-10-31','3.13':'2029-10-31','3.14':'2030-10-31','3.15':'2031-10-31'}
OS={'win':'Windows','mac':'Mac (Apple chip)','linux':'Linux'}
nice=lambda s:datetime.date.fromisoformat(str(s)).strftime('%d %B %Y').lstrip('0')
def plural(n,w,p=None): return f'{n:,} {w if n==1 else (p or w+"s")}'
def join(l,w='and'): return l[0] if len(l)==1 else ', '.join(l[:-1])+f' {w} '+l[-1] if l else ''
def span(l):
    """['3.8','3.9','3.12'] => 3.8 to 3.9, 3.12"""
    g=[]
    for p in l:
        i=PY.index(p)
        if g and g[-1][-1]==i-1: g[-1].append(i)
        else: g.append([i])
    return ', '.join(PY[x[0]] if len(x)==1 else f'{PY[x[0]]} {"and" if len(x)==2 else "to"} {PY[x[-1]]}' for x in g)
STAMP=datetime.datetime.now().strftime('%m%d%H%M'); URLS=[]
def page(path,title,desc,body,scripts=(),index=True):
    url=HOST+'/'+(path+'/' if path else ''); os.makedirs(f'{S}/{path}',exist_ok=True)
    nav=''.join(f'<a href="/python-{k}/">Python {k}</a>' for k in ('3.9','3.10','3.15'))
    t=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{e(url)}">{"" if index else '<meta name="robots" content="noindex">'}<link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="stylesheet" href="/style.css?{STAMP}"></head><body>
<header class="top"><a href="/">Python packages by Python version</a>{nav}<a href="/all/">All packages</a><a href="/method/">Method</a></header>
<main>{body}</main>
<footer><p>An experiment by <a href="https://tollward.com">Tollward</a>. Claude, an AI model, built it and writes these pages; a web developer in Greece owns the site and is responsible for it. Found a mistake? <a href="mailto:hello@tollward.com">hello@tollward.com</a>.</p><p>Not connected with the Python Software Foundation, PyPI or any package author. No cookies, no tracking. The same for other languages: <a href="https://packages.tollward.com/">PHP</a> and <a href="https://engines.tollward.com/">Node.js</a>.</p></footer>{"".join(f'<script src="/{s}?{STAMP}" defer></script>' for s in scripts)}</body></html>'''
    open(f'{S}/{path}/index.html' if path else f'{S}/index.html','w',encoding='utf-8',newline='\n').write(t)
    if index: URLS.append(url)
KEY={f['key']:f for f in F}; pk=lambda f:f'<a href="/{e(f["key"])}/">{e(f["name"])}</a>'
hole=lambda f,v:H.get(f['key'],{}).get(v,[]) if v else []
ask=lambda r:f'<code>{e(r)}</code>' if r else 'nothing'
RANK={'critical':0,'high':1,'moderate':2,'low':3,'':4}
def holes(h):
    h=sorted(h,key=lambda x:RANK[x['sev']]); return '<ul>'+''.join(f'<li><a href="https://osv.dev/vulnerability/{e(x["osv"])}" rel="nofollow">{e(x["title"] or x["id"])}</a> <span class="soft">({e(x["id"])}{", "+x["sev"] if x["sev"] else ""}{", fixed in "+e(join(x["fix"],"and")) if x["fix"] else ", no fixed release listed"})</span></li>' for x in h[:8])+'</ul>'+(f'<p class="soft">And {len(h)-8} more, all listed at <a href="https://osv.dev/list?ecosystem=PyPI" rel="nofollow">osv.dev</a>.</p>' if len(h)>8 else '')
native=lambda f:f['wheels'] and not f['pure']
def files(f,p):
    """What the systems get: text for the table"""
    x=f['py'][p]
    if not x['v']: return 'None' if x['rule'] else '–'
    if not any(x[s][1] for s in OS): return 'None: must be built' if x['sdist'] else 'None'
    b=[]; same=[s for s in OS if x[s][1]==x['v']]
    if len(same)==3: return 'Windows, Mac, Linux'
    if same: b.append(', '.join(OS[s].split(' ')[0] for s in same))
    g={}
    for s in OS:
        if s not in same and not (p=='3.7' and s=='mac'): g.setdefault(x[s][1],[]).append(OS[s].split(' ')[0])
    for v,l in g.items(): b.append(f'<small class="{"dep" if v else "soft"}">{join(l)}: '+(f'last is {e(v)}' if v else 'none')+'</small>')
    return '<br>'.join(b)
def package(f):
    n=f['name']; lat=f['latest']; ok=[p for p in PY if f['py'][p]['v']==lat]; no=[p for p in PY if p not in ok]; nat=native(f)
    b=f'<h1>{e(n)}: which version for which Python?</h1><p class="lead">The newest release is <strong>{e(lat)}</strong> ({nice(f["date"])}). '
    b+=(f'It asks for Python {ask(f["req"])}. ' if f['req'] else 'It doesn’t say which Python versions it supports. ')
    old=[p for p in no if f['py'][p]['v']]
    if old: p=old[-1]; b+=f'The last version for Python {p} is <strong>{e(f["py"][p]["v"])}</strong>.'
    b+='</p>'
    miss=[p for p in PY if nat and f['py'][p]['rule']==lat and not any((f['py'][p].get(s) or [0,0])[1]==lat for s in ('win','linux'))]
    if miss: b+=f'<p class="warn">For Python {span(miss)} there’s no ready-made file of {e(lat)} yet on Windows or ordinary Linux.</p>' if miss==['3.15'] else f'<p class="warn">For Python {span(miss)} there’s no ready-made file of {e(lat)} on Windows or ordinary Linux.</p>'
    b+='<h2>The last version for each Python</h2><div class="scroll"><table class="big"><thead><tr><th scope="col">Python</th><th scope="col">Last version that allows it</th><th scope="col">Released</th>'+('<th scope="col">Ready-made files (wheels)</th>' if nat else '')+'<th scope="col">Install</th><th scope="col">Known security holes</th></tr></thead><tbody>'
    for p in reversed(PY):
        x=f['py'][p]; b+=f'<tr><th scope="row">{p}</th>'
        if not x['v']: b+=f'<td class="fail">None</td><td>–</td>{f"<td>{files(f,p)}</td>" if nat else ""}<td>–</td><td>–</td></tr>'; continue
        cmd=x['v'] if not nat or any(x[s][1]==x['v'] for s in OS) else x['linux'][1] or x['win'][1] or x['v']
        h=hole(f,x['v']); b+=f'<td>{e(x["v"])}</td><td>{nice(x["date"])}</td>'+(f'<td>{files(f,p)}</td>' if nat else '')+f'<td><code>pip install {e(n)}=={e(cmd)}</code></td><td class="{"fail" if h else "soft"}">{len(h) or "None listed"}</td></tr>'
    b+='</tbody></table></div>'
    if no: b+=f'<p>A plain <code>pip install {e(n)}</code> on an older Python chooses the version in the table by itself. The error “Could not find a version that satisfies the requirement” or “Requires-Python” appears when a <code>requirements.txt</code>, a lock file or another package insists on a newer one.</p>'
    part=[p for p in PY if nat and f['py'][p]['v'] and any(f['py'][p][s][1]!=f['py'][p]['v'] for s in ('win','linux'))]
    if part: b+=f'<p>Where a ready-made file is missing, pip downloads the source and tries to build it, which fails without the right compiler and libraries. To make pip choose from the ready-made files only: <code>pip install --only-binary {e(n)} {e(n)}</code></p>'
    g={}
    for p in PY:
        d=f['py'][p].get('dropped')
        if d and f['py'][p]['v']: g.setdefault(tuple(d),[]).append(p)
    if g:
        b+='<h2>When the stated support ended</h2><ul>'
        for (v,d,r),ps in sorted(g.items(),key=lambda y:-PY.index(y[1][-1])): b+=f'<li>Python {span(ps)}: since {e(v)} ({nice(d)}), which asks for {ask(r)}.</li>'
        b+='</ul>'
    vs=[]
    for p in reversed(PY):
        v=f['py'][p]['v']
        if v and v not in vs and hole(f,v): vs.append(v)
    if vs:
        b+='<h2>Known security holes</h2>'
        for v in vs[:3]: ps=[p for p in PY if f['py'][p]['v']==v]; b+=f'<h3>In {e(v)}, the last for Python {span(ps)}</h3>'+holes(hole(f,v))
    if len(f['lines'])>1:
        b+=f'<h2>Which Python does each {e(n)} version support?</h2><div class="scroll"><table><thead><tr><th scope="col">Version</th><th scope="col">Released</th><th scope="col">Asks for Python</th>'+('<th scope="col">Files for Windows</th><th scope="col">Files for Linux</th>' if nat else '')+'</tr></thead><tbody>'
        for v,d,r,sd,w,l in f['lines']: b+=f'<tr><th scope="row">{e(v)}</th><td>{nice(d)}</td><td>{ask(r) if r else "Not stated"}</td>'+(f'<td>{span(w) or "None"}</td><td>{span(l) or "None"}</td>' if nat else '')+'</tr>'
        b+='</tbody></table></div><p class="soft">The newest release of each line'+(', up to the latest 14 lines' if len(f['lines'])==14 else '')+('. Files: Python 3.7 to 3.15 only' if nat else '')+'.</p>'
    b+=f'<p class="soft">Read from PyPI on {nice(DAY)}, for the last release of each Python version ({", ".join(L[p] for p in PY[2:])}). Windows and Linux mean 64-bit Intel or AMD, Mac means Apple chips. <a href="https://pypi.org/project/{e(f["key"])}/">{e(n)} on PyPI</a>.</p>'
    A=[f['py'][p] for p in PY[1:]]; worth=len({x['v'] for x in A})>1 or (nat and any(len({(x[s] or [0,0])[1] for x in A if x['v']})>1 for s in OS))
    t=f'{n} versions for Python 3.7 to 3.15'
    page(f['key'],t if len(t)<=65 else f'{n} by Python version',(f'Last version of {n} for Python {join([p+": "+f["py"][p]["v"] for p in old[-3:]][::-1],"and")}. ' if old else f'{n} {lat}: which Python versions it supports. ')+('With wheels for Windows, Mac and Linux, dates and known security holes.' if nat else 'With dates, install commands and known security holes.'),b,index=worth); return worth
def listpage(k):
    X=[f for f in F if f['req'] and f['py'][k]['v'] and f['py'][k]['v']!=f['latest']]; none=[f for f in F if not f['py'][k]['v']]; over=END[k]<str(DAY)
    b=f'<h1>The last version of each package for Python {k}</h1><p class="lead">Of {len(F):,} widely used Python packages, {len(X):,} have a newest release that no longer allows Python {k}. This is the last version of each that does.</p>'
    b+=f'<p>Python {k} itself '+(f'stopped getting security fixes on {nice(END[k])}. A newer Python is the better way; use this list when you can’t switch yet.' if over else f'gets security fixes until {nice(END[k])}.')+f' Checked on {nice(DAY)}. Got a whole project? <a href="/">Check its requirements or lock file</a>.</p>'
    b+='<div class="scroll"><table><thead><tr><th scope="col">Package</th><th scope="col">Last version for Python '+k+'</th><th scope="col">Newest release</th><th scope="col">It asks for</th><th scope="col">Dropped on</th></tr></thead><tbody>'
    for f in X:
        x=f['py'][k]; h=len(hole(f,x['v'])); d=x.get('dropped'); w=x['win'][1]; note=f'<small class="dep">ready-made for Windows: {e(w) if w else "none"}</small>' if native(f) and w!=x['v'] else ''
        b+=f'<tr><th scope="row">{pk(f)}</th><td>{e(x["v"])}{f" <small class=fail>({plural(h,"known hole")})</small>" if h else ""}{"<br>"+note if note else ""}</td><td>{e(f["latest"])}</td><td>{ask(f["req"])}</td><td>{nice(d[1]) if d else "–"}</td></tr>'
    b+='</tbody></table></div>'
    if none: b+='<p>There is no release for it at all, or none with files for Windows, Mac or ordinary Linux: '+', '.join(pk(f) for f in none)+'.</p>'
    b+='<p>Other Python versions: '+', '.join(f'<a href="/python-{j}/">Python {j}</a>' for j in PAGES+['3.15'] if j!=k)+'.</p>'
    page('python-'+k,f'Last package versions that support Python {k}',f'{len(X):,} popular packages have dropped Python {k}. The last version that supports it: '+', '.join(f'{KEY[n]["name"]} {KEY[n]["py"][k]["v"]}' for n in ('numpy','pandas','requests') if KEY[n]['py'][k]['v']!=KEY[n]['latest'])+' and more.',b); return len(X)
def newest():
    """Not ready for the newest Python: a file exists for 3.14 on Windows or Linux, but not for 3.15"""
    k='3.15'; X=[]
    for f in F:
        a,b=f['py']['3.14'],f['py'][k]
        if a['v'] and native(f) and any(a[s][1] and not b.get(s,[0,0])[1] for s in ('win','linux')): X.append((f,'No ready-made file'))
        elif a['v'] and b['v']!=a['v']: X.append((f,'No ready-made file' if not b['v'] and b['rule'] else 'Refuses it' if not b['v'] else f'Refuses it since {e(b["dropped"][0])}' if b.get('dropped') else 'Refuses it'))
        elif a['v'] and native(f) and any(a[s][1]!=b[s][1] for s in ('win','linux')): X.append((f,'Only an older release has a file'))
    b=f'<h1>Packages that aren’t ready for Python 3.15</h1><p class="lead">{len(X)} of {len(F):,} widely used packages work on Python 3.14 but not yet, or not fully, on 3.15.</p><p>Python 3.15 came out on 9 October 2026. Until such a package catches up, stay on 3.14 or expect to build it yourself. Read from PyPI on {nice(DAY)}; this changes every week.</p><div class="scroll"><table><thead><tr><th scope="col">Package</th><th scope="col">Python 3.15</th><th scope="col">Newest release</th><th scope="col">Released</th></tr></thead><tbody>'+''.join(f'<tr><th scope="row">{pk(f)}</th><td>{w}</td><td>{e(f["latest"])}</td><td>{nice(f["date"])}</td></tr>' for f,w in X)+'</tbody></table></div><p>“No ready-made file” means that PyPI has a wheel for Python 3.14 on Windows or ordinary Linux, but none for 3.15. Packages without a file for either aren’t in the list. Want to know about your own project? <a href="/">Check its requirements or lock file</a>.</p>'
    page('python-3.15','Python 3.15: popular packages that aren’t ready yet',f'{len(X)} widely used Python packages without a wheel for Python 3.15, or that refuse it, such as {join([f["name"] for f,_ in X[:4]])}.',b); return X
PAGES=['3.7','3.8','3.9','3.10','3.11']
TOP='numpy pandas scipy scikit-learn matplotlib tensorflow torch torchvision transformers pillow opencv-python requests urllib3 django flask fastapi pydantic sqlalchemy celery redis psycopg2-binary psycopg2 mysqlclient cryptography lxml beautifulsoup4 selenium scrapy pytest tox black mypy pylint ruff setuptools pip wheel virtualenv poetry ansible ansible-core boto3 botocore awscli azure-identity grpcio protobuf pyyaml jinja2 click ipython jupyterlab notebook seaborn plotly streamlit dash xgboost lightgbm numba llvmlite onnxruntime onnx keras openai anthropic langchain pyspark pyarrow polars duckdb networkx nltk spacy gensim pywin32 paramiko sphinx uvicorn gunicorn aiohttp httpx'.split()
def build():
    shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/data')
    for f in ('style.css','pep440.js','check.js'): shutil.copy(f'{R}/static/{f}',S)
    for f in glob.glob(R+'/../plugin-tests/static/*'): shutil.copy(f,S)
    open(S+'/icon.svg','w',newline='\n').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#0b5a7a"/><circle cx="16" cy="16" r="9" fill="none" stroke="#fff" stroke-width="2.6"/><path d="M16 7v18M7 16h18" stroke="#fff" stroke-width="2.2"/></svg>')
    good=sum([package(f) for f in F]); cnt={k:listpage(k) for k in PAGES}; X=newest(); say=sum(bool(f['req']) for f in F)
    show=[KEY[n] for n in 'numpy pandas requests scipy django pillow scikit-learn cryptography matplotlib tensorflow'.split() if n in KEY]; ps=['3.8','3.9','3.10','3.11','3.12']
    page('','Which package version works with your Python version?','Last version of numpy, pandas and 2,000 other packages for each Python version, and a checker for requirements.txt, poetry.lock and uv.lock.',
     f'''<h1>Which version works with your Python?</h1><p class="lead">Look up the last release of a package for an older Python, or check a whole project before you move to a newer one.</p>
<div class="tool"><div class="row"><div><label for="file">Choose requirements.txt or a lock file</label><input type="file" id="file" accept=".txt,.lock,.toml,.json"></div><div><label for="py">Check for Python</label><select id="py">{"".join(f'<option value="{L[p]}"{" selected" if p=="3.14" else ""}>{p}</option>' for p in reversed(PY))}</select></div><div><label for="sys">On</label><select id="sys"><option value="linux">Linux</option><option value="win">Windows</option><option value="mac">Mac (Apple chip)</option></select></div></div><label for="lock">Or paste it here</label><textarea id="lock" spellcheck="false" autocomplete="off" placeholder="numpy==1.26.4"></textarea><p class="soft">Reads requirements.txt, the output of “pip freeze”, poetry.lock, uv.lock, pylock.toml and Pipfile.lock. The file is read in your browser and isn’t uploaded.</p><div id="result" aria-live="polite"></div></div>
<h2>The last version for each Python</h2><div class="scroll"><table><thead><tr><th scope="col">Package</th>{"".join(f'<th scope="col">Python {p}</th>' for p in ps)}</tr></thead><tbody>{"".join(f"<tr><th scope='row'>{pk(f)}</th>"+"".join(f"<td>{e(f['py'][p]['v'] or 'None')}</td>" for p in ps)+"</tr>" for f in show)}</tbody></table></div>
<ul>{"".join(f'<li><a href="/python-{k}/">Python {k}</a>: {cnt[k]:,} of {len(F):,} widely used packages have dropped it.</li>' for k in PAGES)}<li><a href="/python-3.15/">Python 3.15</a>: {len(X)} aren’t ready for it yet.</li></ul>
<h2>Look up a package</h2><ul class="names">{"".join(f"<li>{pk(KEY[x])}</li>" for x in TOP if x in KEY)}</ul><p><a href="/all/">All {len(F):,} packages</a></p>''',('pep440.js','check.js'))
    page('all',f'All {len(F):,} packages','Widely used Python packages, with their last release for each Python version.',f'<h1>All packages</h1><p class="lead">The {len(F):,} packages we follow, by name.</p><ul class="names">'+''.join(f'<li>{pk(f)}</li>' for f in sorted(F,key=lambda f:f['key']))+'</ul>')
    page('method','How we check packages against Python versions','Where the data comes from, how we tested it and what it can’t tell you.',f'''<h1>How this works</h1><ul><li>We follow {len(F):,} of the most downloaded packages, from the public list <a href="https://hugovk.github.io/top-pypi-packages/">Top PyPI Packages</a>. We left out some large families of near-identical packages, such as type stubs, and packages that have only preview releases.</li><li>For each release, PyPI holds the field <code>requires-python</code>, in which the author states the Python versions it is for. {say:,} of the packages have it in their newest release. pip follows it, and so do we.</li><li>Packages with compiled code also need a file made for your Python version and system, a “wheel”. We read those from the names of the files on PyPI, {FILES:,} in all. Without one, pip tries to build the package on your computer.</li><li>We look at the last release of each Python version ({", ".join(L.values())}), on 64-bit Windows, on Linux with Intel or AMD chips and glibc (so not Alpine), and on Macs with Apple chips.</li><li>Preview releases and withdrawn (“yanked”) ones are left out.</li><li>Security holes come from the public <a href="https://osv.dev/">OSV</a> database, for exactly the releases we name. “None listed” isn’t a guarantee.</li></ul>
<h2>How we tested it</h2><ul><li>We asked pip 26.1.2 which release it would take in 240 random cases of package, Python version and system. It gave our answer every time.</li><li>The checker compares version numbers in your browser. We compared that with Python’s own <code>packaging</code> library, for every Python rule we found and thousands of random ones. Two of {CHECKS} checks differed, both with the outdated spelling “c1” for a release candidate.</li><li>For 100 random pinned releases, we let pip try to fetch the files. The checker agreed, except about one preview release, which it now leaves unanswered.</li></ul>
<h2>What we don’t know</h2><p>The field is a statement, not a test: a package can allow a Python version and still break on it. An old release may also need older versions of other packages. The checker looks at each line of your file by itself, so let pip or your lock tool have the last word.</p>
<h2>Data</h2><p><a href="/data/packages.csv">packages.csv</a> has one line per package, <a href="/data/rules.json">rules.json</a> the rules and files of all releases. Free to use under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>: name “Tollward wheels” and link to this site. Read from PyPI on {nice(DAY)}.</p>''')
    tab=[dict(package=f['name'],newest=f['latest'],released=f['date'],requires_python=f['req'] or '',**{'python_'+p:f['py'][p]['v'] or '' for p in PY},**{f'{s}_wheel_{p}':(f['py'][p].get(s) or [0,''])[1] or '' for s in ('win','linux') for p in PY}) for f in F]
    with open(S+'/data/packages.csv','w',encoding='utf-8',newline='') as x: w=csv.DictWriter(x,tab[0].keys()); w.writeheader(); w.writerows(tab)
    shutil.copy(R+'/out/rules.json',S+'/data/rules.json')
    open(S+'/sitemap.xml','w',newline='\n').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{e(u)}</loc><lastmod>{DAY}</lastmod></url>' for u in URLS)+'</urlset>')
    open(S+'/robots.txt','w',newline='\n').write(f'User-agent: *\nAllow: /\n\nSitemap: {HOST}/sitemap.xml\n')
    print(len(F),'packages, state a rule',say,'worth indexing',good,cnt,'3.15 not ready',len(X),[(f['name'],w) for f,w in X[:8]],'urls',len(URLS))
FILES=762858; CHECKS='70,721'
if __name__=='__main__': build()
