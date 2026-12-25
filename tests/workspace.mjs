/* Keyboard, saved history, responsive layout and find/navigation coverage. */
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { relative, resolve, extname } from 'node:path';
import { chromium } from 'playwright';
import { openView } from './support/open-view.mjs';
import assert from 'node:assert/strict';

const root = resolve(process.env.PHA_TEST_ROOT || '.');
const out = resolve('output/playwright/workspace');
const mime = {'.js':'text/javascript','.css':'text/css','.html':'text/html','.png':'image/png',
  '.webp':'image/webp','.svg':'image/svg+xml','.glb':'model/gltf-binary','.json':'application/json'};
const server = createServer(async (req, res) => {
  try {
    const path = new URL(req.url,'http://localhost').pathname;
    const file = resolve(root, '.'+(path === '/' ? '/index.html' : decodeURIComponent(path)));
    if (relative(root,file).startsWith('..')) return res.writeHead(403).end();
    const bytes = await readFile(file);
    res.writeHead(200,{'Content-Type':mime[extname(file)] || 'application/octet-stream'}).end(bytes);
  } catch { res.writeHead(404).end(); }
});
await mkdir(out,{recursive:true});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
const browser=await chromium.launch({headless:true});
const checks=[], errors=[], views=[];
const passed = name => { checks.push(name); console.log('PASS',name); };
const page=await browser.newPage({viewport:{width:1440,height:900},serviceWorkers:'block',reducedMotion:'reduce'});
const active=()=>page.evaluate(()=>document.activeElement.id);
const shot=async name=>page.screenshot({path:resolve(out,name+'.png'),animations:'disabled'});
const go = async id => page.click('#workNav [data-jump="'+id+'"]');
const atTop=async()=>page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
const locale=async lang=>page.click('[data-lang-choice="'+lang+'"]');
page.on('pageerror', e=>errors.push(e.message));
page.setDefaultTimeout(20000);
try {
  await page.route('https://**',route=>route.request().url().endsWith('/api/grades') ? route.fulfill({json:[]}) : route.abort());
  const html=await readFile(resolve(root,'index.html'),'utf8');
  await page.goto('http://127.0.0.1:'+server.address().port,{waitUntil:'load'});
  await page.keyboard.press('Control+k');
  assert.equal(await page.isVisible('#quickFind'),false);
  await page.fill('#passwordGateInput',html.match(/const PASSWORD = ['"]([^'"]+)['"]/)[1]);
  await page.click('#passwordGateSubmit');
  await page.waitForSelector('#passwordGate',{state:'hidden'});
  await page.waitForFunction(()=>document.querySelector('#injectionMotion')?.dataset.motionState==='ready');
  assert.equal(await page.inputValue('#grade'),'CA1180P');
  for (const lang of ['ko','en']) {
    await locale(lang);
    for (const [width,height] of [[1440,900],[1280,800],[1024,768],[900,800],[768,900],[390,844],[320,720]]) {
      await page.setViewportSize({width,height});
      // Wait for media queries and the chart/canvas ResizeObservers to reflow after the resize.
      await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
      await atTop();
      const info=await page.evaluate(()=>{
        const first=document.querySelector('#dynamicFields input').getBoundingClientRect();
        const nav=[...document.querySelectorAll('#workNav [data-jump]')].map(el=>el.getBoundingClientRect());
        const containers=['.container','.main','#proc','#entry','#selection','#workNav','.tars-masthead-inner','#dynamicFields','#processAtlas'];
        const overflow=containers.filter(sel=>{const el=document.querySelector(sel);return el.scrollWidth>el.clientWidth+2;});
        const visible=document.elementFromPoint(first.x+10,first.y+10)?.id;
        return {lang:document.documentElement.lang,width:innerWidth,first:Math.round(first.y),bottom:Math.round(first.bottom),
          controls:nav.every((r,i)=>r.width>=44&&r.height>=40&&(i===0||r.left>=nav[i-1].right-0.5)),overflow,visible};
      });
      assert.deepEqual(info.overflow,[],lang+' '+width);
      assert.ok(info.controls && info.bottom<=height-68 && info.visible==='f_barrel1',JSON.stringify(info));
      views.push(info);
    }
  }
  passed('First setpoint and section controls visible in both languages across 14 viewports');
  await page.setViewportSize({width:1440,height:900});
  await locale('ko');
  await page.fill('#f_nozzle','180');
  await page.keyboard.press('Enter');assert.equal(await active(),'f_mold');
  await page.keyboard.press('Shift+Enter');assert.equal(await active(),'f_nozzle');
  await page.fill('#f_mold','41');
  await page.fill('#f_barrel1','171');
  assert.match(await page.innerText('#entryCount'),/3 \/ 16/);
  assert.match(await page.innerText('#f_mold_state'),/범위 밖/);
  assert.match(await page.innerText('#f_nozzle_state'),/범위 안/);
  assert.equal(await page.getAttribute('#f_barrel1','aria-invalid'),'false');
  assert.match(await page.innerText('#f_barrel1_source'),/미확인/);
  await page.click('#nextOutside');assert.equal(await active(),'f_mold');
  await page.click('#referenceOnly');
  assert.equal(await page.locator('#dynamicFields input:visible').count(),3);
  assert.equal(await page.inputValue('#f_barrel1'),'171');
  await page.click('#nextEmpty');assert.equal(await active(),'f_packTime');
  passed('Enter and Shift+Enter, source-only filter, next blank and review jumps keep typed values');
  await page.keyboard.press('Control+k');
  await page.fill('#findQuery','barrel 1');
  assert.equal(await page.locator('#findResults button').count(),1);
  await page.keyboard.press('ArrowDown');await page.keyboard.press('Enter');
  assert.equal(await active(),'f_barrel1');
  assert.equal(await page.getAttribute('#referenceOnly','aria-pressed'),'false');
  await page.click('#findOpen');await page.fill('#findQuery','zzzzz');
  assert.equal(await page.locator('#findResults button').count(),0);
  await page.keyboard.press('Escape');assert.equal(await active(),'findOpen');
  await page.click('#findOpen');await page.fill('#findQuery','온도');await shot('find-ko');
  await page.keyboard.press('Escape');await atTop();
  await page.waitForFunction(()=>document.querySelector('#injectionMotion')?.dataset.motionState==='ready');
  await shot('desktop-ko');
  passed('Quick find respects the lock, Korean and English keywords, no matches, keyboard navigation and focus recovery');
  await page.setViewportSize({width:390,height:844});await atTop();await shot('mobile-ko');
  for (const [link,sel] of [['processAtlas','#processAtlas'],['basis','.atlas-evidence'],['hmiPanel','#hmiPanel'],['entry','#entry']]) {
    await go(link);
    const position=await page.locator(sel).evaluate(el=>({y:el.getBoundingClientRect().top,nav:document.querySelector('#workNav').getBoundingClientRect().bottom}));
    assert.ok(position.y>=position.nav-1&&position.y<160,link+' '+JSON.stringify(position));
  }
  await page.locator('#workNav button[data-ui=crystal]').click();
  assert.deepEqual(await page.evaluate(()=>[document.querySelector('.tabpage.active').id,scrollY]),['crystal',0]);
  assert.equal(await page.locator('#crystal details details').count(),0);
  await page.evaluate(()=>switchTab('proc'));
  await page.setViewportSize({width:320,height:720});
  await page.click('#editRanges');
  assert.equal(await active(),'modalCloseBtn');
  for(const el of ['#modalSaveBtn','#modalCloseBtn','#modalResetCurrentBtn','#modalResetAllBtn']){
    const r=await page.locator(el).boundingBox();
    assert.ok(r.y>=0&&r.y+r.height<720&&r.x>=0&&r.x+r.width<=320,el+' '+JSON.stringify(r));
  }
  await page.keyboard.press('Escape');assert.equal(await active(),'editRanges');
  passed('Mobile section links avoid sticky controls, open crystallization, and keep range editor actions in reach');
  await go('notes');await page.fill('#notes','mold check <sample>');await page.click('.fab');
  assert.equal(await page.isVisible('#saveMessage'),true);
  const saved = await page.evaluate(()=>JSON.parse(localStorage.getItem('pha_hist')));
  assert.equal(saved.length,1);assert.equal(saved[0].params.barrel1,'171');
  await openView(page,'hist');assert.equal(await page.isVisible('.fab'),false);
  await page.fill('#historyQuery','sample');assert.equal(await page.innerText('#histBody td:last-child'),'mold check <sample>');
  await page.fill('#historyQuery','사출');assert.equal(await page.locator('#histBody tr').count(),1);
  await page.fill('#historyQuery','absent');assert.equal(await page.isVisible('#historyEmpty'),true);
  await page.click('#historyAction');assert.equal(await page.inputValue('#historyQuery'),'');
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('pha_hist'))),saved);
  passed('Quick save belongs only to Process, history searches grades/processes/literal notes without changing saved data');
  await openView(page,'calc');
  await page.fill('#kpi_holdMass','2');await page.fill('#kpi_rate','12');await page.keyboard.press('Enter');
  assert.match(await page.innerText('#kpi_res_out'),/10\.00 min/);
  await page.fill('#kpi_rate','15');assert.doesNotMatch(await page.innerText('#kpi_res_out'),/10\.00/);
  await page.click('#calcNav [data-jump=film]');assert.equal(await active(),'film');
  await openView(page,'ts');
  await page.fill('#tsSearch','xxnonexistent');
  assert.match(await page.innerText('#tsResultCount'),/없습니다/);
  await page.click('#tsClear');assert.equal(await page.inputValue('#tsSearch'),'');
  assert.equal(await page.isVisible('#tsTree'),true);
  await openView(page,'myai');
  await page.click('[data-ai-target=myaiSettingsPanel]');assert.equal(await active(),'myaiSettingsPanel');
  await page.click('[data-ai-target=myaiChat]');assert.equal(await active(),'myaiChat');
  passed('Calculator Enter, clear stale output, jump between tools, reset symptom filters, and navigate AI without a provider call');
  await openView(page,'proc');
  await page.click('#referenceOnly');await locale('en');
  assert.equal(await page.inputValue('#f_mold'),'41');
  assert.equal(await page.innerText('#f_mold_state'),'Out of range');
  await page.selectOption('#grade','PLA_aPHA_90_10');
  assert.equal(await page.inputValue('#f_mold'),'');
  assert.equal(await page.isDisabled('#referenceOnly'),true);
  assert.equal(await page.locator('#dynamicFields input:visible').count(),16);
  passed('Grade change clears the filter and numeric draft while language changes preserve values and translate states');
  await page.fill('#notes','');
  await page.click('.fab');
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('pha_hist'))),saved);
  await page.fill('#f_mold','0');
  const failure=page.waitForEvent('dialog');
  const attempt=page.evaluate(()=>{
    const write=Storage.prototype.setItem;
    Storage.prototype.setItem=function(key,value){
      if(key==='pha_hist')throw new DOMException('Test quota','QuotaExceededError');
      return write.call(this,key,value);
    };
    try{document.querySelector('.fab').click();}finally{Storage.prototype.setItem=write;}
  });
  const warning=await failure;
  const message=warning.message();
  await warning.accept();
  await attempt;
  assert.match(message,/Could not save/);
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('pha_hist'))),saved);
  assert.equal(await page.inputValue('#f_mold'),'0');
  await page.click('.fab');
  const retry=await page.evaluate(()=>JSON.parse(localStorage.getItem('pha_hist')));
  assert.equal(retry.length,2);assert.equal(retry[1].params.mold,'0');
  passed('Blank forms skip saving. A quota failure keeps all records and a zero draft, then one successful retry appends it');
  assert.deepEqual(errors,[]);
  await writeFile(resolve(out,'report.json'),JSON.stringify({status:'passed',browser:browser.version(),views,checks},null,2)+'\n');
} finally {
  await browser.close();server.close();
}
