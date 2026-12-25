/* Trouble examples beside the 3D equipment (window.PHAEquipmentTrouble): pick a fault, read how its cause was
   confirmed, move the operating levers one at a time and watch product, stack light and operator display respond.
   Both players mount it: mount(host, player) once per host, attach(scene) when the model is on stage, frame() after
   every pose, advance(dt, speed) every tick. The guidance stays usable when 3D cannot be shown. */
(function(){
  'use strict';
  const data=()=>window.PHAEquipmentTroubleData,saved=new Map();
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const escape=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[ch]);
  const LINES={injection:['사출기','Injection'],extrusion:['튜브 압출','Tube line'],sheet:['시트 라인','Sheet line'],castfilm:['캐스트 필름','Cast film'],blownfilm:['블로운 필름','Blown film'],blowmolding:['블로우 성형','Blow moulding'],compounding:['컴파운딩','Compounding'],straw:['스트로 라인','Straw line']};
  const LAMPS={red:0xff2a18,amber:0xffa21a,green:0x2dff7a};
  const kbItem=id=>(window.tsData||window.PHA_TROUBLESHOOTING_DATA||[]).find(item=>item.id===id);
  let current=null,wanted=null;

  // Shape of the trend on the operator display: 0..1 over 44 samples; `beat` lets it scroll.
  function trend(kind,level,beat){
    const noise=i=>{const x=Math.sin((i+beat)*91.7)*4375.5;return x-Math.floor(x);},k=Math.min(1.1,level);
    return Array.from({length:44},(_,i)=>{
      const u=i/43,base=.5+.03*(noise(i)-.5);
      if(kind==='swing')return base+k*(.30*Math.sin((i+beat)*.62)+.10*Math.sin((i+beat)*1.31));
      if(kind==='rise')return base-.12+k*.52*u*u;
      if(kind==='drop')return base+.12-k*.50*Math.min(1,u*1.5);
      if(kind==='steps')return base-.10+k*.42*Math.floor(u*5)/4;
      if(kind==='spots')return base-.28+(noise(Math.floor((i+beat)/2)*2)>.70?k*.62:0);
      if(kind==='profile')return .5+k*(.34*Math.exp(-(((u-.72)/.08)**2))-.28*Math.exp(-(((u-.52)/.09)**2))+.22*Math.exp(-(((u-.32)/.07)**2))-.24*Math.exp(-(((u-.12)/.08)**2)));
      return base;
    });
  }

  function mount(host,player){
    const {kind,locale='ko'}=player,scenarios=data()?.forKind(kind)||[];if(!scenarios.length)return null;
    const en=locale==='en',t=(ko,english)=>en?english:ko,text=pair=>pair[en?1:0];
    if(!saved.has(kind))saved.set(kind,{open:false,id:scenarios[0].id,levers:{}});
    const state=saved.get(kind);
    let scene=null,fx=null,shown=0,clock=0,screenKey='';
    const scenario=()=>scenarios.find(item=>item.id===state.id)||scenarios[0];
    const target=()=>state.open?data().severity(scenario(),state.levers):0;
    const band=level=>level>.6?'fault':level>.05?'easing':'stable';

    const button=document.createElement('button');
    button.type='button';button.dataset.trouble='toggle';button.textContent=t('트러블 예제','Trouble examples');
    const toolbar=host.querySelector('.motion-toolbar'),heat=toolbar.querySelector('[data-eq="heat"],[data-motion="heat"]');
    heat?heat.after(button):toolbar.append(button);
    const panel=document.createElement('section');
    panel.className='motion-trouble';panel.setAttribute('aria-label',t('트러블 예제와 조작 개선 방향','Trouble examples and operating changes'));panel.id='trouble-'+kind;
    button.setAttribute('aria-controls',panel.id);
    host.querySelector('.motion-manual').before(panel);

    function photo(item,kb){
      const path=item.image===undefined?kb?.related_images?.[0]:item.image;if(!path)return '';
      const note=/-example\./.test(path)?t('생성 이미지 · 실측 시편 아님','Generated illustration · not a measured sample'):t('개념 모형 · 크기와 색을 강조함','Teaching model · size and colour emphasised');
      return `<figure class="trouble-photo"><img src="${escape(path)}?v=42" alt="${escape(text(item.title))}" width="960" height="640" loading="lazy" decoding="async"><figcaption>${note}</figcaption></figure>`;
    }
    function leverRow(lever){
      const value=state.levers[lever.key]||0,doing=lever.fix==='do';
      const names=doing?[[0,t('점검 전','Not yet')],[1,t('실시','Done')]]:(lever.options?lever.options.map(text):[t('낮춤','Lower'),t('유지','Hold'),t('높임','Raise')]).map((name,i)=>[i-1,name]);
      const advice=doing?t('먼저 실시','Do this'):names.find(([v])=>v===lever.fix)[1];
      return `<li class="trouble-lever" data-lever="${lever.key}"><div class="trouble-lever-head"><b id="${panel.id}-${lever.key}">${escape(text(lever.label))}</b><span>${t('개선 방향','Direction')} <em>${escape(advice)}</em></span></div>
        <div class="trouble-switch" role="group" aria-labelledby="${panel.id}-${lever.key}">${names.map(([v,name])=>`<button type="button" data-lever-value="${v}" aria-pressed="${v===value}">${escape(name)}</button>`).join('')}</div>
        <p>${escape(text(lever.why))}</p><p class="trouble-watch"><b>${t('함께 확인','Watch')}</b> ${escape(text(lever.watch))}</p></li>`;
    }
    function render(){
      const item=scenario(),kb=item.kb&&kbItem(item.kb),stop=item.stop?text(item.stop):kb?(en?kb.stop_conditions:kb.stop_conditions_ko||kb.stop_conditions):'';
      const sources=[...(item.sources||[]),...(kb?.sources||[])].filter(source=>/^https:\/\//.test(source.url));
      panel.innerHTML=`<header class="trouble-head"><strong>${t('트러블 예제와 조작 개선 방향','Trouble examples and operating changes')}</strong>
          <p>${t('조작을 한 번에 하나씩 바꾸고 3D 제품, 경광등, 조작반의 변화를 보세요. 이해를 돕는 개념 반응이며 실제 공정의 예측값이 아닙니다.','Change one lever at a time and watch the 3D product, stack light and operator display. The response is a teaching concept, not a prediction for a real line.')}</p></header>
        <div class="trouble-picks" role="group" aria-label="${t('트러블 선택','Choose a trouble')}">${scenarios.map(entry=>`<button type="button" data-trouble-id="${entry.id}" aria-pressed="${entry.id===item.id}">${escape(text(entry.title))}</button>`).join('')}</div>
        <p class="trouble-state" role="status"></p>
        <div class="trouble-body"><div class="trouble-read">
            <h4>${t('증상','Symptom')}</h4><p>${escape(text(item.symptom))}</p>
            <h4>${t('원인 확인','Confirm the cause')}</h4><ul>${item.checks.map(check=>`<li>${escape(text(check))}</li>`).join('')}</ul>
            <p class="trouble-assume"><b>${t('이 예제의 전제','This example assumes')}</b> ${escape(text(item.assume))}</p>${photo(item,kb)}
          </div><div class="trouble-act">
            <h4>${t('공정 조작','Operating levers')}</h4><ol class="trouble-levers">${item.levers.map(leverRow).join('')}</ol>
            <div class="trouble-tools"><button type="button" data-trouble="next">${t('다음 개선 조작 적용','Apply the next change')}</button><button type="button" data-trouble="reset">${t('처음 상태로','Back to the fault')}</button></div>
          </div></div>
        ${stop?`<p class="trouble-stop"><b>${t('중지·복귀 기준','Stop or revert')}</b> ${escape(stop)}</p>`:''}
        <div class="trouble-foot">${kb?`<button type="button" data-trouble="kb">${t('트러블슈팅 탭에서 전체 진단 보기','Open the full diagnosis')}</button>`:''}
          ${sources.length?`<details><summary>${t('근거와 적용 범위','Sources and scope')}</summary>${sources.map(source=>`<p><a href="${escape(source.url)}" target="_blank" rel="noopener noreferrer">${escape(source.title)}</a><br>${escape(source.scope||'')}</p>`).join('')}</details>`:''}</div>`;
      status();
    }
    // Text and pressed states follow the levers; the panel is not rebuilt, so keyboard focus stays put.
    function status(){
      const item=scenario(),level=target(),tone=band(level),next=data().nextLever(item,state.levers),node=panel.querySelector('.trouble-state');if(!node)return;
      const wrong=item.levers.some(lever=>state.levers[lever.key]&&!data().answers(lever,state.levers[lever.key]));
      const message=tone==='stable'?t('안정됐습니다. 같은 조건에서 제품과 기록을 다시 비교한 뒤 새 조건을 승인하세요.','Stable. Compare product and records again under the same conditions before you approve the new setting.'):
        wrong?t('개선 방향과 다른 조작이 있습니다. 그 항목을 되돌려 보세요.','One lever works against the improvement. Set it back.'):
        level<1?t('이상이 줄었습니다. 다음 조작을 하나만 더 바꿔 보세요.','The fault is easing. Change just one more lever.'):t('이상이 나타난 상태입니다. 원인을 확인한 뒤 조작을 하나씩 바꾸세요.','The fault is showing. Confirm the cause, then change one lever at a time.');
      node.dataset.tone=tone;
      const name=tone==='fault'?t('이상 발생','Fault'):tone==='easing'?t('완화 중','Easing'):t('안정','Stable');
      if(node.textContent!==name+' '+message)node.innerHTML=`<b>${name}</b> ${escape(message)}`;
      panel.querySelectorAll('.trouble-lever').forEach(row=>{
        const lever=item.levers.find(entry=>entry.key===row.dataset.lever),value=state.levers[lever.key]||0;
        row.classList.toggle('is-next',next===lever);row.classList.toggle('is-wrong',!!value&&!data().answers(lever,value));
        row.querySelectorAll('[data-lever-value]').forEach(control=>control.setAttribute('aria-pressed',String(Number(control.dataset.leverValue)===value)));
      });
      const apply=panel.querySelector('[data-trouble="next"]');apply.disabled=!next;
      panel.querySelector('[data-trouble="reset"]').disabled=!Object.values(state.levers).some(Boolean);
    }
    function lamps(level){
      if(!scene)return;
      const lit=!state.open?'green':level>.6?scenario().lamp:level>.12?'amber':'green';
      for(const [name,color] of Object.entries(LAMPS))for(const material of scene.lamps[name]||[]){material.emissive.setHex(color);material.emissiveIntensity=name===lit?1.5:0;}
    }
    // Operator display in the 3D scene: entered zone temperatures in normal running, the fault while an example is open.
    function screen(level){
      const display=scene?.display;if(!display)return;
      const playing=player.playing(),beat=playing?Math.floor(clock*3):0,item=scenario(),tone=!state.open||level<=.12?'ok':level>.6&&item.lamp==='red'?'crit':'warn';
      const key=[state.open,item.id,Math.round(level*25),playing,beat,state.open?'':JSON.stringify(player.zones())].join('|');if(key===screenKey)return;screenKey=key;
      if(state.open)display.render({title:text(LINES[kind]),tone,status:tone==='ok'?t('정상 운전','NORMAL'):level>.6?text(item.title):t('완화 중','EASING'),page:3,trend:trend(item.trend,level,beat),
        rows:item.hmi.map(([label,bad,good])=>{const same=bad[0]===good[0];return [text(label),level>.6||same?text(bad):level>.12?t('회복 중','Recovering'):text(good),same||level<=.12?'ok':level>.6?tone:'warn'];})});
      else display.render({title:text(LINES[kind]),tone:'ok',status:playing?t('운전 중','RUNNING'):t('일시정지','PAUSED'),page:1,trend:trend('',0,beat),
        rows:player.zones().slice(0,5).map(({label,value})=>[label,value==null?t('미입력','Not set'):value+' °C'])});
    }
    function settle(){if(reduced.matches||!scene)shown=target();status();player.redraw();}
    function build(){
      fx?.dispose();fx=null;
      if(scene&&state.open){fx=window.PHAEquipmentTroubleFx?.create(state.id,scene)||null;shown=reduced.matches?target():Math.min(target(),.25);}
    }
    function choose(id,levers={}){
      state.id=id;state.levers=levers;render();build();if(scene)player.cue(scenario());settle();
    }
    function set(key,value){state.levers={...state.levers,[key]:value};settle();}
    function open(id=state.id,levers){
      state.open=true;panel.hidden=false;button.setAttribute('aria-pressed','true');button.setAttribute('aria-expanded','true');
      player.enter?.();choose(id,levers||(id===state.id?state.levers:{}));
    }
    function close(){
      if(!state.open)return;state.open=false;panel.hidden=true;button.setAttribute('aria-pressed','false');button.setAttribute('aria-expanded','false');
      fx?.dispose();fx=null;shown=0;player.leave?.();player.redraw();
    }
    button.onclick=()=>{state.open?close():open();};
    panel.addEventListener('click',event=>{
      const control=event.target.closest('button');if(!control)return;
      if(control.dataset.troubleId){choose(control.dataset.troubleId);panel.querySelector(`[data-trouble-id="${state.id}"]`)?.focus({preventScroll:true});}
      else if(control.dataset.leverValue!==undefined)set(control.closest('[data-lever]').dataset.lever,Number(control.dataset.leverValue));
      else if(control.dataset.trouble==='next'){const lever=data().nextLever(scenario(),state.levers);if(lever)set(lever.key,lever.fix==='do'?1:lever.fix);}
      else if(control.dataset.trouble==='reset'){state.levers={};settle();}
      else if(control.dataset.trouble==='kb')openDiagnosis(scenario().kb);
    });
    panel.hidden=!state.open;button.setAttribute('aria-pressed',String(state.open));button.setAttribute('aria-expanded',String(state.open));
    if(state.open)render();
    // An example asked for from the troubleshooting tab opens as soon as its machine is here.
    function arrive(){
      if(!wanted||!scenarios.some(item=>item.id===wanted))return false;
      const id=wanted;wanted=null;open(id,{});return true;
    }
    const api={
      open,close,
      attach(stage){
        const lamps={};stage.root.traverse(node=>{const [,name]=/^Lamp \/ (\w+)/.exec(node.isMesh&&node.material.name||'')||[];if(name&&!(lamps[name]||=[]).includes(node.material))lamps[name].push(node.material);});
        scene={...stage,lamps};screenKey='';
        if(!arrive()&&state.open){player.enter?.();build();player.cue(scenario());settle();}
      },
      // 3D is not available: the written guidance keeps working.
      enable(){button.disabled=false;panel.querySelectorAll('button').forEach(control=>{control.disabled=false;});arrive();status();},
      moving:()=>!!(scene&&state.open&&Math.abs(target()-shown)>.002),
      advance(dt,speed){clock+=dt*speed;const goal=target();shown=Math.abs(goal-shown)<.002?goal:shown+(goal-shown)*(1-Math.exp(-1.7*dt));},
      frame(){if(!scene)return;fx?.apply(shown,clock);lamps(shown);screen(shown);},
      dispose(){fx?.dispose();fx=null;if(scene){state.open&&lampsOff();scene=null;}if(current===api)current=null;},
      snapshot:()=>({open:state.open,id:state.id,levers:{...state.levers},target:target(),shown,effect:!!fx})
    };
    function lampsOff(){for(const list of Object.values(scene.lamps))for(const material of list)material.emissiveIntensity=0;}
    current=api;
    return api;
  }

  // Troubleshooting tab, scrolled to one entry with its full diagnosis open.
  function openDiagnosis(id){
    window.switchTab?.('ts');
    const filter=document.getElementById('tsProcessFilter'),search=document.getElementById('tsSearch');
    if(filter)filter.value='all';if(search)search.value='';window.renderTS?.();
    const entry=document.querySelector(`[data-ts-open="${id}"]`)?.closest('.ts-kb-item');if(!entry)return;
    const detail=entry.querySelector('.ts-kb-detail');if(detail)detail.open=true;
    entry.scrollIntoView({block:'start',behavior:'instant'});detail?.querySelector('summary')?.focus({preventScroll:true});
  }
  // From the troubleshooting tab back to the machine that shows the fault.
  function show(id){
    const item=data()?.scenarios.find(entry=>entry.id===id);if(!item)return;
    wanted=id;
    if(['compounding','straw'].includes(item.kind))window.switchTab?.(item.kind);
    else{
      const select=document.getElementById('process');
      if(select&&select.value!==item.kind){select.value=item.kind;select.dispatchEvent(new Event('change',{bubbles:true}));}
      window.switchTab?.('proc');
    }
    document.querySelector('.tabpage.active :is(.equipment-motion,.injection-motion)')?.scrollIntoView({block:'start',behavior:'instant'});
  }
  const links=(kb,locale)=>(data()?.forKb(kb)||[]).map(item=>`<button type="button" class="btn ts-example" data-trouble-example="${item.id}">${locale==='en'?'Try on the 3D equipment: ':'3D 설비에서 조작해 보기: '}${escape(item.title[locale==='en'?1:0])}</button>`).join('');
  document.addEventListener('click',event=>{const link=event.target.closest?.('[data-trouble-example]');if(link)show(link.dataset.troubleExample);});
  window.PHAEquipmentTrouble={mount,show,openDiagnosis,links,getState:()=>current?.snapshot()||null};
})();
