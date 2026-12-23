const test=require('node:test');
const assert=require('node:assert/strict');
const {existsSync,readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const data=require('../equipment-trouble-data.js');
const kb=require('../data/troubleshooting_kb.json');
const root=resolve(__dirname,'..'),items=Array.isArray(kb)?kb:kb.items||kb.entries;
const kinds=['injection','extrusion','sheet','castfilm','blownfilm','blowmolding','compounding','straw'];
const pair=(value,label)=>{assert.equal(value.length,2,label);for(const text of value)assert.ok(typeof text==='string'&&text.trim(),label);};
test('every machine has at least two trouble examples with complete Korean and English guidance',()=>{
  assert.equal(new Set(data.scenarios.map(item=>item.id)).size,data.scenarios.length);
  for(const kind of kinds)assert.ok(data.forKind(kind).length>=2,kind);
  for(const item of data.scenarios){
    assert.ok(kinds.includes(item.kind),item.id);
    for(const key of ['title','symptom','assume'])pair(item[key],item.id+' '+key);
    assert.ok(item.checks.length>=2,item.id+' checks');item.checks.forEach(check=>pair(check,item.id+' check'));
    assert.equal(item.hmi.length,3,item.id);item.hmi.flat().forEach(text=>pair(text,item.id+' display'));
    for(const lever of item.levers){for(const key of ['label','why','watch'])pair(lever[key],item.id+' '+lever.key+' '+key);assert.ok([-1,0,1,'do'].includes(lever.fix),item.id+' '+lever.key);}
    assert.ok(Array.isArray(item.view.center)&&item.view.zoom>1&&Array.isArray(item.view.position),item.id+' view');
  }
});
test('each example cites a knowledge-base entry or its own source, a stop criterion and an existing picture',()=>{
  for(const item of data.scenarios){
    const entry=items.find(row=>row.id===item.kb);
    if(item.kb)assert.ok(entry,item.id+' cites '+item.kb);
    assert.ok(entry?.sources?.length||item.sources?.length,item.id+' source');
    assert.ok((entry?.stop_conditions&&entry?.stop_conditions_ko)||item.stop,item.id+' stop criterion');
    for(const source of item.sources||[])assert.match(source.url,/^https:\/\//);
    const picture=item.image===undefined?entry?.related_images?.[0]:item.image;
    if(picture)assert.ok(existsSync(resolve(root,picture)),item.id+' '+picture);
  }
});
test('moving one lever at a time in the stated direction always ends in a stable line',()=>{
  for(const item of data.scenarios){
    const levers={};let level=data.severity(item,levers);assert.equal(level,1,item.id);
    for(let guard=0,lever;(lever=data.nextLever(item,levers));guard++){
      assert.ok(guard<item.levers.length,item.id+' does not settle');
      levers[lever.key]=lever.fix==='do'?1:lever.fix;
      const after=data.severity(item,levers);assert.ok(after<level,item.id+' '+lever.key);level=after;
    }
    assert.ok(level<=.05,item.id+' ends at '+level);
  }
});
test('the wrong direction, or touching a lever that should rest, never improves the fault',()=>{
  for(const item of data.scenarios)for(const lever of item.levers){
    if(lever.fix==='do')continue;
    for(const value of lever.fix===0?[-1,1]:[-lever.fix])assert.ok(data.severity(item,{[lever.key]:value})>=1,item.id+' '+lever.key);
  }
});
test('guidance gives directions, not invented set points',()=>{
  // Numbers with process units would read as recommendations; the examples have no measured basis for them.
  const unit=/\d+(?:\.\d+)?\s*(?:°C|℃|bar|MPa|rpm|m\/min|kg\/h|초|분|sec|min\b|%)/i;
  for(const item of data.scenarios)for(const text of [item.title,item.symptom,item.assume,...item.checks,...item.hmi.flat(),...item.levers.flatMap(lever=>[lever.label,lever.why,lever.watch])].flat())
    assert.doesNotMatch(text,unit,item.id);
});
test('every example has a visible effect in the 3D module',()=>{
  const source=readFileSync(resolve(root,'equipment-trouble-fx.js'),'utf8'),block=source.slice(source.indexOf('const effects={'),source.indexOf('function web('));
  const ids=[...block.matchAll(/^    '?([a-z][a-z-]+)'?\(tool\)\{/gm)].map(match=>match[1]);
  assert.deepEqual([...ids].sort(),data.scenarios.map(item=>item.id).sort());
});
