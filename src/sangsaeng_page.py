"""상생협력 뉴스 화면 (site/sangsaeng.html) — 삼성전자·SK하이닉스 상생협력 활동 2026년 전체"""
import json
from html import escape

from src.config import ROOT_DIR
from src import sangsaeng_news as sn

SITE_DIR = ROOT_DIR / "site"
CO_COLORS = {"삼성전자": "#1f4e9c", "SK하이닉스": "#c2410c", "공동": "#6b6f76"}


def _criteria(data: dict) -> str:
    last = (data.get("runs") or [{}])[-1]
    stats = last.get("stats") or {}
    site_rows = "".join(
        f"<tr><td>{escape(label)}</td><td class='num'>{stats.get(k, {}).get('queries', '-')}</td>"
        f"<td class='num'>{stats.get(k, {}).get('kept', '-')}</td></tr>"
        for k, label in sn.SOURCE_LABELS.items())
    kw = " · ".join(escape(k) for k in sn.KEYWORDS)
    cats = " · ".join(escape(c) for c, _ in sn.CATEGORIES) + f" · {sn.OTHER}"
    return f"""
    <section class="panel" id="criteria">
      <h2>수집 기준</h2>
      <table class="list ss-crit"><tbody>
        <tr><th scope="row">구분 항목</th><td>상생</td></tr>
        <tr><th scope="row">모니터링 대상 카테고리</th><td>{len(sn.COMPANIES)}개 — {" · ".join(sn.COMPANIES)} (두 회사가 함께 나온 기사는 '공동')</td></tr>
        <tr><th scope="row">수집 키워드</th><td>{len(sn.KEYWORDS)}개 — {kw}<br><span class="panel-sub">영문: {escape(", ".join(sn.EN_KEYWORDS))}</span></td></tr>
        <tr><th scope="row">수집 사이트</th><td>{len(sn.SOURCE_LABELS)}개 — {" · ".join(sn.SOURCE_LABELS.values())} (국내 언론사 RSS {len(__import__("src.news_source_catalog", fromlist=["x"]).KOREAN_INDUSTRY_RSS)}곳)</td></tr>
        <tr><th scope="row">활동 유형</th><td>{cats}</td></tr>
        <tr><th scope="row">제외</th><td>주가·특징주·시황, 노사 쟁의, 인사·부고·포토, 두 회사 이름만 걸린 기사</td></tr>
      </tbody></table>
      <h3 class="ss-h3">최근 수집 ({escape(last.get("at", "-"))}, {"전체" if last.get("mode") == "backfill" else "정기"})</h3>
      <table class="list ss-src"><thead><tr><th scope="col">수집 사이트</th><th scope="col" class="num">검색 수</th><th scope="col" class="num">채택 기사</th></tr></thead><tbody>{site_rows}</tbody></table>
      <p class="panel-sub">채택 기사는 중복 제거 전 건수입니다. 같은 기사가 여러 곳에서 오면 한 번만 셉니다.</p>
    </section>"""


def build(layout, year: int) -> None:
    data = sn.load(year)
    rows = [{"d": r["d"], "co": r["co"], "cat": r["cat"], "t": r["title"], "u": r["link"], "s": r["press"]} for r in data.get("rows", [])]
    payload = json.dumps({"rows": rows, "colors": CO_COLORS, "cos": list(CO_COLORS)}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    updated = data.get("updated", "")
    first = rows[-1]["d"] if rows else f"{year}-01-01"
    last = rows[0]["d"] if rows else f"{year}-01-01"
    empty = "" if rows else '<p class="panel-sub">아직 수집 전입니다. 첫 전체 수집이 끝나면 기사가 나타납니다.</p>'
    main = f"""
    <style>
    .ss-legend{{display:flex;gap:14px;flex-wrap:wrap;margin-top:8px;font-size:13px;color:var(--sub)}}
    .ss-legend i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
    .ss-crit th{{width:180px;font-size:14px;color:var(--sub);text-align:left;vertical-align:top;padding:10px 10px 10px 0;border-bottom:1px solid var(--rule);font-weight:600}}
    .ss-h3{{font-size:15px;margin:18px 0 0}}
    .list .num{{text-align:right;white-space:nowrap}}
    .co-tag{{display:inline-block;padding:1px 7px;border-radius:999px;font-size:12px;font-weight:700;color:#fff}}
    @media (max-width:640px){{.ss-crit th{{width:110px}}}}
    </style>
    <section class="hero">
      <p class="kicker">{year}년 누적 · {int(first[5:7])}/{int(first[8:])} ~ {int(last[5:7])}/{int(last[8:])}{" · 갱신 " + escape(updated[:16].replace("T", " ")) if updated else ""}</p>
      <h1>삼성전자·SK하이닉스 상생협력 <em id="k-total">{len(rows)}</em>건</h1>
      <p class="sub">두 회사가 협력사·중소기업과 함께 한 상생협력 활동 기사를 {year}년 전체에 걸쳐 모았습니다. 같은 기사는 한 번만 세고, 주가·시황 기사는 뺐습니다.</p>
      {empty}
    </section>
    <div class="dash-filters" role="search">
      <label class="search"><span class="sr">기사 검색</span><input id="f-q" type="search" placeholder="키워드로 찾기 (예: 상생펀드, 협력사 안전)" autocomplete="off"></label>
      <label><span class="sr">회사</span><select id="f-co"><option value="">전체 회사</option></select></label>
      <label><span class="sr">활동 유형</span><select id="f-cat"><option value="">전체 활동 유형</option></select></label>
      <label><span class="sr">월</span><select id="f-m"><option value="">전체 월</option></select></label>
      <button type="button" id="f-reset" class="wbtn">초기화</button>
    </div>
    <section class="kpis" aria-label="요약">
      <div class="kpi"><span class="kpi-l">기사</span><b id="k-n">0</b><span class="kpi-u">건</span></div>
      <div class="kpi"><span class="kpi-l">삼성전자</span><b id="k-sec">0</b><span class="kpi-u">건</span></div>
      <div class="kpi"><span class="kpi-l">SK하이닉스</span><b id="k-skh">0</b><span class="kpi-u">건</span></div>
      <div class="kpi kpi-wide"><span class="kpi-l">가장 많은 활동 유형</span><b id="k-top">-</b><span class="kpi-u" id="k-top-n"></span></div>
    </section>
    <section class="panel">
      <h2>월별 기사 수</h2>
      <p class="panel-sub">회사별로 쌓았습니다. 막대를 누르면 그 달 기사만 봅니다.</p>
      <div class="ss-legend" id="legend"></div>
      <div class="chart" id="c-month" role="img" aria-label="월별 상생협력 기사 수 막대 그래프"></div>
    </section>
    <div class="panel-row">
      <section class="panel"><h2>활동 유형별</h2><div class="hbars" id="c-cat"></div></section>
      <section class="panel"><h2>회사별</h2><div class="hbars" id="c-co"></div></section>
    </div>
    <section class="panel">
      <h2>전체 기사 <span class="panel-sub" id="list-n"></span></h2>
      <table class="list"><thead><tr><th scope="col">날짜</th><th scope="col">회사</th><th scope="col">활동 유형</th><th scope="col">제목</th><th scope="col">언론사</th></tr></thead><tbody id="list"></tbody></table>
      <p><button type="button" id="more" class="wbtn" hidden>더 보기</button></p>
    </section>
    {_criteria(data)}
    <div class="tip" id="tip" role="tooltip" hidden></div>"""
    script = "<script>var SS=" + payload + ";</script>\n<script>" + JS + "</script>"
    (SITE_DIR / "sangsaeng.html").write_text(
        layout(prefix="", title=f"{year}년 상생협력 뉴스 · 소부장 주간 동향", main=main, script=script),
        encoding="utf-8")


JS = r"""
(function(){
var R=SS.rows,C=SS.colors,COS=SS.cos,f={q:'',co:'',cat:'',m:''},shown=100;
var $=function(id){return document.getElementById(id)};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function count(l,k){var m={};l.forEach(function(r){var x=k(r);m[x]=(m[x]||0)+1});return m}
function sorted(m){return Object.entries(m).sort(function(a,b){return b[1]-a[1]||(a[0]<b[0]?-1:1)})}
COS.forEach(function(c){$('f-co').insertAdjacentHTML('beforeend','<option>'+esc(c)+'</option>');$('legend').insertAdjacentHTML('beforeend','<span><i style="background:'+C[c]+'"></i>'+esc(c)+'</span>')});
sorted(count(R,function(r){return r.cat})).forEach(function(e){$('f-cat').insertAdjacentHTML('beforeend','<option>'+esc(e[0])+'</option>')});
for(var i=1;i<=12;i++){var mm=(R[0]?R[0].d.slice(0,4):'2026')+'-'+(i<10?'0':'')+i;$('f-m').insertAdjacentHTML('beforeend','<option value="'+mm+'">'+i+'월</option>')}
function pass(r,skip){
  if(f.q){var v=f.q.toLowerCase();if((r.t+' '+r.s+' '+r.cat).toLowerCase().indexOf(v)<0)return false}
  if(f.co&&skip!=='co'&&r.co!==f.co)return false;
  if(f.cat&&skip!=='cat'&&r.cat!==f.cat)return false;
  if(f.m&&skip!=='m'&&r.d.slice(0,7)!==f.m)return false;
  return true}
var tip=$('tip');
function showTip(e,h){tip.innerHTML=h;tip.hidden=false;var x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8),y=e.clientY-tip.offsetHeight-12;tip.style.left=x+'px';tip.style.top=(y<8?e.clientY+18:y)+'px'}
function monthChart(list){
  var y=R[0]?R[0].d.slice(0,4):'2026',M=[],m={};for(var i=1;i<=12;i++)M.push(y+'-'+(i<10?'0':'')+i);
  list.forEach(function(r){var k=r.d.slice(0,7);m[k]=m[k]||{};m[k][r.co]=(m[k][r.co]||0)+1});
  var tot=function(k){var s=0;COS.forEach(function(c){s+=(m[k]||{})[c]||0});return s};
  var max=Math.max.apply(null,M.map(tot).concat([1]));
  var el=$('c-month'),wd=el.clientWidth||900,h=200,pad=30,bw=(wd-pad)/12,gap=Math.max(6,bw*.3);
  var svg='<svg width="'+wd+'" height="'+(h+24)+'" viewBox="0 0 '+wd+' '+(h+24)+'">';
  [0,Math.ceil(max/2),max].forEach(function(t){var yy=h-(t/max)*(h-10);svg+='<line x1="'+pad+'" x2="'+wd+'" y1="'+yy+'" y2="'+yy+'" class="grid"/><text x="'+(pad-6)+'" y="'+(yy+4)+'" class="ax" text-anchor="end">'+t+'</text>'});
  M.forEach(function(k,i){var x=pad+i*bw+gap/2,bwid=bw-gap,base=h,dim=f.m&&f.m!==k;
    svg+='<g class="hit" data-m="'+k+'"><rect x="'+(pad+i*bw)+'" y="0" width="'+bw+'" height="'+h+'" fill="transparent"/>';
    COS.forEach(function(c){var v=(m[k]||{})[c]||0;if(!v)return;var bh=Math.max(2,v/max*(h-10));base-=bh;
      svg+='<rect x="'+x+'" y="'+base+'" width="'+bwid+'" height="'+bh+'" fill="'+C[c]+'" opacity="'+(dim?.3:1)+'"/>'});
    svg+='</g><text x="'+(pad+i*bw+bw/2)+'" y="'+(h+18)+'" class="ax" text-anchor="middle">'+(i+1)+'월</text>'});
  el.innerHTML=svg+'</svg>';
  el.querySelectorAll('.hit').forEach(function(g){var k=g.dataset.m;
    g.addEventListener('mousemove',function(e){var d=m[k]||{};showTip(e,'<b>'+(+k.slice(5))+'월</b> '+tot(k)+'건<br>'+COS.map(function(c){return esc(c)+' '+(d[c]||0)}).join(' · '))});
    g.addEventListener('mouseleave',function(){tip.hidden=true});
    g.addEventListener('click',function(){f.m=f.m===k?'':k;$('f-m').value=f.m;shown=100;render()})});
}
function hbars(id,entries,key){
  var el=$(id),max=Math.max.apply(null,entries.map(function(e){return e[1]}).concat([1])),out='';
  entries.forEach(function(e){var on=f[key]===e[0];    out+='<button type="button" class="hb'+(on?' on':'')+'" data-k="'+esc(e[0])+'" aria-pressed="'+on+'"><span class="hb-l">'+esc(e[0])+'</span><span class="hb-t"><span class="hb-b" style="width:'+(e[1]/max*100).toFixed(1)+'%'+(key==='co'?';background:'+C[e[0]]:'')+'"></span></span><span class="hb-v">'+e[1]+'</span></button>'});
  el.innerHTML=out||'<p class="panel-sub">해당하는 기사가 없습니다.</p>';
  el.querySelectorAll('.hb').forEach(function(b){b.addEventListener('click',function(){f[key]=f[key]===b.dataset.k?'':b.dataset.k;$('f-'+key).value=f[key];shown=100;render()})});
}
function render(){
  var list=R.filter(function(r){return pass(r)}),cc=count(list,function(r){return r.co});
  $('k-n').textContent=list.length.toLocaleString();
  $('k-sec').textContent=((cc['삼성전자']||0)+(cc['공동']||0)).toLocaleString();
  $('k-skh').textContent=((cc['SK하이닉스']||0)+(cc['공동']||0)).toLocaleString();
  var top=sorted(count(list,function(r){return r.cat}))[0];$('k-top').textContent=top?top[0]:'-';$('k-top-n').textContent=top?top[1]+'건':'';
  monthChart(R.filter(function(r){return pass(r,'m')}));
  hbars('c-cat',sorted(count(R.filter(function(r){return pass(r,'cat')}),function(r){return r.cat})),'cat');
  hbars('c-co',sorted(count(R.filter(function(r){return pass(r,'co')}),function(r){return r.co})),'co');
  $('list-n').textContent=list.length.toLocaleString()+'건 · 최신순';
  $('list').innerHTML=list.slice(0,shown).map(function(r){return '<tr><td class="nw">'+r.d.slice(5).replace('-','.')+'</td><td class="nw"><span class="co-tag" style="background:'+(C[r.co]||'#6b6f76')+'">'+esc(r.co)+'</span></td><td class="nw cat">'+esc(r.cat)+'</td><td><a href="'+esc(r.u)+'" target="_blank" rel="noopener">'+esc(r.t)+'</a></td><td class="src">'+esc(r.s)+'</td></tr>'}).join('')||'<tr><td colspan="5" class="panel-sub">조건에 맞는 기사가 없습니다.</td></tr>';
  $('more').hidden=list.length<=shown;
}
$('f-q').addEventListener('input',function(){f.q=this.value.trim();shown=100;render()});
['co','cat','m'].forEach(function(k){$('f-'+k).addEventListener('change',function(){f[k]=this.value;shown=100;render()})});
$('f-reset').addEventListener('click',function(){f={q:'',co:'',cat:'',m:''};['f-q','f-co','f-cat','f-m'].forEach(function(i){$(i).value=''});shown=100;render()});
$('more').addEventListener('click',function(){shown+=200;render()});
var rt;addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){monthChart(R.filter(function(r){return pass(r,'m')}))},150)});
render();
})();
"""
