/* 상생협력 홍보 분석 — 지표 계산 라이브러리 (화면과 테스트가 같은 코드를 쓴다)
   기사 a: {id,d,co,cat,t,u,s(언론사),iss,k(유형),conf,off(공식 발표 여부)}
   이슈 i: {id,co,title,start,end,cat,program,program_name,status}
   회사 c 의 기사 = co===c 또는 co==='공동' (양사 기사는 회사별로 각각, 전체 고유 기사에서는 한 번) */
(function (root) {
  var COS = ['삼성전자', 'SK하이닉스'];
  function dnum(s) { return Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 864e5; }
  function dstr(n) { var d = new Date(n * 864e5); return d.toISOString().slice(0, 10); }
  function addDays(s, k) { return dstr(dnum(s) + k); }
  function monthEnd(ym) { var y = +ym.slice(0, 4), m = +ym.slice(5, 7); return dstr(Date.UTC(y, m, 0) / 864e5); }
  function weekKey(s) { // 월요일 시작 주차 (그 해 1월 1일이 든 주 = 1주)
    var y = s.slice(0, 4), j = dnum(y + '-01-01'), off = (new Date(j * 864e5).getUTCDay() + 6) % 7;
    var w = Math.floor((dnum(s) - j + off) / 7) + 1; return y + '-W' + (w < 10 ? '0' : '') + w;
  }
  function weekStart(s) { var off = (new Date(dnum(s) * 864e5).getUTCDay() + 6) % 7; return addDays(s, -off); }
  function quarter(s) { return 'Q' + Math.ceil(+s.slice(5, 7) / 3); }
  /* 회사·구분 판정. 'S:삼성'·'S:삼성전자'·'S:DX'·'S:DS' 는 삼성 쪽 기사 중 제목 구분(a.g)이 맞는 기사 */
  function of(a, c) {
    if (!c) return true;
    if (c.charAt(1) === ':') return (a.co === '삼성전자' || a.co === '공동') && (a.g || []).indexOf(c.slice(2)) >= 0;
    return a.co === c || a.co === '공동';
  }
  function uniq(arr) { var m = {}, o = []; arr.forEach(function (x) { if (x != null && x !== '' && !m[x]) { m[x] = 1; o.push(x); } }); return o; }
  function round(x, k) { var p = Math.pow(10, k == null ? 1 : k); return Math.round(x * p) / p; }

  /* 기간: {from:'YYYY-MM-DD', to:'YYYY-MM-DD', until:'수집 마지막 날'} → 집계에 쓰는 날짜 범위와 미수집 일수 */
  function span(p) {
    var to = p.to < p.until ? p.to : p.until;
    var days = to >= p.from ? dnum(to) - dnum(p.from) + 1 : 0;
    var all = dnum(p.to) - dnum(p.from) + 1;
    return { from: p.from, to: to, days: days, uncollected: Math.max(0, all - days) };
  }
  function inSpan(a, sp) { return a.d >= sp.from && a.d <= sp.to; }

  /* 회사 c, 기간 p, 조건 filt(a) 의 지표 묶음. 모든 값에 분모를 함께 돌려준다 */
  function metrics(A, I, c, p, filt) {
    var sp = span(p), issById = {};
    I.forEach(function (i) { issById[i.id] = i; });
    var all = A.filter(function (a) { return of(a, c) && inSpan(a, sp) && (!filt || filt(a)); });
    var press = all.filter(function (a) { return !a.off; }), off = all.filter(function (a) { return a.off; });
    var issues = uniq(all.map(function (a) { return a.iss; }));
    var pIssues = uniq(press.map(function (a) { return a.iss; }));
    var outlets = uniq(press.map(function (a) { return a.s; }));
    var perIss = {}, perIssOut = {};
    press.forEach(function (a) { perIss[a.iss] = (perIss[a.iss] || 0) + 1; (perIssOut[a.iss] = perIssOut[a.iss] || {})[a.s] = 1; });
    var outPerIss = pIssues.map(function (k) { return Object.keys(perIssOut[k]).length; });
    var days = uniq(press.map(function (a) { return a.d; })).sort();
    var weeks = uniq(press.map(function (a) { return weekKey(a.d); }));
    var weeksInSpan = sp.days ? uniq(rangeDays(sp.from, sp.to).map(weekKey)).length : 0;
    // 신규 이슈 = 기간 안에 시작(첫 보도·발표)한 이슈. 시작일은 이슈 전체 기준
    var starts = uniq(issues.map(function (k) { return issById[k] && issById[k].start; }).filter(function (s) { return s && s >= sp.from && s <= sp.to; })).sort();
    var newIssues = issues.filter(function (k) { var s = issById[k] && issById[k].start; return s && s >= sp.from && s <= sp.to; });
    var gaps = [];
    for (var g = 1; g < starts.length; g++) gaps.push(dnum(starts[g]) - dnum(starts[g - 1]));
    var lg = longestGap(days, sp);
    var topIss = null, topN = 0;
    Object.keys(perIss).forEach(function (k) { if (perIss[k] > topN || (perIss[k] === topN && k < topIss)) { topIss = k; topN = perIss[k]; } });
    var kinds = {}; all.forEach(function (a) { kinds[a.k] = (kinds[a.k] || 0) + 1; });
    var cats = {}, catIss = {};
    press.forEach(function (a) { cats[a.cat] = (cats[a.cat] || 0) + 1; (catIss[a.cat] = catIss[a.cat] || {})[a.iss] = 1; });
    Object.keys(catIss).forEach(function (k) { catIss[k] = Object.keys(catIss[k]).length; });
    return {
      company: c || '전체', span: sp,
      articles: press.length, official: off.length, allItems: all.length,
      issues: issues.length, pressIssues: pIssues.length, newIssues: newIssues.length,
      outlets: outlets.length,
      artPerIssue: pIssues.length ? round(press.length / pIssues.length) : null,
      outletsPerIssue: pIssues.length ? round(outPerIss.reduce(function (s, x) { return s + x; }, 0) / pIssues.length) : null,
      activeDays: days.length, activeWeeks: weeks.length, weeksInSpan: weeksInSpan,
      dayRatio: sp.days ? round(days.length / sp.days * 100) : null,
      weekRatio: weeksInSpan ? round(weeks.length / weeksInSpan * 100) : null,
      avgInterval: gaps.length ? round(gaps.reduce(function (s, x) { return s + x; }, 0) / gaps.length) : null, // 신규 이슈 1개 이하 → 산출 불가
      intervalBase: starts.length,
      longestGap: lg,
      topIssue: topIss, topIssueN: topN, topShare: press.length ? round(topN / press.length * 100) : null,
      kinds: kinds, cats: cats, catIssues: catIss,
      ids: all.map(function (a) { return a.id; })
    };
  }
  function rangeDays(f, t) { var o = [], a = dnum(f), b = dnum(t); for (var x = a; x <= b; x++) o.push(dstr(x)); return o; }
  /* 기사가 없는 가장 긴 연속 기간 (수집된 범위 안에서만). 기간 시작·끝의 공백도 포함 */
  function longestGap(days, sp) {
    if (!sp.days) return null;
    var best = { len: 0, from: null, to: null }, prev = dnum(sp.from) - 1;
    days.concat([addDays(sp.to, 1)]).forEach(function (d) {
      var len = dnum(d) - prev - 1;
      if (len > best.len) best = { len: len, from: dstr(prev + 1), to: dstr(dnum(d) - 1) };
      prev = dnum(d);
    });
    return best;
  }
  /* 두 대상의 언론 점유율: x/(x+y) */
  function sov(A, p, filt, pair) {
    pair = pair || COS; var m = {}; pair.forEach(function (c) { m[c] = metrics(A, [], c, p, filt).articles; });
    var t = m[pair[0]] + m[pair[1]];
    var o = {}; pair.forEach(function (c) { o[c] = t ? round(m[c] / t * 100) : null; }); o.base = t; return o;
  }
  function months(y, until) { var o = []; for (var i = 1; i <= 12; i++) { var ym = y + '-' + (i < 10 ? '0' : '') + i; if (ym + '-01' <= until) o.push(ym); } return o; }
  /* 월별 시계열: 기사·이슈(그 달에 기사가 난 이슈)·언론사·SOV·누적 SOV */
  function monthly(A, I, y, until, filt, ents) {
    var E = ents || COS, base = E[E.length - 1], cum = {}; E.forEach(function (c) { cum[c] = 0; });
    return months(y, until).map(function (ym) {
      var p = { from: ym + '-01', to: monthEnd(ym), until: until }, row = { ym: ym, span: span(p) };
      E.forEach(function (c) { var m = metrics(A, I, c, p, filt); row[c] = m; cum[c] += m.articles; });
      row.sov = {}; row.cumSov = {};  // 각 대상 vs 마지막 대상(SK하이닉스). 마지막 대상은 첫 대상과의 점유율
      E.forEach(function (c) {
        var o = c === base ? E[0] : base, t = row[c].articles + row[o].articles, ct = cum[c] + cum[o];
        row.sov[c] = t ? round(row[c].articles / t * 100) : null; row.cumSov[c] = ct ? round(cum[c] / ct * 100) : null;
      });
      return row;
    });
  }
  function daily(A, c, p, filt) {
    var sp = span(p), m = {};
    A.forEach(function (a) { if (!a.off && of(a, c) && inSpan(a, sp) && (!filt || filt(a))) m[a.d] = (m[a.d] || 0) + 1; });
    return m;
  }
  function weekly(A, c, p, filt) {
    var sp = span(p), m = {};
    A.forEach(function (a) { if (!a.off && of(a, c) && inSpan(a, sp) && (!filt || filt(a))) { var w = weekStart(a.d); m[w] = (m[w] || 0) + 1; } });
    return m;
  }
  /* 언론사별: {언론사: {삼성전자:n, SK하이닉스:n}} */
  function byPress(A, p, filt, ents) {
    var E = ents || COS, sp = span(p), m = {};
    A.forEach(function (a) {
      if (a.off || !inSpan(a, sp) || (filt && !filt(a))) return;
      var r = m[a.s]; if (!r) { r = m[a.s] = {}; E.forEach(function (c) { r[c] = 0; }); }
      E.forEach(function (c) { if (of(a, c)) r[c]++; });
    });
    return m;
  }
  /* 이슈별: 기사 수, 언론사 수, 공식 발표일, 첫·마지막 보도일, 일자별 누적 */
  function issueStats(A, I, p, filt) {
    var sp = span(p), m = {};
    I.forEach(function (i) { m[i.id] = { issue: i, n: 0, press: {}, off: null, first: null, last: null, byDay: {}, ids: [] }; });
    A.forEach(function (a) {
      if (!inSpan(a, sp) || (filt && !filt(a)) || !m[a.iss]) return;
      var r = m[a.iss]; r.ids.push(a.id);
      if (a.off) { if (!r.off || a.d < r.off) r.off = a.d; return; }
      r.n++; r.press[a.s] = 1; r.byDay[a.d] = (r.byDay[a.d] || 0) + 1;
      if (!r.first || a.d < r.first) r.first = a.d; if (!r.last || a.d > r.last) r.last = a.d;
    });
    return Object.keys(m).map(function (k) { var r = m[k]; r.outlets = Object.keys(r.press).length; return r; })
      .filter(function (r) { return r.ids.length; });
  }
  var api = { COS: COS, dnum: dnum, dstr: dstr, addDays: addDays, monthEnd: monthEnd, weekKey: weekKey, weekStart: weekStart, quarter: quarter,
    of: of, uniq: uniq, round: round, span: span, metrics: metrics, longestGap: longestGap, sov: sov, months: months, monthly: monthly,
    daily: daily, weekly: weekly, byPress: byPress, issueStats: issueStats, rangeDays: rangeDays };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.SSL = api;
})(this);
