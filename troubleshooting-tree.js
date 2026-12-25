/* Symptom page: every reviewed entry in one list and the chosen entry in full beside it (under it on a phone).
   Each row opens the look and the 3D of its fault directly. The decision flow is built only from the entry's
   reviewed fields: stop conditions, diagnostics, likely causes, actions after diagnosis and recurrence review. The
   decision points (stop limit near? cause confirmed? recurs?) are generic control logic, not new technical claims,
   and every action keeps the KB's own conditions. */
(function(){
  'use strict';
  let selected=null;
  const byId=id=>document.getElementById(id);
  const lang=()=>typeof LANG!=='undefined'&&LANG==='en'?'en':'ko';
  const t=(ko,en)=>lang()==='en'?en:ko;
  const esc=value=>String(value??'').replace(/[&<>"]/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[ch]);
  const pick=(item,field)=>tsFieldByLang(item,field,lang());
  const processLabel=proc=>tsProcLabel(proc,lang());
  const lines=value=>(Array.isArray(value)?value:value?[value]:[]).filter(Boolean);
  const entries=()=>window.tsData||window.PHA_TROUBLESHOOTING_DATA||[];

  // Filter labels, the process choices and how many entries match; returns the matching entries.
  function filter(){
    const data=entries(),process=byId('tsProcessFilter'),search=byId('tsSearch');
    const chosen=process.value||'all',term=search.value.trim().toLowerCase();
    process.innerHTML='<option value="all">'+t('전체 공정','All processes')+'</option>'+[...new Set(data.map(item=>item.process))].map(proc=>'<option value="'+esc(proc)+'">'+esc(processLabel(proc))+'</option>').join('');
    process.value=chosen;
    byId('tsProcessLabel').textContent=t('공정','Process');
    byId('tsSearchLabel').textContent=t('증상·점검 내용 검색','Search symptoms / checks');
    search.placeholder=t('예) 기포, 플래시, 과부하','e.g. bubbles, flash, overload');
    const items=data.filter(item=>(chosen==='all'||item.process===chosen)&&(!term||JSON.stringify(item).toLowerCase().includes(term)));
    byId('tsClear').hidden=chosen==='all'&&!term;
    byId('tsClear').textContent=t('필터 지우기','Clear filters');
    byId('tsResultCount').textContent=items.length?t(items.length+'개 증상 · 이름을 누르면 점검 순서, 외관과 3D는 바로 열립니다.',items.length+' symptoms · Select a name for its checks; open its look or 3D directly.')
      :t('검색 결과가 없습니다. 다른 증상이나 공정을 선택해 보세요.','No matches. Try a different symptom or process.');
    return items;
  }
  function row(item){
    const name=pick(item,'symptom');
    const open=(tab,label)=>'<button type="button" class="ts-quick" data-ts-open="'+esc(item.id)+'" data-ts-open-tab="'+tab+'" aria-label="'+esc(name+' · '+label)+'">'+esc(label)+'</button>';
    return '<li><button type="button" data-ts-tree="'+esc(item.id)+'" aria-controls="tsDetail" aria-pressed="'+(item.id===selected)+'">'+esc(name)+'</button>'+open('compare',t('외관','Look'))+open('model','3D')+'</li>';
  }
  function list(items){
    const groups=new Map();
    for(const item of items){const key=item.process||'general';if(!groups.has(key))groups.set(key,[]);groups.get(key).push(item);}
    return [...groups].map(([proc,rows])=>'<h3 class="ts-process">'+esc(processLabel(proc))+'</h3><ul>'+rows.map(row).join('')+'</ul>').join('');
  }
  const bullets=values=>values.length?'<ul>'+values.map(value=>'<li>'+esc(value)+'</li>').join('')+'</ul>':'<p class="ts-node-empty">'+esc(t('검토 자료에 항목이 없습니다.','No reviewed entry.'))+'</p>';
  const step=(kind,index,title,body)=>'<li class="ts-node is-'+kind+'"><span class="ts-node-index">'+index+'</span><div><strong>'+esc(title)+'</strong>'+body+'</div></li>';
  // A decision point: the question, then the branch that leaves the main path.
  const decision=(question,branch,body)=>'<li class="ts-decision"><span class="ts-diamond" aria-hidden="true"></span><div><strong>'+esc(question)+'</strong><p class="ts-branch"><b>'+esc(branch)+'</b></p>'+body+'</div></li>';
  function flow(item){
    const stop=pick(item,'stop_conditions');
    return '<ol class="ts-flowchart">'
      +decision(t('정지 기준에 가까운가? (경보·한도·막힘)','Near a stop criterion? (alarm, limit, blockage)'),t('예 → 승인된 절차로 정지·감압 후 점검','Yes → stop and depressurise by the approved procedure, then inspect'),stop?'<p>'+esc(stop)+'</p>':'<p class="ts-node-empty">'+esc(t('이 항목의 정지 기준이 따로 없습니다. 설비 절차를 따르세요.','No entry-specific stop criterion. Follow the equipment procedure.'))+'</p>')
      +step('measure','1',t('관찰·측정','Observe & measure'),'<p>'+esc(pick(item,'diagnostics'))+'</p>')
      +step('causes','2',t('원인 후보 구분','Distinguish likely causes'),bullets(lines(pick(item,'likely_causes'))))
      +decision(t('원인이 확인되었는가?','Is the cause confirmed?'),t('아니오 → 1로 돌아가 같은 시간축 기록을 더 모읍니다','No → return to 1 and collect more time-aligned records'),'')
      +step('action','3',t('원인 확인 후 조치','Act after diagnosis'),bullets(lines(pick(item,'quick_fixes'))))
      +step('recheck','4',t('같은 조건에서 제품·공정 기록 재비교','Recheck parts and records under equal conditions'),'<p>'+esc(t('조치 하나씩 바꾸고, 제품 합격 기준과 공정 기록을 함께 비교합니다.','Change one action at a time and compare part acceptance with the process records.'))+'</p>')
      +decision(t('다시 발생하는가?','Does it recur?'),t('예 → 재발 방지 검토','Yes → recurrence review'),bullets(lines(pick(item,'root_fixes'))))
      +'</ol>';
  }
  // The same symptom group told apart by what the product looks like, where the entry has that breakdown.
  function appearances(item){
    const checks=item.appearance_checks||[];
    return checks.length?'<div class="ts-appearance"><h3>'+esc(t('보이는 모양으로 먼저 구분','Tell them apart by appearance'))+'</h3><dl>'+checks.map(check=>'<div><dt>'+esc(pick(check,'appearance'))+'</dt><dd>'+esc(pick(check,'check'))+'</dd></div>').join('')+'</dl><p>'+esc(pick(item,'appearance_note'))+'</p></div>':'';
  }
  function detail(item){
    const plain=pick(item,'plain'),knobs=lines(pick(item,'control_knobs')),notes=pick(item,'notes');
    const sources=(Array.isArray(item.sources)?item.sources:[]).filter(source=>/^https:\/\//.test(source.url));
    return '<div class="ts-flow-head"><p>'+esc(processLabel(item.process))+'</p><h2 tabindex="-1">'+esc(pick(item,'symptom'))+'</h2><button type="button" class="ts-back" data-ts-back>↑ '+esc(t('증상 목록','Symptoms'))+'</button></div>'
      +(plain?'<p class="ts-flow-plain">'+esc(plain)+'</p>':'')
      +(window.PHATroubleVisuals?.card(item)||'')
      +'<div class="ts-examples">'+(window.PHAEquipmentTrouble?.links(item.id,lang())||'')+'</div>'
      +appearances(item)
      +flow(item)
      +(knobs.length?'<p><strong>'+esc(t('조절 변수','Control knobs'))+'</strong> '+esc(knobs.join(', '))+'</p>':'')
      +(notes?'<p>'+esc(notes)+'</p>':'')
      +(sources.length?'<div class="ts-sources"><h3>'+esc(t('근거·적용 범위','Sources / scope'))+'</h3>'+sources.map(source=>'<p><a target="_blank" rel="noopener noreferrer" href="'+esc(source.url)+'">'+esc(source.title)+'</a> '+esc(source.scope||'')+'</p>').join('')+'</div>':'')
      +'<p class="ts-flow-scope">'+esc(t('판단 지점은 일반적인 점검 순서이며, 각 칸의 내용은 검토된 점검 자료('+(item.review_version||'')+')에서 그대로 가져왔습니다. 조치 전 그레이드 한도와 설비 절차를 확인하세요.','Decision points are a generic check order; each box quotes the reviewed guide ('+(item.review_version||'')+'). Confirm grade limits and the equipment procedure before acting.'))+'</p>';
  }
  // Follows the filter, the search, the language and the loaded KB.
  function render(){
    const items=filter(),item=items.find(entry=>entry.id===selected)||items[0],panel=byId('tsDetail');
    byId('tsContainer').hidden=!item;
    if(!item)return;
    selected=item.id;
    byId('tsTree').setAttribute('aria-label',t('공정별 증상','Symptoms by process'));
    byId('tsTree').innerHTML=list(items);
    panel.innerHTML=detail(item);
    window.glossFirstInRoot?.(panel,lang());
  }
  // Shows one entry. `reveal` also brings its heading into view, for a phone or an arrival from another page.
  function show(id,reveal=false){
    if(!entries().some(item=>item.id===id))return;
    selected=id;render();
    const heading=byId('tsDetail').querySelector('h2');
    if(!reveal&&heading.getBoundingClientRect().top<innerHeight)return;
    heading.focus({preventScroll:true});
    byId('tsDetail').scrollIntoView({block:'start',behavior:'instant'});
  }
  // Button for a process page: the symptom list, already narrowed to that process.
  function link(process){
    const button=document.createElement('button');
    button.type='button';button.className='btn secondary ts-link';
    button.textContent=t(processLabel(process)+' 증상 찾기','Find a symptom · '+processLabel(process));
    button.addEventListener('click',()=>{
      byId('tsSearch').value='';byId('tsProcessFilter').value=process;
      render();window.switchTab('ts');
    });
    return button;
  }
  document.addEventListener('DOMContentLoaded',()=>{
    render();
    byId('tsContainer').addEventListener('click',event=>{
      const button=event.target.closest('button');if(!button)return;
      const current=()=>byId('tsTree').querySelector('[data-ts-tree="'+CSS.escape(selected)+'"]');
      if(button.dataset.tsTree){show(button.dataset.tsTree);if(!byId('tsDetail').contains(document.activeElement))current()?.focus({preventScroll:true});}
      if('tsBack' in button.dataset){current()?.focus({preventScroll:true});byId('ts').scrollIntoView({block:'start',behavior:'instant'});}
    });
  });
  window.renderTS=render;
  window.PHASymptoms={show,link};
})();
