// The browser's file reading against the analysis (which uses Python's packaging library): every package, all release groups. node bin/test-runs.js
const fs=require('fs'),R=__dirname+'/..',C=require(R+'/static/check.js'),rules=JSON.parse(fs.readFileSync(R+'/out/rules.json')); let same=0,bad=[],files=0;
for(const n in rules){const d=JSON.parse(fs.readFileSync(`${R}/out/meta/${n}.json`)),rel={};for(const[v,q,,w,s]of d.releases){files+=w.length;rel[v]=w.map(f=>({filename:f,packagetype:'bdist_wheel',requires_python:q})).concat(s?[{filename:'x',packagetype:'sdist',requires_python:q}]:[]).concat([{filename:'x.egg',packagetype:'bdist_egg',requires_python:q}])}
const got=C.rulesOf({releases:rel});if(JSON.stringify(got)===JSON.stringify(rules[n]))same++;else{const i=got.findIndex((g,i)=>JSON.stringify(g)!==JSON.stringify(rules[n][i]));bad.push([n,got[i],rules[n][i]])}}
console.log(files,'files;',same,'packages the same, different',bad.length,JSON.stringify(bad.slice(0,8)));
