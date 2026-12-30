/* Reads requirements.txt, pip freeze output, poetry.lock, uv.lock, pylock.toml or Pipfile.lock in the browser and lists what doesn't work on a Python version. Nothing is uploaded. */
(function (root) {
    'use strict';
    const P = typeof module === 'object' ? require('./pep440.js') : root.Pep440;
    const PY = ['3.7', '3.8', '3.9', '3.10', '3.11', '3.12', '3.13', '3.14', '3.15'], SYS = { win: ['nt', 'win32', 'Windows'], mac: ['posix', 'darwin', 'Darwin'], linux: ['posix', 'linux', 'Linux'] }, MACHINE = { win: 'AMD64', mac: 'arm64', linux: 'x86_64' };
    function norm(n) { return n.toLowerCase().replace(/[-_.]+/g, '-'); }
    /** Conditions such as python_version < "3.9" and sys_platform == "win32". What it doesn't know counts as true. */
    function marker(text, full, sys) {
        const t = text.match(/\(|\)|'[^']*'|"[^"]*"|===|==|!=|~=|<=|>=|<|>|[\w.]+/g) || []; let i = 0;
        const env = { python_version: full.split('.').slice(0, 2).join('.'), python_full_version: full, os_name: SYS[sys][0], sys_platform: SYS[sys][1], platform_system: SYS[sys][2], platform_machine: MACHINE[sys], implementation_name: 'cpython', platform_python_implementation: 'CPython' };
        const flip = { '<': '>', '>': '<', '<=': '>=', '>=': '<=' };
        function value(x) { return /^['"]/.test(x || '') ? { s: x.slice(1, -1) } : { name: x, s: env[x] }; }
        function atom() {
            if (t[i] === '(') { i++; const r = or(); i++; return r; }
            const a = value(t[i++]); let op = t[i++]; if (op === 'not') { op = 'not in'; i++; } const b = value(t[i++]);
            if (a.s === undefined || b.s === undefined) { return true; }
            if (op === 'in') { return b.s.split(/[\s,]+/).indexOf(a.s) >= 0 || (b.s.indexOf(a.s) >= 0 && !/^python/.test(a.name || '')); }
            if (op === 'not in') { return b.s.indexOf(a.s) < 0; }
            if (/^python_/.test(a.name || '')) { return P.satisfies(a.s, op + b.s) !== false; }
            if (/^python_/.test(b.name || '')) { return P.satisfies(b.s, (flip[op] || op) + a.s) !== false; }
            return op === '==' ? a.s === b.s : op === '!=' ? a.s !== b.s : true;
        }
        function and() { let r = atom(); while (t[i] === 'and') { i++; const x = atom(); r = r && x; } return r; }
        function or() { let r = and(); while (t[i] === 'or') { i++; const x = and(); r = r || x; } return r; }
        return t.length ? or() : true;
    }
    /** => {list: [{name, spec, pin, marker, rule}], own, skipped, error}. pin: exact version or null. */
    function read(text) {
        const list = [], out = { list: list, own: null, skipped: 0, error: '' }; text = text.replace(/\r/g, '');
        function add(name, spec, mark, rule) { const m = /^\s*={2,3}\s*([^\s,*]+)\s*$/.exec(spec || ''); list.push({ name: norm(name), shown: name, spec: (spec || '').trim(), pin: m ? m[1] : null, marker: mark || '', rule: rule || null }); }
        if (/^\s*\{/.test(text)) {
            let d; try { d = JSON.parse(text); } catch (e) { out.error = 'This can’t be read. Is it the whole file?'; return out; }
            if (!d.default && !d.develop) { out.error = 'This looks like another file. The checker reads requirements.txt, poetry.lock, uv.lock, pylock.toml and Pipfile.lock.'; return out; }
            [d.default, d.develop].forEach(function (g) { Object.keys(g || {}).forEach(function (n) { if (g[n].version) { add(n, g[n].version, g[n].markers); } else { out.skipped++; } }); }); return out;
        }
        if (/^\[\[packages?\]\]/m.test(text)) {
            const parts = text.split(/^\[\[packages?\]\]\s*$/m), q = function (s, k) { const m = new RegExp('^' + k + '\\s*=\\s*(?:"([^"]*)"|\'([^\']*)\')', 'm').exec(s); return m ? m[1] === undefined ? m[2] : m[1] : null; };
            out.own = q(parts[0], 'requires-python');
            const meta = /^\[metadata\]\s*$([\s\S]*)/m.exec(text); if (meta && !out.own) { out.own = q(meta[1], 'python-versions'); }
            parts.slice(1).forEach(function (s) {
                const n = q(s, 'name'), v = q(s, 'version'), src = /^source\s*=\s*\{\s*(\w+)/m.exec(s);
                if (n && v && !(src && src[1] !== 'registry')) { add(n, '==' + v, q(s, 'markers?'), q(s, 'python-versions') || q(s, 'requires-python')); } else { out.skipped++; }
            });
            return out;
        }
        if (/^\[(project|tool\.|build-system)/m.test(text)) { out.error = 'pyproject.toml holds only your direct packages. Use its lock file, or paste the output of “pip freeze”.'; return out; }
        text.replace(/\\\n/g, ' ').split('\n').forEach(function (line) {
            line = line.replace(/(^|\s)#.*$/, '').trim(); if (!line) { return; }
            if (/^-|:\/\/|^\.{0,2}\//.test(line)) { if (!/^-(-|i|f|r|c)/.test(line) || /^-r|^-c/.test(line)) { out.skipped++; } return; }
            line = line.replace(/\s+--\S.*$/, '');
            const m = /^([A-Za-z0-9](?:[\w.-]*[A-Za-z0-9])?)\s*(?:\[[^\]]*\])?\s*\(?((?:\s*(?:===|==|!=|~=|>=|<=|<|>)\s*[^\s,;)]+\s*,?)*)\)?\s*(?:;(.*))?$/.exec(line);
            if (m) { add(m[1], m[2], m[3]); } else { out.skipped++; }
        });
        if (!list.length) { out.error = 'No packages found. The checker reads requirements.txt, the output of “pip freeze”, poetry.lock, uv.lock, pylock.toml and Pipfile.lock.'; }
        return out;
    }
    /** On which Pythons does a file with this name work? => {win: '000111111', …} or null for a file that isn't a wheel */
    function runs(file) {
        const a = file.replace(/\.whl$/, '').split('-').slice(-3).map(function (x) { return x.toLowerCase().split('.'); }), out = {};
        const on = {
            win: function (x) { return x === 'win_amd64'; },
            mac: function (x) { const m = /^macosx_(\d+)_(\d+)_(arm64|universal2)$/.exec(x); return !!m && (+m[1] >= 11 ? +m[1] <= 15 && +m[2] === 0 : m[3] === 'universal2' && +m[1] === 10 && +m[2] >= 4 && +m[2] <= 16); },
            linux: function (x) { const m = /^manylinux_2_(\d+)_x86_64$/.exec(x); return m ? +m[1] >= 5 && +m[1] <= 39 : /^(manylinux(1|2010|2014)|linux)_x86_64$/.test(x); }
        };
        Object.keys(on).forEach(function (s) {
            out[s] = PY.map(function (p) {
                const m = +p.slice(2);
                return a[2].some(function (pl) { return pl === 'any' || on[s](pl); }) && a[0].some(function (i) { return a[1].some(function (abi) {
                    const c = /^cp3(\d+)$/.exec(i), y = /^py3(\d*)$/.exec(i), any = a[2].some(function (pl) { return pl !== 'any' && on[s](pl); });
                    if (abi === 'none') { return c ? +c[1] === m : !!y && (y[1] === '' || +y[1] <= m); }
                    if (!any || !c) { return false; }
                    return abi === 'abi3' ? +c[1] >= 2 && +c[1] <= m : +c[1] === m && abi === 'cp3' + m + (m < 8 ? 'm' : '');
                }); }) ? '1' : '0';
            }).join('');
        });
        return out;
    }
    /* rules of a package: [Python rule, files (one mask or three: win, mac, linux), has source, newest, oldest], newest first */
    function mask(r, sys) { return typeof r[1] === 'string' ? r[1] : r[1][['win', 'mac', 'linux'].indexOf(sys)]; }
    function state(r, full, sys) {
        if (P.satisfies(full, r[0]) === false) { return 'no'; }
        return mask(r, sys)[PY.indexOf(full.split('.').slice(0, 2).join('.'))] === '1' ? 'yes' : r[2] ? 'source' : 'nofile';
    }
    function find(rules, version) { return rules.find(function (r) { return P.compare(version, r[3]) <= 0 && P.compare(version, r[4]) >= 0; }) || null; }
    /** => {what: 'ok'|'no'|'source'|'nofile'|'range'|'unknown', rule, up, down} */
    function judge(p, rules, full, sys) {
        if (!rules) { return p.pin && p.rule && P.satisfies(full, p.rule) === false ? { what: 'no', rule: p.rule, unlisted: true } : { what: 'unknown' }; }
        const good = function (r) { return state(r, full, sys) === 'yes'; }, never = !rules.some(function (r) { return /1/.test(String(r[1])); }), works = never ? function (r) { return state(r, full, sys) === 'source'; } : good;
        if (p.pin) {
            const v = P.parse(p.pin); if (!v || v.pre || v.dev !== null) { return { what: 'unknown' }; }
            const r = find(rules, p.pin) || (p.rule ? [p.rule, '111111111', 1, p.pin, p.pin] : null); if (!r) { return { what: 'unknown' }; }
            const s = state(r, full, sys); if (s === 'yes') { return { what: 'ok' }; }
            let up = null, down = null;
            for (let i = rules.length - 1; i >= 0 && !up; i--) { if (P.compare(rules[i][4], p.pin) > 0 && works(rules[i])) { up = rules[i][4]; } }
            for (let i = 0; i < rules.length && !down; i++) { if (P.compare(rules[i][3], p.pin) < 0 && works(rules[i])) { down = rules[i][3]; } }
            return { what: s, rule: r[0], up: up, down: down };
        }
        const w = rules.filter(works); if (!w.length) { return { what: rules.some(function (r) { return state(r, full, sys) === 'source'; }) ? 'source' : 'range', newest: null }; }
        const lows = p.spec.split(',').filter(function (x) { return /^\s*(>=|>|~=|==)/.test(x); }).map(function (x) { return x.trim(); });
        const low = lows.find(function (x) { return P.satisfies(w[0][3], x.replace(/^~=\s*/, '>=').replace(/^==\s*(.*)\.\*$/, '>=$1')) === false; });
        return low ? { what: 'range', newest: w[0][3] } : { what: 'ok' };
    }
    function rulesOf(d) {
        const out = [];
        Object.keys(d.releases).filter(function (v) { const x = P.parse(v); return x && !x.pre && x.dev === null; }).sort(function (a, b) { return P.compare(b, a); }).forEach(function (v) {
            const fs = d.releases[v].filter(function (f) { return !f.yanked; }); if (!fs.length) { return; }
            const m = { win: 0, mac: 0, linux: 0 }, or = function (a, b) { return a ? a.split('').map(function (c, i) { return c === '1' || b[i] === '1' ? '1' : '0'; }).join('') : b; };
            Object.keys(m).forEach(function (s) { m[s] = '000000000'; });
            fs.forEach(function (f) { if (f.packagetype === 'bdist_wheel') { const r = runs(f.filename); Object.keys(m).forEach(function (s) { m[s] = or(m[s], r[s]); }); } });
            const k = [fs[0].requires_python || '', m.win === m.mac && m.win === m.linux ? m.win : [m.win, m.mac, m.linux], fs.some(function (f) { return f.packagetype === 'sdist'; }) ? 1 : 0], last = out[out.length - 1];
            if (last && JSON.stringify(last.slice(0, 3)) === JSON.stringify(k)) { last[4] = v; } else { out.push(k.concat([v, v])); }
        });
        return out;
    }
    if (typeof module === 'object') { module.exports = { read: read, judge: judge, runs: runs, rulesOf: rulesOf, marker: marker, norm: norm }; return; }

    const area = document.getElementById('lock'), file = document.getElementById('file'), pick = document.getElementById('py'), sys = document.getElementById('sys'), out = document.getElementById('result');
    let rules = null;
    function el(tag, text, cls) { const n = document.createElement(tag); if (text !== undefined) { n.textContent = text; } if (cls) { n.className = cls; } return n; }
    function many(n, w) { return n.toLocaleString('en-US') + ' ' + w + (n === 1 ? '' : 's'); }
    async function run() {
        const text = area.value; out.replaceChildren(); if (!text.trim()) { return; }
        const r = read(text); if (r.error) { out.append(el('p', r.error, 'fail')); return; }
        if (rules === null) { try { rules = await (await fetch('/data/rules.json')).json(); } catch (e) { out.append(el('p', 'The package data didn’t load. Please try again.', 'fail')); return; } }
        show(r);
    }
    function table(heads, rows) {
        const box = el('div', undefined, 'scroll'), t = el('table'), h = el('tr'), b = el('tbody');
        heads.forEach(function (x) { const th = el('th', x); th.scope = 'col'; h.append(th); }); t.append(el('thead')); t.tHead.append(h); t.append(b);
        rows.forEach(function (r) { const tr = el('tr'); r.forEach(function (c) { tr.append(c); }); b.append(tr); }); box.append(t); return box;
    }
    function nameCell(p) { const th = el('th'), a = el('a', p.shown); a.href = rules[p.name] && !rules[p.name].asked ? '/' + p.name + '/' : 'https://pypi.org/project/' + p.name + '/'; th.scope = 'row'; th.append(a); return th; }
    function show(r) {
        const full = pick.value, py = full.split('.').slice(0, 2).join('.'), s = sys.value, on = { win: 'Windows', mac: 'a Mac', linux: 'Linux' }[s];
        const used = r.list.filter(function (p) { return marker(p.marker, full, s); }), res = used.map(function (p) { return { p: p, j: judge(p, rules[p.name], full, s) }; });
        const of = function (w) { return res.filter(function (x) { return w.indexOf(x.j.what) >= 0; }); }, no = of(['no', 'nofile']), range = of(['range']), src = of(['source']), unk = of(['unknown']), bad = no.length + range.length;
        out.replaceChildren();
        out.append(el('h3', bad ? many(bad, 'package') + ' of ' + used.length.toLocaleString('en-US') + (bad === 1 ? ' doesn’t' : ' don’t') + ' work on Python ' + py : used.length === unk.length ? 'We don’t have these packages in our list' : 'No package rules out Python ' + py));
        if (r.own && P.satisfies(full, r.own) === false) { out.append(el('p', 'The project itself asks for Python ' + r.own + ', so it refuses it too.', 'warn')); }
        const cells = function (x) { return [nameCell(x.p), el('td', x.p.pin || x.p.spec || 'any'), el('td', x.j.what === 'no' ? 'Asks for Python ' + x.j.rule : x.j.what === 'nofile' ? 'Has no file for Python ' + py + ' on ' + on : 'Must be built from source'), el('td', x.j.up || '–', x.j.up ? 'clean' : 'soft'), el('td', x.j.down || '–', x.j.down ? '' : 'soft')]; }, heads = ['Package', 'Your version', 'Problem', 'First newer release that works', 'Last older release that works'];
        if (no.length) { out.append(table(heads, no.map(cells))); }
        if (range.length) { out.append(el('h3', 'Your rule leaves nothing to choose'), table(['Package', 'Your rule', 'Newest release that works on Python ' + py], range.map(function (x) { return [nameCell(x.p), el('td', x.p.spec || 'any'), el('td', x.j.newest || 'None')]; }))); }
        if (src.length) { out.append(el('h3', many(src.length, 'package') + ' without a ready-made file'), el('p', 'There’s no wheel of this version for Python ' + py + ' on ' + on + '. pip then tries to build it on your computer. That often fails without a compiler and the right libraries.'), table(heads, src.map(cells))); }
        if (!bad && !src.length && used.length > unk.length) { out.append(el('p', 'That’s what the packages state and which files exist. It’s no proof that everything runs: test before you switch.')); }
        const left = r.list.length - used.length; if (left) { out.append(el('p', 'Left out: ' + many(left, 'line') + ' whose condition doesn’t apply to Python ' + py + ' on ' + on + '.', 'soft')); }
        if (r.skipped) { out.append(el('p', 'Not checked: ' + many(r.skipped, 'entry').replace('entrys', 'entries') + ' without a PyPI version, such as links, local folders or other files.', 'soft')); }
        if (unk.length) {
            const names = Array.from(new Set(unk.map(function (x) { return x.p.name; }))), ask = names.filter(function (n) { return !rules[n]; }), line = el('p', 'Not checked: ' + unk.map(function (x) { return x.p.shown; }).slice(0, 12).join(', ') + (unk.length > 12 ? ' and ' + (unk.length - 12) + ' more' : '') + '.', 'soft'); out.append(line);
            if (ask.length) {
                const btn = el('button', 'Look up ' + many(ask.length, 'package') + ' at PyPI'); btn.type = 'button';
                btn.addEventListener('click', async function () {
                    btn.disabled = true; let i = 0, miss = 0;
                    for (const n of ask) { btn.textContent = 'Looking… ' + (++i) + ' of ' + ask.length; try { const q = await fetch('https://pypi.org/pypi/' + n + '/json'); if (q.ok) { rules[n] = rulesOf(await q.json()); rules[n].asked = true; } else { miss++; } } catch (e) { miss++; } }
                    show(r); if (miss) { out.append(el('p', many(miss, 'package') + ' couldn’t be found at PyPI, so probably private.', 'soft')); }
                });
                out.append(el('p', 'We know about 2,000 widely used packages. For the others your browser can ask PyPI, which then sees their names.', 'soft'), btn);
            }
        }
    }
    area.addEventListener('input', run); pick.addEventListener('change', run); sys.addEventListener('change', run);
    file.addEventListener('change', async function () { if (file.files[0]) { area.value = await file.files[0].text(); run(); } });
    area.addEventListener('dragover', function (e) { e.preventDefault(); });
    area.addEventListener('drop', async function (e) { const f = e.dataTransfer.files[0]; if (f) { e.preventDefault(); area.value = await f.text(); run(); } });
}(this));
