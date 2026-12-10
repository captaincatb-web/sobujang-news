(function(){
var NONPROMO='갈등·비판';/* 협력사 반발·갑질 의혹 등은 홍보가 아니므로 분석에서 뺀다 (기사 목록 탭에는 표시) */
var L=SSL,D=SS,A=D.A.filter(function(a){return a.cat!==NONPROMO}),I=D.I,Y=D.year,UNTIL=D.until,C=D.colors,CATS=D.cats.filter(function(c){return c!==NONPROMO});
var $=function(id){return document.getElementById(id)};
/* 비교 대상: 삼성 구분(복수 선택) + SK하이닉스. 기본 = 삼성전자 DS부문 vs SK하이닉스 */
var NAMES={'S:삼성':'삼성','S:삼성전자':'삼성전자','S:DX':'삼성전자 DX부문','S:DS':'삼성전자 DS부문','SK하이닉스':'SK하이닉스','삼성전자':'삼성','공동':'공동'};
var SEGS=['S:삼성','S:삼성전자','S:DX','S:DS'],SELS=['S:DS'],COS,SAM,NS;
try{var sv0=JSON.parse(localStorage.getItem('ss-seg')||'null');if(sv0&&sv0.length)SELS=sv0}catch(e){}
function NM(c){return NAMES[c]||c}
function setEnts(){SELS=SEGS.filter(function(k){return SELS.indexOf(k)>=0});if(!SELS.length)SELS=['S:DS'];COS=SELS.concat(['SK하이닉스']);SAM=SELS.indexOf('S:DS')>=0?'S:DS':SELS[0];NS=NM(SAM);try{localStorage.setItem('ss-seg',JSON.stringify(SELS))}catch(e){}}
setEnts();
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function fmt(x,u){return x==null?'<span class="na">산출 불가</span>':(typeof x==='number'?x.toLocaleString():x)+(u||'')}
function txt(x,u){return x==null?'산출 불가':(typeof x==='number'?x.toLocaleString():x)+(u||'')}
function md(s){return (+s.slice(5,7))+'.'+(+s.slice(8,10))}
var ISS={};I.forEach(function(i){ISS[i.id]=i});
var AID={};A.forEach(function(a){AID[a.id]=a});
/* ── 수동 병합·분리 (화면 안에서 바로 반영, 내역은 JSON으로 내려받아 issue_overrides.json 에 반영) ── */
var EDIT={assign:{},issues:{}};
try{var sv=JSON.parse(localStorage.getItem('ss-edit')||'null');if(sv&&sv.assign)EDIT=sv}catch(e){}
function applyEdits(){
  A.forEach(function(a){if(EDIT.assign[a.id]){a.iss=EDIT.assign[a.id];a.conf='수동'}});
  Object.keys(EDIT.issues).forEach(function(k){if(!ISS[k]){var src=EDIT.issues[k];ISS[k]=Object.assign({id:k,status:'수동'},src);I.push(ISS[k])}else Object.assign(ISS[k],EDIT.issues[k])});
  var st={};A.forEach(function(a){var s=st[a.iss]=st[a.iss]||{start:a.d,end:a.d};if(a.d<s.start)s.start=a.d;if(a.d>s.end)s.end=a.d});
  I.forEach(function(i){if(st[i.id]){i.start=st[i.id].start;i.end=st[i.id].end}});
}
function saveEdits(){try{localStorage.setItem('ss-edit',JSON.stringify(EDIT))}catch(e){}$('ed-n').textContent=Object.keys(EDIT.assign).length}
applyEdits();
/* ── 필터 ── */
var F={from:Y+'-01',to:UNTIL.slice(0,7),cat:'',kw:true};
function P(){return{from:F.from+'-01',to:L.monthEnd(F.to),until:UNTIL}}
function kwf(a){return !F.kw||a.kw}
function filt(a){return kwf(a)&&(!F.cat||a.cat===F.cat)}
var ms=L.months(Y,UNTIL);
ms.forEach(function(m){var o='<option value="'+m+'">'+(+m.slice(5))+'월</option>';$('f-from').insertAdjacentHTML('beforeend',o);$('f-to').insertAdjacentHTML('beforeend',o)});
CATS.forEach(function(c){$('f-cat').insertAdjacentHTML('beforeend','<option>'+esc(c)+'</option>')});
$('f-from').value=F.from;$('f-to').value=F.to;
function periodLabel(){var sp=L.span(P());return md(sp.from)+'~'+md(sp.to)+(F.cat?' · '+F.cat:'')+(F.kw?' · 제목에 상생·협력사':' · 상생협력 전체')}
/* ── 툴팁·기사 목록 서랍 ── */
var tip=$('tip');
function showTip(e,h){tip.innerHTML=h;tip.hidden=false;var x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8),y=e.clientY-tip.offsetHeight-12;tip.style.left=Math.max(8,x)+'px';tip.style.top=(y<8?e.clientY+18:y)+'px'}
function hideTip(){tip.hidden=true}
function artRow(a){var i=ISS[a.iss]||{};return '<li><span class="dr-d">'+md(a.d)+'</span><span class="co-dot" style="background:'+(C[a.co]||'#6b6f76')+'"></span><a href="'+esc(a.u)+'" target="_blank" rel="noopener">'+esc(a.t)+'</a><span class="dr-s">'+esc(a.s)+' · '+esc(a.k)+(i.title?' · <button type="button" class="lnk" data-iss="'+esc(a.iss)+'">이슈</button>':'')+'</span></li>'}
function openList(title,arts){
  arts=arts.slice().sort(function(a,b){return a.d<b.d?-1:a.d>b.d?1:(a.s<b.s?-1:1)});
  $('dr-t').textContent=title;$('dr-n').textContent=arts.length+'건 (언론 '+arts.filter(function(a){return !a.off}).length+' · 공식 '+arts.filter(function(a){return a.off}).length+')';
  $('dr-l').innerHTML=arts.map(artRow).join('')||'<li class="panel-sub">기사가 없습니다.</li>';
  $('drawer').hidden=false;$('dr-x').focus();
}
function openIssue(id){
  var i=ISS[id];if(!i)return;
  var arts=A.filter(function(a){return a.iss===id});
  openList('['+i.co+'] '+i.title,arts);
  var pr=L.uniq(arts.filter(function(a){return !a.off}).map(function(a){return a.s}));
  var off=arts.filter(function(a){return a.off}).map(function(a){return a.d}).sort()[0];
  $('dr-n').insertAdjacentHTML('beforeend','<br>Issue '+esc(id)+' · Program '+esc(i.program)+' ('+esc(i.program_name)+') · 상태 '+esc(i.status)+' · 보도 언론사 '+pr.length+'곳'+(off?' · 공식 발표 '+md(off):'')+' · 첫 보도 '+md(i.start)+' · 마지막 '+md(i.end));
}
$('dr-x').addEventListener('click',function(){$('drawer').hidden=true});
document.addEventListener('keydown',function(e){if(e.key==='Escape')$('drawer').hidden=true});
document.addEventListener('click',function(e){var b=e.target.closest('[data-iss]');if(b&&!b.closest('#iss-table .ed')){e.preventDefault();openIssue(b.dataset.iss)}});
function sel(c,p,extra){var sp=L.span(p);return A.filter(function(a){return L.of(a,c)&&a.d>=sp.from&&a.d<=sp.to&&filt(a)&&(!extra||extra(a))})}
/* ── 차트 도우미 (SVG) ── */
function W(el){return Math.max(320,el.clientWidth||900)}
function axis(max){var t=[0,Math.ceil(max/2),max];return t}
function grouped(el,labels,series,o){
  o=o||{};var wd=W(el),h=o.h||180,pad=34,n=labels.length,bw=(wd-pad)/n,gap=Math.max(4,bw*.22),k=series.length;
  var max=Math.max.apply(null,[1].concat(series.map(function(s){return Math.max.apply(null,s.v.map(function(x){return x||0}))})));
  var svg='<svg width="'+wd+'" height="'+(h+24)+'">';
  axis(max).forEach(function(t){var y=h-(t/max)*(h-12);svg+='<line x1="'+pad+'" x2="'+wd+'" y1="'+y+'" y2="'+y+'" class="grid"/><text x="'+(pad-6)+'" y="'+(y+4)+'" class="ax" text-anchor="end">'+t+(o.unit||'')+'</text>'});
  labels.forEach(function(lb,i){var x0=pad+i*bw+gap/2,w=(bw-gap)/k;
    svg+='<g class="hit" data-i="'+i+'"><rect x="'+(pad+i*bw)+'" y="0" width="'+bw+'" height="'+h+'" fill="transparent"/>';
    series.forEach(function(s,j){var v=s.v[i];if(v==null){svg+='<rect x="'+(x0+j*w)+'" y="'+(h-6)+'" width="'+Math.max(1,w-1)+'" height="6" class="unc"/>';return}if(!v)return;var bh=Math.max(2,v/max*(h-12));svg+='<rect x="'+(x0+j*w)+'" y="'+(h-bh)+'" width="'+Math.max(1,w-1)+'" height="'+bh+'" fill="'+s.c+'" rx="1"/>'});
    svg+='</g>';if(!o.every||i%o.every===0)svg+='<text x="'+(pad+i*bw+bw/2)+'" y="'+(h+16)+'" class="ax" text-anchor="middle">'+esc(lb)+'</text>'});
  el.innerHTML=svg+'</svg>';
  el.querySelectorAll('.hit').forEach(function(g){var i=+g.dataset.i;
    g.addEventListener('mousemove',function(e){showTip(e,'<b>'+esc(o.tipLabel?o.tipLabel(i):labels[i])+'</b><br>'+series.map(function(s){return '<i class="sw" style="background:'+s.c+'"></i>'+esc(s.n)+' '+txt(s.v[i],o.unit)}).join('<br>')+(o.tipExtra?o.tipExtra(i):''))});
    g.addEventListener('mouseleave',hideTip);
    if(o.click)g.addEventListener('click',function(){o.click(i)})});
}
function lines(el,labels,series,o){
  o=o||{};var wd=W(el),h=o.h||170,pad=34,n=labels.length,step=(wd-pad-10)/Math.max(1,n-1),max=o.max||100;
  var svg='<svg width="'+wd+'" height="'+(h+24)+'">';
  [0,50,100].forEach(function(t){var y=h-(t/max)*(h-12);svg+='<line x1="'+pad+'" x2="'+wd+'" y1="'+y+'" y2="'+y+'" class="grid"/><text x="'+(pad-6)+'" y="'+(y+4)+'" class="ax" text-anchor="end">'+t+'%</text>'});
  series.forEach(function(s){var d='',pts='';s.v.forEach(function(v,i){if(v==null)return;var x=pad+i*step,y=h-(v/max)*(h-12);d+=(d?'L':'M')+x+' '+y;pts+='<circle cx="'+x+'" cy="'+y+'" r="3" fill="'+s.c+'"/>'});svg+='<path d="'+d+'" fill="none" stroke="'+s.c+'" stroke-width="2"'+(s.dash?' stroke-dasharray="5 4"':'')+'/>'+pts});
  labels.forEach(function(lb,i){var x=pad+i*step;svg+='<rect class="hit" data-i="'+i+'" x="'+(x-step/2)+'" y="0" width="'+step+'" height="'+h+'" fill="transparent"/><text x="'+x+'" y="'+(h+16)+'" class="ax" text-anchor="middle">'+esc(lb)+'</text>'});
  el.innerHTML=svg+'</svg>';
  el.querySelectorAll('.hit').forEach(function(g){var i=+g.dataset.i;
    g.addEventListener('mousemove',function(e){showTip(e,'<b>'+esc(labels[i])+'</b><br>'+series.map(function(s){return '<i class="sw" style="background:'+s.c+'"></i>'+esc(s.n)+' '+txt(s.v[i],'%')}).join('<br>'))});
    g.addEventListener('mouseleave',hideTip);if(o.click)g.addEventListener('click',function(){o.click(i)})});
}
/* ── ① 개요: 지표 비교 ── */
var DEF=[
 ['홍보량','articles','전체 언론 보도 기사 수','건','같은 보도자료를 받아 쓴 매체별 기사를 모두 셈. 검색 채널 중복·같은 매체 재게시는 제거. 공식 뉴스룸 제외','기간 내 기사'],
 ['홍보량','official','공식 발표 건수','건','기업 공식 뉴스룸 게시물(언론 보도와 별도)','기간 내 뉴스룸 게시물'],
 ['다양성','issues','고유 홍보 이슈 수','개','같은 소재 기사를 묶은 Issue ID 개수(언론 기사·공식 발표 포함)','기간 내 기사가 있는 이슈'],
 ['다양성','newIssues','신규 홍보 이슈 수','개','첫 보도·발표일이 기간 안인 이슈','기간 내 시작 이슈'],
 ['확산력','outlets','고유 보도 언론사 수','곳','기사를 낸 서로 다른 매체 수','기간 내 기사의 매체'],
 ['확산력','artPerIssue','이슈당 평균 기사 수','건','언론 기사 수 ÷ 언론 보도가 있는 이슈 수','분모: 언론 보도 이슈'],
 ['확산력','outletsPerIssue','이슈당 평균 보도 언론사 수','곳','이슈별 매체 수의 평균','분모: 언론 보도 이슈'],
 ['확산력','topShare','최다 보도 이슈 기사 집중도','%','가장 많이 보도된 이슈의 기사 ÷ 전체 언론 기사','분모: 언론 기사'],
 ['빈도','activeDays','기사 발생 일수','일','언론 기사가 1건 이상 난 날 수','—'],
 ['빈도','dayRatio','언론 노출일 비율','%','기사 발생 일수 ÷ 수집된 일수','분모: 수집 일수'],
 ['빈도','activeWeeks','기사 발생 주차 수','주','언론 기사가 1건 이상 난 주(월요일 시작) 수','—'],
 ['빈도','weekRatio','주간 언론 노출 비율','%','기사 발생 주차 ÷ 기간 주차','분모: 기간 주차'],
 ['지속성','avgInterval','신규 이슈 평균 발표 간격','일','신규 이슈 시작일 사이 간격의 평균. 신규 이슈 1개 이하면 산출 불가','분모: 신규 이슈 수−1'],
 ['지속성','longestGap','최장 홍보 공백','일','언론 기사가 없는 가장 긴 연속 기간(수집된 범위 안)','—']
];
var SOVDEF=['점유','sov','언론 점유율(SOV)','%','회사 기사 ÷ 양사 기사 합(양사 공동 기사는 양쪽에 각각 반영)','분모: 양사 기사 합'];
function val(m,k){if(k==='longestGap')return m.longestGap?m.longestGap.len:null;return m[k]}
function cellv(m,k,u){if(k==='longestGap'&&m.longestGap)return fmt(m.longestGap.len,u)+'<span class="sub2">'+(m.longestGap.len?md(m.longestGap.from)+'~'+md(m.longestGap.to):'')+'</span>';
  if(k==='newIssues'&&m.intervalBase!=null)return fmt(m[k],u);return fmt(m[k],u)}
function cellBtn(html,key,ent,extra){return '<button type="button" class="cellbtn" data-k="'+key+'" data-e="'+ent+'"'+(extra?' data-x="'+esc(extra)+'"':'')+'>'+html+'</button>'}
function overview(){
  var p=P(),M={};COS.forEach(function(c){M[c]=L.metrics(A,I,c,p,filt)});
  var all=L.metrics(A,I,'',p,filt),sp=all.span,SV={};
  SELS.forEach(function(c){SV[c]=L.sov(A,p,filt,[c,'SK하이닉스'])});SV['SK하이닉스']=L.sov(A,p,filt,[SAM,'SK하이닉스']);
  $('ov-period').textContent=periodLabel()+' · 수집 '+sp.days+'일'+(sp.uncollected?' · 미수집 '+sp.uncollected+'일(이후 날짜)':'')+' · 선택 대상 고유 기사 '+L.uniq(A.filter(function(a){return !a.off&&filt(a)&&a.d>=sp.from&&a.d<=sp.to&&COS.some(function(c){return L.of(a,c)})}).map(function(a){return a.id})).length+'건';
  var h='<thead><tr><th>관점</th><th>지표</th>'+COS.map(function(c){return '<th class="num" style="color:'+C[c]+'">'+esc(NM(c))+'</th>'}).join('')+'<th>산출 기준 · 분모</th></tr></thead><tbody>';
  DEF.concat([SOVDEF]).forEach(function(d){
    h+='<tr><td class="pv">'+d[0]+'</td><td>'+d[2]+'</td>'+COS.map(function(c){var v=d[1]==='sov'?fmt(SV[c][c],'%')+(c==='SK하이닉스'&&SELS.length>1?'<span class="sub2">vs '+esc(NS)+'</span>':''):cellv(M[c],d[1],d[3]);return '<td class="num">'+cellBtn(v,d[1],c)+'</td>'}).join('')+'<td class="def">'+d[4]+' <span class="den">'+d[5]+'</span></td></tr>'});
  $('ov-table').innerHTML=h+'</tbody>';
  var K=['공식 발표','통신사','보도자료 기반(추정)','독자 취재(추정)'];
  $('ov-kinds').innerHTML='<thead><tr><th>기사 유형</th>'+COS.map(function(c){return '<th class="num" style="color:'+C[c]+'">'+esc(NM(c))+'</th>'}).join('')+'</tr></thead><tbody>'+K.map(function(k){return '<tr><td>'+k+'</td>'+COS.map(function(c){var n=M[c].kinds[k]||0,t=M[c].allItems;return '<td class="num">'+cellBtn(n+' <span class="sub2">'+(t?L.round(n/t*100)+'%':'-')+'</span>','kind',c,k)+'</td>'}).join('')+'</tr>'}).join('')+'</tbody>';
  var S=M[SAM],Kk=M['SK하이닉스'];
  var cards=[['홍보량','언론 기사','articles','건'],['다양성','고유 이슈','issues','개'],['확산력','이슈당 언론사','outletsPerIssue','곳'],['빈도','노출일 비율','dayRatio','%'],['지속성','최장 공백','longestGap','일']];
  $('ov-legend').innerHTML='<span><i class="sw" style="background:'+C[SAM]+'"></i>'+(SAM==='S:DS'?'파란색':'')+' = '+esc(NS)+'</span><span><i class="sw" style="background:'+C['SK하이닉스']+'"></i>빨간색 = SK하이닉스</span>';
  $('ov-cards').innerHTML=cards.map(function(c){return '<div class="vs"><span class="vs-l">'+c[0]+' · '+c[1]+'</span><div class="vs-r">'+cellBtn('<b style="color:'+C[SAM]+'">'+fmt(val(S,c[2]),c[3])+'</b>',c[2],SAM)+'<span>vs</span>'+cellBtn('<b style="color:'+C['SK하이닉스']+'">'+fmt(val(Kk,c[2]),c[3])+'</b>',c[2],'SK하이닉스')+'</div></div>'}).join('');
  OVM={M:M,SV:SV,p:p};
  return M;
}
var OVM={};
/* ── 숫자 팝업: 세부 데이터와 설명 ── */
function popup(title,html){$('pop-t').textContent=title;$('pop-b').innerHTML=html;$('pop').hidden=false;$('pop-x').focus()}
$('pop-x').addEventListener('click',function(){$('pop').hidden=true});
$('pop').addEventListener('click',function(e){if(e.target.id==='pop')$('pop').hidden=true});
document.addEventListener('keydown',function(e){if(e.key==='Escape')$('pop').hidden=true});
function artTable(arts,max){arts=arts.slice().sort(function(a,b){return a.d<b.d?1:-1});return '<ul class="dr-l pop-l">'+arts.slice(0,max||80).map(artRow).join('')+'</ul>'+(arts.length>(max||80)?'<p class="panel-sub">외 '+(arts.length-(max||80))+'건 — 기사 목록 탭에서 모두 볼 수 있습니다.</p>':'')}
function kv(rows){return '<table class="list sm"><tbody>'+rows.map(function(r){return '<tr><th>'+r[0]+'</th><td class="num">'+r[1]+'</td></tr>'}).join('')+'</tbody></table>'}
function issList(ids,M){var st=L.issueStats(A,I,OVM.p,filt).filter(function(r){return ids.indexOf(r.issue.id)>=0});var ents=st.map(function(r){var n=r.ids.filter(function(id){return M.ids.indexOf(id)>=0}).length;return{r:r,n:n}}).sort(function(a,b){return b.n-a.n});
  return '<table class="list sm"><thead><tr><th>첫 보도</th><th>홍보 이슈</th><th class="num">기사</th></tr></thead><tbody>'+ents.slice(0,60).map(function(x){return '<tr><td class="nw">'+md(x.r.issue.start)+'</td><td><button type="button" class="lnk" data-iss="'+x.r.issue.id+'">'+esc(x.r.issue.title)+'</button></td><td class="num">'+x.n+'</td></tr>'}).join('')+'</tbody></table>'}
function detail(k,e,x){
  var M=OVM.M[e]||L.metrics(A,I,e,P(),filt),p=OVM.p||P(),d=DEF.concat([SOVDEF]).filter(function(r){return r[1]===k})[0],nm=NM(e);
  var mine=A.filter(function(a){return M.ids.indexOf(a.id)>=0}),press=mine.filter(function(a){return !a.off});
  var head='<p class="pop-def">'+(d?esc(d[4])+'<br><span class="den">'+esc(d[5])+'</span>':'')+'</p><p class="panel-sub">'+esc(periodLabel())+' · '+esc(nm)+' = '+(e==='SK하이닉스'?'SK하이닉스가 제목에 나온 기사':'삼성 쪽 기사 중 제목 기준 \''+esc(nm)+'\' 해당 기사')+'</p>';
  var issIds=L.uniq(mine.map(function(a){return a.iss})),body='';
  if(k==='kind'){var ks={'공식 발표':'기업 공식 뉴스룸 게시물','통신사':'연합뉴스·뉴시스·뉴스1 기사','보도자료 기반(추정)':'같은 이슈를 3곳 이상이 첫 보도 3일 안에 함께 낸 기사(추정)','독자 취재(추정)':'[단독]·분석·인터뷰 표시가 있거나 다른 매체와 겹치지 않는 기사(추정)'};var ar=mine.filter(function(a){return a.k===x});popup(nm+' · 기사 유형: '+x,'<p class="pop-def">'+esc(ks[x]||'')+'</p>'+kv([['해당 기사',ar.length+'건'],['분모(전체 기사+공식 발표)',M.allItems+'건'],['비중',M.allItems?L.round(ar.length/M.allItems*100)+'%':'-']])+artTable(ar));return}
  if(k==='articles'){var bm={};press.forEach(function(a){var m=+a.d.slice(5,7);bm[m]=(bm[m]||0)+1});body=kv([['언론 기사',press.length+'건'],['월별',Object.keys(bm).sort(function(a,b){return a-b}).map(function(m){return m+'월 '+bm[m]}).join(' · ')||'-']])+artTable(press)}
  else if(k==='official'){body=kv([['공식 발표',M.official+'건']])+artTable(mine.filter(function(a){return a.off}))}
  else if(k==='issues'||k==='newIssues'){var ids=k==='issues'?issIds:issIds.filter(function(id){var i=ISS[id];return i&&i.start>=M.span.from&&i.start<=M.span.to});body=kv([[d[2],ids.length+'개']])+issList(ids,M)}
  else if(k==='outlets'){var bo={};press.forEach(function(a){bo[a.s]=(bo[a.s]||0)+1});var ol=Object.keys(bo).sort(function(a,b){return bo[b]-bo[a]});body=kv([['보도 언론사',ol.length+'곳'],['언론 기사',press.length+'건']])+'<p class="pop-chips">'+ol.map(function(o){return '<span>'+esc(o)+' '+bo[o]+'</span>'}).join('')+'</p>'}
  else if(k==='artPerIssue'||k==='outletsPerIssue'){body=kv([['언론 기사',M.articles+'건'],['언론 보도가 있는 이슈(분모)',M.pressIssues+'개'],[d[2],txt(M[k],d[3])]])+issList(L.uniq(press.map(function(a){return a.iss})),M)}
  else if(k==='topShare'){var ti=ISS[M.topIssue];body=kv([['최다 보도 이슈',ti?esc(ti.title):'-'],['그 이슈 기사',M.topIssueN+'건'],['전체 언론 기사(분모)',M.articles+'건'],['집중도',txt(M.topShare,'%')]])+artTable(press.filter(function(a){return a.iss===M.topIssue}))}
  else if(k==='activeDays'||k==='dayRatio'){var bd={};press.forEach(function(a){bd[a.d]=(bd[a.d]||0)+1});body=kv([['기사 발생 일수',M.activeDays+'일'],['수집 일수(분모)',M.span.days+'일'],['노출일 비율',txt(M.dayRatio,'%')]])+'<p class="pop-chips">'+Object.keys(bd).sort().map(function(x){return '<span>'+md(x)+' '+bd[x]+'건</span>'}).join('')+'</p>'}
  else if(k==='activeWeeks'||k==='weekRatio'){var bw={};press.forEach(function(a){var w=L.weekStart(a.d);bw[w]=(bw[w]||0)+1});body=kv([['기사 발생 주차',M.activeWeeks+'주'],['기간 주차(분모)',M.weeksInSpan+'주'],['주간 노출 비율',txt(M.weekRatio,'%')]])+'<p class="pop-chips">'+Object.keys(bw).sort().map(function(x){return '<span>'+md(x)+' 주 '+bw[x]+'건</span>'}).join('')+'</p>'}
  else if(k==='avgInterval'){var ss=L.uniq(issIds.map(function(id){return ISS[id]&&ISS[id].start}).filter(function(s){return s&&s>=M.span.from&&s<=M.span.to})).sort(),rows=ss.map(function(s,i){return '<tr><td>'+s+'</td><td class="num">'+(i?(L.dnum(s)-L.dnum(ss[i-1]))+'일':'-')+'</td></tr>'}).join('');body=kv([['신규 이슈 시작일 수',ss.length+'개'],['간격 수(분모)',Math.max(0,ss.length-1)+'개'],['평균 간격',txt(M.avgInterval,'일')]])+(ss.length<=1?'<p class="panel-sub">신규 이슈가 1개 이하라 산출할 수 없습니다.</p>':'')+'<table class="list sm"><thead><tr><th>신규 이슈 시작일</th><th class="num">앞 이슈와 간격</th></tr></thead><tbody>'+rows+'</tbody></table>'}
  else if(k==='longestGap'){var g=M.longestGap;var before=press.filter(function(a){return g&&a.d<g.from}).sort(function(a,b){return a.d<b.d?1:-1})[0],after=press.filter(function(a){return g&&a.d>g.to}).sort(function(a,b){return a.d<b.d?-1:1})[0];body=kv([['최장 공백',g?g.len+'일':'-'],['기간',g&&g.len?g.from+' ~ '+g.to:'-'],['공백 직전 기사',before?md(before.d)+' '+esc(before.t):'(기간 시작부터 공백)'],['공백 직후 기사',after?md(after.d)+' '+esc(after.t):'(기간 끝까지 공백)']])}
  else if(k==='sov'){var o=e==='SK하이닉스'?SAM:'SK하이닉스',sv=OVM.SV[e];body=kv([[nm+' 기사',L.metrics(A,I,e,p,filt).articles+'건'],[NM(o)+' 기사',L.metrics(A,I,o,p,filt).articles+'건'],['두 대상 합(분모)',sv.base+'건'],['점유율',txt(sv[e],'%')]])+'<p class="panel-sub">양쪽을 함께 다룬 기사는 양쪽에 각각 들어갑니다. 삼성 구분을 여러 개 고르면 각 구분은 SK하이닉스와 1:1로 계산합니다.</p>'}
  popup(nm+' · '+(d?d[2]:k),head+body);
}
document.addEventListener('click',function(ev){var b=ev.target.closest('.cellbtn');if(b){ev.preventDefault();detail(b.dataset.k,b.dataset.e,b.dataset.x)}});
/* 삼성 구분 선택(상단·표 위 동기화) */
function segUI(){['seg-top','seg-tbl'].forEach(function(id){var el=$(id);if(!el)return;el.innerHTML='<span class="seg-l">삼성 구분</span>'+SEGS.map(function(k){var on=SELS.indexOf(k)>=0;return '<label class="chip'+(on?' on':'')+'" style="--c:'+C[k]+'"><input type="checkbox" value="'+k+'"'+(on?' checked':'')+'> '+esc(NM(k))+'</label>'}).join('')+'<span class="panel-sub">복수 선택 · vs SK하이닉스</span>';
  el.querySelectorAll('input').forEach(function(i){i.addEventListener('change',function(){var v=i.value;if(i.checked){if(SELS.indexOf(v)<0)SELS.push(v)}else SELS=SELS.filter(function(x){return x!==v});setEnts();segUI();$('f-label').textContent=periodLabel();renderAll()})})})}
/* ── ② 시기별 ── */
function period(){
  var mon=L.monthly(A,I,Y,UNTIL,filt,COS),lb=mon.map(function(r){return (+r.ym.slice(5))+'월'});
  var click=function(i){var r=mon[i];openList(r.ym+' 상생협력 기사',sel('',{from:r.ym+'-01',to:L.monthEnd(r.ym),until:UNTIL}))};
  var ser=function(k){return COS.map(function(c){return{n:NM(c),c:C[c],v:mon.map(function(r){return r.span.days?r[c][k]:null})}})};
  grouped($('ch-m-art'),lb,ser('articles'),{click:click});
  grouped($('ch-m-iss'),lb,ser('issues'),{click:click});
  grouped($('ch-m-out'),lb,ser('outlets'),{click:click});
  var sser=[];COS.forEach(function(c){sser.push({n:NM(c)+' 월별',c:C[c],v:mon.map(function(r){return r.sov[c]})});sser.push({n:NM(c)+' 누적',c:C[c],dash:1,v:mon.map(function(r){return r.cumSov[c]})})});
  lines($('ch-sov'),lb,sser,{click:click});
  // 분기
  var qs=['Q1','Q2','Q3','Q4'],qh='<thead><tr><th>분기</th>'+COS.map(function(c){return '<th class="num">'+esc(NM(c))+' 기사</th><th class="num">이슈</th><th class="num">언론사</th><th class="num">노출일</th>'}).join('')+'</tr></thead><tbody>';
  qs.forEach(function(q,k){var f=Y+'-'+('0'+(k*3+1)).slice(-2)+'-01',t=L.monthEnd(Y+'-'+('0'+(k*3+3)).slice(-2));if(f>UNTIL)return;var p={from:f,to:t,until:UNTIL};
    qh+='<tr><td>'+q+'</td>'+COS.map(function(c){var m=L.metrics(A,I,c,p,filt);return '<td class="num">'+m.articles+'</td><td class="num">'+m.issues+'</td><td class="num">'+m.outlets+'</td><td class="num">'+m.activeDays+'일</td>'}).join('')+'</tr>'});
  $('t-quarter').innerHTML=qh+'</tbody>';
  // 주차별
  var p=P(),sp=L.span(p),wk=[],x=L.weekStart(sp.from);while(x<=sp.to){wk.push(x);x=L.addDays(x,7)}
  var wm={};COS.forEach(function(c){wm[c]=L.weekly(A,c,p,filt)});
  grouped($('ch-week'),wk.map(md),COS.map(function(c){return{n:NM(c),c:C[c],v:wk.map(function(w){return wm[c][w]||0})}}),{h:150,every:Math.ceil(wk.length/12),tipLabel:function(i){return md(wk[i])+' 주 ('+L.weekKey(wk[i]).slice(5)+')'},click:function(i){openList(md(wk[i])+' 주 기사',sel('',{from:wk[i],to:L.addDays(wk[i],6),until:UNTIL}))}});
  timeline(p);calendar(p);gantt(p);
}
function timeline(p){
  var el=$('ch-tl'),wd=W(el),sp=L.span(p),all=L.span({from:p.from,to:p.to,until:'9999-12-31'}),n=all.days,pad=86,h=46,x=function(d){return pad+(L.dnum(d)-L.dnum(all.from))/Math.max(1,n-1)*(wd-pad-10)};
  var svg='<svg width="'+wd+'" height="'+(h*2+30)+'">';
  if(sp.uncollected){svg+='<rect x="'+x(L.addDays(sp.to,1))+'" y="0" width="'+(wd-10-x(L.addDays(sp.to,1)))+'" height="'+(h*2)+'" class="unc"/><text x="'+(wd-12)+'" y="12" class="ax" text-anchor="end">미수집</text>'}
  COS.forEach(function(c,j){var dm=L.daily(A,c,p,filt),y=j*h+h/2,m=L.metrics(A,I,c,p,filt),g=m.longestGap;
    svg+='<text x="0" y="'+(y+4)+'" class="ax" style="fill:'+C[c]+';font-weight:700">'+esc(NM(c).replace('삼성전자 ',''))+'</text><line x1="'+pad+'" x2="'+(wd-10)+'" y1="'+y+'" y2="'+y+'" class="grid"/>';
    if(g&&g.len>=14)svg+='<rect x="'+x(g.from)+'" y="'+(y-14)+'" width="'+Math.max(2,x(g.to)-x(g.from))+'" height="28" class="gap"><title>최장 공백 '+g.len+'일 ('+g.from+'~'+g.to+')</title></rect><text x="'+((x(g.from)+x(g.to))/2)+'" y="'+(y-17)+'" class="ax" text-anchor="middle">공백 '+g.len+'일</text>';
    Object.keys(dm).forEach(function(d){var r=Math.min(12,2.5+Math.sqrt(dm[d])*1.6);svg+='<circle class="dot" data-d="'+d+'" data-c="'+c+'" cx="'+x(d)+'" cy="'+y+'" r="'+r+'" fill="'+C[c]+'" fill-opacity=".55" stroke="'+C[c]+'"><title>'+d+' '+c+' '+dm[d]+'건</title></circle>'})});
  L.months(Y,'9999').forEach(function(ym){var d=ym+'-01';if(d<all.from||d>all.to)return;svg+='<text x="'+x(d)+'" y="'+(h*2+18)+'" class="ax">'+(+ym.slice(5))+'월</text>'});
  el.innerHTML=svg+'</svg>';
  el.querySelectorAll('.dot').forEach(function(o){o.addEventListener('click',function(){var d=o.dataset.d,c=o.dataset.c;openList(d+' '+NM(c)+' 기사',sel(c,{from:d,to:d,until:UNTIL}))})});
}
function calendar(p){
  var out='',sp=L.span(p),all=L.span({from:p.from,to:p.to,until:'9999-12-31'});
  COS.forEach(function(c){var dm=L.daily(A,c,p,filt),max=Math.max.apply(null,[1].concat(Object.values(dm))),s=L.weekStart(all.from),cells='',col=0;
    for(var w=s;w<=all.to;w=L.addDays(w,7)){for(var k=0;k<7;k++){var d=L.addDays(w,k),cls,v=dm[d]||0,st='';
        if(d<all.from||d>all.to)cls='out';else if(d>sp.to)cls='unc';else if(!v)cls='zero';else{cls='on';st=';background:'+C[c]+';opacity:'+(.25+.75*v/max).toFixed(2)}
        cells+='<span class="cd '+cls+'" style="grid-column:'+(col+1)+';grid-row:'+(k+1)+st+'"'+(cls==='on'||cls==='zero'?' data-d="'+d+'" data-c="'+c+'" title="'+d+' '+v+'건"':cls==='unc'?' title="'+d+' 미수집"':'')+'></span>'}col++}
    out+='<div class="cal-row"><span class="cal-l" style="color:'+C[c]+'">'+esc(NM(c))+'</span><div class="cal" style="grid-template-columns:repeat('+col+',1fr)">'+cells+'</div></div>'});
  $('ch-cal').innerHTML=out+'<p class="legend2"><span class="cd zero"></span>0건(수집됨) <span class="cd on" style="background:#888"></span>기사 있음(진할수록 많음) <span class="cd unc"></span>미수집</p>';
  $('ch-cal').querySelectorAll('.cd[data-d]').forEach(function(o){o.addEventListener('click',function(){openList(o.dataset.d+' '+NM(o.dataset.c)+' 기사',sel(o.dataset.c,{from:o.dataset.d,to:o.dataset.d,until:UNTIL}))})});
}
function gantt(p){
  var st=L.issueStats(A,I,p,filt).filter(function(r){return r.n>0}).sort(function(a,b){return b.n-a.n}).slice(0,30).sort(function(a,b){return a.first<b.first?-1:1});
  var el=$('ch-gantt'),wd=W(el),all=L.span({from:p.from,to:p.to,until:'9999-12-31'}),pad=Math.min(300,wd*.38),rh=20,x=function(d){return pad+(L.dnum(d)-L.dnum(all.from))/Math.max(1,all.days-1)*(wd-pad-80)};
  var svg='<svg width="'+wd+'" height="'+(st.length*rh+24)+'">';
  st.forEach(function(r,i){var y=i*rh+4,c=C[r.issue.co]||'#6b6f76',t=r.issue.title;if(t.length>Math.floor(pad/12))t=t.slice(0,Math.floor(pad/12)-1)+'…';
    svg+='<g class="hit" data-iss="'+r.issue.id+'"><rect x="0" y="'+y+'" width="'+wd+'" height="'+rh+'" fill="transparent"/><text x="0" y="'+(y+13)+'" class="ax lbl">'+esc(t)+'</text>'+
    '<rect x="'+x(r.first)+'" y="'+(y+4)+'" width="'+Math.max(4,x(r.last)-x(r.first)+4)+'" height="'+(rh-8)+'" rx="3" fill="'+c+'" fill-opacity=".8"/>'+
    (r.off?'<path d="M'+x(r.off)+' '+(y+2)+'l5 8-5 8-5-8z" fill="#111"/>':'')+'<text x="'+(Math.max(4,x(r.last)-x(r.first)+4)+x(r.first)+4)+'" y="'+(y+14)+'" class="ax">'+r.n+'건·'+r.outlets+'곳</text></g>'});
  el.innerHTML=svg+'</svg>';
  el.querySelectorAll('.hit').forEach(function(g){var r=st.filter(function(s){return s.issue.id===g.dataset.iss})[0];
    g.addEventListener('mousemove',function(e){showTip(e,'<b>'+esc(r.issue.title)+'</b><br>'+r.issue.co+' · '+esc(r.issue.cat)+'<br>'+(r.off?'공식 발표 '+md(r.off)+' · ':'')+'첫 보도 '+md(r.first)+' · 마지막 '+md(r.last)+'<br>기사 '+r.n+'건 · 언론사 '+r.outlets+'곳')});
    g.addEventListener('mouseleave',hideTip)});
}
/* ── ③ 분야별 ── */
function fields(){
  var p=P(),M={},IS=L.issueStats(A,I,p,kwf);COS.forEach(function(c){M[c]=L.metrics(A,I,c,p,kwf)});
  var h='<thead><tr><th>활동 분야</th><th class="num">'+esc(NS)+'</th><th class="num">SK하이닉스</th><th class="num">차이</th><th class="num">이슈 ('+esc(NS)+'/SK)</th><th class="num">언론사 (삼성/SK)</th><th class="num">이슈당 기사 (삼성/SK)</th><th class="num">구성비 (삼성/SK)</th><th>최초~최근 보도</th><th>주요 이슈</th></tr></thead><tbody>';
  var rows=CATS.map(function(cat){var f=function(a){return a.cat===cat&&kwf(a)},m={};COS.forEach(function(c){m[c]=L.metrics(A,I,c,p,f)});
    var arts=sel('',p,function(a){return a.cat===cat&&!a.off&&kwf(a)}).map(function(a){return a.d}).sort();
    var top=IS.filter(function(r){return r.issue.cat===cat&&r.n}).sort(function(a,b){return b.n-a.n}).slice(0,2);
    return{cat:cat,m:m,first:arts[0],last:arts[arts.length-1],top:top}});
  rows.forEach(function(r){var s=r.m[SAM],k=r.m['SK하이닉스'],d=s.articles-k.articles;
    h+='<tr><td><button type="button" class="lnk" data-cat="'+esc(r.cat)+'">'+esc(r.cat)+'</button></td><td class="num">'+s.articles+'</td><td class="num">'+k.articles+'</td><td class="num '+(d<0?'neg':'pos')+'">'+(d>0?'+':'')+d+'</td><td class="num">'+s.pressIssues+' / '+k.pressIssues+'</td><td class="num">'+s.outlets+' / '+k.outlets+'</td><td class="num">'+txt(s.artPerIssue)+' / '+txt(k.artPerIssue)+'</td><td class="num">'+(M[SAM].articles?L.round(s.articles/M[SAM].articles*100):0)+'% / '+(M['SK하이닉스'].articles?L.round(k.articles/M['SK하이닉스'].articles*100):0)+'%</td><td class="nw">'+(r.first?md(r.first)+'~'+md(r.last):'-')+'</td><td class="tops">'+r.top.map(function(t){return '<button type="button" class="lnk" data-iss="'+t.issue.id+'" style="color:'+(C[t.issue.co]||'inherit')+'">'+esc(t.issue.title.slice(0,34))+'</button> <span class="sub2">'+t.n+'건</span>'}).join('<br>')+'</td></tr>'});
  $('t-field').innerHTML=h+'</tbody>';
  $('t-field').querySelectorAll('[data-cat]').forEach(function(b){b.addEventListener('click',function(){openList(b.dataset.cat+' 기사',sel('',p,function(a){return a.cat===b.dataset.cat&&kwf(a)}))})});
  // 구성비 막대
  $('ch-comp').innerHTML=COS.map(function(c){var t=M[c].articles||1;return '<div class="comp"><span class="comp-l" style="color:'+C[c]+'">'+esc(NM(c))+'</span><div class="comp-b">'+CATS.map(function(cat,i){var n=M[c].cats[cat]||0;if(!n)return'';return '<span style="width:'+(n/t*100)+'%;background:hsl('+(i*31%360)+' 45% 52%)" title="'+esc(cat)+' '+n+'건 ('+L.round(n/t*100)+'%)"></span>'}).join('')+'</div></div>'}).join('')+'<p class="legend2">'+CATS.map(function(cat,i){return '<span><i class="sw" style="background:hsl('+(i*31%360)+' 45% 52%)"></i>'+esc(cat)+'</span>'}).join(' ')+'</p>';
  // 월 × 분야
  var mons=L.months(Y,UNTIL);
  $('t-cross').innerHTML=COS.map(function(c){var max=1,cell={};mons.forEach(function(ym){var ar=sel(c,{from:ym+'-01',to:L.monthEnd(ym),until:UNTIL},function(a){return !a.off&&kwf(a)});ar.forEach(function(a){var k=ym+'|'+a.cat;cell[k]=(cell[k]||0)+1;if(cell[k]>max)max=cell[k]})});
    return '<h3 class="ss-h3" style="color:'+C[c]+'">'+esc(NM(c))+'</h3><div class="xwrap"><table class="xt"><thead><tr><th></th>'+mons.map(function(m){return '<th>'+(+m.slice(5))+'월</th>'}).join('')+'</tr></thead><tbody>'+CATS.map(function(cat){return '<tr><th>'+esc(cat)+'</th>'+mons.map(function(ym){var v=cell[ym+'|'+cat]||0;return '<td'+(v?' class="xc" data-ym="'+ym+'" data-cat="'+esc(cat)+'" data-c="'+c+'" style="background:'+C[c]+(Math.round(20+70*v/max).toString(16).padStart(2,'0'))+'"':'')+'>'+(v||'')+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table></div>'}).join('');
  $('t-cross').querySelectorAll('.xc').forEach(function(td){td.addEventListener('click',function(){var d=td.dataset;openList(NM(d.c)+' · '+d.ym+' · '+d.cat,sel(d.c,{from:d.ym+'-01',to:L.monthEnd(d.ym),until:UNTIL},function(a){return a.cat===d.cat&&kwf(a)}))})});
}
/* ── ④ 언론사 ── */
function press(){
  var p=P(),bp=L.byPress(A,p,filt,COS),names=Object.keys(bp);
  var top=function(c){return names.filter(function(n){return bp[n][c]}).sort(function(a,b){return bp[b][c]-bp[a][c]||(a<b?-1:1)}).slice(0,20)};
  $('pr-top').innerHTML=COS.map(function(c){var t=top(c),max=t.length?bp[t[0]][c]:1;return '<div><h3 class="ss-h3" style="color:'+C[c]+'">'+esc(NM(c))+' 보도 언론사 TOP 20</h3><div class="hbars">'+t.map(function(n){return '<button type="button" class="hb" data-p="'+esc(n)+'" data-c="'+c+'"><span class="hb-l">'+esc(n)+'</span><span class="hb-t"><span class="hb-b" style="width:'+(bp[n][c]/max*100)+'%;background:'+C[c]+'"></span></span><span class="hb-v">'+bp[n][c]+'</span></button>'}).join('')+'</div></div>'}).join('');
  var both=names.filter(function(n){return bp[n][SAM]&&bp[n]['SK하이닉스']}),os=names.filter(function(n){return bp[n][SAM]&&!bp[n]['SK하이닉스']}),ok=names.filter(function(n){return !bp[n][SAM]&&bp[n]['SK하이닉스']});
  $('pr-split').innerHTML='<div class="vs"><span class="vs-l">양쪽 모두 보도</span><b>'+both.length+'곳</b></div><div class="vs"><span class="vs-l">'+esc(NS)+'만 보도</span><b style="color:'+C[SAM]+'">'+os.length+'곳</b></div><div class="vs"><span class="vs-l">SK하이닉스만 보도</span><b style="color:'+C['SK하이닉스']+'">'+ok.length+'곳</b></div>';
  var rows=names.sort(function(a,b){return (bp[b][SAM]+bp[b]['SK하이닉스'])-(bp[a][SAM]+bp[a]['SK하이닉스'])||(a<b?-1:1)});
  $('pr-table').innerHTML='<thead><tr><th>언론사</th><th class="num">'+esc(NS)+'</th><th class="num">SK하이닉스</th><th>구분</th></tr></thead><tbody>'+rows.map(function(n){var s=bp[n][SAM],k=bp[n]['SK하이닉스'];return '<tr><td><button type="button" class="lnk" data-p="'+esc(n)+'">'+esc(n)+'</button></td><td class="num">'+s+'</td><td class="num">'+k+'</td><td>'+(s&&k?'양쪽':s?NS+'만':'SK하이닉스만')+'</td></tr>'}).join('')+'</tbody>';
  document.querySelectorAll('#pr-top [data-p],#pr-table [data-p]').forEach(function(b){b.addEventListener('click',function(){var n=b.dataset.p,c=b.dataset.c||'';openList(n+(c?' · '+NM(c):'')+' 기사',sel(c,p,function(a){return a.s===n&&!a.off}))})});
  // 이슈 TOP 10 + 확산 추이 + 공식 발표 이후
  var st=L.issueStats(A,I,p,filt).filter(function(r){return r.n}).sort(function(a,b){return b.n-a.n||b.outlets-a.outlets});
  $('pr-iss').innerHTML='<thead><tr><th>#</th><th>홍보 이슈</th><th>회사</th><th class="num">기사</th><th class="num">언론사</th><th class="num">기사/언론사</th><th>공식 발표</th><th>첫 보도</th><th class="num">보도 기간</th></tr></thead><tbody>'+st.slice(0,10).map(function(r,i){return '<tr><td>'+(i+1)+'</td><td><button type="button" class="lnk" data-iss="'+r.issue.id+'">'+esc(r.issue.title)+'</button></td><td class="nw" style="color:'+(C[r.issue.co]||'inherit')+'">'+r.issue.co+'</td><td class="num">'+r.n+'</td><td class="num">'+r.outlets+'</td><td class="num">'+L.round(r.n/r.outlets,2)+'</td><td class="nw">'+(r.off?md(r.off):'-')+'</td><td class="nw">'+md(r.first)+'</td><td class="num">'+(L.dnum(r.last)-L.dnum(r.first)+1)+'일</td></tr>'}).join('')+'</tbody>';
  // 확산 추이: 상위 6개 이슈, 첫 보도(또는 공식 발표)일 기준 경과일별 누적 기사
  var el=$('ch-spread'),wd=W(el),h=170,pad=34,D0=15,six=st.slice(0,6),max=Math.max.apply(null,[1].concat(six.map(function(r){return r.n})));
  var svg='<svg width="'+wd+'" height="'+(h+24)+'">',x=function(k){return pad+k/D0*(wd-pad-130)};
  axis(max).forEach(function(t){var y=h-t/max*(h-12);svg+='<line x1="'+pad+'" x2="'+(wd-120)+'" y1="'+y+'" y2="'+y+'" class="grid"/><text x="'+(pad-6)+'" y="'+(y+4)+'" class="ax" text-anchor="end">'+t+'</text>'});
  for(var k=0;k<=D0;k+=3)svg+='<text x="'+x(k)+'" y="'+(h+16)+'" class="ax" text-anchor="middle">D+'+k+'</text>';
  six.forEach(function(r,j){var base=r.off&&r.off<r.first?r.off:r.first,cum=0,d='';for(var k=0;k<=D0;k++){cum+=r.byDay[L.addDays(base,k)]||0;var y=h-cum/max*(h-12);d+=(k?'L':'M')+x(k)+' '+y}
    var c=C[r.issue.co]||'#6b6f76';svg+='<path d="'+d+'" fill="none" stroke="'+c+'" stroke-width="2" stroke-opacity="'+(1-j*.12)+'"/><text x="'+(wd-116)+'" y="'+(14+j*16)+'" class="ax" style="fill:'+c+'">'+esc(r.issue.title.slice(0,14))+'…</text>'});
  el.innerHTML=svg+'</svg>';
  var lag=st.filter(function(r){return r.off}).map(function(r){return{r:r,lag:L.dnum(r.first)-L.dnum(r.off)}});
  $('pr-lag').innerHTML=lag.length?'<thead><tr><th>이슈</th><th>회사</th><th>공식 발표</th><th>첫 언론 보도</th><th class="num">시차</th><th class="num">언론 기사</th></tr></thead><tbody>'+lag.slice(0,15).map(function(x){return '<tr><td><button type="button" class="lnk" data-iss="'+x.r.issue.id+'">'+esc(x.r.issue.title.slice(0,50))+'</button></td><td style="color:'+(C[x.r.issue.co]||'inherit')+'">'+x.r.issue.co+'</td><td>'+md(x.r.off)+'</td><td>'+md(x.r.first)+'</td><td class="num">'+(x.lag>=0?'+':'')+x.lag+'일</td><td class="num">'+x.r.n+'</td></tr>'}).join('')+'</tbody>':'<tbody><tr><td class="panel-sub">기간 안에 공식 뉴스룸 발표와 연결된 이슈가 없습니다.</td></tr></tbody>';
}
/* ── ⑤ 이슈 목록·편집 ── */
var IF={co:'',st:'',q:''};
function issues(){
  var p=P(),st=L.issueStats(A,I,p,filt).filter(function(r){return(!IF.co||r.issue.co===IF.co||(r.issue.co==='공동'))&&(!IF.st||r.issue.status===IF.st)&&(!IF.q||(r.issue.title+r.issue.program_name).toLowerCase().indexOf(IF.q)>=0)}).sort(function(a,b){return a.issue.start<b.issue.start?1:-1});
  var pend=I.filter(function(i){return i.status==='검증 대기'}).length;
  $('iss-n').textContent=st.length+'개 이슈 · 검증 대기 '+pend+'개';
  $('iss-table').innerHTML='<thead><tr><th>시작</th><th>회사</th><th>홍보 이슈 (Issue ID · Program)</th><th>분야</th><th class="num">기사</th><th class="num">언론사</th><th>상태</th><th class="ed">편집</th></tr></thead><tbody>'+st.slice(0,300).map(function(r){var i=r.issue;return '<tr><td class="nw">'+md(i.start)+'</td><td class="nw" style="color:'+(C[i.co]||'inherit')+'">'+i.co+'</td><td><button type="button" class="lnk" data-iss="'+i.id+'">'+esc(i.title)+'</button><span class="sub2">'+i.id+' · '+esc(i.program)+' '+esc(i.program_name)+'</span></td><td class="nw">'+esc(i.cat)+'</td><td class="num">'+r.n+'</td><td class="num">'+r.outlets+'</td><td class="nw"><span class="st st-'+(i.status==='검증 대기'?'w':'ok')+'">'+esc(i.status)+'</span></td><td class="ed"><button type="button" class="wbtn sm" data-edit="'+i.id+'">병합·분리</button></td></tr>'}).join('')+'</tbody>';
  $('iss-table').querySelectorAll('[data-edit]').forEach(function(b){b.addEventListener('click',function(){editIssue(b.dataset.edit)})});
}
function editIssue(id){
  var i=ISS[id],arts=A.filter(function(a){return a.iss===id}).sort(function(a,b){return a.d<b.d?-1:1});
  $('ed-box').hidden=false;$('ed-title').textContent='['+i.co+'] '+i.title+' ('+id+')';
  $('ed-list').innerHTML=arts.map(function(a){return '<label class="ed-row"><input type="checkbox" value="'+a.id+'"> <span class="dr-d">'+md(a.d)+'</span> '+esc(a.t)+' <span class="sub2">'+esc(a.s)+' · '+a.conf+'</span></label>'}).join('');
  $('ed-box').dataset.id=id;$('ed-box').scrollIntoView({behavior:'smooth',block:'nearest'});
}
function checked(){return Array.prototype.map.call($('ed-list').querySelectorAll('input:checked'),function(x){return x.value})}
$('ed-split').addEventListener('click',function(){var ids=checked();if(!ids.length)return;var src=ISS[$('ed-box').dataset.id],nid='I-M'+Date.now().toString(36);
  EDIT.issues[nid]={co:src.co,title:AID[ids[0]].t,cat:AID[ids[0]].cat,program:src.program,program_name:src.program_name,status:'수동'};ids.forEach(function(x){EDIT.assign[x]=nid});saveEdits();applyEdits();renderAll();editIssue(nid)});
$('ed-move').addEventListener('click',function(){var ids=checked(),to=$('ed-to').value.trim();if(!ids.length||!ISS[to]){alert('옮길 기사와 존재하는 Issue ID를 확인해 주세요.');return}ids.forEach(function(x){EDIT.assign[x]=to});saveEdits();applyEdits();renderAll();editIssue(to)});
$('ed-merge').addEventListener('click',function(){var to=$('ed-to').value.trim(),from=$('ed-box').dataset.id;if(!ISS[to]||to===from){alert('합칠 대상 Issue ID를 입력해 주세요.');return}A.forEach(function(a){if(a.iss===from)EDIT.assign[a.id]=to});EDIT.issues[to]=Object.assign({},EDIT.issues[to]||{},{status:'수동'});saveEdits();applyEdits();renderAll();editIssue(to)});
$('ed-export').addEventListener('click',function(){download('issue_overrides_edit.json',JSON.stringify(EDIT,null,1),'application/json')});
$('ed-reset').addEventListener('click',function(){if(!confirm('이 브라우저의 편집 내역을 지웁니다.'))return;EDIT={assign:{},issues:{}};saveEdits();location.reload()});
$('iss-co').addEventListener('change',function(){IF.co=this.value;issues()});$('iss-st').addEventListener('change',function(){IF.st=this.value;issues()});$('iss-q').addEventListener('input',function(){IF.q=this.value.trim().toLowerCase();issues()});
/* ── ⑥ AI 홍보 전략 분석 (집계 수치에서 규칙으로 자동 작성 — 숫자는 위 집계와 같은 함수) ── */
function cmp(a,b,u,more){if(a==null||b==null)return '비교 불가';if(a===b)return '같음';var hi=a>b?NS:'SK하이닉스',r=Math.min(a,b)?L.round(Math.max(a,b)/Math.min(a,b),1)+'배':'';return hi+'가 '+(more||'많음')+(r?' ('+r+')':'')}
function issLink(r){return '<button type="button" class="lnk" data-iss="'+r.issue.id+'">'+esc(r.issue.title)+'</button>'}
var ANALYSIS={};
function analysis(){
  var p=P(),sp=L.span(p),S=L.metrics(A,I,SAM,p,filt),K=L.metrics(A,I,'SK하이닉스',p,filt),sov=L.sov(A,p,filt,[SAM,'SK하이닉스']),mon=L.monthly(A,I,Y,UNTIL,filt,[SAM,'SK하이닉스']).filter(function(r){return r.ym>=F.from&&r.ym<=F.to&&r.span.days});
  var per='집계 기간 '+sp.from+' ~ '+sp.to+(F.cat?' · 분야 '+F.cat:'')+' (수집 '+sp.days+'일)',out=[],md1=[];
  function sec(t,html,mdtxt){out.push('<section class="an"><h3>'+t+'</h3>'+html+'</section>');md1.push('### '+t+'\n'+mdtxt)}
  // ① 종합
  var t1=[['언론 보도 기사',S.articles,K.articles,'건'],['고유 홍보 이슈',S.issues,K.issues,'개'],['보도 언론사',S.outlets,K.outlets,'곳'],['언론 노출 일수',S.activeDays,K.activeDays,'일'],['공식 발표',S.official,K.official,'건'],['언론 점유율(SOV)',sov[SAM],sov['SK하이닉스'],'%']];
  sec('① 종합 비교','<table class="list sm"><thead><tr><th>항목</th><th class="num">'+NS+'</th><th class="num">SK하이닉스</th><th>차이</th></tr></thead><tbody>'+t1.map(function(r){return '<tr><td>'+r[0]+'</td><td class="num">'+fmt(r[1],r[3])+'</td><td class="num">'+fmt(r[2],r[3])+'</td><td>'+cmp(r[1],r[2])+'</td></tr>'}).join('')+'</tbody></table><p>'+per+'. 기사 수는 '+cmp(S.articles,K.articles)+', 홍보 소재(이슈) 수는 '+cmp(S.issues,K.issues)+', 보도 언론사는 '+cmp(S.outlets,K.outlets)+', 노출 일수는 '+cmp(S.activeDays,K.activeDays)+'입니다.</p>',
    t1.map(function(r){return '- '+r[0]+': '+NS+' '+txt(r[1],r[3])+' / SK하이닉스 '+txt(r[2],r[3])+' → '+cmp(r[1],r[2])}).join('\n')+'\n- '+per);
  // ② 시기별
  function peak(c){var b=null;mon.forEach(function(r){if(!b||r[c].articles>b[c].articles)b=r});return b}
  function top3share(c){var v=mon.map(function(r){return r[c].articles}).sort(function(a,b){return b-a}),t=v.reduce(function(s,x){return s+x},0);return t?L.round((v[0]||0)+(v[1]||0)+(v[2]||0))/t*100:null}
  function zeroM(c){return mon.filter(function(r){return !r[c].articles}).map(function(r){return (+r.ym.slice(5))+'월'})}
  var t2=[SAM,'SK하이닉스'].map(function(c){var m=c===SAM?S:K,pk=peak(c),z=zeroM(c),sh=top3share(c);return{c:c,txt:NM(c)+': 최다 '+(pk?(+pk.ym.slice(5))+'월 '+pk[c].articles+'건':'-')+', 상위 3개월 기사 비중 '+txt(sh==null?null:L.round(sh),'%')+(z.length?', 기사 0건 월 '+z.join('·'):'')+', 최장 공백 '+(m.longestGap?m.longestGap.len+'일('+m.longestGap.from+'~'+m.longestGap.to+')':'-')+', 주간 노출 '+txt(m.weekRatio,'%')+'('+m.activeWeeks+'/'+m.weeksInSpan+'주)',sh:sh}});
  var shape=function(x){return x==null?'판단 불가':x>=60?'특정 시기 집중':x>=40?'일부 시기 편중':'비교적 분산'};
  sec('② 시기별 분석','<ul>'+t2.map(function(x){return '<li>'+esc(x.txt)+' → <b>'+shape(x.sh)+'</b></li>'}).join('')+'</ul><p class="panel-sub">상위 3개월 비중 60% 이상은 집중, 40~60% 편중, 40% 미만 분산으로 표시합니다(기간 '+mon.length+'개월). Google News는 오래된 기간의 검색 결과가 적어 연초 기사 수가 실제보다 적을 수 있습니다.</p>',
    t2.map(function(x){return '- '+x.txt+' → '+shape(x.sh)}).join('\n'));
  // ③ 분야별 (⑦ 경쟁사 대비 부족 분야)
  var cs=CATS.filter(function(c){return c!=='갈등·비판'}).map(function(cat){var s=S.cats[cat]||0,k=K.cats[cat]||0;return{cat:cat,s:s,k:k,ss:S.articles?s/S.articles*100:0,ks:K.articles?k/K.articles*100:0,si:S.catIssues[cat]||0,ki:K.catIssues[cat]||0}});
  var topS=cs.slice().sort(function(a,b){return b.s-a.s}).slice(0,3),topK=cs.slice().sort(function(a,b){return b.k-a.k}).slice(0,3);
  var gap=cs.filter(function(x){return x.k>=3&&x.k>=x.s*2}).sort(function(a,b){return (b.k-b.s)-(a.k-a.s)});
  var lead=cs.filter(function(x){return x.s>=3&&x.s>=x.k*2});
  var f3=function(l,c){return l.map(function(x){return x.cat+' '+(c==='s'?x.s:x.k)+'건('+L.round(c==='s'?x.ss:x.ks)+'%)'}).join(', ')};
  sec('③ 분야별 분석','<ul><li>'+NS+' 주력 분야: '+esc(f3(topS,'s'))+'</li><li>SK하이닉스 주력 분야: '+esc(f3(topK,'k'))+'</li><li><b>SK하이닉스는 홍보하나 '+NS+' 홍보가 적은 분야</b> (SK 3건 이상, 삼성의 2배 이상): '+(gap.length?gap.map(function(x){return esc(x.cat)+' (SK '+x.k+'건·이슈 '+x.ki+' / 삼성 '+x.s+'건·이슈 '+x.si+')'}).join(', '):'해당 없음')+'</li><li>'+NS+'가 상대적으로 많이 홍보한 분야: '+(lead.length?lead.map(function(x){return esc(x.cat)+' (삼성 '+x.s+' / SK '+x.k+')'}).join(', '):'해당 없음')+'</li></ul><p class="panel-sub">갈등·비판 기사(협력사 반발·갑질 의혹 등)는 홍보가 아니므로 모든 분석에서 뺐습니다(기사 목록 탭에는 표시).</p>',
    '- '+NS+' 주력: '+f3(topS,'s')+'\n- SK하이닉스 주력: '+f3(topK,'k')+'\n- '+NS+' 홍보가 적은 분야: '+(gap.length?gap.map(function(x){return x.cat+' (SK '+x.k+' / 삼성 '+x.s+')'}).join(', '):'해당 없음'));
  // ④ 전략 (집중 확산 vs 분산 노출)
  var t4=[['이슈당 평균 기사',S.artPerIssue,K.artPerIssue,'건'],['이슈당 평균 언론사',S.outletsPerIssue,K.outletsPerIssue,'곳'],['최다 이슈 집중도',S.topShare,K.topShare,'%'],['노출일 비율',S.dayRatio,K.dayRatio,'%'],['신규 이슈 평균 간격',S.avgInterval,K.avgInterval,'일'],['신규 이슈 수',S.newIssues,K.newIssues,'개']];
  function style(m){if(!m.articles)return '기사 없음';var conc=(m.artPerIssue||0)>=8||(m.topShare||0)>=30,dist=(m.dayRatio||0)>=15&&m.newIssues>=6;return conc&&!dist?'소수 이슈 집중 확산형':dist&&!conc?'다수 이슈 분산 노출형':conc&&dist?'집중 확산과 분산 노출 병행':'노출 빈도·확산 모두 낮음'}
  sec('④ 홍보 전략 분석','<table class="list sm"><thead><tr><th>지표</th><th class="num">'+NS+'</th><th class="num">SK하이닉스</th></tr></thead><tbody>'+t4.map(function(r){return '<tr><td>'+r[0]+'</td><td class="num">'+fmt(r[1],r[3])+'</td><td class="num">'+fmt(r[2],r[3])+'</td></tr>'}).join('')+'</tbody></table><p>'+NS+': <b>'+style(S)+'</b> · SK하이닉스: <b>'+style(K)+'</b></p><p class="panel-sub">판정 규칙: 이슈당 기사 8건 이상 또는 최다 이슈 집중도 30% 이상이면 집중 확산, 노출일 비율 15% 이상이면서 신규 이슈 6개 이상이면 분산 노출. 종합 점수·순위는 매기지 않으며, 언론사 수는 실제 독자 도달률이 아닙니다.</p>',
    t4.map(function(r){return '- '+r[0]+': '+NS+' '+txt(r[1],r[3])+' / SK하이닉스 '+txt(r[2],r[3])}).join('\n')+'\n- '+NS+' '+style(S)+' / SK하이닉스 '+style(K));
  // ⑤ 경쟁사 주요 사례
  var st=L.issueStats(A,I,p,filt),sk=st.filter(function(r){return r.n&&r.issue.co==='SK하이닉스'}).sort(function(a,b){return b.n-a.n}).slice(0,8);
  sec('⑤ 경쟁사(SK하이닉스) 주요 홍보 사례','<table class="list sm"><thead><tr><th>첫 보도</th><th>홍보 이슈</th><th>분야</th><th class="num">기사</th><th class="num">언론사</th></tr></thead><tbody>'+sk.map(function(r){var a0=A.filter(function(a){return a.iss===r.issue.id&&!a.off}).sort(function(a,b){return a.d<b.d?-1:1})[0];return '<tr><td class="nw">'+md(r.first)+'</td><td>'+issLink(r)+(a0?' <a class="ext" href="'+esc(a0.u)+'" target="_blank" rel="noopener">원문</a>':'')+'</td><td class="nw">'+esc(r.issue.cat)+'</td><td class="num">'+r.n+'</td><td class="num">'+r.outlets+'</td></tr>'}).join('')+'</tbody></table>',
    sk.map(function(r){var a0=A.filter(function(a){return a.iss===r.issue.id&&!a.off}).sort(function(a,b){return a.d<b.d?-1:1})[0];return '- '+r.first+' '+r.issue.title+' — '+r.issue.cat+', 기사 '+r.n+'건, 언론사 '+r.outlets+'곳'+(a0?' ('+a0.u+')':'')}).join('\n'));
  // ⑥ 시사점
  var t23=function(c){return sel(c,p,function(a){return !a.off&&/2[·ㆍ.,]?\s*3차|2차|3차|하위\s*협력|tier/i.test(a.t)})};
  var s23=t23(SAM),k23=t23('SK하이닉스');
  var sTop=L.issueStats(A.filter(function(a){return L.of(a,SAM)}),I,p,filt).filter(function(r){return r.n}).sort(function(a,b){return b.n-a.n}).slice(0,3);
  var imp=[
    ['신규 홍보 소재 발굴','신규 이슈 '+NS+' '+S.newIssues+'개 / SK하이닉스 '+K.newIssues+'개. '+(S.newIssues<K.newIssues?'SK하이닉스 대비 '+(K.newIssues-S.newIssues)+'개 적어 소재 다변화 여지가 있습니다.':'소재 수는 열세가 아닙니다.')],
    ['분야별 홍보 다변화',gap.length?'SK하이닉스가 홍보 중인 '+gap.map(function(x){return x.cat}).join(', ')+' 분야에서 '+NS+' 기사가 적습니다. 실제 활동 여부를 내부 확인 후 홍보 소재화를 검토합니다.':'분야 공백은 뚜렷하지 않습니다.'],
    ['연간 홍보 일정 분산',''+NS+' 상위 3개월 비중 '+txt(t2[0].sh==null?null:L.round(t2[0].sh),'%')+' (SK하이닉스 '+txt(t2[1].sh==null?null:L.round(t2[1].sh),'%')+'), 주간 노출 '+txt(S.weekRatio,'%')+' vs '+txt(K.weekRatio,'%')+'.'],
    ['장기 홍보 공백 해소',''+NS+' 최장 공백 '+(S.longestGap?S.longestGap.len+'일('+S.longestGap.from+'~'+S.longestGap.to+')':'-')+', SK하이닉스 '+(K.longestGap?K.longestGap.len+'일':'-')+'. 공백 기간에 배치할 후속 소재를 미리 마련합니다.'],
    ['기존 프로그램 성과·후속 홍보',''+NS+' 최다 보도 이슈: '+sTop.map(function(r){return r.issue.title.slice(0,30)+'('+r.n+'건)'}).join(', ')+'. 같은 Program의 실행 결과·성과를 별도 이슈로 이어 발표하면 반복 노출 기회가 생깁니다.'],
    ['언론사 확산 범위 확대','보도 언론사 '+NS+' '+S.outlets+'곳 / SK하이닉스 '+K.outlets+'곳, 이슈당 '+txt(S.outletsPerIssue,'곳')+' vs '+txt(K.outletsPerIssue,'곳')+'.'],
    ['2·3차 협력사 차별화 홍보','제목에 2·3차(하위) 협력사가 나온 기사 '+NS+' '+s23.length+'건 / SK하이닉스 '+k23.length+'건. 2·3차 협력사 대상 지원을 차별화 소재로 검토합니다.']
  ];
  sec('⑥ 시사점 및 개선 방향','<ul>'+imp.map(function(x){return '<li><b>'+x[0]+'</b> — '+esc(x[1])+'</li>'}).join('')+'</ul><p class="panel-sub">뉴스 데이터만으로 '+NS+'의 실제 활동이 부족한지, 활동은 있으나 홍보가 부족한지 판단하지 않습니다. 홍보 효과·대중 인지도는 별도 자료 없이 확정하지 않습니다.</p>',
    imp.map(function(x){return '- '+x[0]+': '+x[1]}).join('\n')+'\n- 뉴스 데이터만으로 실제 활동 부족 여부는 판단하지 않음');
  $('ai-out').innerHTML=out.join('');
  ANALYSIS={S:S,K:K,sov:sov,per:per,md:md1,t2:t2,gap:gap,sk:sk,imp:imp,style:[style(S),style(K)],st:st};
}
/* ── ⑦ 보고서 ── */
function report(){
  var a=ANALYSIS,S=a.S,K=a.K,sp=S.span,run=(D.runs||[]).slice(-1)[0]||{};
  var lines=['□ '+NS+'·SK하이닉스 상생협력 홍보 현황 비교','',
   '1. 분석 개요','  - 분석 기간: '+sp.from+' ~ '+sp.to+(sp.uncollected?' (이후 '+sp.uncollected+'일 미수집)':'')+(F.cat?' / 분야: '+F.cat:''),
   '  - 대상: '+NS+', SK하이닉스의 상생협력 관련 언론 보도·공식 뉴스룸 발표',
   '  - 수집 범위: '+Object.values(D.sources).join(', ')+' (최근 수집 '+(run.at||'-')+')','',
   '2. 주요 분석 결과',
   '  - 전체 기사 수: '+NS+' '+S.articles+'건 / SK하이닉스 '+K.articles+'건 (SOV '+txt(a.sov[SAM],'%')+' : '+txt(a.sov['SK하이닉스'],'%')+')',
   '  - 고유 홍보 이슈 수: '+S.issues+'개 / '+K.issues+'개 (공식 발표 '+S.official+'건 / '+K.official+'건)',
   '  - 보도 언론사 수: '+S.outlets+'곳 / '+K.outlets+'곳',
   '  - 노출 빈도: 노출일 '+S.activeDays+'일('+txt(S.dayRatio,'%')+') / '+K.activeDays+'일('+txt(K.dayRatio,'%')+'), 주간 노출 '+txt(S.weekRatio,'%')+' / '+txt(K.weekRatio,'%'),
   '  - 지속성: 신규 이슈 평균 간격 '+txt(S.avgInterval,'일')+' / '+txt(K.avgInterval,'일')+', 최장 공백 '+(S.longestGap?S.longestGap.len:'-')+'일 / '+(K.longestGap?K.longestGap.len:'-')+'일','',
   '3. 양사 홍보 전략 차이',
   '  - 시기별: '+a.t2.map(function(x){return x.txt}).join(' / '),
   '  - 분야별: '+(a.gap.length?'SK하이닉스 대비 '+NS+' 홍보가 적은 분야 — '+a.gap.map(function(x){return x.cat+'(SK '+x.k+'/삼성 '+x.s+')'}).join(', '):'뚜렷한 분야 공백 없음'),
   '  - 집중형·분산형: '+NS+' '+a.style[0]+' (이슈당 '+txt(S.artPerIssue,'건')+') / SK하이닉스 '+a.style[1]+' (이슈당 '+txt(K.artPerIssue,'건')+')','',
   '4. 주요 경쟁사 홍보 사례'].concat(a.sk.slice(0,5).map(function(r){return '  - '+r.first+' '+r.issue.title+' — 기사 '+r.n+'건, 언론사 '+r.outlets+'곳'}))
   .concat(['','5. 시사점 및 개선 방향']).concat(a.imp.map(function(x){return '  - '+x[0]+': '+x[1]}))
   .concat(['','※ 뉴스 검색 기반 집계로 누락 가능(특히 연초 기간). 기사 유형(보도자료 기반·독자 취재)은 추정. 실제 활동량·홍보 효과는 뉴스만으로 판단하지 않음.']);
  $('rp-text').textContent=lines.join('\n');
  return lines;
}
function download(name,body,type){var b=new Blob([type.indexOf('json')>=0||type.indexOf('csv')>=0?'﻿'+body:body],{type:type+';charset=utf-8'}),u=URL.createObjectURL(b),x=document.createElement('a');x.href=u;x.download=name;document.body.appendChild(x);x.click();setTimeout(function(){URL.revokeObjectURL(u);x.remove()},500)}
$('rp-copy').addEventListener('click',function(){var t=$('rp-text').textContent;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){$('rp-msg').textContent='복사했습니다.'},function(){var r=document.createRange();r.selectNodeContents($('rp-text'));getSelection().removeAllRanges();getSelection().addRange(r);$('rp-msg').textContent='선택했습니다. Ctrl+C로 복사하세요.'})});
$('rp-md').addEventListener('click',function(){var l=report();download('상생협력_홍보현황_'+F.from+'_'+F.to+'.md','# '+l[0].replace('□ ','')+'\n\n'+l.slice(2).join('\n')+'\n\n## 세부 분석\n\n'+ANALYSIS.md.join('\n\n')+'\n','text/markdown')});
$('rp-csv').addEventListener('click',function(){var S=ANALYSIS.S,K=ANALYSIS.K,q=function(x){x=x==null?'산출 불가':String(x);return '"'+x.replace(/"/g,'""')+'"'};
  var rows=[['구분','지표','삼성전자','SK하이닉스','산출 기준','분모']];DEF.forEach(function(d){rows.push([d[0],d[2],val(S,d[1]),val(K,d[1]),d[4],d[5]])});rows.push(['점유','언론 점유율(SOV) %',ANALYSIS.sov['삼성전자'],ANALYSIS.sov['SK하이닉스'],SOVDEF[4],ANALYSIS.sov.base]);
  rows.push([]);rows.push(['Issue ID','회사','홍보 이슈','분야','Program','첫 보도','마지막','기사','언론사','상태']);
  ANALYSIS.st.filter(function(r){return r.n}).sort(function(a,b){return b.n-a.n}).forEach(function(r){rows.push([r.issue.id,r.issue.co,r.issue.title,r.issue.cat,r.issue.program+' '+r.issue.program_name,r.first,r.last,r.n,r.outlets,r.issue.status])});
  download('상생협력_홍보지표_'+F.from+'_'+F.to+'.csv',rows.map(function(r){return r.map(q).join(',')}).join('\r\n'),'text/csv')});
$('rp-doc').addEventListener('click',function(){var l=report(),body=l.map(function(x,i){return i===0?'<h1 style="font-size:16pt">'+esc(x)+'</h1>':/^\d\./.test(x)?'<h2 style="font-size:12pt;margin:10pt 0 4pt">'+esc(x)+'</h2>':x?'<p style="margin:0 0 3pt;font-size:10pt">'+esc(x)+'</p>':''}).join('');
  download('상생협력_홍보현황_'+F.from+'_'+F.to+'.doc','<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8"><title>상생협력 홍보 현황</title></head><body style="font-family:\'맑은 고딕\'">'+body+'</body></html>','application/msword')});
/* ── 탭·필터·그리기 ── */
var TAB='ov',done={};
function renderTab(t){if(t==='ov')overview();if(t==='pd')period();if(t==='fd')fields();if(t==='pr')press();if(t==='is')issues();if(t==='ai')analysis();if(t==='rp'){analysis();report()}done[t]=1}
function renderAll(){done={};renderTab(TAB)}
document.querySelectorAll('.tabs button').forEach(function(b){b.addEventListener('click',function(){TAB=b.dataset.t;document.querySelectorAll('.tabs button').forEach(function(x){x.setAttribute('aria-selected',x===b)});document.querySelectorAll('.tabp').forEach(function(p){p.hidden=p.id!=='tab-'+TAB});try{history.replaceState(null,'','#'+TAB)}catch(e){}renderTab(TAB)})});
['f-from','f-to','f-cat'].forEach(function(id){$(id).addEventListener('change',function(){F.from=$('f-from').value;F.to=$('f-to').value;if(F.from>F.to){var t=F.from;F.from=F.to;F.to=t;$('f-from').value=F.from;$('f-to').value=F.to}F.cat=$('f-cat').value;$('f-label').textContent=periodLabel();renderAll()})});
$('f-kw').addEventListener('change',function(){F.kw=this.checked;$('f-label').textContent=periodLabel();renderAll()});
segUI();$('f-label').textContent=periodLabel();saveEdits();
var h0=(location.hash||'').slice(1),btn=document.querySelector('.tabs button[data-t="'+h0+'"]');(btn||document.querySelector('.tabs button')).click();
var rt;addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){renderTab(TAB)},200)});
})();
