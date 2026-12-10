// node tests/sangsaeng_lib_check.js — 지표 정합성 점검 (가상 사례: 집중형 vs 분산형)
const L = require('../src/sangsaeng_lib.js'); const assert = require('assert');
const A = [], I = [];
// 삼성전자: 이슈 1개를 이틀간 50개 매체가 보도
I.push({ id: 'S1', co: '삼성전자', start: '2026-03-02' });
for (let k = 0; k < 50; k++) A.push({ id: 's' + k, d: k < 30 ? '2026-03-02' : '2026-03-03', co: '삼성전자', cat: '금융지원', s: 'P' + k, iss: 'S1', off: false, k: '보도자료 기반(추정)' });
A.push({ id: 'so', d: '2026-03-02', co: '삼성전자', cat: '금융지원', s: '삼성전자 뉴스룸', iss: 'S1', off: true, k: '공식 발표' });
// SK하이닉스: 이슈 5개를 6일 간격, 이슈마다 10건(2일)
for (let i = 0; i < 5; i++) {
  const d0 = L.addDays('2026-03-01', i * 6); I.push({ id: 'K' + i, co: 'SK하이닉스', start: d0 });
  for (let k = 0; k < 10; k++) A.push({ id: 'k' + i + '-' + k, d: k < 5 ? d0 : L.addDays(d0, 1), co: 'SK하이닉스', cat: i % 2 ? '기술·R&D 지원' : '협약·소통·행사', s: 'P' + k, iss: 'K' + i, off: false, k: '독자 취재(추정)' });
}
// 양사 공동 기사 1건 (회사별 각각, 전체 고유는 1)
I.push({ id: 'J1', co: '공동', start: '2026-03-20' });
A.push({ id: 'j', d: '2026-03-20', co: '공동', cat: '지역·사회 상생', s: 'PX', iss: 'J1', off: false, k: '독자 취재(추정)' });
const p = { from: '2026-03-01', to: '2026-03-31', until: '2026-12-10' };
const noJ = a => a.co !== '공동';
const s = L.metrics(A, I, '삼성전자', p, noJ), sj = L.metrics(A, I, '삼성전자', p), h = L.metrics(A, I, 'SK하이닉스', p), all = L.metrics(A, I, '', p);
assert.strictEqual(s.articles, 50); assert.strictEqual(sj.articles, 51); assert.strictEqual(sj.avgInterval, 18); assert.strictEqual(s.official, 1); assert.strictEqual(s.issues, 1);
assert.strictEqual(s.avgInterval, null); // 신규 이슈 1개 → 산출 불가
assert.strictEqual(h.articles, 51); assert.strictEqual(h.pressIssues, 6); assert.strictEqual(h.newIssues, 6);
assert.strictEqual(h.avgInterval, 4.8); assert.strictEqual(h.activeDays, 10);
assert.strictEqual(all.articles, 101); // 공동 기사는 전체에서 한 번
assert.strictEqual(s.outlets, 50); assert.strictEqual(s.topShare, 100);
assert.strictEqual(s.longestGap.len, 28); assert.strictEqual(s.longestGap.from, '2026-03-04');
const sov = L.sov(A, p); assert.strictEqual(sov['삼성전자'] + sov['SK하이닉스'], 100);
// 미수집 기간 구분
const sp = L.span({ from: '2026-12-01', to: '2026-12-31', until: '2026-12-10' });
assert.strictEqual(sp.days, 10); assert.strictEqual(sp.uncollected, 21);
// 월별 합 = 연간
const mon = L.monthly(A, I, '2026', '2026-12-10');
assert.strictEqual(mon.reduce((t, r) => t + r['삼성전자'].articles, 0), L.metrics(A, I, '삼성전자', { from: '2026-01-01', to: '2026-12-31', until: '2026-12-10' }).articles);
assert.strictEqual(L.weekKey('2026-01-01'), '2026-W01'); assert.strictEqual(L.weekKey('2026-01-05'), '2026-W02');
// 삼성 구분(제목 기준) 판정
const g = { id: 'g', co: '삼성전자', g: ['삼성', '삼성전자', 'DS'] };
assert.ok(L.of(g, 'S:DS') && L.of(g, 'S:삼성') && !L.of(g, 'S:DX') && !L.of(g, 'SK하이닉스'));
assert.ok(L.of({ co: '공동', g: ['삼성', 'DS'] }, 'S:DS') && L.of({ co: '공동', g: [] }, 'SK하이닉스'));
console.log('ok');
