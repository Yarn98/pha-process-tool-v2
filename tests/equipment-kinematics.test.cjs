const test=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const {createHash}=require('node:crypto');
const {runInNewContext}=require('node:vm');
const {rpm,cuts,sawCycle,travel,degrees}=require('../equipment-kinematics.js');
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,`${a} != ${b}`);
test('missing and corrupt rig metadata are distinct, and unavailable shader precompilation is recoverable',async()=>{
  const warnings=[],window={};
  runInNewContext(readFileSync(resolve(__dirname,'../machine-viewer.js'),'utf8'),{window,console:{warn:message=>warnings.push(message)}});
  const {prepareModel,warm}=window.PHAMachineViewer;
  const rig=raw=>({traverse(){},getObjectByName:()=>({userData:{pha_machine:raw}})});
  assert.equal(prepareModel(rig(undefined)),null);
  assert.throws(()=>prepareModel(rig('{bad')), {name:'SyntaxError'});
  assert.equal(prepareModel(rig('{"schema":"pha-machine-v1"}')).schema,'pha-machine-v1');
  await warm({renderer:{}},{});
  await warm({renderer:{compileAsync:async()=>{throw new Error('Driver fixture');}}},{});
  assert.equal(warnings.length,1);
});
test('the eight Unreal stills match their Blender sources, exports and web assets',()=>{
  const manifest=require('../assets/equipment/unreal/manifest.json');
  const exports=require('../output/unreal/exports.json');
  const sha=path=>createHash('sha256').update(readFileSync(resolve(__dirname,'..',path))).digest('hex');
  assert.equal(new Set(manifest.map(row=>row.kind)).size,8);
  for(const row of manifest){
    const fbx=exports.find(entry=>entry.kind===row.kind);
    assert.equal(sha(row.source),row.source_sha256,row.kind+' native source');
    assert.equal(sha(row.webp),row.webp_sha256,row.kind+' web image');
    assert.equal(fbx.source_sha256,row.source_sha256,row.kind+' exported source');
    assert.equal(fbx.fbx_sha256,row.fbx_sha256,row.kind+' rendered export');
  }
});
test('the web player has the same controls, camera presets and example values as the Blender line metadata',()=>{
  const source=readFileSync(resolve(__dirname,'../equipment-models.js'),'utf8');
  const models=JSON.parse(source.slice(source.indexOf('{'),source.lastIndexOf('}')+1));
  for(const kind of ['extrusion','sheet','castfilm','blownfilm','blowmolding','straw','compounding']){
    assert.deepEqual(models[kind],require(`../assets/equipment/${kind}-motion.json`),kind);
  }
});
test('m/min and millimetres round-trip through no-slip roll circumference',()=>{
  for(const speed of [0,.01,6,135])for(const diameter of [10,200,1000])near(rpm(speed,diameter)*Math.PI*diameter/1000,speed);
  near(rpm(6,200),30/Math.PI);
});
test('cutting rate is per strand or lane and accounts for the actual rotor edges',()=>{
  const pellet=require('../assets/equipment/compounding-motion.json');
  const straw=require('../assets/equipment/straw-motion.json');
  assert.equal(cuts(6,200),30);
  assert.equal(cuts(6,3)/4,500);
  assert.equal(cuts(6,3)/pellet.cut_edges,250);
  assert.equal(cuts(12,200)/straw.cut_edges,60);
  assert.equal(cuts(0,200),0);
});
test('tube length controls flying-saw cycles, independently of spindle speed',()=>{
  const {study,teaching,cuts_per_cycle}=require('../assets/equipment/extrusion-motion.json');
  assert.equal(teaching.rpm.cutter,undefined);
  assert.deepEqual(sawCycle(study.speed,study.pitch,cuts_per_cycle),{cyclesPerMinute:6,seconds:10});
  assert.deepEqual(sawCycle(6,500,1),{cyclesPerMinute:12,seconds:5});
  assert.deepEqual(sawCycle(6,1000,1),{cyclesPerMinute:6,seconds:10});
  assert.deepEqual(sawCycle(0,500,1),{cyclesPerMinute:0,seconds:null});
  for(const invalid of [0, '', null, NaN, Infinity, -1]){
    assert.equal(sawCycle(6,invalid,1),null);
    assert.equal(sawCycle(6,500,invalid),null);
  }
  assert.equal(sawCycle(-1,500,1),null);
});
test('travel uses seconds and rotation accounts for explicit slow display',()=>{
  assert.equal(travel(100,50),2);
  assert.equal(travel(0,50),0);
  assert.equal(degrees(30,2),360);
  assert.equal(degrees(30,2,.1),36);
});
test('missing, non-finite, negative and zero denominators cannot produce a result',()=>{
  for(const invalid of ['',null,undefined,NaN,Infinity,-1]){
    assert.equal(rpm(invalid,200),null);assert.equal(cuts(invalid,200),null);
    assert.equal(travel(100,invalid),null);assert.equal(degrees(invalid,2),null);
  }
  assert.equal(rpm(6,0),null);assert.equal(cuts(6,0),null);assert.equal(travel(100,0),null);assert.equal(degrees(30,1,0),null);
});
