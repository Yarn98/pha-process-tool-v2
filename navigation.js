/* The one map of the app's screens: five menu groups and the views beneath each.
   The desktop menu, the view row, the phone bar, Quick find and My AI all read it, so a
   screen is added, renamed or moved here only. switchTab() in index.html does the switching. */
(function () {
  'use strict';
  const view = (tab, label, ...words) => ({ tab, label, words });
  const process = (id, name, label = name) => ({ tab: 'proc', process: id, label, name, words: [] });
  // words: earlier menu names and everyday synonyms, for Quick find and My AI.
  const GROUPS = [
    { id: 'process', icon: 'input', label: ['공정', 'Process'], words: ['proc', '공정 조건', 'Process conditions'], views: [
      process('injection', ['사출 성형', 'Injection molding']),
      process('sheet', ['시트 압출', 'Sheet extrusion']),
      process('extrusion', ['프로파일/일반 압출', 'Profile / general extrusion'], ['프로파일 압출', 'Profile extrusion']),
      process('blownfilm', ['블로운 필름', 'Blown film']),
      process('blowmolding', ['블로우 몰딩', 'Blow molding']),
      process('castfilm', ['캐스트 필름', 'Cast film']),
      view('compounding', ['컴파운딩', 'Compounding'], '컴파운딩 가이드', 'Compounding guide', '배합'),
      view('straw', ['스트로', 'Straw'], '스트로 가이드', 'Straw guide', '빨대')
    ] },
    { id: 'trouble', icon: 'flash', label: ['문제 해결', 'Troubleshoot'], views: [
      view('ts', ['증상 찾기', 'Find a symptom'], '트러블슈팅', 'Troubleshooting', '불량', 'defect'),
      view('flash', ['플래시 점검', 'Flash checks'], '플래시', '플래시 제어', 'Flash control', '버', 'burr')
    ] },
    { id: 'records', icon: 'hist', label: ['기록', 'Records'], views: [
      view('hist', ['저장 이력', 'Saved entries'], '이력', '이력 관리', 'History'),
      view('log', ['공정 로그', 'Process log'], '배치', 'batch', '이벤트', 'event log', '템플릿', 'template'),
      view('ana', ['추이 분석', 'Trends'], '분석', '데이터 분석', 'Analysis', 'Data analysis'),
      view('photos', ['사진', 'Photos'], '사진 관리', 'Photo')
    ] },
    { id: 'calc', icon: 'calc', label: ['계산', 'Calculate'], views: [
      view('calc', ['계산기', 'Calculators'], 'Calculator'),
      view('crystal', ['결정화', 'Crystallization'], '결정화 이력', 'Crystallization history', '냉각 이력', 'cooling history')
    ] },
    { id: 'data', icon: 'book', label: ['자료', 'Reference'], views: [
      view('props', ['물성 DB', 'Materials DB'], '물성', '재료', 'Materials', 'Properties'),
      view('glossary', ['용어 사전', 'Glossary'], '용어', '현장 용어', 'Terminology', 'Terms'),
      view('sources', ['근거 자료', 'Sources'], '근거', '출처', '원문', 'Evidence', 'References')
    ] }
  ];
  const ASSISTANT = view('myai', ['My AI', 'My AI']);
  const VIEWS = GROUPS.flatMap(group => group.views);
  const byId = id => document.getElementById(id);
  const lang = () => typeof LANG !== 'undefined' && LANG === 'en' ? 1 : 0;
  const text = label => label[lang()];
  const key = value => String(value ?? '').toLowerCase().replace(/[\s·/_-]+/g, '');
  const lastView = {};
  let shownGroup;

  // Tab id for an id, a menu name in either language or an earlier name; null when nothing matches.
  function resolve(name) {
    const wanted = key(name);
    if (!wanted) return null;
    const hit = item => [item.id, item.tab, ...item.label, ...(item.words || [])].some(word => word && key(word) === wanted);
    return [...VIEWS.filter(item => !item.process), ASSISTANT].find(hit)?.tab || GROUPS.find(hit)?.views[0].tab || null;
  }
  function label(tab) {
    const group = GROUPS[0];
    return tab === 'proc' ? text(group.label) : text([...VIEWS, ASSISTANT].find(item => item.tab === tab)?.label || [tab, tab]);
  }
  function open(target) {
    if (target.process) {
      const select = byId('process');
      if (select.value !== target.process) {
        select.value = target.process;
        select.dispatchEvent(new Event('change', { bubbles: true }));
      }
    }
    switchTab(target.tab);
  }
  function button(className, item, content) {
    const node = document.createElement('button');
    node.type = 'button';
    node.className = className;
    node.append(...content);
    node.addEventListener('click', () => open(item.views ? lastView[item.id] || item.views[0] : item));
    return node;
  }
  function caption() { return document.createElement('span'); }
  function setCurrent(node, current, value) {
    node.classList.toggle('active', current);
    if (current) node.setAttribute('aria-current', value);
    else node.removeAttribute('aria-current');
  }
  // Follows the open page, the chosen process and the language.
  function sync() {
    const tab = document.querySelector('.tabpage.active')?.id;
    const current = VIEWS.find(item => item.tab === tab && (!item.process || item.process === byId('process').value));
    const group = GROUPS.find(item => item.views.includes(current));
    if (group) lastView[group.id] = current;
    const row = byId('viewNav');
    if (!row) return;
    if (group !== shownGroup) {
      shownGroup = group;
      row.replaceChildren(...(group ? group.views : []).map(item => {
        const node = button('view-tab', item, [caption()]);
        node.dataset.tab = item.tab;
        if (item.process) node.dataset.process = item.process;
        return node;
      }));
      row.dataset.count = String(group ? group.views.length : 0);
    }
    row.hidden = !group || group.views.length < 2;
    row.setAttribute('aria-label', group ? text(group.label) : '');
    [...row.children].forEach((node, index) => {
      node.lastElementChild.textContent = text(group.views[index].label);
      setCurrent(node, group.views[index] === current, 'page');
    });
    for (const node of document.querySelectorAll('[data-nav]')) {
      const item = GROUPS.find(entry => entry.id === node.dataset.nav);
      node.lastElementChild.textContent = text(item.label);
      setCurrent(node, item === group, 'true');
    }
    setCurrent(byId('openAI'), tab === ASSISTANT.tab, 'page');
    for (const id of ['mainNav', 'mobileTabBar']) byId(id).setAttribute('aria-label', text(['메뉴', 'Menu']));
  }
  function mount() {
    for (const group of GROUPS) {
      const desktop = button('tab', group, [caption()]);
      const icon = caption();
      icon.dataset.icon = group.icon;
      const phone = button('mtb-item', group, [icon, caption()]);
      desktop.dataset.nav = phone.dataset.nav = group.id;
      byId('mainNav').append(desktop);
      byId('mobileTabBar').append(phone);
    }
    byId('openAI').addEventListener('click', () => open(ASSISTANT));
    window.addEventListener('pha-tab-change', sync);
    window.addEventListener('pha-language-change', sync);
    sync();
  }
  window.PHANavigation = {
    groups: GROUPS, assistant: ASSISTANT, open, sync, resolve, label,
    tabs: [...new Set(VIEWS.map(item => item.tab))],
    processNames: Object.fromEntries(VIEWS.filter(item => item.process).map(item => [item.process, item.name]))
  };
  document.addEventListener('DOMContentLoaded', mount);
})();
