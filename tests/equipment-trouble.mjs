// Trouble examples on the running equipment: every scenario shows its defect, settles with the levers, and leaves the
// machine as it was. Usage: node tests/equipment-trouble.mjs [kind ...] (all kinds and the shared checks by default).
import {createServer} from 'node:http';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {resolve,relative,extname} from 'node:path';
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
const MODEL_READY_MS=90000;
const root=resolve(process.env.PHA_TEST_ROOT||'.'),out=resolve('output/playwright/equipment-trouble');
await mkdir(out,{recursive:true});
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.webp':'image/webp','.png':'image/png','.json':'application/json','.glb':'model/gltf-binary'};
const server=createServer(async(req,res)=>{try{const url=new URL(req.url,'http://localhost'),file=resolve(root,'.'+(url.pathname==='/'?'/index.html':decodeURIComponent(url.pathname)));if(relative(root,file).startsWith('..')){res.writeHead(403).end();return;}const body=await readFile(file);res.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream'}).end(body);}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin=`http://127.0.0.1:${server.address().port}`,browser=await chromium.launch({headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const gate=(await readFile(resolve(root,'index.html'),'utf8')).match(/const PASSWORD = ['"]([^'"]+)['"]/);assert.ok(gate);
const wanted=process.argv.slice(2),kinds=wanted.filter(name=>name!=='shared').length||wanted.length?wanted.filter(name=>name!=='shared'):['injection','extrusion','sheet','castfilm','blownfilm','blowmolding','compounding','straw'];
const shared=!wanted.length||wanted.includes('shared'),checks=[],errors=[];
async function open(context,setup){
  const page=await context.newPage();page.setDefaultTimeout(MODEL_READY_MS);   // software rendering can hold a click for a while
  page.on('pageerror',error=>errors.push(String(error)));
  page.on('console',message=>{if(/Shader Error|Trouble effect unavailable/.test(message.text()))errors.push(message.text().slice(0,600));});
  await page.route('https://tars-api.sorisem98.workers.dev/**',route=>route.fulfill({json:[]}));await setup?.(page);
  await page.goto(origin,{waitUntil:'load',timeout:60000});
  await page.fill('#passwordGateInput',gate[1]);await page.click('#passwordGateSubmit');return page;
}
const hostOf=(page,kind)=>page.locator(kind==='injection'?'#injectionMotion':`.tabpage.active [data-equipment-model="${kind}"]`);
async function settled(page,kind,state='ready'){
  await page.waitForFunction(([kind,state])=>document.querySelector(kind==='injection'?'#injectionMotion':`.tabpage.active [data-equipment-model="${kind}"]`)?.dataset.motionState===state,[kind,state],{timeout:MODEL_READY_MS});
  return hostOf(page,kind);
}
async function select(page,kind,state){
  if(['compounding','straw'].includes(kind))await page.evaluate(kind=>switchTab(kind),kind);
  else{await page.evaluate(()=>switchTab('proc'));await page.selectOption('#process',kind);}
  return settled(page,kind,state);
}
const trouble=page=>page.evaluate(()=>PHAEquipmentTrouble.getState());
const player=(page,kind)=>page.evaluate(kind=>{const s=kind==='injection'?__phaInjectionMotionTest():__phaEquipmentTest();return {zoom:s.camera.zoom,target:s.camera.target,mode:s.mode};},kind);
try{
  if(kinds.length){
    const context=await browser.newContext({viewport:{width:1280,height:1000},reducedMotion:'reduce',serviceWorkers:'block'}),page=await open(context);
    for(const kind of kinds){
      const host=await select(page,kind),before=await player(page,kind),toggle=host.locator('[data-mode="trouble"]'),panel=host.locator('.motion-trouble');
      assert.equal(await panel.isVisible(),false);await toggle.click();assert.equal(await panel.isVisible(),true);
      const ids=await panel.locator('[data-trouble-id]').evaluateAll(list=>list.map(node=>node.dataset.troubleId));
      assert.deepEqual(ids,await page.evaluate(kind=>PHAEquipmentTroubleData.forKind(kind).map(item=>item.id),kind));
      for(const id of ids){
        await panel.locator(`[data-trouble-id="${id}"]`).click();
        let state=await trouble(page);
        const view=await page.evaluate(id=>PHAEquipmentTroubleData.scenarios.find(item=>item.id===id).view,id),seen=await player(page,kind);
        assert.ok(Math.abs(seen.zoom/view.zoom-1)<.001&&seen.target.every((v,i)=>Math.abs(v-view.center[i])<.001),id+' is framed as authored '+JSON.stringify(seen));
        assert.equal(state.id,id);assert.equal(state.effect,true,id+' has a 3D effect');assert.equal(state.shown,1,id+' shows the full fault');
        assert.equal(await panel.locator('.trouble-state').getAttribute('data-tone'),'fault');
        await host.locator('.motion-viewport').screenshot({path:resolve(out,`${kind}-${id}.png`)});
        const levers=await panel.locator('[data-lever]').count();
        for(let i=0;i<levers&&await panel.locator('[data-trouble="next"]').isEnabled();i++)await panel.locator('[data-trouble="next"]').click();
        state=await trouble(page);
        assert.ok(state.shown<=.05,id+' settles');assert.equal(await panel.locator('.trouble-state').getAttribute('data-tone'),'stable');
        await panel.locator('[data-trouble="reset"]').click();assert.equal((await trouble(page)).shown,1);
      }
      const wrong=await page.evaluate(id=>{const lever=PHAEquipmentTroubleData.scenarios.find(item=>item.id===id).levers.find(item=>Math.abs(item.fix)===1);return lever&&[lever.key,-lever.fix];},ids.at(-1));
      if(wrong){
        const row=panel.locator(`[data-lever="${wrong[0]}"]`);await row.locator(`[data-lever-value="${wrong[1]}"]`).click();
        assert.ok((await trouble(page)).shown>1,'the wrong direction worsens '+ids.at(-1));assert.match(await row.getAttribute('class'),/is-wrong/);
      }
      await toggle.click();assert.equal(await panel.isVisible(),false);
      const closed=await trouble(page);assert.equal(closed.effect,false);assert.equal(closed.open,false);
      assert.equal((await player(page,kind)).mode,'cycle');
      await host.locator('select:is([data-eq="focus"],[data-motion="focus"])').selectOption('all');
      const after=await player(page,kind);assert.ok(Math.abs(after.zoom-before.zoom)<.01,kind+' normal view returns');
      checks.push(`${kind}: ${ids.join(', ')} show, settle lever by lever and clear away`);
    }
    await context.close();
  }
  if(shared){
    const context=await browser.newContext({viewport:{width:390,height:844},reducedMotion:'reduce',serviceWorkers:'block'}),page=await open(context);
    // From the written diagnosis to the machine and back.
    const kb=await page.evaluate(()=>PHAEquipmentTroubleData.scenarios.find(item=>item.id==='roll-sticking').kb);
    await page.evaluate(()=>switchTab('ts'));await page.locator(`[data-ts-tree="${kb}"]`).click();
    await page.locator('#tsDetail [data-trouble-example="roll-sticking"]').click();
    const host=await settled(page,'sheet'),panel=host.locator('.motion-trouble');
    await page.waitForFunction(()=>PHAEquipmentTrouble.getState()?.id==='roll-sticking'&&PHAEquipmentTrouble.getState().open);
    assert.equal(await panel.isVisible(),true);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'no sideways scroll on a phone');
    const small=await panel.locator('button:visible').evaluateAll(list=>list.filter(node=>node.getBoundingClientRect().height<43.5).map(node=>node.textContent));assert.deepEqual(small,[]);
    await panel.locator('.trouble-lever').first().locator('button').last().focus();await page.keyboard.press('Enter');
    assert.equal(await page.evaluate(()=>document.activeElement.dataset.leverValue!==undefined),true,'focus stays on the lever');
    await page.screenshot({path:resolve(out,'mobile-ko.png')});
    // The study and manual modes take over from an example.
    await host.locator('[data-mode="manual"]').click();assert.equal((await trouble(page)).open,false);await host.locator('[data-mode="manual"]').click();
    await host.locator('[data-mode="trouble"]').click();
    // A filter left on the symptom page must not hide the entry.
    await page.evaluate(()=>{document.getElementById('tsSearch').value='zzz';renderTS();});
    await panel.locator('[data-trouble="kb"]').click();
    assert.equal(await page.locator(`#tsTree [data-ts-tree="${kb}"]`).getAttribute('aria-pressed'),'true');
    assert.equal(await page.locator(`#tsDetail [data-ts-open="${kb}"]`).first().isVisible(),true);
    await context.close();
    checks.push('Diagnosis tab opens the example on its machine and back; phone layout, focus and mode changes hold');
    const plain=await browser.newContext({viewport:{width:1280,height:900},reducedMotion:'reduce',serviceWorkers:'block'});
    const fallback=await open(plain,page=>page.route('**/*-motion.glb*',route=>route.abort())),flat=await select(fallback,'castfilm','fallback');
    await flat.locator('[data-mode="trouble"]').click();await flat.locator('[data-trouble="next"]').click();
    const state=await trouble(fallback);assert.equal(state.open,true);assert.ok(state.target<1);assert.equal(state.effect,false);
    checks.push('Without 3D the written example still answers its levers');
    const bare=await open(plain,page=>page.route('**/equipment/studio/**',route=>route.abort())),stage=await select(bare,'extrusion');
    await stage.locator('[data-mode="trouble"]').click();assert.equal((await trouble(bare)).effect,true);
    checks.push('Without the hall images the plain studio keeps the machine and its examples');
    await bare.evaluate(()=>setLanguage('en'));await settled(bare,'extrusion');
    const english=await bare.locator('.tabpage.active .motion-trouble').innerText();assert.doesNotMatch(english,/[가-힣]/);assert.match(english,/Operating levers/i);
    checks.push('English guidance carries no Korean text');await plain.close();
  }
  assert.deepEqual(errors,[]);
  await writeFile(resolve(out,wanted.length?`report-${wanted.join('-')}.json`:'report.json'),JSON.stringify({ok:true,checks},null,2)+'\n');
  console.log('EQUIPMENT_TROUBLE_OK',checks.length,JSON.stringify(checks));
}finally{await browser.close();server.close();}
