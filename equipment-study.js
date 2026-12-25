/* The row of modes above every machine, its photoreal render and the explicit-unit motion calculator. */
(function(){
  'use strict';
  const saved=new Map(),chosen=new Map();
  const MODES={auto:['공정 재생','Run'],manual:['직접 조작','Manual'],trouble:['트러블','Trouble'],heat:['온도','Heat'],study:['속도 계산','Speed'],photo:['실사 이미지','Render']};
  /* One row of modes per machine: exactly one is on and only its panel shows. Pressing the mode that is on goes
     back to the running line. The player and the panels say what entering and leaving a mode does; the choice is
     kept per machine, so a language or process change comes back to it. */
  function createModes(host,{kind,locale,changed}){
    const at=locale==='en'?1:0,entries=new Map();
    let current=chosen.get(kind)||'auto';
    const bar=document.createElement('div');
    bar.className='motion-modes';bar.setAttribute('role','group');bar.setAttribute('aria-label',['설비 보기 방식','Equipment view'][at]);
    host.prepend(bar);
    function show(){
      host.dataset.motionMode=current;
      for(const [key,{button,panel}] of entries){button.setAttribute('aria-pressed',String(key===current));if(panel)panel.hidden=key!==current;}
      changed();
    }
    function set(next){
      if(next===current||!entries.has(next))return;
      const before=entries.get(current);current=next;chosen.set(kind,next);
      show();before.leave?.();entries.get(next).enter?.();
    }
    // `model` marks a mode that needs the loaded 3D model; it stays off until then.
    function add(key,panel,{enter,leave,model=false}={}){
      const button=document.createElement('button');
      button.type='button';button.dataset.mode=key;button.textContent=MODES[key][at];
      if(panel){panel.id||=key+'-'+kind;button.setAttribute('aria-controls',panel.id);}
      button.disabled=model;button.onclick=()=>set(key===current?'auto':key);
      bar.append(button);entries.set(key,{button,panel,enter,leave,model});
    }
    // 3D is not available: the written and pictured modes keep working.
    function withoutModel(){
      for(const {button,model} of entries.values())button.disabled=model;
      if(entries.get(current).model){current='auto';show();}
    }
    add('auto');
    return {add,set,show,withoutModel,is:key=>current===key};
  }
  // Valid short strokes and short pitches can produce nonzero times smaller than 0.001 s.
  const display=(value,places=2)=>value>0&&value<10**-places?value.toPrecision(3):value.toFixed(places);
  const descriptions={
    injection:['스크류·배럴 절개와 열린 금형, 타이바, 취출 구조를 확인하세요.','Inspect the cutaway screw/barrel, open mold, tie bars and ejection mechanism.'],
    extrusion:['단축 압출기 → 튜브 다이·진공 교정조 → 벨트 인취 → 플라잉 톱 구성입니다.','Single-screw extruder → tube die and vacuum calibration bath → belt haul-off → flying saw.'],
    sheet:['평다이와 3롤 업스택 배치의 예입니다. 실제 롤 배치는 설비마다 다릅니다.','A flat die and three-roll upstack example. Actual roll arrangements vary.'],
    castfilm:['평다이, 에어 갭, 칠 롤, 가이드 롤과 권취부의 경로를 확인하세요.','Trace the flat die, air gap, chill roll, guide rolls and winding path.'],
    blownfilm:['환형 다이와 에어링, 버블, 접힘부, 닙롤, 권취부의 구성입니다.','Annular die, air ring, bubble, collapsing frame, nip rolls and winder.'],
    blowmolding:['압출 블로우 성형의 패리슨, 분할 금형, 블로우 핀과 병 형상입니다.','Extrusion blow molding: parison, split mold, blow pin and formed bottle.'],
    compounding:['동방향 이축 스크류·혼련 디스크, 사이드 피더, 벤트와 펠릿화 후단입니다.','Co-rotating twin screws, kneading discs, side feeder, vent and pelletizing section.'],
    straw:['4열 튜브 헤드 → 진공 사이징조 → 냉각 수조 → 벨트 인취 → 회전 커터 구성의 스트로 라인입니다.','Straw line: four-outlet tube head → vacuum sizing tank → cooling bath → belt haul-off → rotary cutter.']
  };
  function mount(host,modes,{kind,locale,start,stop,leave,hold,release}){
    const en=locale==='en',t=(ko,english)=>en?english:ko,model=window.PHAEquipmentModels?.[kind];
    // A rig may carry its own worked example (e.g. the compounding line's feed roll and pellet length).
    const example={rpm:30,speed:6,diameter:200,stroke:100,velocity:50,scale:.1,...model?.study,
      windingDiameter:model?.teaching?.roll_mm?.winder_now};
    if(!saved.has(kind))saved.set(kind,{drive:kind==='blowmolding'?'travel':'screw',...example});
    const state=saved.get(kind);
    const roller={
      sheet:['roll','3롤 스택','Roll stack'],castfilm:['roll','칠 롤','Chill roll'],
      blownfilm:['haul','닙 롤','Nip rolls'],compounding:['haul','피드 롤','Feed rolls']
    }[kind]||['haul','인취 벨트 풀리','Haul-off pulley'];
    const saw=kind==='extrusion';
    const choices=kind==='blowmolding'?[['travel','금형 이동','Mold travel']]:[
      ['screw','스크류 회전','Screw rotation'],
      ...(kind==='injection'?[['travel','스크류 전진','Screw advance']]:
        [roller,...(example.windingDiameter?[['winder','권취 롤','Winding roll']]:[]),
          ...(saw?[['cutter','플라잉 톱 왕복','Flying saw cycle']]:
            model?.cut_edges?[['cutter',kind==='straw'?'회전 커터':'펠릿 커터',kind==='straw'?'Rotary cutter':'Pellet cutter']]:[])])
    ];
    // A winding roll and the upstream roll have separate diameters, including blank drafts.
    const fieldKey=key=>key==='diameter'&&state.drive==='winder'?'windingDiameter':key;
    const figure=document.createElement('figure');figure.className='study-photo';figure.hidden=true;
    figure.innerHTML=`<img src="assets/equipment/render/${kind}.webp?v=45" width="1600" height="900" decoding="async" alt="${descriptions[kind][en?1:0]}"><figcaption><span>${descriptions[kind][en?1:0]}</span><small>${t('3D와 같은 Blender 모델의 경로 추적 렌더 · 설명용 설비','Path-traced from the same Blender model as the 3D view · Illustrative equipment')}</small></figcaption>`;
    host.querySelector('.motion-modes').after(figure);
    const panel=document.createElement('section');panel.className='equipment-study';panel.setAttribute('aria-label',t('속도 계산과 3D 동작 확인','Motion calculator & 3D study'));
    const fields=[
      ['rpm','스크류 회전수','Screw speed','rpm',0,3000,.1],
      ['speed','제품 선속도','Product line speed','m/min',0,1000,.1],
      ['diameter','현재 직경','Current diameter','mm',1,5000,.1],
      ['pitch',saw?'튜브 절단 길이':kind==='straw'?'스트로 절단 길이':'펠릿 절단 피치',saw?'Tube cut length':kind==='straw'?'Straw cut length':'Pellet cut pitch','mm',.1,10000,.1],
      ['stroke',kind==='blowmolding'?'금형 이동 거리':'스크류 전진 거리',kind==='blowmolding'?'Mold travel distance':'Screw forward stroke','mm',0,5000,.1],
      ['velocity','평균 이동 속도','Mean travel velocity','mm/s',.1,5000,.1]
    ];
    panel.innerHTML=`<p class="study-basis">${t('설비 모형의 예제입니다. 실측값을 입력해 비교하세요. 생산 조건을 추천하지 않습니다.','Model examples for comparison with your measurements. No production settings are recommended.')}</p>
      <div class="study-fields">
        <label>${t('관찰할 동작','Mechanism')}<select data-study-drive>${choices.map(([key,ko,english])=>`<option value="${key}">${t(ko,english)}</option>`).join('')}</select></label>
        ${fields.map(([key,ko,english,unit,min,max,step])=>`<label data-study-field="${key}">${t(ko,english)} <small>${unit}</small>
          <input type="number" inputmode="decimal" data-study-input="${key}" min="${min}" max="${max}" step="${step}" value="${state[fieldKey(key)]??''}" aria-label="${t(ko,english)} (${unit})"></label>`).join('')}
        <label>${t('3D 재생 속도','Playback speed')}<select data-study-input="scale"><option value="0.1">0.1×</option><option value="0.25">0.25×</option><option value="1">1×</option></select></label>
      </div>
      <div class="study-reading"><output class="study-result" aria-live="polite"></output><p class="study-formula"></p></div>
      <div class="study-actions">
        <button type="button" data-study-run>${t('계산 동작 보기','Play motion')}</button>
        <button type="button" data-study-stop>${t('멈춤','Stop')}</button>
        <button type="button" data-study-reset>${t('예제 복원','Reset example')}</button>
      </div>
      <span class="study-status" role="status"></span><p class="study-limit"></p>`;
    host.querySelector('.motion-manual').before(panel);
    panel.querySelector('[data-study-drive]').value=state.drive;
    panel.querySelector('[data-study-input="scale"]').value=String(state.scale);
    let drive=null;
    const status=panel.querySelector('.study-status');
    const halted=()=>{stop();status.textContent='';};
    const inputFor=key=>panel.querySelector(`[data-study-input="${key}"]`);
    const result=panel.querySelector('.study-result'),formula=panel.querySelector('.study-formula');
    const limit=panel.querySelector('.study-limit'),run=panel.querySelector('[data-study-run]');
    function calculate(){
      const motion=state.drive,linear=motion==='travel',cut=motion==='cutter',flying=cut&&saw;
      const required=linear?['stroke','velocity']:motion==='screw'?['rpm']:cut?['speed','pitch']:['speed','diameter'];
      let problem='';
      panel.querySelectorAll('[data-study-field]').forEach(label=>{
        const key=label.dataset.studyField,input=inputFor(key);
        label.hidden=!required.includes(key);
        const invalid=!label.hidden&&(!Number.isFinite(input.valueAsNumber)||!input.validity.valid);
        input.setAttribute('aria-invalid',String(invalid));
        if(invalid&&!problem)problem=`${input.getAttribute('aria-label')} · ${input.min}–${input.max} · ${t('간격','step')} ${input.step}`;
      });
      const edges=model?.cut_edges;
      const cycle=flying?PHAKinematics.sawCycle(state.speed,state.pitch,model.cuts_per_cycle):null;
      const value=linear?PHAKinematics.travel(state.stroke,state.velocity):motion==='screw'?state.rpm:
        flying?cycle?.cyclesPerMinute:cut?PHAKinematics.cuts(state.speed,state.pitch)/edges:
        PHAKinematics.rpm(state.speed,state[fieldKey('diameter')]);
      const valid=!problem&&Number.isFinite(value);
      drive=null;
      run.disabled=!valid||host.dataset.motionState!=='ready';
      result.classList.toggle('is-invalid',!valid);
      if(!valid){
        result.textContent=t('입력 범위와 단위를 확인하세요.','Check the input range and units.');
        formula.textContent=problem;limit.textContent='';return;
      }
      const group=motion==='screw'&&kind==='injection'?'rotation':motion;
      drive={group,scale:state.scale,...(flying?{type:'saw',...cycle}:linear?{type:'travel',seconds:value}:{type:'spin',rpm:value})};
      if(flying){
        result.textContent=value===0?t('0 회/분 · 정지','0 cuts/min · Stopped'):
          `${display(value)} ${t('회/분','cuts/min')} · ${display(cycle.seconds)} ${t('초/회','s/cut')}`;
        formula.textContent=t('절단 횟수 = 1000 × 선속도 / 절단 길이','Cuts/min = 1000 × line speed / cut length');
        limit.textContent=t('왕복 한 번에 한 번 절단합니다. 입력값은 왕복 주기만 바꿉니다. 톱날 회전수와 이송 거리는 모형의 예시입니다.',
          'One cut per round trip. Only the cycle period follows the inputs. Blade rotation and carriage travel are illustrative.');
      }else if(linear){
        result.textContent=`${display(value,3)} s · ${t('편도 이동','one-way travel')}`;
        formula.textContent=t('시간 = 이동 거리 / 평균 이동 속도','Time = stroke / mean velocity');
        limit.textContent=t('입력 거리를 모형의 전체 이동에 대응시킵니다. 평균 속도가 일정하다고 가정하며 가감속·보압·냉각 시간은 제외합니다.',
          'Input distance maps to the full model stroke at constant speed. Acceleration, packing and cooling are excluded.');
      }else{
        result.textContent=`${display(value)} rpm · ${display(value*6)} °/s`+(cut?` · ${display(value*edges)} ${t('회/분','cuts/min')}`:'');
        formula.textContent=motion==='screw'?'ω = 6 × RPM':cut?`RPM = 1000 × v / (L × ${edges})`:'RPM = 1000 × v / (π × D)';
        limit.textContent=cut?(kind==='straw'?t('표시한 횟수는 한 열 기준입니다. 4열 모형에서 커터가 한 바퀴 돌면 각 열을 한 번씩 자릅니다.',
          'Cuts per lane. Each rotation cuts each of the four model lanes once.'):
          t(`날 ${edges}개가 한 바퀴 도는 동안 스트랜드 한 가닥을 ${edges}번 자릅니다.`,`The ${edges}-edge rotor cuts each strand ${edges} times per revolution.`)):
          motion==='screw'?t('스크류 회전만 표시합니다. 토출량·점도·발열을 예측하지 않습니다.','Only screw rotation is linked. Output, viscosity and heat generation are not predicted.'):
          t('입력 직경에서 미끄럼이 없다고 가정합니다. 권취 직경 변화·연신·장력은 계산하지 않습니다.','Assumes no slip at the entered diameter. Roll buildup, draw and tension are excluded.');
      }
    }
    panel.querySelector('[data-study-drive]').onchange=event=>{
      halted();state.drive=event.target.value;inputFor('diameter').value=state[fieldKey('diameter')];calculate();
    };
    panel.querySelectorAll('[data-study-input]').forEach(input=>input.oninput=()=>{
      halted();state[fieldKey(input.dataset.studyInput)]=input.value===''?'':Number(input.value);calculate();
    });
    panel.querySelector('[data-study-reset]').onclick=()=>{
      halted();
      for(const input of panel.querySelectorAll('[data-study-input]')){
        if(input.closest('[hidden]'))continue;
        const key=fieldKey(input.dataset.studyInput);
        state[key]=example[key];input.value=example[key];
      }
      calculate();
    };
    panel.querySelector('[data-study-run]').onclick=()=>{
      calculate();if(!drive||run.disabled)return;
      start({...drive,onComplete:()=>{status.textContent=t('편도 이동 완료','One-way travel complete');}});
      status.textContent=drive.type==='travel'&&drive.seconds===0?t('이동 거리 0 · 정지','Zero distance · Stopped'):drive.type==='saw'&&!drive.cyclesPerMinute?t('정지','Stopped'):drive.type==='spin'&&drive.rpm===0?t('0 rpm · 정지','0 rpm · Stopped'):t('선택 동작 표시 중 · ','Showing selected motion · ')+state.scale+'×';
      host.querySelector('.motion-viewport')?.scrollIntoView({block:'nearest',behavior:'instant'});
    };
    panel.querySelector('[data-study-stop]').onclick=halted;
    figure.querySelector('img').onerror=()=>{figure.querySelector('figcaption small').textContent=t('상세 이미지를 열 수 없습니다. 공정 재생으로 돌아가세요.','Detail image unavailable. Return to Run.');};
    calculate();
    modes.add('study',panel,{leave(){halted();leave();}});
    modes.add('photo',figure,{enter:hold,leave:release});
    return {refresh:calculate,clearStatus:()=>{status.textContent='';}};
  }
  window.PHAEquipmentStudy={createModes,mount};
})();
