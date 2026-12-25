/* The menu map: every view has a page, no page is unreachable, and earlier menu names still resolve. */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const context = { window: {}, document: { addEventListener() {} } };
vm.runInNewContext(fs.readFileSync(path.join(root, 'navigation.js'), 'utf8'), context);
const nav = context.window.PHANavigation;
const pages = [...html.matchAll(/<section id="([\w-]+)" class="tabpage/g)].map(match => match[1]);

test('five groups reach every page of the app', () => {
  assert.equal(nav.groups.length, 5);
  assert.deepEqual([...nav.tabs, nav.assistant.tab].sort(), [...pages].sort());
});

test('each view is listed once and named in both languages', () => {
  const views = nav.groups.flatMap(group => [...group.views]);
  const ids = views.map(view => view.tab + ':' + (view.process || ''));
  assert.equal(new Set(ids).size, ids.length);
  for (const item of [...nav.groups, ...views]) assert.ok(item.label.length === 2 && item.label.every(Boolean), JSON.stringify(item));
});

test('the process views match the process selector', () => {
  const select = html.slice(html.indexOf('<select id="process"'), html.indexOf('</select>', html.indexOf('<select id="process"')));
  assert.deepEqual([...select.matchAll(/value="(\w+)"/g)].map(match => match[1]).sort(), Object.keys(nav.processNames).sort());
});

test('current, earlier and spaced menu names resolve; unknown names do not', () => {
  const expected = {
    proc: ['proc', '공정', '공정 조건', '공정조건', 'process', 'Process Conditions'], ts: ['ts', '트러블슈팅', '증상 찾기', 'Troubleshooting', '문제 해결'],
    hist: ['이력', '이력 관리', 'History', '기록'], ana: ['분석', '데이터 분석', 'analysis'], calc: ['계산기', 'Calculator'],
    props: ['물성', '물성 DB', 'materials', '자료'], photos: ['사진', 'photo'], glossary: ['용어 사전', '현장 용어'], sources: ['근거 자료', 'evidence'], log: ['공정 로그', '배치'], crystal: ['결정화', '결정화 이력', 'Crystallization history'], flash: ['플래시', '플래시 제어', 'Flash Control'],
    compounding: ['컴파운딩', '컴파운딩 가이드'], straw: ['스트로', 'Straw Guide'], myai: ['myai', 'My AI']
  };
  for (const [tab, names] of Object.entries(expected)) for (const name of names) assert.equal(nav.resolve(name), tab, name);
  for (const name of ['', null, undefined, 'nowhere', '사출 성형']) assert.equal(nav.resolve(name), null, String(name));
});
