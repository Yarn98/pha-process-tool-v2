/* PHA work area. Keep form data, reference status and history in the existing app. */
(function () {
  'use strict';
  const byId = id => document.getElementById(id);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const t = (ko, en) => LANG === 'ko' ? ko : en;
  const labels = {
    grade: ['재료 · 그레이드', 'Material grade'], start: ['공정 조건 열기', 'Open Process Conditions'],
    chat: ['대화', 'Chat'], settings: ['연결 설정', 'Connection settings'],
    moldMode: ['금형 모드', 'Mold mode'],
    moldGeneral: ['일반용 (40 °C)', 'General (40 °C)'],
    moldHigh: ['고내열 시험 (110–120 °C)', 'High-heat trial (110–120 °C)'],
    moldNotice: ['고온 운전 가능한 금형·온조기인지 확인하세요. 내열 성능은 별도 시험이 필요합니다.', 'Verify mold and controller capability. Confirm heat performance separately.'],
    setup: ['재료 선택', 'Setup'], entry: ['조건 입력', 'Setpoints'], model: ['설비 3D', '3D equipment'],
    basis: ['자료 근거', 'References'], results: ['입력 결과', 'Readouts'], crystal: ['결정화', 'Crystallization'],
    notes: ['메모', 'Notes'], saveShort: ['저장', 'Save'], next: ['다음 빈칸', 'Next blank'],
    field: ['항목', 'Parameter'], value: ['입력값', 'Value'], reference: ['참고 범위 · 출처', 'Reference & source'],
    edit: ['참고 범위 편집', 'Edit references'], rangeNote: ['수정 범위는 현재 재료·공정에만 적용됩니다.', 'Edits apply only to this grade and process.'],
    csv: ['CSV 가져오기', 'Import CSV'], json: ['JSON 가져오기', 'Import JSON'], exportAll: ['전체 내보내기', 'Export all'],
    allValues: ['전체 입력값과 참고 범위 비교', 'Compare all entries with references'],
    find: ['빠른 찾기', 'Quick find'], close: ['닫기', 'Close'], calcTitle: ['공정 KPI 계산기', 'Process calculators'],
    residence: ['체류시간', 'Residence time'], cooling: ['냉각시간', 'Cooling time'], film: ['필름 두께', 'Film thickness'],
    coolingTitle: ['사출품 냉각시간 예측', 'Injection cooling time'], filmTitle: ['블로운 필름 두께', 'Blown film thickness']
  };
  const short = {
    setup: ['선택', 'Setup'], entry: ['입력', 'Input'], model: ['설비 3D', '3D'],
    basis: ['근거', 'Refs'], results: ['결과', 'HMI'], crystal: ['결정화', 'Crystal'], notes: ['메모', 'Notes']
  };
  const mobile = {
    proc: ['공정', 'Process'], hist: ['이력', 'History'], calc: ['계산기', 'Calc'],
    flash: ['플래시', 'Flash'], more: ['더보기', 'More']
  };
  const processes = {
    injection: ['사출 성형', 'Injection molding'], sheet: ['시트 압출', 'Sheet extrusion'],
    extrusion: ['프로파일/일반 압출', 'Profile / general extrusion'],
    blownfilm: ['블로운 필름', 'Blown film'], blowmolding: ['블로우 몰딩', 'Blow molding'],
    castfilm: ['캐스트 필름', 'Cast film']
  };
  const paths = {
    search: 'M16 16l5 5M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0Z',
    up: 'M5 12l7-7 7 7M12 5v15', input: 'M4 6h6m4 0h6M4 12h11m4 0h1M4 18h2m4 0h10M10 4v4m5 2v4m-5 2v4',
    cube: 'M12 2l9 5v10l-9 5-9-5V7l9-5ZM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5',
    book: 'M12 6c-3-2-6-2-10-2v15c4 0 7 0 10 2 3-2 6-2 10-2V4c-4 0-7 0-10 2Zm0 0v15',
    chart: 'M3 3v17h18M7 14l4-5 4 3 6-8', crystal: 'M12 2v20M3.3 7l17.4 10M3.3 17 20.7 7M8 4l4 3 4-3M8 20l4-3 4 3M3 12l4-3-1-4M21 12l-4 3 1 4',
    note: 'M14 4H4v16h16V10M10 14l1-4L19 2l3 3-8 8Z',
    save: 'M4 3h13l4 4v14H3V3h1ZM8 3v6h8V3M7 21v-8h10v8',
    hist: 'M3 5v5h5M3 10a9 9 0 1 1 .8 6M12 7v6l3 2',
    calc: 'M5 2h14v20H5ZM8 6h8M8 11h1m3 0h.1M15 11h1M8 15h1m3 0h.1M15 15h1M8 18h1m3 0h.1M15 18h1',
    flash: 'M12 3 2 21h20ZM12 9v5m0 3v.2',
    more: 'M3 4h18M3 12h18M3 20h18'
  };
  function icon(name) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    const path = document.createElementNS(svg.namespaceURI, 'path');
    path.setAttribute('d', paths[name]);
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.classList.add('work-icon');
    svg.appendChild(path);
    return svg;
  }
  function translate() {
    for (const el of all('[data-ui]')) {
      const key = el.dataset.ui;
      el.textContent = t(...labels[key]);
      if (short[key] && el.dataset.jump) {
        const compact = document.createElement('span');
        compact.textContent = t(...short[key]);
        const full = document.createElement('span');
        full.textContent = el.textContent;
        el.replaceChildren(full, compact);
        el.setAttribute('aria-label', full.textContent);
      }
    }
    for (const el of all('[data-icon]')) {
      el.querySelector('.work-icon')?.remove();
      el.prepend(icon(el.dataset.icon));
    }
    for (const btn of all('.mtb-item')) {
      const key = btn.dataset.tab;
      btn.firstElementChild.replaceChildren(icon(key === 'proc' ? 'input' : key));
      btn.lastElementChild.textContent = t(...mobile[key]);
    }
    for (const option of byId('process').options) {
      if (processes[option.value]) option.textContent = t(...processes[option.value]);
    }
    document.querySelector('.tabs').setAttribute('aria-label', t('메뉴', 'Menu'));
    byId('workNav').setAttribute('aria-label', t('공정 바로가기', 'Process shortcuts'));
    byId('calcNav').setAttribute('aria-label', t('계산기 바로가기', 'Calculator shortcuts'));
    byId('mobileTabBar').setAttribute('aria-label', t('메뉴', 'Menu'));
    document.querySelector('.fab').setAttribute('aria-label', I18N[LANG].save);
    for (const el of all('[data-lang-choice]')) el.setAttribute('aria-pressed', String(el.dataset.langChoice === LANG));
    for (const [id, hint] of [
      ['historyQuery', t('그레이드, 공정, 메모 검색', 'Find grade, process or note')],
      ['findQuery', t('메뉴, 입력 항목, 계산기 검색', 'Search menus, setpoints or calculators')]
    ]) {
      byId(id).placeholder = hint;
      byId(id).setAttribute('aria-label', hint);
    }
    byId('findOpen').setAttribute('aria-label', t(...labels.find));
    translateCalculators();
    refreshParamTable();
    renderHistory();
    window.PHAHmiPanel?.render();
  }
  let timer;
  function notify(message) {
    const outlet = byId('saveMessage');
    clearTimeout(timer);
    outlet.textContent = message;
    outlet.hidden = false;
    timer = setTimeout(() => { outlet.hidden = true; }, 4200);
  }
  const rows = () => all('#dynamicFields .group');
  let onlyReferences = false;
  let lastTarget = '';
  function refresh(states) {
    const entries = rows();
    const count = entries.filter(row => row.dataset.reference === 'true').length;
    if (!count) onlyReferences = false;
    const done = states.filter(s => s !== 'empty' && s !== 'invalid').length;
    byId('entryCount').textContent = t('입력 ', 'Entered ') + done + ' / ' + entries.length;
    const filter = byId('referenceOnly');
    filter.disabled = !count;
    filter.textContent = count ? t('참고 범위만 ', 'With reference ') + count : t('참고 범위 없음', 'No reference ranges');
    filter.setAttribute('aria-pressed', String(onlyReferences));
    for (const row of entries) row.hidden = onlyReferences && row.dataset.reference !== 'true';
    const issues = states.filter(s => s === 'warn' || s === 'invalid').length;
    byId('nextOutside').hidden = !issues;
    byId('nextOutside').textContent = t('확인 필요 ', 'Review ') + issues;
    byId('nextEmpty').disabled = !entries.some(row => !row.hidden && row.dataset.state === 'empty');
  }
  function revealField(input) {
    if (!input) return;
    if (input.parentElement.hidden) {
      onlyReferences = false;
      refreshParamTable();
    }
    lastTarget = input.id;
    input.focus({preventScroll:true});
    input.scrollIntoView({block:'center', behavior:'instant'});
  }
  function seek(eligible) {
    const fields = rows().filter(row => !row.hidden).map(row => row.querySelector('input'));
    const start = fields.findIndex(el => el.id === lastTarget) + 1;
    const next = fields.slice(start).concat(fields.slice(0, start)).find(input => eligible(input.parentElement.dataset.state));
    if (next) revealField(next);
  }
  function matchingHistory(saved) {
    const term = byId('historyQuery').value.trim().toLowerCase();
    const matches = term ? saved.filter(row => {
      const name = processes[row?.proc];
      return [row?.grade, row?.proc, row?.notes, ...(Array.isArray(name) ? name : [])]
        .some(value => historyCellText(value).toLowerCase().includes(term));
    }) : saved;
    const last = saved.at(-1);
    byId('tsHint').textContent = last?.ts != null ? t('최근 저장 ', 'Last saved ') + historyDateText(last.ts) : '';
    const total = matches.length;
    const count = Math.min(200,total);
    byId('historyCount').textContent = t(count+'건 표시 / 전체 '+saved.length+'건', count+' shown / '+saved.length+' total');
    byId('historyEmpty').hidden = total > 0;
    byId('histBody').closest('.tablewrap').hidden = total === 0;
    byId('historyPrompt').textContent = saved.length
      ? t('일치하는 이력이 없습니다.', 'No matching records.')
      : t('아직 저장된 기록이 없습니다. 공정 조건에서 입력값이나 메모를 저장하세요.', 'No records yet. Save a value or note in Process Conditions.');
    const action = byId('historyAction');
    action.textContent = saved.length ? t('검색 지우기', 'Clear search') : t('공정 조건 열기', 'Open Process Conditions');
    action.onclick = () => {
      if (!saved.length) return switchTab('proc');
      byId('historyQuery').value = '';
      renderHistory();
      byId('historyQuery').focus();
    };
    return matches;
  }
  function markActive(tab) {
    const direct = mobile[tab] !== undefined;
    for (const button of all('.tab, .mtb-item, #morePopover button')) {
      const current = button.dataset.tab === tab || (!direct && button.id === 'moreBtn');
      button.classList.toggle('active', current);
      if (current) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    }
  }
  function navigate(tab) {
    markActive(tab);
    const selected = document.querySelector('.tabs .active');
    if (selected) {
      const tabs = selected.parentElement;
      tabs.scrollLeft += selected.getBoundingClientRect().left - tabs.getBoundingClientRect().left
        - (tabs.clientWidth - selected.offsetWidth) / 2;
    }
    window.scrollTo({ top:0, behavior:'instant' });
  }
  function jump(id, tab='proc') {
    if (!byId(tab).classList.contains('active')) switchTab(tab);
    const el = id === 'basis' ? document.querySelector('.atlas-evidence') : byId(id);
    if (!el) return;
    if (id === 'xtalPanel') el.querySelector('details').open = true;
    if (id === 'selection') {
      window.scrollTo({top:0,behavior:'instant'});
      byId('grade').focus({preventScroll:true});
      return;
    }
    if (!el.matches('input,textarea,button,select')) el.tabIndex = -1;
    el.focus({preventScroll:true});
    el.scrollIntoView({block:id === 'notes' ? 'center' : 'start',behavior:'instant'});
  }
  function findItems() {
    const items = [];
    const add = (label, group, words, action) => items.push({label,group,words,action});
    for (const button of all('.tabs .tab')) {
      const key = button.dataset.i18n;
      add(button.textContent, t('메뉴','Menu'), [I18N.ko[key],I18N.en[key]], () => switchTab(button.dataset.tab));
    }
    for (const button of all('[data-jump]')) {
      const key = button.dataset.ui;
      const calc = !!button.closest('#calcNav');
      add(t(...labels[key]), calc ? t('계산기', 'Calculator') : t('공정', 'Process'),
        [ ...labels[key], key, ...(key === 'results' ? ['HMI'] : []) ], () => jump(button.dataset.jump, calc ? 'calc' : 'proc'));
    }
    const terms = {
      '°C': ['온도', 'temperature'], 'MPa': ['압력', 'pressure'], 'bar': ['압력', 'pressure'],
      's': ['시간', 'time'], 'RPM': ['회전수', 'rpm'], 'm/min': ['속도', 'speed']
    };
    for (const field of SCHEMAS[byId('process').value]) {
      const input = byId('f_'+field.id);
      if (input) add(input.labels[0].textContent, t('입력', 'Field'), [field.ko, field.en, field.id, field.unit, ...(terms[field.unit] || [])],
        () => {
          if (!byId('proc').classList.contains('active')) switchTab('proc');
          revealField(input);
        });
    }
    return items;
  }
  const dialog = byId('quickFind');
  const query = byId('findQuery');
  function showResults() {
    const search = query.value.trim().toLowerCase().split(/\s+/);
    const list = byId('findResults');
    list.replaceChildren();
    for (const item of findItems()) {
      const index = [item.label,item.group,...item.words].join(' ').toLowerCase();
      if (!search.every(part => index.includes(part))) continue;
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = item.label;
      const group = document.createElement('small');
      group.textContent = item.group;
      button.append(group);
      button.addEventListener('click', () => { dialog.close(); item.action(); });
      list.append(button);
    }
    list.scrollTop = 0;
    const n = list.childElementCount;
    byId('findStatus').textContent = n ? t(n+'개 항목 · ↑ ↓ 이동 · Enter 선택', n+' results · ↑ ↓ to move · Enter to select')
      : t('다른 메뉴명이나 공정 항목으로 검색해 보세요.', 'Try a different menu or field name.');
  }
  function openFinder() {
    if (document.body.classList.contains('app-locked') || document.querySelector('dialog[open]')
      || byId('modal').style.display !== 'none' || byId('lightbox').classList.contains('active')) return;
    query.value = '';
    showResults();
    dialog.showModal();
    query.focus();
  }
  function dialogKeys(event) {
    if (event.isComposing) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      dialog.close();
      return;
    }
    const first = byId('findResults').firstElementChild;
    if (event.target === query && event.key === 'Enter') {
      event.preventDefault();
      first?.click();
    }
    if (!['ArrowDown','ArrowUp'].includes(event.key)) return;
    if (event.target !== query && event.target.parentElement !== byId('findResults')) return;
    event.preventDefault();
    const next = event.key === 'ArrowDown' ? (event.target === query ? first : event.target.nextElementSibling)
      : (event.target === query ? byId('findResults').lastElementChild : event.target.previousElementSibling);
    (next || query).focus();
  }
  function keyboard(event) {
    if (event.isComposing || event.defaultPrevented) return;
    if (byId('modal').style.display === 'flex') {
      if (event.key === 'Escape') closeModal();
      if (event.key === 'Tab') {
        const controls = all('#modal :is(button,input,select,textarea):enabled').filter(e=>e.getClientRects().length);
        const first = controls[0], last = controls.at(-1);
        if (event.shiftKey ? event.target === first : event.target === last) {
          event.preventDefault();
          (event.shiftKey ? last : first).focus();
        }
      }
      return;
    }
    if (event.key === 'Escape' && !byId('morePopover').classList.contains('hidden')) {
      byId('moreBtn').click();
      byId('moreBtn').focus();
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k'
      && !document.body.classList.contains('app-locked') && !document.querySelector('dialog[open]')) {
      event.preventDefault();
      openFinder();
    }
  }
  function entryKeys(event) {
    if (event.isComposing || event.key !== 'Enter' || !event.target.matches('input')) return;
    event.preventDefault();
    const fields = all('#dynamicFields .group:not([hidden]) input');
    const index = fields.indexOf(event.target);
    const next = fields[index + (event.shiftKey ? -1 : 1)];
    if (next) revealField(next);
    else if (!event.shiftKey) jump('notes');
  }
  const calcNames = {
    kpi_rho:'Melt density (kg/m³)', kpi_holdVol:'Holdup volume (L)', kpi_holdMass:'Holdup mass (kg)', kpi_rate:'Throughput (kg/h)',
    cool_t:'Thickness t (mm)', cool_alpha:'Thermal diffusivity α (mm²/s)', cool_Tm:'Initial polymer temperature (°C)',
    cool_Tmold:'Mold temperature (°C)', cool_Te:'Ejection temperature (°C)',
    bf_Q:'Output Q (kg/h)', bf_rho:'Final film density (kg/m³)', bf_D:'Mean die diameter (mm)', bf_BUR:'BUR',
    bf_v:'Take-up speed (m/min)', bf_gap:'Die gap (mm, optional)'
  };
  function translateCalculators() {
    for (const [id, en] of Object.entries(calcNames)) {
      const field = byId(id);
      const label = field.previousElementSibling;
      label.htmlFor = id;
      if (!label.dataset.ko) label.dataset.ko = label.textContent;
      label.textContent = t(label.dataset.ko, en);
      field.inputMode = 'decimal';
      if (!field.dataset.original) field.dataset.original = field.placeholder;
      field.placeholder = t(field.dataset.original, id === 'kpi_holdMass' ? 'Or enter density and volume' :
        field.dataset.original.replace('예:', 'e.g.'));
    }
    for (const card of all('#calc .card')) {
      const button = card.querySelector('button');
      const result = card.querySelector('[id$="_out"]');
      button.textContent = t('계산', 'Calculate');
      result.setAttribute('role','status');
      if (result.textContent.startsWith('결과: -') || result.dataset.pending) {
        result.dataset.pending = 'true';
        result.textContent = t('결과 대기', 'Awaiting calculation');
      }
    }
  }
  function attach() {
    byId('tsClear').addEventListener('click', () => {
      byId('tsSearch').value = '';
      byId('tsProcessFilter').value = 'all';
      renderTS();
      byId('tsSearch').focus();
    });
    for (const btn of all('[data-ai-target]')) {
      btn.addEventListener('click', () => jump(btn.dataset.aiTarget, 'myai'));
    }
    byId('findOpen').addEventListener('click', openFinder);
    byId('findClose').addEventListener('click', () => dialog.close());
    query.addEventListener('input', showResults);
    dialog.addEventListener('keydown', dialogKeys);
    document.addEventListener('keydown', keyboard);
    byId('historyQuery').addEventListener('input', renderHistory);
    for (const btn of all('[data-jump]')) btn.addEventListener('click', () => jump(btn.dataset.jump, btn.closest('#calc') ? 'calc' : 'proc'));
    byId('dynamicFields').addEventListener('focusin', event => { lastTarget = event.target.id; });
    byId('dynamicFields').addEventListener('keydown', entryKeys);
    byId('selection').addEventListener('change', () => {
      onlyReferences = false;
      lastTarget = '';
      refreshParamTable();
    });
    byId('referenceOnly').addEventListener('click', () => { onlyReferences = !onlyReferences; refreshParamTable(); });
    byId('nextEmpty').addEventListener('click', () => seek(s => s === 'empty'));
    byId('nextOutside').addEventListener('click', () => {
      onlyReferences = false;
      refreshParamTable();
      seek(s => s === 'invalid' || s === 'warn');
    });
    for (const card of all('#calc .card')) {
      const output = card.querySelector('[id$="_out"]');
      const calculate = card.querySelector('button');
      card.addEventListener('input', () => {
        output.dataset.pending = 'true';
        output.textContent = t('결과 대기', 'Awaiting calculation');
      });
      calculate.addEventListener('click', () => { delete output.dataset.pending; });
      card.addEventListener('keydown', event => {
        if (event.target.matches('input') && event.key === 'Enter' && !event.isComposing) calculate.click();
      });
    }
    window.addEventListener('pha-language-change', translate);
    markActive(document.querySelector('.tab.active').dataset.tab);
    translate();
  }
  window.PHAWorkspace = {navigate, refresh, notify, revealField, matchingHistory};
  document.addEventListener('DOMContentLoaded', attach);
})();
