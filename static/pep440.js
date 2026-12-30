/* Python version numbers and rules (PEP 440), small. Checked against Python's own "packaging" library, see /method/. */
(function (root) {
    'use strict';
    const RE = /^\s*v?(?:(\d+)!)?(\d+(?:\.\d+)*)(?:[-_.]?(a|b|c|rc|alpha|beta|pre|preview)[-_.]?(\d*))?(?:-(\d+)|[-_.]?(post|rev|r)[-_.]?(\d*))?(?:[-_.]?(dev)[-_.]?(\d*))?(?:\+([a-z0-9]+(?:[-_.][a-z0-9]+)*))?\s*$/i;
    const cache = new Map();
    function parse(s) {
        if (cache.has(s)) { return cache.get(s); }
        const m = RE.exec(s); let v = null;
        if (m) {
            const pre = m[3] ? { a: 'a', alpha: 'a', b: 'b', beta: 'b' }[m[3].toLowerCase()] || 'rc' : null;
            v = { epoch: +(m[1] || 0), rel: m[2].split('.').map(Number), pre: pre ? [pre, +(m[4] || 0)] : null, post: m[5] !== undefined ? +m[5] : m[6] ? +(m[7] || 0) : null, dev: m[8] ? +(m[9] || 0) : null, local: m[10] ? m[10].toLowerCase().split(/[-_.]/) : null };
        }
        cache.set(s, v); return v;
    }
    function num(a, b) { return a < b ? -1 : a > b ? 1 : 0; }
    function rel(a, b) { for (let i = 0; i < Math.max(a.length, b.length); i++) { const c = num(a[i] || 0, b[i] || 0); if (c) { return c; } } return 0; }
    function preKey(v) { return v.pre ? ['a', 'b', 'rc'].indexOf(v.pre[0]) * 1e9 + v.pre[1] : v.post === null && v.dev !== null ? -1 : Infinity; }
    function local(a, b) {
        if (!a || !b) { return a ? 1 : b ? -1 : 0; }
        for (let i = 0; i < Math.max(a.length, b.length); i++) {
            if (a[i] === undefined || b[i] === undefined) { return a[i] === undefined ? -1 : 1; }
            const x = /^\d+$/.test(a[i]), y = /^\d+$/.test(b[i]), c = x && y ? num(+a[i], +b[i]) : x !== y ? (x ? 1 : -1) : num(a[i], b[i]);
            if (c) { return c; }
        }
        return 0;
    }
    function order(a, b, noLocal) {
        return num(a.epoch, b.epoch) || rel(a.rel, b.rel) || num(preKey(a), preKey(b)) || num(a.post === null ? -1 : a.post, b.post === null ? -1 : b.post) || num(a.dev === null ? Infinity : a.dev, b.dev === null ? Infinity : b.dev) || (noLocal ? 0 : local(a.local, b.local));
    }
    function compare(a, b) { return order(parse(a), parse(b)); }
    /** Does the release start with these numbers? (for ==1.2.* and ~=) */
    function starts(v, epoch, r) { return v.epoch === epoch && r.every(function (x, i) { return (v.rel[i] || 0) === x; }); }
    function one(v, op, text) {
        if (op === '===') { return null; }
        if (/\.\*$/.test(text)) {
            const p = parse(text.slice(0, -2)); if (!p || (op !== '==' && op !== '!=') || p.pre || p.post !== null || p.dev !== null || p.local) { return null; }
            const yes = starts(v, p.epoch, p.rel);
            return op === '==' ? yes : !yes;
        }
        const p = parse(text); if (!p) { return null; }
        if (op === '==' || op === '!=') { const same = order(v, p, !p.local) === 0; return op === '==' ? same : !same; }
        if (p.local) { return null; }
        const c = order(v, p, true), base = v.epoch === p.epoch && rel(v.rel, p.rel) === 0;
        if (op === '>=') { return c >= 0; }
        if (op === '<=') { return c <= 0; }
        if (op === '<') { return c < 0 && !(base && !(p.pre || p.dev !== null) && (p.post === null ? v.pre || v.dev !== null : v.post === p.post && v.dev !== null)); }
        if (op === '>') { return c > 0 && !(base && !p.pre && p.dev === null && p.post === null && v.post !== null); }
        if (op === '~=') { return p.rel.length < 2 ? null : c >= 0 && starts(v, p.epoch, p.rel.slice(0, -1)); }
        return null;
    }
    /** true, false, or null when the rule can't be read (pip then ignores a package's Python rule). */
    function satisfies(version, spec) {
        const v = parse(version); if (!v) { return null; }
        let all = true;
        for (const part of (spec || '').split(',')) {
            if (!part.trim()) { continue; }
            const m = /^\s*(===|==|!=|~=|>=|<=|<|>)\s*(\S+)\s*$/.exec(part); if (!m) { return null; }
            const r = one(v, m[1], m[2]); if (r === null) { return null; }
            all = all && r;
        }
        return all;
    }
    const api = { parse: parse, compare: compare, satisfies: satisfies };
    if (typeof module === 'object') { module.exports = api; } else { root.Pep440 = api; }
}(this));
