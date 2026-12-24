// Free camera on the running equipment: any side and height, moves along the line, closes in on a part and always comes
// back. Usage: node tests/equipment-camera.mjs [kind ...] [touch] (all kinds and the touch checks by default).
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {resolve,relative,extname} from 'node:path';
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
const root=resolve(process.env.PHA_TEST_ROOT||'.'),checks=[],errors=[];
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.webp':'image/webp','.png':'image/png','.json':'application/json','.glb':'model/gltf-binary'};
const server=createServer(async(req,res)=>{
  try{
    const url=new URL(req.url,'http://localhost'),file=resolve(root,'.'+(url.pathname==='/'?'/index.html':decodeURIComponent(url.pathname)));
    if(relative(root,file).startsWith('..')){res.writeHead(403).end();return;}
    const data=await readFile(file);res.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream','Cache-Control':'no-store'}).end(data);
  }catch{res.writeHead(404).end();}
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
const origin=`http://127.0.0.1:${server.address().port}`,browser=await chromium.launch({headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const gate=(await readFile(resolve(root,'index.html'),'utf8')).match(/const PASSWORD = ['"]([^'"]+)['"]/);assert.ok(gate);
const all=['injection','extrusion','sheet','castfilm','blownfilm','blowmolding','compounding','straw'],wanted=process.argv.slice(2);
const kinds=wanted.length?wanted.filter(name=>name!=='touch'):all,touch=!wanted.length||wanted.includes('touch');
async function open(context){
  const page=await context.newPage();page.setDefaultTimeout(90000);   // software rendering can hold a click for a while
  page.on('pageerror',error=>errors.push(String(error)));
  await page.route('https://tars-api.sorisem98.workers.dev/**',route=>route.fulfill({json:[]}));
  await page.goto(origin,{waitUntil:'load',timeout:60000});
  await page.fill('#passwordGateInput',gate[1]);await page.click('#passwordGateSubmit');return page;
}
async function select(page,kind){
  if(['compounding','straw'].includes(kind))await page.evaluate(kind=>switchTab(kind),kind);
  else{await page.evaluate(()=>switchTab('proc'));await page.selectOption('#process',kind);}
  const css=kind==='injection'?'#injectionMotion':`.tabpage.active [data-equipment-model="${kind}"]`;
  await page.waitForFunction(css=>document.querySelector(css)?.dataset.motionState==='ready',css);
  const host=page.locator(css),canvas=host.locator('.motion-viewport canvas');
  await canvas.evaluate(node=>node.scrollIntoView({block:'center',behavior:'instant'}));
  const box=await canvas.boundingBox(),at=(x,y)=>[box.x+box.width*x,box.y+box.height*y];
  const camera=async()=>{
    const {zoom,target,position}=await page.evaluate(kind=>(kind==='injection'?__phaInjectionMotionTest():__phaEquipmentTest()).camera,kind);
    const offset=position.map((v,i)=>v-target[i]),distance=Math.hypot(...offset);
    return {zoom,target,position,distance,elevation:Math.asin(offset[1]/distance)*180/Math.PI};
  };
  const drag=async(from,to,button='left')=>{
    await page.mouse.move(...at(...from));await page.mouse.down({button});await page.mouse.move(...at(...to),{steps:6});await page.mouse.up({button});return camera();
  };
  return {host,canvas,at,camera,drag,press:async(key,times=1)=>{for(let i=0;i<times;i++)await host.locator(`[data-view="${key}"]`).click();return camera();},
    home:async()=>{await host.locator(':is([data-eq="view"],[data-motion="view"])').click();return camera();}};
}
const near=(a,b,tolerance=.002)=>a.every((v,i)=>Math.abs(v-b[i])<=tolerance);
const minus=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((sum,v,i)=>sum+v*b[i],0),unit=a=>a.map(v=>v/Math.hypot(...a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
// Where a point of the machine appears in the picture (shares of width and height; 30 degree lens).
function onPicture({position,target},point,aspect){
  const forward=unit(minus(target,position)),right=unit(cross(forward,[0,1,0])),up=cross(right,forward),ray=minus(point,position),scale=dot(ray,forward)*Math.tan(Math.PI/12);
  return [(1+dot(ray,right)/scale/aspect)/2,(1-dot(ray,up)/scale)/2];
}
try{
  if(kinds.length){
    const context=await browser.newContext({viewport:{width:1280,height:1000},reducedMotion:'reduce',serviceWorkers:'block'}),page=await open(context);
    for(const kind of kinds){
      const view=await select(page,kind),start=await view.home();
      // Straight above, and down to the floor with the camera lower than the part it looks at.
      const top=await view.drag([.4,.1],[.4,.95]);assert.ok(top.elevation>88,kind+' from above: '+top.elevation);assert.ok(near(top.target,start.target));
      await view.drag([.4,.95],[.4,.05]);const low=await view.drag([.4,.95],[.4,.05]);
      assert.ok(low.elevation<0&&low.position[1]>.05&&low.position[1]<.2,kind+' just above the floor: '+JSON.stringify(low));
      // Moving takes the camera and the orbit centre along together, also upwards, but never away from the machine.
      await view.home();const moved=await view.drag([.5,.4],[.65,.7],'right');
      assert.ok(moved.target[1]>start.target[1]+.2&&near(moved.position.map((v,i)=>v-moved.target[i]),start.position.map((v,i)=>v-start.target[i])),kind+' moves');
      for(let i=0;i<4;i++)await view.drag([.05,.5],[.95,.5],'right');
      const edge=await view.drag([.05,.5],[.95,.5],'right'),again=await view.drag([.05,.5],[.95,.5],'right');
      assert.ok(near(edge.target,again.target,.35)&&Math.hypot(...edge.target.map((v,i)=>v-start.target[i]))<10,kind+' stays at the machine');
      const back=await view.home();assert.ok(near(back.position,start.position)&&near(back.target,start.target),kind+' returns to the whole view');
      // Every authored view keeps its own centre.
      const centres=await page.evaluate(kind=>kind==='injection'?Object.entries(__phaInjectionMotionTest().meta.focus).map(([key,v])=>[key,v.target]):PHAEquipmentModels[kind].views.map(v=>[v.key,v.center]),kind);
      for(const [key,centre] of centres){
        await view.host.locator('select:is([data-eq="focus"],[data-motion="focus"])').selectOption(key);
        const seen=await view.camera();assert.ok(near(seen.target,centre),`${kind} ${key} is centred as authored`);
      }
      await view.home();
      checks.push(`${kind}: from straight above to ${low.position[1].toFixed(2)} m over the floor, moved along the line, ${centres.length} views intact`);
      if(kind!==kinds[0])continue;
      // The wheel closes in on the part under the pointer and stops in front of it.
      await page.mouse.move(...view.at(.5,.5));let previous=await view.camera();const slow=[];
      for(let i=0;i<60;i++){const began=Date.now();await page.mouse.wheel(0,-120);slow.push(Date.now()-began);}
      let close=await view.camera();assert.ok(close.zoom>12&&close.distance>=.099,'wheel zooms in: '+JSON.stringify(close));
      assert.ok(close.distance<previous.distance/12);
      for(let i=0;i<60;i++)await page.mouse.wheel(0,240);
      const far=await view.camera();assert.ok(Math.abs(far.zoom-.6)<.01,'wheel zooms out to the limit: '+far.zoom);
      // A double-click makes the part the new centre without turning the view.
      const from=await view.home(),screw=centres.find(([key])=>key==='screw')[1],box=await view.canvas.boundingBox();
      await page.mouse.dblclick(...view.at(...onPicture(from,screw,box.width/box.height)));const centred=await view.camera();
      assert.ok(!near(centred.target,from.target,.2)&&Math.abs(centred.elevation-from.elevation)<.1,'double-click centres a part '+JSON.stringify(centred));
      assert.ok(dot(unit(minus(centred.target,from.position)),unit(minus(screw,from.position)))>.9999,'the new centre is the part that was clicked');
      // Buttons: turn, raise, lower, zoom; the switch makes the same buttons and dragging move the view.
      const base=await view.home(),up=await view.press('up',2);assert.ok(up.elevation>base.elevation+20&&near(up.target,base.target),'raise');
      const down=await view.press('down',3);assert.ok(down.elevation<up.elevation-30,'lower');
      await view.home();const left=await view.press('left'),right=await view.press('right');assert.ok(left.position[0]<base.position[0]&&near(right.position,base.position),'turn left and back');
      assert.ok((await view.press('in')).zoom>1.2);assert.ok(Math.abs((await view.press('out')).zoom-1)<.001);
      const toggle=view.host.locator('[data-view="shift"]'),raise=view.host.locator('[data-view="up"]');
      assert.equal(await toggle.getAttribute('aria-pressed'),'false');assert.equal(await raise.getAttribute('aria-label'),'시점 높이기');
      await toggle.focus();await page.keyboard.press('Enter');
      assert.equal(await toggle.getAttribute('aria-pressed'),'true');assert.equal(await raise.getAttribute('aria-label'),'위로 이동');
      const lifted=await view.press('up');assert.ok(lifted.target[1]>base.target[1]+.1&&Math.abs(lifted.elevation-base.elevation)<.1,'move up');
      const slid=await view.drag([.5,.5],[.7,.5]);assert.ok(slid.target[0]<lifted.target[0]-.2&&Math.abs(slid.elevation-base.elevation)<.1,'left drag moves');
      // A new language or size keeps the drag mode and the view.
      await page.setViewportSize({width:1100,height:1000});const resized=await view.camera();assert.ok(near(resized.target,slid.target)&&Math.abs(resized.zoom-slid.zoom)<.001,'resizing keeps the view');
      await page.locator('[data-lang-choice="en"]').click();const english=await select(page,kind);
      assert.equal(await english.host.locator('[data-view="up"]').getAttribute('aria-label'),'Move up');await english.press('shift');
      assert.equal(await english.host.locator('[data-view="up"]').getAttribute('aria-label'),'Raise the view');
      assert.match(await english.host.locator('.motion-hint').textContent(),/Right-drag or two fingers to move/);
      await page.locator('[data-lang-choice="ko"]').click();await page.setViewportSize({width:1280,height:1000});
      checks.push(`${kind}: wheel to ${close.distance.toFixed(2)} m, double-click, view buttons, keyboard, resize and language (slowest wheel step ${Math.max(...slow)} ms)`);
    }
    await context.close();
  }
  if(touch){
    const context=await browser.newContext({viewport:{width:390,height:844},hasTouch:true,isMobile:true,reducedMotion:'reduce',serviceWorkers:'block'}),page=await open(context);
    const view=await select(page,'injection'),cdp=await context.newCDPSession(page),start=await view.home(),scrolled=await page.evaluate(()=>scrollY);
    const gesture=async(from,to)=>{
      const points=k=>from.map((p,i)=>{const [x,y]=view.at(p[0]+(to[i][0]-p[0])*k,p[1]+(to[i][1]-p[1])*k);return {x,y,id:i};});
      for(let i=1;i<=from.length;i++)await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:points(0).slice(0,i)});
      for(let k=1;k<=6;k++)await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:points(k/6)});
      await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});return view.camera();
    };
    const raised=await gesture([[.4,.3]],[[.4,.6]]);assert.ok(raised.elevation>start.elevation+15,'one finger raises the view');
    await view.home();const moved=await gesture([[.4,.3],[.6,.3]],[[.4,.6],[.6,.6]]);assert.ok(moved.target[1]>start.target[1]+.2,'two fingers move the view: '+JSON.stringify(moved));
    await view.home();const pinched=await gesture([[.45,.5],[.55,.5]],[[.25,.5],[.75,.5]]);assert.ok(pinched.zoom>2.5,'pinch zooms in: '+pinched.zoom);
    assert.equal(await page.evaluate(()=>scrollY),scrolled,'the page stays put while the view turns');
    const sizes=await view.host.locator('.view-pad button').evaluateAll(list=>list.map(node=>node.getBoundingClientRect()).filter(r=>r.width).map(r=>({w:r.width,h:r.height,left:r.left,right:r.right})));
    const frame=await view.canvas.boundingBox();
    assert.ok(sizes.every(r=>r.w>=32&&r.h>=44&&r.left>=frame.x&&r.right<=frame.x+frame.width),'finger-sized view buttons inside the picture '+JSON.stringify(sizes));
    checks.push('Touch: one finger turns and raises, two fingers move and zoom, view buttons 44 px high inside the picture');await context.close();
  }
  assert.deepEqual(errors,[]);
  console.log('EQUIPMENT_CAMERA_OK',checks.length,JSON.stringify(checks,null,1));
}finally{await browser.close();server.close();}
