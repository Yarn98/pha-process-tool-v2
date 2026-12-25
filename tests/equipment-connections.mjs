/* Targeted connection regressions beyond the existing full motion suites. */
import {createServer} from 'node:http';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {resolve,relative,extname} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
// Real-scale GLBs (up to ~4 MB) load and compile slowly on software WebGL; 30 s was intermittently tight.
const MODEL_READY_MS=90000;

const root=resolve(process.env.PHA_TEST_ROOT||'.');
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.webp':'image/webp','.png':'image/png','.json':'application/json','.glb':'model/gltf-binary'};
const server=createServer(async(req,res)=>{try{const url=new URL(req.url,'http://localhost'),file=resolve(root,'.'+decodeURIComponent(url.pathname==='/'?'/index.html':url.pathname));if(relative(root,file).startsWith('..')){res.writeHead(403).end();return;}res.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream','Cache-Control':'no-store'}).end(await readFile(file));}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin=`http://127.0.0.1:${server.address().port}`;
const browser=await chromium.launch({headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const html=await readFile(resolve(root,'index.html'),'utf8'),gate=html.match(/const PASSWORD = ['"]([^'"]+)['"]/);assert.ok(gate);
const checks=[],errors=[];
async function check(name,run){try{const evidence=await run();checks.push({name,status:'passed',evidence});console.log('PASS',name);}catch(error){checks.push({name,status:'failed',error:error.message});console.log('FAIL',name,error.message);}}
async function select(page,kind){
  if(['compounding','straw'].includes(kind))await page.evaluate(k=>switchTab(k),kind);
  else{await page.evaluate(()=>switchTab('proc'));await page.selectOption('#process',kind);}
  const panel=page.locator(kind==='injection'?'#injectionMotion':`.tabpage.active [data-equipment-model="${kind}"]`);
  await panel.waitFor();await page.waitForFunction(kind=>document.querySelector(kind==='injection'?'#injectionMotion':`.tabpage.active [data-equipment-model="${kind}"]`)?.dataset.motionState==='ready',kind,{timeout:MODEL_READY_MS});
  await panel.evaluate(el=>el.scrollIntoView({block:'nearest',behavior:'instant'}));
  if(await panel.getAttribute('data-motion-mode')!=='study')await panel.locator('[data-mode="study"]').click();
  return panel;
}
const snapshot=(page,kind)=>page.evaluate(k=>k==='injection'?__phaInjectionMotionTest():__phaEquipmentTest(),kind);
async function fields(panel,values){for(const [key,value] of Object.entries(values)){const input=panel.locator(`[data-study-input="${key}"]`);if(key==='scale')await input.selectOption(String(value));else await input.fill(String(value));}}
try{
  const context=await browser.newContext({viewport:{width:1440,height:1100},reducedMotion:'reduce',serviceWorkers:'block'}),page=await context.newPage();
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://tars-api.sorisem98.workers.dev/api/grades',r=>r.fulfill({json:[]}));
  await page.goto(origin,{waitUntil:'networkidle'});await page.fill('#passwordGateInput',gate[1]);await page.click('#passwordGateSubmit');
  await check('Tube extrusion checkpoints, cut plane and flying-saw cycle stay aligned',async()=>{
    const panel=await select(page,'extrusion'),machine=()=>snapshot(page,'extrusion');
    const step=page.locator('.atlas-step[data-step="3"]');
    assert.match(await step.textContent(),/절단·배출/);
    await step.click();
    const atCut=await machine();
    assert.equal(atCut.focus,'saw');assert.equal(atCut.phase,3);
    assert.ok(Math.abs(atCut.time-2)<.001);
    assert.match(await page.locator('.atlas-explanation').innerText(),/플라잉 톱/);
    assert.doesNotMatch(await page.locator('#processAtlas').innerText(),/펠릿 절단/);
    const sawX=s=>s.nodes.cutter.find(n=>n.name==='SawCarriage').world[0];
    const tubeEnd=s=>s.nodes.feed[0].world[0]+.8*s.nodes.feed[0].scale[0];
    const rear=s=>s.nodes.flow.find(n=>n.name==='CutPiece00').world[0]-.248;
    assert.ok(Math.abs(sawX(atCut)-4.1)<1e-5);
    assert.ok(Math.abs(tubeEnd(atCut)+.002-sawX(atCut))<1e-5);
    assert.ok(Math.abs(rear(atCut)-.002-sawX(atCut))<1e-5);
    await panel.locator('[data-study-drive]').selectOption('cutter');
    assert.match(await panel.locator('.study-result').innerText(),/6\.00 회\/분.*10\.00 초\/회/);
    assert.doesNotMatch(await panel.locator('.study-result').innerText(),/rpm|°/);
    const viewer=page.locator('.atlas-visual');
    await viewer.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}));
    await mkdir(resolve('output/playwright/equipment-study'),{recursive:true});
    await viewer.screenshot({path:resolve('output/playwright/equipment-study/extrusion-saw-ko.png'),animations:'disabled'});
    await fields(panel,{speed:6,pitch:50,scale:1});
    await panel.locator('[data-study-run]').click();
    const a=await machine();
    await page.waitForFunction(t=>PHAEquipmentMotion.getState().study.elapsed>t+.15,a.study.elapsed);
    await panel.locator('[data-eq="focus"]').selectOption('finish');
    const b=await machine();
    assert.equal(b.mode,'study');assert.equal(b.studyPlaying,true);
    assert.equal(b.study.cyclesPerMinute,120);assert.equal(b.study.seconds,.5);
    assert.ok(Math.abs(b.study.cycles-2*b.study.elapsed)<1e-6);
    assert.ok(Math.abs(rear(b)-tubeEnd(b)-.004)<1e-5);
    for(const [group,nodes] of Object.entries(a.nodes)){
      if(['cutter','flow','feed'].includes(group))continue;
      assert.deepEqual(b.nodes[group],nodes,group+' must stay paused during saw study');
    }
    await fields(panel,{speed:0});await panel.locator('[data-study-run]').click();
    const zero=await machine();
    assert.equal(zero.studyPlaying,false);assert.equal(zero.study.cycles,0);
    assert.ok(Math.abs(sawX(zero)-4)<1e-5);
    await fields(panel,{speed:1000,pitch:.1});
    assert.match(await panel.locator('.study-result').innerText(),/0\.00000600 초\/회/);
    await fields(panel,{pitch:0});
    assert.equal(await panel.locator('[data-study-input="pitch"]').getAttribute('aria-invalid'),'true');
    assert.equal(await panel.locator('[data-study-run]').isDisabled(),true);
    await panel.locator('[data-study-reset]').click();
    assert.equal(await panel.locator('[data-study-input="pitch"]').inputValue(),'500');
    assert.equal(await panel.locator('[data-study-input="speed"]').inputValue(),'3');
    await page.evaluate(()=>setLanguage('en'));
    const translated=await select(page,'extrusion');
    assert.match(await translated.locator('.study-result').innerText(),/6\.00 cuts\/min.*10\.00 s\/cut/);
    assert.match(await translated.locator('[data-study-field="pitch"]').innerText(),/Tube cut length/);
    await page.setViewportSize({width:390,height:844});
    await step.click();
    await translated.locator('[data-study-input="pitch"]').focus();
    await translated.locator('[data-study-input="pitch"]').evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}));
    await page.waitForFunction(()=>{
      const host=document.querySelector('#processEquipmentMotion'),model=host.querySelector('.motion-viewport').getBoundingClientRect(),
        bar=host.querySelector('.motion-modes').getBoundingClientRect(),input=host.querySelector('[data-study-input="pitch"]').getBoundingClientRect();
      return bar.top>=0&&Math.abs(bar.bottom-model.top)<2&&model.bottom<input.top&&input.bottom<innerHeight;
    });
    await page.screenshot({path:resolve('output/playwright/equipment-study/extrusion-saw-mobile-en.png'),animations:'disabled'});
    await page.setViewportSize({width:1440,height:1100});
    await page.evaluate(()=>setLanguage('ko'));
    return {cutSeconds:atCut.time,cutPositionM:sawX(atCut),cutsPerMinute:b.study.cyclesPerMinute,zeroStopped:true};
  });
  await check('Roll and winder input drafts are independent, including a cleared diameter',async()=>{
    for(const [kind,key,diameter,wound] of [['castfilm','roll',400,200],['blownfilm','haul',100,150],['sheet','roll',250,250]]){
      const panel=await select(page,kind),drive=panel.locator('[data-study-drive]'),field=panel.locator('[data-study-input="diameter"]');
      assert.equal(await panel.locator('[data-study-run]').isEnabled(),true,kind+' fractional screw RPM');
      await drive.selectOption(key);assert.equal(await field.inputValue(),String(diameter));
      await field.fill('');await drive.selectOption('winder');assert.equal(await field.inputValue(),String(wound));
      await field.fill('222');await drive.selectOption(key);assert.equal(await field.inputValue(),'');
      await panel.locator('[data-study-reset]').click();assert.equal(await field.inputValue(),String(diameter));
      await drive.selectOption('winder');assert.equal(await field.inputValue(),'222');
    }
  });
  const drives={extrusion:['haul'],compounding:['haul','cutter'],sheet:['roll','winder'],castfilm:['winder'],blownfilm:['haul','winder']};
  await check('Previously untested roll, haul and winder selections affect real GLB nodes only',async()=>{
    const cases=[];
    for(const [kind,mechanisms] of Object.entries(drives)){
      const panel=await select(page,kind);
      for(const drive of mechanisms){
        await panel.locator('[data-study-drive]').selectOption(drive);
        await fields(panel,drive==='cutter'?{speed:6,pitch:50,scale:1}:{speed:6,diameter:200,scale:1});await panel.locator('[data-study-run]').click();
        const a=await snapshot(page,kind);
        await page.waitForFunction(elapsed=>PHAEquipmentMotion.getState().study.elapsed>elapsed+.15,a.study.elapsed);
        await panel.locator('[data-study-stop]').click();const b=await snapshot(page,kind);
        assert(b.nodes[drive]?.length,kind+' '+drive+' has no mechanism nodes');
        assert.notDeepEqual(b.nodes[drive],a.nodes[drive],kind+' '+drive+' did not move');
        for(const [group,nodes] of Object.entries(a.nodes))if(group!==drive)assert.deepEqual(b.nodes[group],nodes,kind+' '+drive+' also moved '+group);
        cases.push({kind,drive,rpm:b.study.rpm,elapsed:b.study.elapsed});
      }
    }
    return cases;
  });
  await check('Invalid active study input clears output, stops nodes and remains invalid after locale remount',async()=>{
    const panel=await select(page,'castfilm');await panel.locator('[data-study-drive]').selectOption('winder');
    await fields(panel,{speed:6,diameter:200,scale:1});await panel.locator('[data-study-run]').click();
    await page.waitForFunction(()=>PHAEquipmentMotion.getState().study?.elapsed>.1);
    await fields(panel,{diameter:''});assert.equal(await panel.locator('[data-study-run]').isDisabled(),true);
    assert.doesNotMatch(await panel.locator('.study-result').textContent(),/rpm|°\/s/);
    const held=(await snapshot(page,'castfilm')).nodes;await page.waitForTimeout(150);assert.deepEqual((await snapshot(page,'castfilm')).nodes,held);
    await page.evaluate(()=>setLanguage('en'));const translated=await select(page,'castfilm');
    assert.equal(await translated.locator('[data-study-input="diameter"]').inputValue(),'');
    assert.equal(await translated.locator('[data-study-run]').isDisabled(),true);
    assert.match(await translated.locator('.study-result').textContent(),/Check the input range/);
    await fields(translated,{diameter:200});assert.equal(await translated.locator('[data-study-run]').isDisabled(),false);
    return {invalidOutputCleared:true,motionStopped:true,blankInputRetained:true};
  });
  await check('Injection and blow-molding travel reject invalid velocity without retaining completed output',async()=>{
    for(const kind of ['injection','blowmolding']){
      const panel=await select(page,kind);await panel.locator('[data-study-drive]').selectOption('travel');
      await fields(panel,{stroke:10,velocity:20,scale:1});assert.match(await panel.locator('.study-result').textContent(),/0\.500 s/);
      await fields(panel,{velocity:0});assert.equal(await panel.locator('[data-study-run]').isDisabled(),true);assert.doesNotMatch(await panel.locator('.study-result').textContent(),/0\.500 s/);
      await fields(panel,{velocity:20});
    }
  });
  await check('Calculated motion suspends when the main tab becomes inactive',async()=>{
    const panel=await select(page,'straw');await panel.locator('[data-study-drive]').selectOption('cutter');await fields(panel,{speed:6,pitch:200,scale:1});
    await panel.locator('[data-study-run]').click();await page.waitForFunction(()=>PHAEquipmentMotion.getState().study?.elapsed>.1);
    await page.evaluate(()=>switchTab('calc'));const a=await snapshot(page,'straw');await page.waitForTimeout(150);const b=await snapshot(page,'straw');
    assert.equal(b.frames,a.frames);assert.equal(b.studyPlaying,false);assert.equal(b.visible,false);
    return {framesHeld:true,studyPlaying:false};
  });
  await check('Straw residence calculator clears stale results on edits and preserves inputs across locale',async()=>{
    await page.evaluate(()=>{switchTab('straw');setLanguage('ko');});await page.locator('#sg-tcrit').fill('20');await page.locator('#sg-calc').click();
    assert.equal(await page.locator('#sg-result .calc-result').count(),1);const original=await page.locator('#sg-result').textContent();
    await page.locator('#sg-tcrit').fill('');
    assert.equal(await page.locator('#sg-result .calc-result').count(),0,'Old production output remains after a required input was erased');
    await page.locator('#sg-tcrit').fill('20');await page.locator('#sg-calc').click();await page.locator('#sg-lw').fill('10');
    assert.equal(await page.locator('#sg-result .calc-result').count(),0,'Old result remains after a valid input changed');
    await page.evaluate(()=>setLanguage('en'));assert.equal(await page.locator('#sg-tcrit').inputValue(),'20');assert.equal(await page.locator('#sg-lw').inputValue(),'10');
    assert.equal(await page.locator('#sg-result .calc-result').count(),0);await page.locator('#sg-calc').click();assert.notEqual(await page.locator('#sg-result').textContent(),original);
    return {invalidEditClears:true,validEditClears:true,localeKeepsInputs:true};
  });
  await check('Compounding and straw pages show one of three tabs and keep it across the other guide and a language switch',async()=>{
    const open=id=>page.evaluate(id=>[...document.getElementById(id).querySelectorAll(':scope>[role=tabpanel]')].filter(panel=>!panel.hidden).map(panel=>panel.id),id);
    const tab=(guide,id)=>page.locator(`#${guide} .page-tabs [aria-controls="${id}"]`);
    await page.evaluate(()=>switchTab('compounding'));assert.equal(await page.locator('#compounding .page-tabs [role=tab]').count(),3);
    await tab('compounding','cg-reference').click();assert.deepEqual(await open('compounding'),['cg-reference']);
    await page.evaluate(()=>switchTab('straw'));assert.equal(await page.locator('#straw .page-tabs [role=tab]').count(),3);
    await tab('straw','straw-source').click();assert.deepEqual(await open('straw'),['straw-source']);
    await page.evaluate(()=>{setLanguage(LANG==='ko'?'en':'ko');switchTab('compounding');});
    assert.deepEqual([await open('compounding'),await open('straw')],[['cg-reference'],['straw-source']]);
    assert.equal(await tab('compounding','cg-reference').getAttribute('aria-selected'),'true');
    return {compoundingTab:'cg-reference',strawTab:'straw-source'};
  });
  await check('Straw checkpoints follow a click on their text and survive a language switch',async()=>{
    await page.evaluate(()=>switchTab('straw'));await page.locator('#straw [aria-controls="straw-checks"]').click();
    await page.locator('#straw-cl-ck0 label').click();await page.locator('#straw-cb-ck5').click();
    const checked=()=>page.evaluate(()=>[...document.querySelectorAll('#straw .checklist-checkbox')].filter(box=>box.checked).map(box=>box.id));
    assert.deepEqual(await checked(),['straw-cb-ck0','straw-cb-ck5']);
    await page.evaluate(()=>setLanguage(LANG==='ko'?'en':'ko'));assert.deepEqual(await checked(),['straw-cb-ck0','straw-cb-ck5'],'saved checkpoints are lost on re-render');
    return {textToggles:true,saved:true};
  });
  await page.evaluate(()=>switchTab('ts'));
  const entry=await page.evaluate(()=>PHATroubleVisualData.entries.find(e=>e.cases.length>1&&e.equipment));
  await check('Keyboard focus remains on the selected troubleshooting case after rerender',async()=>{
    await page.evaluate(id=>PHATroubleVisuals.open(id,{tab:'model'}),entry.kb_id);await page.waitForFunction(()=>PHATroubleVisuals.getState()?.modelState==='ready');
    await page.locator('[data-ts-case="1"]').click();await page.waitForFunction(()=>PHATroubleVisuals.getState()?.modelState==='ready');
    const active=await page.evaluate(()=>({tag:document.activeElement.tagName,id:document.activeElement.id,selected:document.activeElement.dataset.tsCase}));
    assert.equal(active.selected,'1','Selected case lost focus: '+JSON.stringify(active));return active;
  });
  await check('Keyboard focus remains on equipment scope after switching from defect geometry',async()=>{
    await page.locator('[data-ts-context="true"]').click();await page.waitForFunction(()=>PHATroubleVisuals.getState()?.modelState==='ready');
    const active=await page.evaluate(()=>({tag:document.activeElement.tagName,id:document.activeElement.id,selected:document.activeElement.dataset.tsContext}));
    assert.equal(active.selected,'true','Equipment-scope button lost focus: '+JSON.stringify(active));return active;
  });
  await check('Troubleshooting animation pauses and closes when leaving its main tab',async()=>{
    await page.locator('[data-ts-play]').click();await page.waitForFunction(()=>PHATroubleVisuals.getState()?.playing);
    await page.evaluate(()=>switchTab('calc'));await page.waitForFunction(()=>PHATroubleVisuals.getState()===null);
    assert.equal(await page.locator('#tsVisualDialog canvas').count(),0);return {dialogDisposed:true};
  });
  await context.close();
  checks.push({name:'No uncaught browser errors',status:errors.length?'failed':'passed',errors});
}finally{
  await browser.close();server.close();
  const files=['equipment-study.js','equipment-kinematics.js','equipment-motion.js','equipment-models.js','machine-viewer.js','process-atlas.js','process-atlas.css','assets/equipment/extrusion-motion.glb','injection-motion.js','troubleshooting-visuals.js','straw-guide.js'],hashes={};
  for(const file of files){
    const raw=await readFile(resolve(root,file));
    const canonical=file.endsWith('.glb')?raw:raw.toString('utf8').replace(/\r\n?/g,'\n');
    hashes[file]=createHash('sha256').update(canonical).digest('hex');
  }
  const report={status:checks.some(c=>c.status==='failed')?'failed':'passed',root:relative(resolve('.'),root)||'.',checks,source_sha256:hashes,
    hash_basis:'UTF-8 text normalized to LF, binary GLB bytes unchanged.',
    scope:'Supplementary browser checks for teaching geometry, equipment controls and tab connections. Isolated browser storage. No process solver acceptance or production claim.'};
  await writeFile(resolve('docs/verification/equipment-connections.json'),JSON.stringify(report,null,2)+'\n');
  if(report.status==='failed')process.exitCode=1;
  console.log('EQUIPMENT_CONNECTIONS',report.status,checks.length);
}
