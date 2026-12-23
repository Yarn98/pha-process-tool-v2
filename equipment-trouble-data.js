/* Worked trouble examples for the 3D equipment (window.PHAEquipmentTroubleData).
   Every example states the cause it assumes; its operating levers are only valid once that cause is confirmed on the
   real line. Texts carry no set values. Stop criteria, photos and sources come from the troubleshooting data (kb);
   an example without a kb entry brings its own. Pairs are [Korean, English].
   lever.fix: -1 lower, 1 raise, 0 leave alone, 'do' a check or repair. lever.share: part of the example's response.
   view: camera of the close-up; stage or time: where the cycle stands when the example opens. */
(function(){
  'use strict';
  const L=(key,label,fix,share,why,watch,options)=>({key,label,fix,share,why,watch,...(options?{options}:{})});
  const S=(kind,id,kb,view,rest)=>({kind,id,kb,view,...rest});
  const HEAT_IN=['초기 용융부 온도','Heat in the first melting zones'],FEED=['공급량','Feed rate'],SPEED=['라인 속도','Line speed'];
  const scenarios=[
    /* ---- Compounding ---- */
    S('compounding','torque-spike','pha-kb-1',{center:[.30,1.05,0],zoom:9,position:[1.0,3.4,5]},{
      lamp:'red',trend:'rise',title:['토크 급등','Torque spike'],
      symptom:['구동 토크가 계속 오르고, 공급구에 펠릿이 차오릅니다. 녹지 않은 펠릿이 혼련부까지 밀려갑니다.','Drive torque keeps rising and pellets back up in the feed throat. Unmelted pellets reach the kneading section.'],
      assume:['공급량이 스크류의 처리 능력을 넘은 것으로 확인된 경우','The feed rate is confirmed to exceed what the screws can melt'],
      checks:[['공급량·토크·압력·실측 수지온도를 같은 시간축에 놓고 어느 값이 먼저 변했는지 봅니다.','Put feed rate, torque, pressure and measured melt temperature on one time axis and find which moved first.'],
        ['공급구 브리징과 후단 스크린 막힘이 없는지 먼저 확인합니다.','First rule out bridging in the throat and a blocked screen downstream.']],
      levers:[
        L('feed',FEED,-1,.55,['충만 길이가 줄어 토크가 함께 내려갑니다.','The filled length shortens and torque falls with it.'],['체류시간이 길어집니다. MI와 색을 함께 확인합니다.','Residence time grows. Check melt flow and colour.']),
        L('heat',HEAT_IN,1,.25,['펠릿이 일찍 무르면 단단한 펠릿을 짓누르는 토크가 줄어듭니다.','Pellets soften earlier, so less torque goes into crushing solids.'],['실측 수지온도가 그레이드 범위를 넘지 않는지 봅니다.','Keep the measured melt temperature inside the grade range.']),
        L('rpm',['스크류 회전수','Screw speed'],1,.20,['공급량이 같다면 회전수가 높을수록 충만도가 낮아집니다.','At the same feed rate a faster screw runs less filled.'],['전단열이 늘어 분자량이 떨어질 수 있습니다.','Shear heat rises and can lower molecular weight.'])],
      hmi:[[['구동 토크','Torque'],['상한 접근','Near limit'],['안정','Stable']],[['공급구','Feed throat'],['정체','Backing up'],['정상','Clear']],[['수지온도','Melt temp.'],['상승','Rising'],['안정','Stable']]]}),
    S('compounding','unmelted-gels','pha-kb-2',{center:[1.58,.925,0],zoom:26,position:[2.2,2.3,5]},{
      lamp:'amber',trend:'spots',title:['미용융 알갱이','Unmelted gels'],
      symptom:['스트랜드 표면에 좁쌀 같은 알갱이가 불규칙하게 솟습니다.','Grain-like lumps stand out at random on the strands.'],
      assume:['알갱이를 다시 가열했을 때 녹아, 이물이나 열화물이 아닌 미용융 수지로 확인된 경우','The lumps melt when reheated, so they are unmelted resin and not contamination or degraded material'],
      checks:[['알갱이, 스크린 잔류물, 정상 원료를 확대해서 비교합니다.','Compare the lumps, the screen residue and good feedstock under magnification.'],
        ['스크린 앞뒤 차압과 실측 수지온도를 기록합니다.','Record the pressure difference across the screen and the measured melt temperature.']],
      levers:[
        L('heat',HEAT_IN,1,.40,['혼련부에 닿기 전에 더 많은 펠릿이 녹습니다.','More of the pellets melt before the kneading section.'],['열화가 원인이면 알갱이가 오히려 늘어납니다.','If degradation is the cause, the lumps increase instead.']),
        L('feed',FEED,-1,.35,['용융 구간에 머무는 시간에 여유가 생깁니다.','The melt gets more time in the melting section.'],['지나치게 줄이면 체류시간이 길어져 분자량이 떨어질 수 있습니다.','Too low a rate lengthens residence time and can cost molecular weight.']),
        L('screen',['스크린 차압 확인·교체','Check and change the screen'],'do',.25,['막히거나 찢어진 스크린을 빼면 압력과 누출된 알갱이가 함께 줄어듭니다.','Replacing a blocked or torn screen lowers pressure and stops lumps passing.'],['더 촘촘한 망은 압력과 열 이력을 늘립니다.','A finer mesh adds pressure and heat history.'])],
      hmi:[[['스트랜드 외관','Strand surface'],['알갱이','Lumps'],['양호','Good']],[['스크린 차압','Screen dP'],['높음','High'],['안정','Stable']],[['수지온도','Melt temp.'],['낮음','Low'],['안정','Stable']]]}),
    S('compounding','vent-flooding','pha-kb-16',{center:[.48,1.10,0],zoom:14,position:[1.2,2.9,5]},{
      lamp:'red',trend:'rise',title:['벤트 역류','Vent flooding'],
      symptom:['대기 벤트로 수지가 밀려 올라와 개구부를 덮습니다.','Melt climbs out of the atmospheric vent and covers the opening.'],
      assume:['인서트 방향과 후단 저항은 정상이고, 벤트 앞에서 덜 녹은 것이 확인된 경우','Insert and downstream resistance are in order, and melting is confirmed to be incomplete ahead of the vent'],
      checks:[['벤트 인서트의 방향·마모·부착물과 후단 스크린·다이 저항을 먼저 봅니다.','Check the vent insert, its wear and deposits, and the screen and die resistance first.'],
        ['초기 공기 배출과 용융 탈기 중 어느 벤트에서 생기는지 구분합니다.','Tell whether it happens at the early air vent or at the melt devolatilisation vent.']],
      levers:[
        L('heat',HEAT_IN,1,.45,['벤트 전에 용융과 씰이 완성되어 벤트 아래가 부분 충만으로 돌아옵니다.','Melting and the seal finish before the vent, so the vent section runs part-filled again.'],['RPM과 공급량은 그대로 두고 비교합니다. 수지온도와 MI를 함께 봅니다.','Keep RPM and feed rate constant for the comparison and watch melt temperature and MFR.']),
        L('feed',FEED,-1,.30,['벤트 아래 충만도가 낮아집니다.','The section under the vent fills less.'],['체류시간이 길어집니다.','Residence time grows.']),
        L('insert',['인서트·스크린 점검','Check insert and screen'],'do',.25,['막힌 인서트나 스크린이 만드는 역압을 없앱니다.','Removes back pressure from a clogged insert or screen.'],['정지·감압·격리 절차 뒤에 작업합니다. 가동 중인 벤트에 공구를 넣지 않습니다.','Work only after stop, pressure relief and isolation. Never put tools into a running vent.'])],
      hmi:[[['대기 벤트','ATM vent'],['역류','Flooding'],['정상','Clear']],[['벤트 전 용융','Melting'],['부족','Incomplete'],['완료','Complete']],[['후단 압력','Head press.'],['상승','Rising'],['안정','Stable']]]}),
    S('compounding','strand-bubbles','pha-kb-16',{center:[1.58,.925,0],zoom:26,position:[2.2,2.3,5]},{
      lamp:'amber',trend:'spots',image:'assets/troubleshooting/vent-bubbles_section.webp',title:['스트랜드 기포','Strand bubbles'],
      symptom:['다이를 나온 스트랜드가 군데군데 부풀고 표면이 거칩니다.','Strands swell in places after the die and the surface turns rough.'],
      assume:['펠릿 수분이 그레이드 기준을 넘은 것으로 확인된 경우','Pellet moisture is confirmed to be above the grade limit'],
      checks:[['그레이드에 맞는 방법(예: 오븐 Karl Fischer)으로 펠릿 수분을 잽니다. 건조공기 이슬점은 대신할 수 없습니다.','Measure pellet moisture with a method verified for the grade, such as oven Karl Fischer. Dryer dew point is no substitute.'],
        ['진공 벤트의 진공도와 배관 막힘을 확인합니다.','Check the vacuum level and the vacuum line for blockage.']],
      levers:[
        L('dry',['건조 시간','Drying time'],1,.50,['용융 중 기화하고 가수분해를 일으키는 수분을 줄입니다.','Less water is left to vaporise and hydrolyse the melt.'],['온도와 시간이 지나치면 펠릿이 뭉칩니다.','Too much heat or time makes the pellets clump.']),
        L('vacuum',['진공 벤트의 진공도','Vacuum at the melt vent'],1,.30,['남은 수분과 휘발분을 다이 전에 빼냅니다.','Draws residual water and volatiles off before the die.'],['벤트로 수지가 올라오지 않는지 봅니다.','Watch that melt does not climb the vent.']),
        L('melt',['후단 수지온도','Melt temperature downstream'],-1,.20,['열분해로 생기는 휘발분을 줄입니다.','Reduces volatiles from thermal degradation.'],['압력과 미용융을 확인합니다.','Check pressure and unmelted material.'])],
      hmi:[[['펠릿 수분','Moisture'],['기준 초과','Above limit'],['기준 이내','Within limit']],[['진공 벤트','VAC vent'],['부족','Weak'],['정상','Normal']],[['스트랜드','Strands'],['기포','Bubbles'],['양호','Good']]]}),
    /* ---- Tube extrusion ---- */
    S('extrusion','die-drool','pha-kb-3',{center:[.35,1,0],zoom:24,position:[2,1.9,4.6]},{
      lamp:'amber',trend:'rise',title:['다이 드룰','Die drool'],
      symptom:['다이 립 둘레에 갈색 침적물이 자라고, 떨어져 나온 조각이 제품에 줄을 남깁니다.','Brown deposit grows around the die lip and pieces drag a line along the product.'],
      assume:['침적물이 열을 오래 받은 저분자 성분으로 확인된 경우','The deposit is confirmed to be low-molecular material from excess heat'],
      checks:[['침적이 시작되는 위치와 다시 쌓이기까지 걸리는 시간을 기록합니다.','Record where the deposit starts and how long it takes to return.'],
        ['압출물·원료·침적물의 색과 냄새, 가능하면 열분석 결과를 비교합니다.','Compare colour and odour of product, feedstock and deposit, and thermal analysis where available.']],
      levers:[
        L('clean',['다이 립 청소','Clean the die lip'],'do',.40,['쌓인 침적물을 없애 새로 시작하는 기준을 만듭니다.','Removes the deposit and gives a clean starting point.'],['설비의 정지·감압·청소 절차를 따릅니다.','Follow the stop, pressure relief and cleaning procedure.']),
        L('melt',['수지온도','Melt temperature'],-1,.35,['열화로 생기는 저분자 성분이 줄어듭니다.','Less low-molecular material forms.'],['미용융과 다이 압력 상승을 확인합니다.','Check for unmelted material and rising die pressure.']),
        L('rpm',['스크류 회전수','Screw speed'],-1,.25,['립 벽면의 전단과 전단열이 낮아집니다.','Shear at the lip wall and shear heat fall.'],['토출량이 줄고 체류시간이 길어집니다.','Output falls and residence time grows.'])],
      hmi:[[['다이 립','Die lip'],['침적','Deposit'],['깨끗함','Clean']],[['다이 압력','Die pressure'],['흔들림','Drifting'],['안정','Stable']],[['수지온도','Melt temp.'],['높음','High'],['안정','Stable']]]}),
    S('extrusion','surging',null,{center:[4.75,1,0],zoom:9,position:[5.6,3,4.6]},{
      lamp:'amber',trend:'swing',image:null,title:['외경 흔들림(서징)','Surging diameter'],
      symptom:['튜브 외경이 굵어졌다 가늘어지기를 되풀이하고, 다이 압력도 함께 출렁입니다.','The tube swells and thins again and again while die pressure swings with it.'],
      assume:['압력과 구동 전류가 함께 불규칙하게 흔들려 공급 불균일로 판단된 경우','Pressure and drive current swing together and irregularly, which points to uneven feeding'],
      checks:[['압력과 구동 전류의 흔들림을 겹쳐 봅니다. 함께 불규칙하면 공급 쪽, 전류는 그대로이고 압력만 일정한 주기면 계량부의 충만 부족을 의심합니다.','Overlay pressure and drive current. Irregular swings in both suggest feeding; a regular pressure cycle with steady current suggests a metering section that is not full.'],
        ['공급구 온도, 호퍼 브리징, 펠릿 입도와 재생재 비율을 확인합니다.','Check feed-throat temperature, hopper bridging, pellet size and regrind share.']],
      levers:[
        L('throat',['호퍼·공급구 냉각 점검','Check hopper and throat cooling'],'do',.55,['펠릿이 뭉치거나 막히지 않아야 스크류에 고르게 들어갑니다.','Pellets feed evenly only when they neither stick nor bridge.'],['공급구를 지나치게 식히면 결로가 생길 수 있습니다.','An over-cooled throat can collect condensation.']),
        L('rpm',['스크류 회전수','Screw speed'],-1,.45,['서징은 대체로 회전수가 높을수록 심해집니다.','Surging generally gets worse as screw speed rises.'],['토출량이 줄어든 만큼 인취도 맞춰야 외경이 유지됩니다.','Output falls, so the haul-off has to follow to keep the diameter.']),
        L('haul',['인취 속도','Haul-off speed'],0,.20,['흔들리는 외경을 인취로 쫓아가면 두 흔들림이 섞여 원인을 찾기 어렵습니다.','Chasing the diameter with the haul-off mixes two oscillations and hides the cause.'],['공급이 안정된 뒤 평균 외경을 맞출 때만 조정합니다.','Adjust it only to set the mean diameter once feeding is steady.'])],
      hmi:[[['다이 압력','Die pressure'],['출렁임','Swinging'],['안정','Stable']],[['구동 전류','Drive current'],['함께 변동','Swinging'],['안정','Stable']],[['튜브 외경','Tube OD'],['편차 큼','Varying'],['안정','Stable']]],
      stop:['압력이 설비 한도에 가까워지거나 진공 교정조에서 튜브가 끊기면 시험을 멈추고 이전 조건으로 돌아갑니다. 회전수를 낮춰 흔들림만 줄었다면 근본 원인은 남아 있습니다.','Stop and return to the previous condition if pressure nears the machine limit or the tube breaks in the sizing bath. If only a slower screw calmed it, the root cause is still there.'],
      sources:[{title:'SPE Extrusion Division, Consultants Corner Vol. 31 No. 2 (2004): Surging, J. Frankland',url:'https://extrusion.4spe.org/wp-content/uploads/2019/01/Vol31-02-03-Surging-SPE-Extrusion-Division-1-0-Wiki.pdf',scope:'서징 원인 구분, 전류·압력 비교, 회전수 영향 / causes, current and pressure comparison, effect of screw speed'}]}),
    /* ---- Sheet ---- */
    S('sheet','roll-sticking','pha-kb-4',{center:[.75,.56,0],zoom:7.5,position:[5.6,1.25,3.4]},{
      lamp:'red',trend:'swing',title:['롤 점착','Roll sticking'],
      symptom:['시트가 정해진 자리에서 떨어지지 않고 아래 롤을 따라 말려 올라갑니다. 떨어질 때마다 가로줄이 남습니다.','The sheet misses its release line, follows the lower roll and leaves a cross mark each time it lets go.'],
      assume:['박리 위치의 표면이 아직 무르고, 롤에서 빼는 열이 부족한 것으로 확인된 경우','The surface is still soft at the release line and the rolls are confirmed to remove too little heat'],
      checks:[['롤 표면온도(설정값 아님), 접촉시간, 박리 위치를 함께 기록합니다.','Record the roll surface temperature (not the set value), contact time and release position together.'],
        ['박리 직후 표면온도와 결정화 상태를 비교해 냉각 부족인지 결정화 지연인지 구분합니다.','Compare surface temperature and crystallinity just after release to separate slow cooling from slow crystallisation.']],
      levers:[
        L('roll',['롤 표면온도','Roll surface temperature'],-1,.45,['떨어지기 전에 빼는 열이 늘어 표면이 굳은 뒤 박리됩니다.','More heat leaves before release, so the surface is set when it parts.'],['결정화가 느린 그레이드는 온도를 내리면 더 붙을 수 있습니다. 이때는 반대로 시험합니다.','Slow-crystallising grades can stick more when cooler. Test the other direction then.']),
        L('line',SPEED,-1,.35,['롤에 닿아 있는 시간이 길어집니다.','Contact time on the rolls grows.'],['토출량을 함께 낮추지 않으면 시트가 두꺼워집니다.','Without a matching output cut the sheet gets thicker.']),
        L('clean',['롤 표면·접촉 점검','Check roll surface and contact'],'do',.20,['오염과 들뜬 접촉을 없애 폭 전체가 고르게 식습니다.','Removes dirt and lifted contact so the width cools evenly.'],['회전 중인 롤은 닦지 않습니다. 정지·격리 뒤에 작업합니다.','Never wipe a turning roll. Work after stop and isolation.'])],
      hmi:[[['박리 위치','Release line'],['밀림','Late'],['정상','Normal']],[['롤 표면온도','Roll surface'],['높음','High'],['안정','Stable']],[['인취 장력','Tension'],['출렁임','Swinging'],['안정','Stable']]]}),
    S('sheet','gauge-bands','pha-kb-5',{center:[1.75,.50,0],zoom:4.6,position:[3.6,4.4,4.6]},{
      lamp:'amber',trend:'profile',title:['폭 방향 두께 편차','Cross-web gauge bands'],
      symptom:['진행 방향으로 두꺼운 띠와 얇은 띠가 같은 자리에 계속 이어집니다.','Thick and thin bands run along the machine direction and stay in the same place.'],
      assume:['공급과 인취는 안정하고, 같은 폭 위치가 늘 두꺼워 다이 유량 편차로 확인된 경우','Feeding and haul-off are steady and the same position is always thick, which confirms uneven die flow'],
      checks:[['두께 분포를 시간별로 겹쳐, 자리가 고정된 띠인지 시간에 따라 변하는 서징인지 구분합니다.','Overlay gauge profiles over time to separate fixed bands from time-dependent surging.'],
        ['측정기 영점과 다이·롤 정렬을 먼저 확인합니다.','Check the gauge zero and the die and roll alignment first.']],
      levers:[
        L('lip',['두꺼운 자리의 다이 립 간격','Die gap at the thick position'],-1,.60,['그 폭 위치로 나오는 유량이 줄어듭니다.','Less melt leaves the die at that position.'],['옆자리도 함께 변합니다. 두께가 안정된 뒤 다시 재고 조금씩 조정합니다.','Neighbouring positions move too. Let the profile settle, measure again and adjust in small steps.']),
        L('zones',['다이 폭 방향 온도 균일화','Even out die temperature across the width'],'do',.25,['온도가 높은 자리로 유량이 몰리는 것을 줄입니다.','Keeps flow from favouring the hotter position.'],['표시값이 아니라 실제 온도 차이를 확인합니다.','Check the real difference, not only the display.']),
        L('nip',['롤 간격·정렬 점검','Check roll gap and alignment'],'do',.15,['롤 기울기로 생기는 좌우 편차를 없앱니다.','Removes a left-right taper caused by roll skew.'],['OEM 조정 절차를 따릅니다.','Follow the OEM adjustment procedure.']),
        L('line',SPEED,0,.15,['속도를 바꾸면 평균 두께만 변하고 띠는 남습니다.','Speed changes the mean gauge only; the bands remain.'],['평균 두께를 맞출 때만 사용합니다.','Use it only to set the mean gauge.'])],
      hmi:[[['폭 두께 편차','Cross-web'],['편차 큼','Wide'],['범위 이내','Within limit']],[['다이 압력','Die pressure'],['안정','Stable'],['안정','Stable']],[['인취 속도','Haul-off'],['안정','Stable'],['안정','Stable']]]}),
    /* ---- Injection ---- */
    S('injection','short-shot','pha-kb-6',{center:[.52,1.12,0],zoom:9,position:[-3.2,2.6,4.6]},{
      stage:3,lamp:'red',trend:'drop',title:['미충전','Short shot'],
      symptom:['게이트에서 먼 쪽이 채워지지 않고 끝이 둥글게 굳었습니다.','The end away from the gate stays unfilled with a rounded, frozen front.'],
      assume:['쿠션은 남아 있고 실제 사출압이 제한값에 닿아, 유로 저항이 원인으로 확인된 경우','Cushion remains and the actual injection pressure reaches its limit, which confirms flow resistance'],
      checks:[['보압 없이 충전만 한 제품의 멈춘 위치와 중량을 여러 샷 비교합니다.','Compare the stop position and weight of several fill-only shots.'],
        ['쿠션, 실제 압력·속도 곡선, V/P 전환 기록을 함께 봅니다.','Read cushion, actual pressure and speed curves and the V/P transfer record together.']],
      levers:[
        L('limit',['사출 속도·압력 제한','Injection speed and pressure limit'],1,.40,['굳기 전에 끝까지 밀어 넣을 여유가 생깁니다.','Leaves room to reach the end before the front freezes.'],['플래시와 번 마크를 확인합니다.','Watch for flash and burn marks.']),
        L('melt',['수지온도','Melt temperature'],1,.30,['점도가 낮아져 유로 저항이 줄어듭니다.','Viscosity falls and so does flow resistance.'],['열화 위험이 커지므로 그레이드 범위 안에서 시험합니다.','Degradation risk rises, so stay within the grade range.']),
        L('vent',['게이트·벤트 점검','Check gate and vents'],'do',.30,['막힌 게이트와 갇힌 공기의 저항을 없앱니다.','Removes resistance from a blocked gate or trapped air.'],['정지·격리 절차 뒤에 점검합니다.','Inspect only after stop and isolation.']),
        L('hold',['보압','Holding pressure'],0,.15,['채워지지 않은 형상을 보압으로 메우면 응력과 플래시가 먼저 생깁니다.','Forcing an unfilled shape with holding pressure brings stress and flash first.'],['충전이 끝까지 되는 것을 확인한 뒤 정합니다.','Set it after the part fills completely.'])],
      hmi:[[['제품 중량','Part weight'],['부족','Low'],['기준 이내','Within limit']],[['사출압','Inj. pressure'],['제한 도달','At limit'],['여유 있음','Has margin']],[['쿠션','Cushion'],['남음','Remains'],['일정','Constant']]]}),
    S('injection','silver-streak','pha-kb-7',{center:[.52,1.10,0],zoom:11,position:[-3.2,2.2,4.2]},{
      stage:3,lamp:'amber',trend:'spots',title:['은줄','Silver streaks'],
      symptom:['게이트에서 흐름 방향으로 은백색 줄이 번집니다.','Silvery lines spread from the gate along the flow.'],
      assume:['펠릿 수분이 그레이드 기준을 넘은 것으로 확인된 경우','Pellet moisture is confirmed to be above the grade limit'],
      checks:[['호퍼 출구에서 채취한 펠릿의 수분을 잽니다.','Measure moisture on pellets taken at the hopper outlet.'],
        ['줄의 위치가 샷마다 같은지, 체류 뒤 첫 샷에서 심한지 비교합니다.','Compare whether the lines repeat in place and whether the first shot after a pause is worse.']],
      levers:[
        L('dry',['건조 시간','Drying time'],1,.50,['용융 중 기화하는 수분을 줄입니다.','Less water is left to vaporise.'],['지나친 온도·시간은 펠릿 뭉침을 만듭니다.','Excess heat or time clumps the pellets.']),
        L('seal',['호퍼·이송 구간 밀폐','Seal hopper and conveying'],'do',.25,['말린 펠릿이 다시 습기를 먹지 않습니다.','Dried pellets do not pick moisture up again.'],['호퍼에 오래 남은 펠릿은 다시 측정합니다.','Measure again if pellets waited in the hopper.']),
        L('back',['배압','Back pressure'],1,.25,['계량 중 섞인 공기와 가스를 호퍼 쪽으로 밀어냅니다.','Pushes entrained air and gas back to the hopper.'],['전단열과 계량 시간이 늘어납니다.','Shear heat and dosing time increase.'])],
      hmi:[[['펠릿 수분','Moisture'],['기준 초과','Above limit'],['기준 이내','Within limit']],[['외관','Surface'],['은줄','Streaks'],['양호','Good']],[['계량 시간','Dosing time'],['불규칙','Irregular'],['일정','Constant']]]}),
    S('injection','flash','pha-kb-8',{center:[.52,1.10,0],zoom:11,position:[-3.2,2.2,4.2]},{
      stage:3,lamp:'red',trend:'rise',title:['플래시','Flash'],
      symptom:['파팅라인을 따라 얇은 수지 막이 밀려 나왔습니다.','A thin fin of polymer has squeezed out along the parting line.'],
      assume:['충전만 한 제품에는 없고 보압을 걸면 생기는 것으로 확인된 경우','Fill-only parts are clean and the fin appears once holding pressure is applied'],
      checks:[['충전만 한 제품과 보압을 건 제품을 나란히 비교합니다.','Compare fill-only and packed parts side by side.'],
        ['파팅면 접촉 자국, 벤트 깊이, 캐비티압 또는 수지압 이력을 확인합니다.','Check parting-face contact, vent depth and the cavity or melt pressure history.']],
      levers:[
        L('hold',['보압','Holding pressure'],-1,.50,['금형을 벌리는 힘이 줄어듭니다.','The force that opens the mould falls.'],['싱크, 중량, 치수를 함께 확인합니다.','Check sink, weight and dimensions as well.']),
        L('face',['파팅면·벤트 점검','Check parting face and vents'],'do',.30,['눌린 자국이나 이물이 만든 틈을 없앱니다.','Removes gaps from dents or debris.'],['손상이 보이면 생산을 멈추고 금형 정비로 넘깁니다.','Stop and hand the mould to maintenance if it is damaged.']),
        L('vp',['V/P 전환 시점','V/P transfer point'],-1,.20,['다 찬 뒤 속도 제어로 밀어붙이는 압력 튐을 줄입니다.','Avoids the pressure spike from speed control after the cavity is full.'],['너무 이르면 미충전이 생깁니다.','Too early a transfer leaves the part short.'],[['앞당김','Earlier'],['유지','Hold'],['늦춤','Later']]),
        L('clamp',['형체력','Clamp force'],0,.15,['틈의 원인을 확인하기 전에 형체력부터 올리면 파팅면 손상을 키울 수 있습니다.','Raising clamp force before finding the gap can worsen parting-face damage.'],['필요한 형체력은 투영면적과 캐비티압으로 검토합니다.','Review the need from projected area and cavity pressure.'])],
      hmi:[[['보압','Hold press.'],['과다','Excess'],['적정','Suitable']],[['파팅라인','Parting line'],['플래시','Flash'],['깨끗함','Clean']],[['제품 중량','Part weight'],['높음','High'],['기준 이내','Within limit']]]}),
    S('injection','sink-mark','pha-kb-9',{center:[.52,1.10,0],zoom:11,position:[-3.2,2.2,4.2]},{
      stage:3,lamp:'amber',trend:'drop',title:['싱크 마크','Sink marks'],
      symptom:['두꺼운 부위의 표면이 움푹 꺼져 빛이 휘어 보입니다.','The surface over thick sections dips and bends the reflections.'],
      assume:['보압시간을 늘릴수록 중량이 계속 늘어, 게이트가 굳기 전에 보압이 끝난 것으로 확인된 경우','Weight keeps rising with longer holding time, so holding ends before the gate freezes'],
      checks:[['보압시간별 제품 중량을 그려 더 늘지 않는 지점을 찾습니다.','Plot part weight against holding time and find where it levels off.'],
        ['꺼진 부위를 잘라 내부 보이드와 구분합니다.','Section the area to separate sink from an internal void.']],
      levers:[
        L('time',['보압 시간','Holding time'],1,.50,['게이트가 굳을 때까지 수축분을 채웁니다.','Feeds the shrinkage until the gate freezes.'],['게이트가 굳은 뒤에는 늘려도 효과가 없고 사이클만 길어집니다.','Beyond gate freeze it only lengthens the cycle.']),
        L('hold',['보압','Holding pressure'],1,.30,['수축하는 부위로 더 많은 수지를 보냅니다.','Sends more melt to the shrinking section.'],['플래시와 잔류응력을 확인합니다.','Watch flash and residual stress.']),
        L('cool',['두꺼운 부위 냉각 점검','Check cooling at the thick section'],'do',.20,['늦게 굳는 부위와 주변의 차이를 줄입니다.','Narrows the gap between late-freezing and thin areas.'],['설계 두께 차이가 크면 조건만으로 없애기 어렵습니다.','Large design thickness changes cannot be solved by settings alone.'])],
      hmi:[[['제품 중량','Part weight'],['부족','Low'],['기준 이내','Within limit']],[['게이트 고화','Gate freeze'],['전에 종료','Hold too short'],['확인','Confirmed']],[['표면','Surface'],['꺼짐','Sink'],['양호','Good']]]}),
    S('injection','warpage','pha-kb-10',{center:[.52,1.10,0],zoom:11,position:[.4,2.0,5.2]},{
      stage:3,lamp:'amber',trend:'steps',title:['휨','Warpage'],
      symptom:['취출한 제품이 한쪽으로 둥글게 휩니다.','The ejected part bows to one side.'],
      assume:['금형 양쪽의 표면온도가 달라 뜨거운 쪽으로 휘는 것으로 확인된 경우','The mould halves differ in surface temperature and the part bows towards the hot side'],
      checks:[['고정측과 이동측 금형의 표면온도를 직접 잽니다.','Measure the surface temperature of both mould halves directly.'],
        ['취출 직후와 보관 뒤의 휨 방향과 양을 같은 자세로 잽니다.','Measure bow direction and amount right after ejection and after storage in the same position.']],
      levers:[
        L('diff',['금형 양쪽의 온도 차','Temperature difference between mould halves'],-1,.50,['두 면이 같은 속도로 굳어 수축 차이가 줄어듭니다.','Both faces freeze at the same rate and shrink alike.'],['그레이드의 금형온도 범위 안에서 맞춥니다.','Balance them inside the grade mould range.']),
        L('time',['냉각 시간','Cooling time'],1,.30,['더 단단해진 뒤 취출됩니다.','The part is stiffer when it is ejected.'],['사이클이 길어집니다.','The cycle gets longer.']),
        L('eject',['이젝터 균형 점검','Check ejector balance'],'do',.20,['한쪽만 밀어 생기는 변형을 없앱니다.','Removes distortion from one-sided pushing.'],['핀 자국과 백화를 확인합니다.','Look for pin marks and whitening.'])],
      hmi:[[['금형 온도 차','Mould temp. gap'],['큼','Large'],['작음','Small']],[['제품 휨','Bow'],['초과','Out of limit'],['기준 이내','Within limit']],[['취출','Ejection'],['한쪽 쏠림','One-sided'],['균일','Even']]]}),
    /* ---- Blown film ---- */
    S('blownfilm','bubble-instability','pha-kb-12',{center:[.55,2,0],zoom:3.4,position:[3.2,2.7,6]},{
      lamp:'red',trend:'swing',title:['버블 흔들림','Bubble instability'],
      symptom:['버블이 좌우로 흔들리고 굵기가 오르내립니다.','The bubble sways sideways while its diameter pulses.'],
      assume:['토출은 안정하지만 에어링 바람이 한쪽으로 치우치고 연신이 큰 것으로 확인된 경우','Output is steady, but the air ring blows unevenly and the draw is high'],
      checks:[['토출량·다이압·버블 직경·프로스트 라인을 함께 기록해 먼저 흔들리는 값을 찾습니다.','Log output, die pressure, bubble diameter and frost line together and find what moves first.'],
        ['에어링 둘레의 풍속 차이와 주변 외풍을 확인합니다.','Check air speed around the ring and draughts in the hall.']],
      levers:[
        L('air',['에어링 균형·외풍 점검','Balance the air ring, stop draughts'],'do',.45,['둘레가 고르게 식어 버블을 한쪽으로 미는 힘이 없어집니다.','Even cooling removes the side force on the bubble.'],['풍량을 너무 올리면 버블이 떨립니다.','Too much air makes the bubble flutter.']),
        L('haul',['인취 속도','Haul-off speed'],-1,.30,['연신비가 낮아져 버블이 버틸 여유가 생깁니다.','A lower draw ratio leaves the melt more margin.'],['필름이 두꺼워집니다.','The film gets thicker.']),
        L('output',['토출량','Output'],-1,.25,['같은 냉각으로 더 낮은 위치에서 굳습니다.','With the same cooling the film sets lower.'],['인취와 함께 바꿔 두께를 다시 확인합니다.','Change it with the haul-off and recheck gauge.']),
        L('melt',['수지온도','Melt temperature'],0,.20,['흔들린다고 온도를 올리면 용융강도가 더 떨어집니다.','Raising it because the bubble sways lowers melt strength further.'],['미용융이 확인될 때만 따로 시험합니다.','Test it separately, only if unmelted resin is found.'])],
      hmi:[[['버블 직경','Bubble dia.'],['출렁임','Swinging'],['안정','Stable']],[['프로스트 라인','Frost line'],['오르내림','Moving'],['안정','Stable']],[['에어링','Air ring'],['치우침','Uneven'],['균일','Even']]]}),
    S('blownfilm','film-fisheyes','pha-kb-2',{center:[.55,1.75,0],zoom:5,position:[2.3,2.4,6]},{
      lamp:'amber',trend:'spots',title:['필름 피시아이','Film fish-eyes'],
      symptom:['필름에 렌즈처럼 빛을 모으는 점이 흩어져 올라갑니다.','Lens-like spots are scattered over the rising film.'],
      assume:['점의 중심이 녹지 않은 같은 수지로 확인된 경우','The core of the spots is confirmed to be unmelted resin of the same grade'],
      checks:[['점을 잘라 현미경으로 보고 스크린 잔류물과 비교합니다.','Cut the spots out, view them under a microscope and compare with the screen residue.'],
        ['재생재 비율과 이전 생산 그레이드를 확인합니다.','Check the regrind share and the grade that ran before.']],
      levers:[
        L('heat',['용융부 배럴 온도','Barrel temperature in the melting zone'],1,.40,['계량부에 닿기 전에 용융이 끝납니다.','Melting finishes before the metering section.'],['열화가 원인이면 점과 변색이 늘어납니다.','If degradation is the cause, spots and discolouration increase.']),
        L('rpm',['스크류 회전수','Screw speed'],-1,.30,['미용융이 앞으로 밀려가는 양이 줄어듭니다.','Less unmelted material is carried forward.'],['체류시간이 길어지고 버블 조건도 다시 맞춰야 합니다.','Residence time grows and the bubble must be reset.']),
        L('screen',['스크린 차압 확인·교체','Check and change the screen'],'do',.30,['막히거나 찢어진 스크린으로 새는 점을 막습니다.','Stops spots passing a blocked or torn screen.'],['더 촘촘한 망은 압력과 열 이력을 늘립니다.','A finer mesh adds pressure and heat history.'])],
      hmi:[[['필름 결점','Defects'],['증가','Rising'],['기준 이내','Within limit']],[['스크린 차압','Screen dP'],['높음','High'],['안정','Stable']],[['버블','Bubble'],['안정','Stable'],['안정','Stable']]]}),
    /* ---- Blow moulding ---- */
    S('blowmolding','parison-sag','pha-kb-13',{center:[.35,1.24,0],zoom:11,position:[1.6,1.9,6]},{
      time:.92,lamp:'amber',trend:'drop',title:['패리슨 처짐','Parison sag'],
      symptom:['패리슨 위쪽은 가늘어지고 아래쪽은 뭉쳐 길게 늘어집니다.','The parison thins at the top, collects at the bottom and hangs too long.'],
      assume:['금형이 닫히기까지 대기가 길고 자중으로 늘어지는 것으로 확인된 경우','The wait before mould closing is long and the parison is confirmed to stretch under its own weight'],
      checks:[['토출 시작부터 금형 닫힘까지 패리슨 길이를 시간별로 기록합니다.','Record parison length over time from the start of extrusion to mould closing.'],
        ['실측 수지온도와 헤드 체류시간을 확인합니다.','Check the measured melt temperature and the residence time in the head.']],
      levers:[
        L('wait',['금형 닫힘 대기시간','Wait before mould closing'],-1,.40,['매달려 있는 시간이 줄어 늘어짐이 줄어듭니다.','Less hanging time means less stretch.'],['토출 길이와 닫힘 시점이 어긋나지 않는지 봅니다.','Keep the drop length matched to the closing time.']),
        L('melt',['수지온도','Melt temperature'],-1,.40,['점도가 올라 자중으로 늘어지는 속도가 느려집니다.','Higher viscosity slows the stretch.'],['핀치오프 융착과 미용융을 확인합니다.','Check pinch-off welding and unmelted material.']),
        L('program',['패리슨 두께 프로그램 보정','Correct the parison programme'],'do',.20,['늦게 나오는 위쪽을 두껍게 해 처짐을 보상합니다.','A thicker late section makes up for the stretch.'],['용기 높이별 벽 두께를 매번 확인합니다.','Check wall thickness over the height every time.'])],
      hmi:[[['패리슨 길이','Parison length'],['초과','Too long'],['일정','Constant']],[['수지온도','Melt temp.'],['높음','High'],['안정','Stable']],[['대기시간','Wait time'],['김','Long'],['적정','Suitable']]]}),
    S('blowmolding','uneven-wall','pha-kb-13',{center:[.35,1.21,.3],zoom:11,position:[1.4,2.4,6]},{
      time:.63,lamp:'amber',trend:'profile',image:'assets/troubleshooting/blowmolding-wall_section.webp',title:['용기 벽 두께 불균일','Uneven bottle wall'],
      symptom:['어깨와 모서리는 얇아 비치고, 바닥 핀치오프 쪽은 두껍게 뭉칩니다.','Shoulder and corners are thin and see-through while the pinch-off end is heavy.'],
      assume:['패리슨 길이는 일정한데 늘 같은 높이의 벽이 얇은 것으로 확인된 경우','Parison length is constant and the wall is always thin at the same height'],
      checks:[['용기를 높이와 둘레 방향으로 나눠 벽 두께를 잽니다.','Measure the wall in a grid over height and circumference.'],
        ['둘레 방향 편차는 다이·코어 중심을, 높이 방향 편차는 프로그램을 먼저 봅니다.','For variation around the wall check die centring; for variation over height check the programme.']],
      levers:[
        L('program',['얇은 높이의 패리슨 두께','Parison thickness at the thin height'],1,.60,['그 높이로 보내는 수지가 늘어납니다.','More polymer goes to that height.'],['전체 중량과 다른 높이의 두께를 함께 봅니다.','Watch total weight and the other heights.']),
        L('centre',['다이·코어 중심 맞춤','Centre die and core'],'do',.25,['한쪽으로 치우친 두께를 없앱니다.','Removes a one-sided wall.'],['OEM 조정 절차를 따릅니다.','Follow the OEM adjustment procedure.']),
        L('head',['헤드 온도 편차 점검','Check head temperature balance'],'do',.15,['둘레 방향 유량 차이를 줄입니다.','Reduces flow differences around the die.'],['설정값이 아니라 실제 온도를 비교합니다.','Compare real temperatures, not set values.']),
        L('air',['블로우 공기압','Blow pressure'],0,.15,['공기압은 벽 두께 분포를 고르게 만들지 못합니다.','Blow pressure does not even out the wall distribution.'],['누설과 블로우아웃이 있으면 압력을 올리지 않습니다.','Do not raise it when there is leakage or blow-out.'])],
      hmi:[[['어깨 두께','Shoulder wall'],['얇음','Thin'],['기준 이내','Within limit']],[['바닥 두께','Base wall'],['두꺼움','Heavy'],['기준 이내','Within limit']],[['패리슨 길이','Parison length'],['일정','Constant'],['일정','Constant']]]}),
    /* ---- Cast film ---- */
    S('castfilm','draw-resonance','pha-kb-14',{center:[1.55,.62,0],zoom:3.4,position:[2.6,4.2,4.4]},{
      lamp:'red',trend:'swing',image:'assets/troubleshooting/castfilm-resonance_full.webp',title:['드로 레조넌스','Draw resonance'],
      symptom:['필름 폭과 두께가 일정한 주기로 넓어졌다 좁아집니다.','Film width and thickness swell and shrink at a steady period.'],
      assume:['토출 압력은 일정한데 폭과 두께만 주기적으로 변하는 것으로 확인된 경우','Die pressure is steady while only width and thickness cycle'],
      checks:[['폭·두께의 주기를 토출 압력, 롤 회전 주기와 비교합니다.','Compare the width and gauge period with die pressure and roll revolution.'],
        ['에어갭과 드로비(인취 속도/다이 출구 속도)를 기록합니다.','Record the air gap and the draw ratio (line speed over die exit speed).']],
      levers:[
        L('haul',['인취 속도(드로비)','Haul-off speed (draw ratio)'],-1,.55,['드로비가 임계값 아래로 내려가면 주기적인 변동이 사라집니다.','Below the critical draw ratio the oscillation dies out.'],['필름이 두꺼워집니다. 토출량과 함께 다시 맞춥니다.','The film gets thicker. Rebalance with output.']),
        L('gap',['에어갭 단계 시험','Step test of the air gap'],'do',.25,['에어갭의 영향은 폭과의 비에 따라 달라집니다. 변동이 줄어드는 방향을 찾습니다.','The effect depends on the gap-to-width ratio. Find the direction that calms the web.'],['폭 수축과 롤 접촉 위치가 함께 변합니다.','Neck-in and the contact line move too.']),
        L('feed',['공급·토출 안정 점검','Check feed and output stability'],'do',.20,['다른 주기의 서징이 겹치지 않게 합니다.','Keeps a separate surge from overlapping.'],['압력 기록으로 확인합니다.','Confirm it on the pressure record.'])],
      hmi:[[['필름 폭','Film width'],['주기 변동','Cycling'],['안정','Stable']],[['두께','Gauge'],['주기 변동','Cycling'],['안정','Stable']],[['다이 압력','Die pressure'],['안정','Stable'],['안정','Stable']]],
      sources:[{title:'F. Chambon, S. Ohlsson, D. Silagy (1996): Validation of a model for the cast-film process',url:'https://www.osti.gov/biblio/602824-validation-model-cast-film-process',scope:'드로비와 웹 종횡비에 따른 드로 레조넌스 영역(초록, LLDPE) / draw resonance zone against draw ratio and web aspect ratio (abstract, LLDPE)'},
        {title:'M. Bechert (2020): Non-Newtonian effects on draw resonance in film casting',url:'https://arxiv.org/abs/2001.03363',scope:'임계 드로비와 유변 특성(초록) / critical draw ratio and rheology (abstract)'}]}),
    S('castfilm','neck-in','pha-kb-14',{center:[.62,1.16,0],zoom:6,position:[5.6,2,2.4]},{
      lamp:'amber',trend:'drop',image:'assets/troubleshooting/castfilm-neckin_full.webp',title:['폭 수축(네크인)','Neck-in'],
      symptom:['다이를 나온 필름이 칠 롤에 닿기 전에 좁아지고 양 끝이 두꺼워집니다.','The film narrows before it meets the chill roll and its edges thicken.'],
      assume:['폭이 줄어든 상태로 일정하고, 에어갭에서 수축하는 것으로 확인된 경우','The width is steadily narrow and the loss is confirmed to happen in the air gap'],
      checks:[['다이 폭, 칠 롤 접촉 폭, 권취 폭을 차례로 잽니다.','Measure die width, width at the chill roll and wound width in turn.'],
        ['양 끝의 두꺼운 테두리 폭을 기록합니다.','Record how wide the thick edge bead is.']],
      levers:[
        L('gap',['에어갭','Air gap'],-1,.50,['폭이 줄어들 거리가 짧아집니다.','There is less distance in which to shrink.'],['다이와 롤의 간섭, 드로 안정성을 확인합니다.','Check die-to-roll clearance and draw stability.']),
        L('haul',['인취 속도','Haul-off speed'],-1,.30,['길이 방향 연신이 약해집니다.','Less stretch along the machine direction.'],['필름이 두꺼워집니다.','The film gets thicker.']),
        L('edge',['에지 고정·에어 나이프 점검','Check edge pinning and air knife'],'do',.20,['롤에 닿는 순간 양 끝을 붙잡아 줍니다.','Holds the edges as they reach the roll.'],['바람이 세면 용융막이 떨립니다.','Too much air makes the melt curtain flutter.'])],
      hmi:[[['접촉 폭','Contact width'],['좁음','Narrow'],['기준 이내','Within limit']],[['에지 두께','Edge bead'],['두꺼움','Heavy'],['보통','Normal']],[['다이 압력','Die pressure'],['안정','Stable'],['안정','Stable']]]}),
    S('castfilm','unstable-release','pha-kb-14',{center:[.8,.7,0],zoom:6,position:[5.7,1.9,2.4]},{
      lamp:'amber',trend:'swing',image:'assets/troubleshooting/castfilm-release_full.webp',title:['박리 불안','Unstable release'],
      symptom:['칠 롤에서 떨어지는 선이 앞뒤로 움직이고 필름이 순간순간 처집니다.','The release line on the chill roll wanders and the film slackens at moments.'],
      assume:['롤 표면 오염과 고르지 못한 접촉으로 일부가 늦게 떨어지는 것으로 확인된 경우','Roll deposits and uneven contact are confirmed to delay release in places'],
      checks:[['박리선의 위치를 영상으로 기록해 롤 한 바퀴 주기와 비교합니다.','Film the release line and compare it with one roll revolution.'],
        ['롤 표면온도와 박리 직후 필름 온도를 폭 방향으로 잽니다.','Measure roll surface and film temperature across the width at release.']],
      levers:[
        L('clean',['롤 청소·접촉 점검','Clean the roll, check contact'],'do',.40,['같은 자리에서 반복해 붙는 원인을 없앱니다.','Removes the spots that keep grabbing the film.'],['회전 중인 롤은 닦지 않습니다. 정지·격리 뒤에 작업합니다.','Never wipe a turning roll. Work after stop and isolation.']),
        L('roll',['칠 롤 온도','Chill-roll temperature'],-1,.35,['박리 전에 표면이 더 단단해집니다.','The surface is firmer at release.'],['결정화가 느린 그레이드는 반대로 반응할 수 있습니다.','Slow-crystallising grades can respond the other way.']),
        L('tension',['박리 장력','Release tension'],1,.25,['박리선이 한자리에 머뭅니다.','Holds the release line in place.'],['필름이 늘어나거나 주름이 생기지 않는지 봅니다.','Watch for stretching and wrinkles.'])],
      hmi:[[['박리 위치','Release line'],['이동','Wandering'],['고정','Fixed']],[['장력','Tension'],['출렁임','Swinging'],['안정','Stable']],[['롤 표면','Roll surface'],['자국','Marks'],['깨끗함','Clean']]]}),
    /* ---- Straw ---- */
    S('straw','ovality','pha-kb-15',{center:[7.4,.98,.02],zoom:62,position:[8.1,2.9,3.2]},{
      lamp:'amber',trend:'drop',image:'assets/troubleshooting/straw-oval_full.webp',title:['스트로 타원','Oval straws'],
      symptom:['원형으로 나온 튜브가 수조를 지나며 납작해집니다.','Tubes leave the die round and flatten on the way through the bath.'],
      assume:['다이 출구는 원형인데 사이징조 이후 납작해지는 것으로 확인된 경우','The tube is confirmed round at the die and flat after the sizing tank'],
      checks:[['다이, 사이징조, 수조 끝, 인취 뒤에서 장축과 단축을 잽니다.','Measure long and short axis after the die, the sizing tank, the bath and the haul-off.'],
        ['네 가닥을 따로 기록해 한 가닥만의 문제인지 봅니다.','Record the four lanes separately to see whether only one is affected.']],
      levers:[
        L('vacuum',['사이징조 진공도','Sizing-tank vacuum'],1,.40,['튜브 바깥면이 사이징 구멍에 고르게 붙습니다.','The tube wall sits evenly against the sizing bore.'],['끌림과 표면 자국을 확인합니다.','Watch drag and surface marks.']),
        L('grip',['인취 벨트 누름','Haul-off belt grip'],-1,.30,['덜 굳은 튜브를 누르는 힘이 줄어듭니다.','Less force squeezes a tube that is still soft.'],['벨트가 미끄러지면 외경이 변합니다.','Belt slip changes the diameter.']),
        L('line',SPEED,-1,.30,['수조에 머무는 시간이 늘어 벨트 전에 형상이 굳습니다.','More time in the bath sets the shape before the belts.'],['토출량과 함께 맞춰 벽 두께를 확인합니다.','Match output and check the wall.'])],
      hmi:[[['진원도','Roundness'],['벗어남','Out of limit'],['기준 이내','Within limit']],[['사이징 진공','Sizing vacuum'],['낮음','Low'],['안정','Stable']],[['벨트 누름','Belt grip'],['강함','High'],['적정','Suitable']]]}),
    S('straw','cut-cracks','pha-kb-15',{center:[7.4,.98,.02],zoom:62,position:[8.1,2.9,3.2]},{
      lamp:'red',trend:'steps',image:'assets/troubleshooting/straw-crack_full.webp',title:['절단 균열','Cutting cracks'],
      symptom:['자른 끝이 하얗게 변하고 길이 방향으로 갈라집니다.','Cut ends turn white and split along the length.'],
      assume:['수조를 나온 튜브는 온전하고 절단 직후에만 갈라지는 것으로 확인된 경우','Tubes leave the bath intact and are confirmed to split only at the cut'],
      checks:[['절단 전 튜브와 절단 뒤 끝단을 같은 배율로 비교합니다.','Compare the tube before the cutter and the cut end at the same magnification.'],
        ['날의 사용 시간, 이 빠짐, 날과 부싱 사이 간극을 확인합니다.','Check blade hours, chips and the clearance between blade and bushing.']],
      levers:[
        L('blade',['날 교체·간극 점검','Change the blade, check clearance'],'do',.50,['누르고 찢는 대신 깨끗하게 자릅니다.','Cuts cleanly instead of pressing and tearing.'],['커터는 정지·잠금 뒤에만 엽니다.','Open the cutter only after stop and lockout.']),
        L('temp',['커터 앞 튜브 온도','Tube temperature at the cutter'],1,.25,['튜브가 조금 더 질긴 상태에서 잘립니다.','The tube is cut while it is a little tougher.'],['너무 무르면 끝이 눌립니다.','If too soft, the ends are crushed.']),
        L('line',SPEED,-1,.25,['날이 닿을 때의 충격과 잼이 줄어듭니다.','Reduces impact and jams at the blade.'],['절단 길이를 다시 확인합니다.','Recheck the cut length.'])],
      hmi:[[['절단면','Cut face'],['균열','Cracks'],['양호','Good']],[['날 상태','Blade'],['점검 필요','Check'],['정상','Normal']],[['절단 길이','Cut length'],['안정','Stable'],['안정','Stable']]]}),
    S('straw','size-drift','pha-kb-15',{center:[5.905,1,.02],zoom:60,position:[6.7,2.7,4.4]},{
      lamp:'amber',trend:'swing',image:'assets/troubleshooting/straw-dimension_full.webp',title:['외경 변화','Diameter drift'],
      symptom:['스트로 외경이 천천히 커졌다 작아지기를 되풀이합니다.','The straw diameter slowly grows and shrinks again.'],
      assume:['외경 변화가 인취 속도의 흔들림과 같은 주기인 것으로 확인된 경우','The diameter is confirmed to cycle in step with the haul-off speed'],
      checks:[['외경, 인취 속도, 다이 압력을 같은 시간축에 놓고 주기를 비교합니다.','Compare the periods of diameter, haul-off speed and die pressure on one time axis.'],
        ['보관 뒤 치수를 다시 재 후결정화 수축과 구분합니다.','Measure again after storage to separate it from post-crystallisation shrinkage.']],
      levers:[
        L('belt',['인취 벨트 미끄럼·구동 점검','Check belt slip and drive'],'do',.50,['가닥을 당기는 속도가 일정해집니다.','The lanes are pulled at a constant speed.'],['누름을 올려 해결하면 타원이 생길 수 있습니다.','Fixing it with more grip can make the straws oval.']),
        L('feed',['공급·다이 압력 점검','Check feed and die pressure'],'do',.30,['토출 쪽 흔들림이 겹치지 않게 합니다.','Keeps output variation from adding to it.'],['압력 기록으로 확인합니다.','Confirm it on the pressure record.']),
        L('line',SPEED,-1,.20,['냉각과 치수가 안정될 시간이 늘어납니다.','More time for cooling and size to settle.'],['생산량이 줄어듭니다.','Output falls.'])],
      hmi:[[['스트로 외경','Straw OD'],['변동','Drifting'],['안정','Stable']],[['인취 속도','Haul-off'],['흔들림','Swinging'],['안정','Stable']],[['다이 압력','Die pressure'],['안정','Stable'],['안정','Stable']]]})
  ];
  /* Teaching response, not a prediction: 1 is the full fault, 0 stable. A lever moved the right way takes its share
     off, the wrong way adds to the fault, and a lever that should rest only adds noise. */
  const answers=(lever,value)=>lever.fix===0?!value:lever.fix==='do'?value===1:value===lever.fix;
  function severity(scenario,levers={}){
    let level=1;
    for(const lever of scenario.levers){
      const value=levers[lever.key]||0;if(!value)continue;
      level+=lever.fix===0?lever.share:answers(lever,value)?-lever.share:lever.share*.6;
    }
    return Math.min(1.25,Math.max(0,Math.round(level*1000)/1000));
  }
  const nextLever=(scenario,levers={})=>scenario.levers.find(lever=>!answers(lever,levers[lever.key]||0))||null;
  const api={version:'2026-12-24',scenarios,severity,answers,nextLever,forKind:kind=>scenarios.filter(item=>item.kind===kind),forKb:kb=>scenarios.filter(item=>item.kb===kb)};
  if(typeof window!=='undefined')window.PHAEquipmentTroubleData=api;
  if(typeof module!=='undefined')module.exports=api;
})();
