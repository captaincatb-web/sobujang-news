"""주차별 뉴스 홈페이지 (정적 사이트, GitHub Pages용 site/). 디자인 기준은 DESIGN.md.

- site/index.html           주차 목록 (월별 구간, 주요 소식 미리보기)
- site/news/YYYY-MM-DD.html 그 주(목요일 발행일 기준) 뉴스레터 전체 + 회사 검색
- data/site_weeks.json      주차별 요약 (목록 재생성용)
- data/weeks/YYYY-MM-DD.html 뉴스레터 본문 원본 (디자인을 바꿔도 모든 주차를 다시 만들 수 있게 보관)
배포는 .github/workflows/pages.yml 이 site/ 를 올린다.
"""
import json
import re
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

from src.config import ROOT_DIR

SITE_DIR = ROOT_DIR / "site"
NEWS_DIR = SITE_DIR / "news"
WEEKS_DIR = ROOT_DIR / "data" / "weeks"
META_PATH = ROOT_DIR / "data" / "site_weeks.json"
SITE_START = date(2026, 1, 1)  # 첫 주차: 1월 첫 목요일
REPO_URL = "https://github.com/captaincatb-web/sobujang-news"
WEEKDAY = "월화수목금토일"

EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]\\s*")
# 뉴스레터 본문 맨 위의 제목·발행 정보 (페이지 머리말과 겹치므로 사이트에서는 뺀다)
INNER_HEAD_RE = re.compile(r'<h2 style="margin:0 0 4px">.*?</h2>\s*<div style="font-size:12px;[^>]*>.*?</div>', re.S)


def week_key(d: date) -> date:
    """발행일이 속한 주의 목요일 (월~수 수동 발행분도 그 주 목요일 페이지로 모은다)"""
    return d + timedelta(days=(3 - d.weekday()) % 7)


def all_week_keys(today: date) -> list:
    keys, d = [], SITE_START
    while d <= week_key(today):
        keys.append(d)
        d += timedelta(days=7)
    return keys


def _load_meta() -> dict:
    try:
        return json.loads(META_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


LEGEND_RE = re.compile(r"제목 색:.*?지분 = ", re.S)


# 이미 저장된 주차 본문에 들어 있는 '오탐 제외 사례'와 5그룹 '뉴스 미확인' 목록은 페이지에서 뺀다
FP_BLOCK_RE = re.compile(r'<div style="margin:18px 0 6px"><b style="font-size:13px">🚫 오탐 제외 사례.*?(?=<div style="font-size:11px;color:#8b95a1;margin-top:14px)', re.S)
QUIET_BLOCK_RE = re.compile(r'<div style="color:#6b7684;line-height:1.8;font-size:11px;margin-bottom:8px">📭 <b>최근 7일 뉴스 미확인.*?</div>', re.S)


OLD_EXTRA_RE = re.compile(r'<div style="font-size:12px;color:#6b7684;margin:-6px 0 12px">5그룹 .*?</div>', re.S)
CHIP_RE = re.compile(r'(<a [^>]*>)([^<]*)(</a>) <b style="color:#3182f6">([^<]*)</b>')
GROUP_H3_RE = re.compile(r"<h3([^>]*)>(.*?)</h3>", re.S)


def _group_nav(body: str) -> list:
    """본문의 그룹 제목 → [(앵커 id, '1그룹')]"""
    return [(f"g{i}", re.sub(r"<[^>]+>|\s*\(.*", "", t).strip()) for i, (_, t) in enumerate(GROUP_H3_RE.findall(body), 1)]


def _clean_body(body: str) -> str:
    body = QUIET_BLOCK_RE.sub("", FP_BLOCK_RE.sub("", body))
    body = OLD_EXTRA_RE.sub("", body)
    # 제목에 이미 든 금액을 뒤에 한 번 더 붙인 칩은 뺀다
    body = CHIP_RE.sub(lambda m: m.group(0) if m.group(4).strip() not in m.group(2) else m.group(1) + m.group(2) + m.group(3), body)
    # 그룹 제목은 h2로 (h1 다음에 h3가 오면 제목 단계가 건너뛴다) + 이동용 앵커
    counter = iter(range(1, 99))
    body = GROUP_H3_RE.sub(lambda m: f'<h2 id="g{next(counter)}"{m.group(1)}>{m.group(2)}</h2>', body)
    body = EMOJI_RE.sub("", INNER_HEAD_RE.sub("", body, count=1))
    # 제목 색 안내를 이 사이트의 색(청록·검정·회색)에 맞게 바꾼다
    return LEGEND_RE.sub("제목 색: 청록색 24시간 이내 · 검정 최근 7일 · 회색 지난 소식(8~30일) · 지분 = ", body)


SITE_ROOT = "https://captaincatb-web.github.io/Sangsaengnews/"
LIB = "https://captaincatb-web.github.io/vibe-coding-lecture/silicon-library/"


CUR = ' aria-current="page"'
SECTION_ON = ' class="site-section-active"'


CARET = ('<svg class="caret" viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M4 6l4 4 4-4"/></svg>')
NEWS_ROOT = "https://captaincatb-web.github.io/sobujang-news/"
NAV_MENU = json.loads((Path(__file__).with_name("nav_menu.json")).read_text(encoding="utf-8"))


def _gnb(prefix: str = "", cur: str = "") -> str:
    """본 사이트(소부장 분석)와 같은 주 메뉴. 뉴스레터가 현재 위치.

    항목은 src/nav_menu.json(본 사이트 site/shared-nav.js 의 사본)에서 읽는다. 본 사이트 메뉴가 바뀌면
    화면에서 shared-nav.js 가 최신 메뉴로 맞추고, 사본은 그 파일을 못 읽을 때 보이는 예비다.
    """
    here = {"index": NEWS_ROOT, "dashboard": f"{NEWS_ROOT}dashboard.html", "quality": f"{NEWS_ROOT}quality.html"}.get(cur)

    def link(item, extra=""):
        href = item["href"]
        mark = CUR if href == here else ""
        if href.startswith(NEWS_ROOT):
            href = (prefix + href[len(NEWS_ROOT):]) or "./"
        return f'<li><a href="{escape(href)}"{mark}{extra}>{escape(item["label"])}</a></li>'

    out = []
    for m in NAV_MENU:
        if "items" not in m:
            out.append(link(m))
            continue
        news = m["label"] == "뉴스레터"
        links = "".join(link(i) for i in m["items"])
        if news and _ss_public():  # 이 사이트에만 있는 항목은 data-nav-own 으로 표시해 메뉴를 맞출 때도 남긴다
            links += f'<li><a href="{prefix}sangsaeng.html"{CUR if cur == "sangsaeng" else ""} data-nav-own>상생협력 뉴스</a></li>'
        out.append(f'<li class="site-menu-section"><details{SECTION_ON if news else ""}><summary>{escape(m["label"])} {CARET}</summary>'
                   f'<ul class="site-subnav">{links}</ul></details></li>')
    return '<nav class="gnb" id="site-gnb" aria-label="주 메뉴"><ul class="site-primary">' + "".join(out) + "</ul></nav>"


def _ss_public() -> bool:
    """상생협력 뉴스 화면 공개 여부(src/sangsaeng_page.PUBLIC)."""
    from src import sangsaeng_page  # 순환 import 방지

    return sangsaeng_page.PUBLIC


_EXT_LINK = re.compile(r'<a (?![^>]*\btarget=)([^>]*\bhref="https?://)')


def _external_new_tab(html: str) -> str:
    """본문의 외부 링크(기사·공시)는 새 창으로 연다."""
    return _EXT_LINK.sub(r'<a target="_blank" rel="noopener" \1', html)


def _layout(*, prefix: str, title: str, main: str, script: str = "", nav: str = "", side: str = "") -> str:
    """머리말·왼쪽 메뉴·바닥글. prefix: 사이트 루트까지의 상대 경로('' 또는 '../')

    머리말과 주 메뉴는 본 사이트(소부장 분석)와 같게 맞춘다. side: 화면별 왼쪽 메뉴 추가 묶음(HTML).
    """
    home = prefix or "./"
    cur = ("dashboard" if "대시보드" in title else "quality" if "수집 품질" in title else "sangsaeng" if "상생협력 뉴스" in title
           else "index" if title == "소부장 주간 동향" else "week")
    def item(key, href, label):
        mark = ' aria-current="page"' if cur == key else ""
        return f'<li><a href="{href}"{mark}>{label}</a></li>'
    local = (item("index", f"{home}", "전체 주차") + item("dashboard", f"{prefix}dashboard.html", "올해 대시보드")
             + (item("sangsaeng", f"{prefix}sangsaeng.html", "상생협력 뉴스") if _ss_public() else "") + item("quality", f"{prefix}quality.html", "수집 품질"))
    gnb = _gnb(prefix, cur)
    main = _external_new_tab(main)
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>{escape(title)}</title>
  <link rel="icon" href="data:,">
  <link rel="preload" href="{prefix}vendor/pretendard/PretendardVariable.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{prefix}news.css?v=20261226b">
</head>
<body>
  <a class="skip" href="#content">본문 바로가기</a>
  <header class="site-head">
    <a class="brand" href="{SITE_ROOT}" aria-label="소부장 정보 홈"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false"><rect x="6.5" y="6.5" width="11" height="11" rx="1.5"/><path d="M10 3v3.5M14 3v3.5M10 17.5V21M14 17.5V21M3 10h3.5M3 14h3.5M17.5 10H21M17.5 14H21"/></svg></span><span class="brand-name">소부장 정보</span></a>
    {gnb}
    <div class="head-actions">
      <button type="button" class="site-menu" aria-expanded="false" aria-controls="site-gnb"><svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true" focusable="false"><path d="M2 4h12M2 8h12M2 12h12"/></svg>메뉴</button>
      <a class="head-search" href="{SITE_ROOT}search.html" aria-label="통합 검색"><svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true" focusable="false"><circle cx="7" cy="7" r="4.6"/><path d="M10.5 10.5L14 14"/></svg><span>통합 검색</span></a>
    </div>
  </header>
  <div class="layout">
    <aside class="side" id="news-side" aria-label="뉴스레터 메뉴">
      <button type="button" class="side-toggle" aria-controls="news-side" aria-expanded="true" aria-label="왼쪽 메뉴 접기" title="왼쪽 메뉴 접기">«</button>
      <p class="side-title">뉴스레터</p>
      <nav aria-label="뉴스레터 화면"><ul>{local}</ul></nav>
      {side}
      <p class="side-title">함께 보기</p>
      <nav aria-label="관련 화면"><ul><li><a href="{SITE_ROOT}dashboard.html">소부장 경영 정보</a></li><li><a href="{SITE_ROOT}companies.html">기업 프로필</a></li><li><a href="{SITE_ROOT}pair-compare.html">업체 비교</a></li></ul></nav>
      <p class="side-note">매주 목요일 아침, 협력사 뉴스·공시를 모아 갱신합니다.</p>
    </aside>
    <main id="content" class="wrap">
      {main}
    </main>
  </div>
  <footer class="foot">
    <div class="foot-in">
      <div><strong>소부장 분석 · 주간 뉴스레터</strong><br>기사 제목과 원문 링크만 모아 보여 주는 자동 수집 페이지입니다. 기사의 저작권은 각 언론사에 있습니다.</div>
      <nav aria-label="바닥글 링크"><a href="{SITE_ROOT}guide.html">이용안내</a><a href="{SITE_ROOT}">소부장 분석 홈</a><a href="#content">맨 위로</a></nav>
    </div>
  </footer>
  {script}
  <script>(function(){{var K="sobujang:side-collapsed",r=document.documentElement,b=document.querySelector(".side-toggle");if(!b)return;
function a(c){{r.classList.toggle("side-collapsed",c);b.setAttribute("aria-expanded",String(!c));b.setAttribute("aria-label",c?"왼쪽 메뉴 펼치기":"왼쪽 메뉴 접기");b.title=b.getAttribute("aria-label");b.textContent=c?"\u00bb":"\u00ab";}}
try{{a(localStorage.getItem(K)==="1")}}catch(e){{}}
var s=b.parentElement;function p(){{b.style.left=Math.round(s.getBoundingClientRect().right-1)+"px"}}
b.addEventListener("click",function(){{var n=!r.classList.contains("side-collapsed");a(n);p();try{{localStorage.setItem(K,n?"1":"0")}}catch(e){{}}}});p();addEventListener("resize",p);}})();</script>
  <script>(function(){{var h=document.querySelector(".site-head"),n=h.querySelector(".gnb"),m=h.querySelector(".site-menu");
function shut(x){{n.querySelectorAll("details[open]").forEach(function(d){{if(d!==x)d.open=false}})}}
function menu(o){{h.classList.toggle("open",o);m.setAttribute("aria-expanded",String(o));if(!o)shut()}}
m.addEventListener("click",function(){{menu(!h.classList.contains("open"))}});
n.addEventListener("toggle",function(e){{if(e.target.open)shut(e.target)}},true);
document.addEventListener("click",function(e){{if(!h.contains(e.target))menu(false);else if(!n.contains(e.target)&&!m.contains(e.target))shut()}});
document.addEventListener("keydown",function(e){{if(e.key!=="Escape")return;var d=n.querySelector("details[open]");
if(d){{d.open=false;d.querySelector("summary").focus()}}else if(h.classList.contains("open")){{menu(false);m.focus()}}}});}})();</script>
  <script src="{SITE_ROOT}shared-nav.js" defer></script>
  <script src="{SITE_ROOT}visit.js" defer></script>
</body>
</html>
"""


def publish_week(now: datetime, body_html: str, stats: dict, highlights: list) -> None:
    """한 주차를 저장하고 페이지·목록을 다시 만든다. highlights: [(회사, article)]"""
    key = week_key(now.date())
    WEEKS_DIR.mkdir(parents=True, exist_ok=True)
    META_PATH.parent.mkdir(parents=True, exist_ok=True)
    (WEEKS_DIR / f"{key}.html").write_text(body_html, encoding="utf-8")
    meta = _load_meta()
    meta[key.isoformat()] = {
        "fresh_news": stats["fresh_news"],
        "fresh_dart": stats["fresh_dart"],
        "fresh_companies": stats["fresh_companies"],
        "total": stats["total_companies"],
        "extra_companies": (stats.get("extra") or {}).get("fresh_companies"),
        "extra_total": (stats.get("extra") or {}).get("total_companies"),
        "highlights": [{"company": c, "title": a["title"], "link": a["link"], "cat": a["cat2"]} for c, a in highlights[:3]],
    }
    META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    rebuild_all()


def rebuild_all() -> None:
    """보관된 본문과 요약으로 모든 주차 페이지·목록·서식 파일을 다시 만든다 (디자인을 바꿨을 때도 쓴다)"""
    meta = _load_meta()
    NEWS_DIR.mkdir(parents=True, exist_ok=True)
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    (SITE_DIR / "news.css").write_text(NEWS_CSS, encoding="utf-8")
    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")
    keys = sorted(meta)
    for i, k in enumerate(keys):
        raw = WEEKS_DIR / f"{k}.html"
        if raw.exists():
            _write_week_page(k, meta[k], raw.read_text(encoding="utf-8"), keys[i - 1] if i else None, keys[i + 1] if i + 1 < len(keys) else None)
    _write_index(meta)
    from src import dashboard  # site ↔ dashboard 순환 import를 피해 여기서 불러온다

    dashboard.build(_layout)
    from src import sangsaeng_page, sangsaeng_news  # 상생협력 뉴스 화면도 같은 메뉴로 다시 만든다

    for p in sorted(q for q in sangsaeng_news.DATA_DIR.glob("*.json") if q.stem.isdigit())[-1:] or [None]:  # 연도 파일만(review.json 등 제외)
        sangsaeng_page.build(_layout, int(p.stem) if p else datetime.now().year)


def _write_week_page(k: str, s: dict, body_html: str, prev_k, next_k) -> None:
    d = date.fromisoformat(k)
    start = d - timedelta(days=7)
    pager = (
        (f'<a href="{prev_k}.html" rel="prev">← 이전 주</a>' if prev_k else '<span>← 이전 주</span>')
        + (f'<a href="{next_k}.html" rel="next">다음 주 →</a>' if next_k else '<span>다음 주 →</span>')
    )
    cleaned = _clean_body(body_html)
    nav_items = _group_nav(body_html)
    jump = "".join(f'<a href="#{i}">{escape(t)}</a>' for i, t in nav_items)
    is_latest = next_k is None
    title_txt = "이번 주 소식" if is_latest else f"{start.month}/{start.day}~{d.month}/{d.day} 소식"
    extra = ""
    if s.get("extra_total"):
        extra = f' · 5그룹 {s["extra_total"]}곳 중 {s.get("extra_companies") or 0}곳 소식 확인'
    main = f"""
    <section class="hero">
      <p class="kicker">{d.year}년 {d.month}월 {d.day}일 {WEEKDAY[d.weekday()]}요일 발행 · {start.month}/{start.day} ~ {d.month}/{d.day}</p>
      <h1>{title_txt} <em>{s['fresh_news']}</em>건</h1>
      <p class="sub">1~4그룹 {s['total']}곳 기준 · 공시 {s['fresh_dart']}건 별도 집계 · 소식이 있는 회사 {s['fresh_companies']}곳{extra}</p>
    </section>
    <div class="tools">
      <label class="search"><span class="sr">이 주 소식 검색</span>
        <input id="q" type="search" placeholder="회사명·키워드로 찾기  (예: 심텍, 수주, 증설)" autocomplete="off"></label>
      <nav class="pager" aria-label="주차 이동">{pager}</nav>
      <nav class="jump" aria-label="그룹 이동"><span>바로가기</span>{jump}</nav>
    </div>
    <p class="none" id="none" role="status" aria-live="polite" hidden></p>
    <div class="news-body">{cleaned}</div>"""
    script = """<script>
var q=document.getElementById('q'),n=document.getElementById('none'),body=document.querySelector('.news-body');
function run(){
  var v=q.value.trim().toLowerCase(),c=0;
  body.querySelectorAll('table tr').forEach(function(r){if(r.querySelector('th'))return;
    var ok=!v||r.textContent.toLowerCase().indexOf(v)>-1;r.style.display=ok?'':'none';if(ok&&!r.querySelector('td[colspan]'))c++;});
  var filtering=!!v;
  // 결과가 없는 그룹은 제목·표 머리까지 숨기고, 걸러 보는 중에는 요약 블록도 접는다
  body.querySelectorAll('h2').forEach(function(h){var t=h.nextElementSibling;while(t&&t.tagName!=='TABLE'&&t.tagName!=='H2')t=t.nextElementSibling;
    var show=!filtering||(t&&t.tagName==='TABLE'&&Array.prototype.some.call(t.querySelectorAll('tr'),function(r){return !r.querySelector('th')&&r.style.display!=='none'}));
    h.style.display=show?'':'none';if(t&&t.tagName==='TABLE')t.style.display=show?'':'none';});
  Array.prototype.forEach.call(body.children,function(el){if(el.tagName!=='H2'&&el.tagName!=='TABLE'&&!el.matches('div[style*="font-size:11px"]'))el.style.display=filtering?'none':'';});
  n.hidden=!filtering;
  var label=v?'\u201c'+q.value.trim()+'\u201d ':'';
  n.textContent=filtering?(c?label+c+'\uacf3\uc5d0\uc11c \ucc3e\uc558\uc2b5\ub2c8\ub2e4.':label+'\uc774 \uc8fc\ucc28\uc5d0 \uc5c6\uc2b5\ub2c8\ub2e4. \ub2e4\ub978 \uc8fc\ucc28\ub3c4 \ucc3e\uc544\ubcf4\uc138\uc694.'):'';
  try{history.replaceState(null,'',v?'#q='+encodeURIComponent(q.value.trim()):location.pathname)}catch(e){}
}
q.addEventListener('input',run);
q.addEventListener('keydown',function(e){if(e.key==='Escape'){q.value='';run();}});
var m=location.hash.match(/^#q=(.*)$/);if(m){q.value=decodeURIComponent(m[1]);run();}
</script>"""
    (NEWS_DIR / f"{k}.html").write_text(
        _layout(prefix="../", title=f"{d:%m/%d} 주간 동향 · 소부장 주간 동향", main=main, script=script, nav='<a href="../index.html">전체 주차</a>',
                side=(f'<p class="side-title">이 주 그룹</p><nav aria-label="이 주 그룹(왼쪽 메뉴)"><ul>' + "".join(f'<li><a href="#{i}">{escape(t)}</a></li>' for i, t in nav_items) + "</ul></nav>") if nav_items else ""),
        encoding="utf-8",
    )


def _write_latest(key: str) -> None:
    """latest.html: 다른 사이트 메뉴의 '이번 주 소식'이 늘 최신 주차로 가도록 넘겨준다"""
    target = f"news/{key}.html"
    (SITE_DIR / "latest.html").write_text(
        f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>이번 주 소식 · 소부장 주간 동향</title>
<meta http-equiv="refresh" content="0; url={target}"><link rel="canonical" href="{target}">
<script>location.replace("{target}" + location.hash)</script></head>
<body><p><a href="{target}">이번 주 소식({key}) 보기</a></p></body></html>
''', encoding="utf-8")


def _write_index(meta: dict) -> None:
    keys = sorted(meta, reverse=True)
    if not keys:
        return
    latest = keys[0]
    ls = meta[latest]
    ld = date.fromisoformat(latest)
    _write_latest(latest)

    def heads(s, n=3):
        return "".join(
            f'<li><span class="cat">{escape(h["cat"])}</span><b>{escape(h["company"])}</b> '
            f'<a href="{escape(h["link"])}" target="_blank" rel="noopener">{escape(h["title"])}</a></li>'
            for h in s["highlights"][:n]
        )

    feature = f"""
    <section class="feature" aria-labelledby="latest">
      <p class="kicker">최신 · {ld.year}.{ld.month:02d}.{ld.day:02d}({WEEKDAY[ld.weekday()]}) 발행</p>
      <h1 id="latest"><a href="news/{latest}.html">이번 주 소식 <em>{ls['fresh_news']}</em>건</a></h1>
      <p class="sub">1~4그룹 {ls['total']}곳 기준 · 공시 {ls['fresh_dart']}건 별도 집계 · 소식이 있는 회사 {ls['fresh_companies']}곳</p>
      <ul class="heads">{heads(ls)}</ul>
      <p><a class="go" href="news/{latest}.html">이 주 전체 보기 →</a></p>
    </section>"""

    months = sorted({k[:7] for k in keys}, reverse=True)
    groups = []
    for m in months:
        rows = []
        for k in [k for k in keys if k[:7] == m and k != latest]:
            d, s = date.fromisoformat(k), meta[k]
            rows.append(
                f'<li class="row"><a class="date" href="news/{k}.html"><span class="d">{d.month}.{d.day:02d}</span>'
                f'<span class="w">{WEEKDAY[d.weekday()]}</span></a>'
                f'<ul class="heads">{heads(s, 2)}</ul>'
                f'<p class="count"><b>{s["fresh_news"]}</b>건<br><span>{s["fresh_companies"]}/{s["total"]}곳</span></p></li>'
            )
        if rows:
            groups.append(f'<section class="month" id="m{m}"><h2>{int(m[5:])}월</h2><ol class="rows">{"".join(rows)}</ol></section>')
    toc = "".join(f'<a href="#m{m}">{int(m[5:])}월</a>' for m in months)
    main = f"""{feature}
    <nav class="toc" aria-label="월 바로가기"><span>지난 주차</span>{toc}</nav>
    {"".join(groups)}"""
    (SITE_DIR / "index.html").write_text(_layout(prefix="", title="소부장 주간 동향", main=main), encoding="utf-8")


NEWS_CSS = """/* 디자인 기준: DESIGN.md */
@font-face{font-family:"Pretendard Variable";font-weight:45 920;font-display:swap;src:local("Pretendard Variable"),url("vendor/pretendard/PretendardVariable.woff2") format("woff2-variations")}
:root{--paper:#f5f2ea;--surface:#fffdf9;--ink:#17191c;--sub:#5d6168;--dim:#6b6f76;--rule:#e2dccf;--cu:#1f6f66;--brand:#1f6f66;--brand-soft:#e1eeea;--up:#b8261f;--down:#2a5bb8}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:400 16px/1.6 "Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;font-variant-numeric:tabular-nums;word-break:keep-all}
a{color:inherit;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:#b8b2a2}
a:hover{text-decoration-color:var(--cu);color:var(--cu)}
a:focus-visible,input:focus-visible{outline:2px solid var(--cu);outline-offset:2px}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
.sr,.skip:not(:focus){position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip:focus{position:fixed;top:8px;left:8px;background:var(--ink);color:#fff;padding:8px 12px;z-index:9}
/* 머리말 */
.kicker{margin:36px 0 8px;font-size:14px;font-weight:600;color:var(--cu);letter-spacing:.01em}
h1{margin:0;font-size:clamp(34px,6vw,56px);line-height:1.12;font-weight:800;letter-spacing:-.035em}
h1 em{font-style:normal;color:var(--cu)}
h1 a{text-decoration:none}h1 a:hover{color:inherit}
.sub{margin:12px 0 0;font-size:17px;color:var(--sub)}
/* 최신 주차 */
.feature{padding-bottom:28px;border-bottom:2px solid var(--ink)}
.heads{list-style:none;margin:22px 0 0;padding:0}
.heads li{display:flex;gap:10px;align-items:baseline;padding:9px 0;border-top:1px solid var(--rule);font-size:17px}
.heads li:first-child{border-top:0}
.feature .heads li{font-size:19px}
.cat{flex:none;min-width:4.6em;font-size:12px;font-weight:600;color:var(--sub);letter-spacing:.02em}
.heads b{flex:none;font-weight:800}
.go{display:inline-block;margin-top:14px;font-weight:600;color:var(--cu);text-decoration:none;border-bottom:2px solid var(--cu)}
.go:hover{color:var(--ink);border-color:var(--ink)}
/* 지난 주차 */
.toc{display:flex;gap:6px 18px;flex-wrap:wrap;align-items:baseline;margin:26px 0 0;padding:10px 0;border-bottom:1px solid var(--rule);font-size:15px}
.toc span{font-size:13px;color:var(--sub);margin-right:6px}
.toc a{display:inline-block;padding:10px 4px;text-decoration:none;font-weight:600}
.month{margin-top:30px}
.month h2{margin:0;padding-bottom:8px;border-bottom:2px solid var(--ink);font-size:22px;font-weight:800;letter-spacing:-.02em}
.rows{list-style:none;margin:0;padding:0}
.row{position:relative;display:grid;grid-template-columns:84px 1fr 92px;gap:0 18px;padding:14px 0;border-bottom:1px solid var(--rule);align-items:start}
.date{text-decoration:none;display:flex;flex-direction:column;line-height:1.1}
.date .d{font-size:26px;font-weight:800;letter-spacing:-.03em}
.date .w{font-size:12px;color:var(--sub);margin-top:4px}
.date:hover .d{color:var(--cu)}
.date::after{content:"";position:absolute;inset:0}
.row .heads a{position:relative;z-index:1}
.row .heads{margin:0}
.row .heads li{padding:3px 0;border:0;font-size:16px}
.count{margin:0;text-align:right;font-size:14px;color:var(--sub);line-height:1.35}
.count b{font-size:24px;font-weight:800;color:var(--ink);letter-spacing:-.02em}
.count span{font-size:12px}
/* 주차 페이지 */
.hero{padding-bottom:6px}
.tools{position:sticky;top:0;z-index:5;background:var(--paper);display:flex;flex-wrap:wrap;gap:6px 20px;justify-content:space-between;align-items:center;margin:22px 0 4px;padding:10px 0 6px;border-top:1px solid var(--ink);border-bottom:1px solid var(--rule)}
.jump{flex:1 0 100%;display:flex;flex-wrap:wrap;gap:0 4px;align-items:center;font-size:14px;font-weight:600}
.jump span{font-size:12px;font-weight:400;color:var(--sub);margin-right:8px}
.jump a{display:inline-block;padding:10px 8px;text-decoration:none}.jump a:hover{color:var(--cu)}
.search{flex:1 1 280px;max-width:440px}
.search input{width:100%;height:44px;padding:0 12px;border:1px solid #9b9686;border-radius:0;background:#fff;font:inherit;font-size:16px;color:var(--ink)}
.pager{display:flex;gap:18px;font-size:14px;font-weight:600}
.pager a,.pager span{display:inline-block;padding:11px 0}.pager a{text-decoration:none}.pager a:hover{color:var(--cu)}.pager span{color:var(--dim)}
.none{margin:14px 0;color:var(--sub)}
.wbtn{height:44px;padding:0 14px;border:1px solid #9b9686;background:#fff;color:var(--ink);font:inherit;font-size:14px;font-weight:600;cursor:pointer}
.wbtn[aria-pressed="true"]{background:var(--ink);color:#fff;border-color:var(--ink)}
.wbtn:focus-visible{outline:2px solid var(--cu);outline-offset:2px}
html{scroll-padding-top:120px}
/* 본문(뉴스레터 HTML 재서식: 인라인 서식을 이 사이트 기준으로 덮어쓴다) */
.news-body{margin-top:8px;font-size:15px;max-width:none!important}
.news-body *{font-family:inherit!important}
.news-body div[style*="max-width:1000px"]{max-width:none!important}
.news-body div[style*="border-radius:8px"]{border:0!important;border-top:2px solid var(--ink)!important;border-radius:0!important;background:transparent!important;padding:14px 0 6px!important;margin:18px 0 6px!important}
.news-body div[style*="font-weight:bold"]{font-size:14px!important;color:var(--cu);letter-spacing:.02em}
.news-body h2{border:0!important;border-top:2px solid var(--ink)!important;padding:12px 0 0!important;margin:34px 0 4px!important;font-size:21px!important;font-weight:800!important;letter-spacing:-.02em}
.news-body table{border:0!important;border-collapse:collapse!important;width:100%;margin-bottom:8px!important}
.news-body th,.news-body td{border:0!important;border-top:1px solid var(--rule)!important;padding:12px 10px 12px 0!important;vertical-align:top;background:transparent!important}
.news-body tr{background:transparent!important}
.news-body th{font-size:12px!important;font-weight:600!important;color:var(--sub);text-align:left!important;letter-spacing:.02em;border-top:1px solid var(--ink)!important;padding:8px 10px 8px 0!important}
.news-body td{line-height:1.7}
/* 이번 주 선정 뉴스: 칸 테두리와 글씨를 또렷하게 */
.news-body div.curated{border:2px solid var(--ink)!important;border-radius:10px!important;padding:8px 20px 12px!important;margin:18px 0 22px!important;background:var(--surface)!important}
.news-body .curated table{border:1px solid #a9a393!important;margin-bottom:18px!important}
.news-body .curated th,.news-body .curated td{border:1px solid #cfc8b6!important;padding:10px 12px!important;font-size:15px;line-height:1.6;color:var(--ink)}
.news-body .curated th{background:#ebe5d6!important;font-size:13.5px!important;font-weight:700!important;color:var(--ink)!important;letter-spacing:0}
.news-body .curated td:first-child{width:auto;min-width:0}
.news-body .curated td[rowspan],.news-body .curated td[style*="white-space"]{font-weight:700;color:#3a3d42}
.news-body .curated a{color:var(--ink);text-decoration:underline;text-decoration-color:#b8b09c;text-underline-offset:3px}
.news-body .curated a:hover{text-decoration-color:var(--brand)}
@media (max-width:700px){
  .news-body div.curated{padding:6px 12px 10px!important}
  .news-body .curated table{table-layout:fixed;width:100%!important}
  .news-body .curated .c-g{display:none!important}
  .news-body .curated th,.news-body .curated td{padding:8px 7px!important;font-size:13.5px;white-space:normal!important;word-break:keep-all;overflow-wrap:anywhere}
  .news-body .curated td.c-l,.news-body .curated th:nth-child(2){width:23%}
  .news-body .curated td.c-co{width:24%}
}
.news-body td:first-child{width:19%;min-width:110px}
.news-body td b{font-weight:700}
.news-body td[colspan]{color:var(--sub)!important}
.news-body a[style*="#f04452"]{color:var(--cu)!important}
.news-body a[style*="#3182f6"]{color:var(--ink)!important}
.news-body a[style*="#8b95a1"]{color:var(--dim)!important}
.news-body a{text-decoration:underline!important;text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:#c9c3b4}
.news-body span[style*="background:#f2f4f6"]{background:transparent!important;color:var(--sub)!important;padding:0!important;margin-right:4px;font-size:11px!important;font-weight:600;letter-spacing:.02em;border-left:2px solid #9b9686;padding-left:6px!important}
.news-body span[style*="background:#e8f3ff"]{background:transparent!important;border:0!important;color:var(--sub)!important;font-weight:600;padding:0!important;border-left:2px solid var(--ink)!important;padding-left:6px!important}
.news-body [style*="color:#8b95a1"],.news-body [style*="color:#6b7684"],.news-body [style*="color:#b0b8c1"]{color:var(--sub)!important}
.news-body font[color="#8b95a1"]{color:var(--sub)!important}
.news-body font[color="#4e5968"]{color:var(--sub)!important}
.news-body [style*="font-size:10px"],.news-body [style*="font-size:11px"],.news-body font[size="1"]{font-size:12px!important}
.news-body font[color="#f04452"],.news-body span[style*="color:#f04452"]{color:var(--up)!important}
.news-body font[color="#3182f6"],.news-body span[style*="color:#3182f6"]{color:var(--down)!important}
.news-body b[style*="color:#f04452"],.news-body b[style*="color:#3182f6"]{color:var(--ink)!important}
.news-body div[style*="margin:0 0 7px"] span[style*="font-size:12px"]{white-space:nowrap}
/* 1~4그룹 회사 칸: 종가·등락을 한 줄로 이어 쓰고, 관련기사 줄은 접는다 */
.news-body td:first-child div[style*="font-size"] br{display:none}
.news-body td:first-child div[style*="font-size"] span{margin-left:6px}
.news-body td:first-child a{display:inline-block;padding:4px 0}
.news-body span:has(>a[style*="color:#6b7684"]){display:none}
.news-body td a{padding:2px 0}
/* 대시보드 */
.dash-filters{position:sticky;top:0;z-index:5;background:var(--paper);display:flex;flex-wrap:wrap;gap:10px 12px;align-items:center;margin:22px 0 0;padding:10px 0;border-top:1px solid var(--ink);border-bottom:1px solid var(--rule)}
.dash-filters select{height:44px;padding:0 10px;border:1px solid #9b9686;border-radius:0;background:#fff;font:inherit;font-size:15px;color:var(--ink)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0;min-height:4px}
.chip{border:1px solid var(--ink);background:var(--ink);color:#fff;font:inherit;font-size:14px;padding:6px 10px;cursor:pointer}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:0;margin:22px 0 0;border-top:2px solid var(--ink);border-bottom:1px solid var(--rule)}
.kpi{padding:14px 16px 14px 0;display:flex;flex-direction:column;gap:2px}
.kpi+.kpi{padding-left:16px;border-left:1px solid var(--rule)}
.kpi-l{font-size:13px;color:var(--sub)}
.kpi b{font-size:34px;font-weight:800;letter-spacing:-.03em;line-height:1.1}
.kpi-wide b{font-size:24px;line-height:1.35}
.kpi-u{font-size:13px;color:var(--sub)}
.panel{margin-top:34px}
.panel h2{margin:0;padding-bottom:8px;border-bottom:2px solid var(--ink);font-size:20px;font-weight:800;letter-spacing:-.02em}
.panel-sub{font-size:13px;font-weight:400;color:var(--sub);letter-spacing:0;margin:8px 0 0}
.panel-row{display:grid;grid-template-columns:1fr 1fr;gap:0 36px}
.chart{margin-top:12px;width:100%;overflow:hidden}
.chart svg{display:block}
.chart .grid{stroke:var(--rule);stroke-width:1}
.chart .ax{font-size:12px;fill:var(--sub)}
.chart .bar{fill:var(--cu)}
.chart .bar.on{fill:var(--ink)}
.chart .hit{cursor:pointer}.chart .hit:hover .bar{fill:#7f350b}
.hbars{margin-top:8px}
.hb{display:grid;grid-template-columns:minmax(84px,30%) 1fr 44px;gap:10px;align-items:center;width:100%;min-height:36px;padding:4px 0;border:0;border-bottom:1px solid var(--rule);background:transparent;font:inherit;font-size:15px;color:var(--ink);text-align:left;cursor:pointer}
.hb:hover .hb-b{background:#7f350b}
.hb.on{font-weight:700}.hb.on .hb-b{background:var(--ink)}
.hb-l{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hb-t{height:10px;background:transparent}
.hb-b{display:block;height:10px;background:var(--cu);border-radius:0 4px 4px 0;min-width:2px}
.hb-v{text-align:right;font-weight:600}
.hb:focus-visible,.chip:focus-visible,.dash-filters select:focus-visible{outline:2px solid var(--cu);outline-offset:2px}
.list{width:100%;border-collapse:collapse;margin-top:6px;font-size:15px}
.list th{text-align:left;font-size:12px;font-weight:600;color:var(--sub);padding:8px 10px 8px 0;border-bottom:1px solid var(--ink)}
.list td{padding:10px 10px 10px 0;border-bottom:1px solid var(--rule);vertical-align:top;line-height:1.55}
.list .nw{white-space:nowrap}.list .cat,.list .src{font-size:13px;color:var(--sub)}
.tip{position:fixed;z-index:20;pointer-events:none;background:var(--ink);color:#fff;font-size:13px;line-height:1.45;padding:6px 9px}
/* 바닥글: 본 사이트(소부장 분석)와 같은 형태 */
.foot{margin-top:56px;border-top:1px solid var(--rule);padding:22px clamp(16px,3vw,40px) 28px;font-size:13px;color:var(--sub);line-height:1.6}
.foot-in{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px 24px;max-width:1320px;margin:0 auto}
.foot strong{color:var(--ink);font-size:14px}
.foot nav{display:flex;flex-wrap:wrap;gap:4px 14px}
.foot a{color:var(--sub);text-decoration:none}.foot a:hover{color:var(--brand);text-decoration:underline}
/* 머리말: 본 사이트(소부장 분석)와 같은 한 줄 머리글 */
.site-head{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:8px 18px;min-height:68px;padding:10px clamp(16px,3vw,40px);
  background:var(--surface);border-bottom:1px solid var(--rule)}
.brand{display:inline-flex;align-items:center;gap:9px;text-decoration:none;color:var(--ink)}
.brand:hover{color:var(--ink)}
.brand-mark{display:grid;place-items:center;width:34px;height:34px;border-radius:10px;background:var(--brand);color:#fff;font-size:15px}
.brand-name{font-size:18px;font-weight:800;letter-spacing:-.03em}
.site-home-label{padding:5px 8px;border-radius:8px;background:var(--brand-soft);color:var(--brand);font-size:13px;font-weight:700;line-height:1.2}
.gnb{justify-self:end}
.gnb ul{list-style:none;margin:0;padding:0}
.site-primary{display:flex;align-items:center;gap:4px}
.site-primary>li>a,.site-menu-section summary{display:flex;align-items:center;gap:5px;min-height:40px;padding:0 11px;border-radius:10px;color:#46524c;
  font-size:15px;font-weight:700;text-decoration:none;white-space:nowrap;cursor:pointer;list-style:none}
.site-menu-section summary::-webkit-details-marker{display:none}
.site-primary>li>a:hover,.site-primary>li>a[aria-current],.site-menu-section summary:hover,.site-menu-section details[open]>summary,.site-menu-section .site-section-active>summary{background:var(--brand-soft);color:var(--brand)}
.site-menu-section{position:relative}
.site-subnav{position:absolute;top:100%;left:0;z-index:20;display:grid;gap:2px;min-width:190px;padding:6px;border:1px solid var(--rule);border-radius:12px;background:var(--surface);box-shadow:0 10px 26px #101a1720}
.site-subnav a{display:flex;min-height:40px;align-items:center;padding:7px 11px;border-radius:7px;font-size:14px;font-weight:700;text-decoration:none;color:#46524c}
.site-subnav a[aria-current]{background:var(--brand-soft);color:var(--brand);font-weight:700}
.site-subnav a:hover{background:var(--brand-soft);color:var(--brand)}
.head-actions{display:flex;align-items:center;gap:6px}
.site-menu{display:none}
.head-search,.site-menu{align-items:center;gap:6px;min-height:40px;padding:0 12px;border:1px solid var(--rule);border-radius:10px;background:var(--surface);
  color:var(--ink);font-family:inherit;font-size:14px;font-weight:700;text-decoration:none;white-space:nowrap;cursor:pointer}
.head-search{display:inline-flex}
.head-search:hover,.site-menu:hover{background:var(--brand-soft);color:var(--brand)}
/* 왼쪽 메뉴 */
.layout{display:grid;grid-template-columns:240px minmax(0,1fr);align-items:start}
.layout>main{min-width:0;width:100%;max-width:1160px;margin:0;padding:0 clamp(20px,2.2vw,36px)}
.side{position:sticky;top:0;height:100vh;overflow-y:auto;padding:16px 12px;border-right:1px solid var(--rule);background:color-mix(in srgb,var(--surface) 96%,transparent)}
.side ul{list-style:none;margin:0 0 6px;padding:0;display:grid;gap:2px}
.side-title{margin:14px 10px 6px;font-size:12px;font-weight:700;color:var(--dim)}
.side-title:first-child{margin-top:4px}
.side a{display:flex;align-items:center;min-height:40px;padding:8px 12px;border-radius:12px;color:var(--sub);font-size:15px;font-weight:600;text-decoration:none}
.side a:hover,.side a[aria-current]{background:var(--brand-soft);color:var(--brand)}
.side a[aria-current]{font-weight:700}
.side-toggle{position:fixed;top:50%;left:239px;transform:translateY(-50%);z-index:30;display:flex;align-items:center;justify-content:center;width:30px;height:72px;padding:0;
  border:1px solid var(--rule);border-left:0;border-radius:0 14px 14px 0;background:var(--surface);color:var(--brand);font:700 22px/1 system-ui,sans-serif;cursor:pointer;box-shadow:3px 0 10px #1018101a}
.side-toggle:hover{background:var(--brand-soft)}
.side-toggle:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
@media (min-width:901px){html.side-collapsed .side>*:not(.side-toggle){display:none}
  html.side-collapsed .side{padding:0;border-right:1px solid var(--rule)}
  html.side-collapsed .layout{grid-template-columns:20px minmax(0,1fr)}}
@media (max-width:900px){.side-toggle{display:none!important}}
.side-note{margin:16px 10px 0;padding-top:12px;border-top:1px solid var(--rule);font-size:12.5px;line-height:1.55;color:var(--sub)}
@media (max-width:1140px){.site-primary>li>a,.site-menu-section summary{padding:0 8px;font-size:14px}.head-search span{display:none}}
@media (min-width:901px) and (max-width:1010px){.site-menu-section .caret{display:none}}
@media (max-width:900px){
  .site-head{grid-template-columns:minmax(0,1fr) auto}
  .site-head{min-height:60px;padding-block:8px}
  .site-menu{display:inline-flex}
  .gnb{display:none;grid-column:1/-1;grid-row:2;justify-self:stretch}
  .site-head.open .gnb{display:block}
  .site-primary{display:grid;grid-template-columns:minmax(0,1fr);gap:4px;padding:5px 0 8px}
  .site-primary>li>a,.site-menu-section summary{justify-content:space-between;min-height:44px;font-size:15px}
  .site-subnav{position:static;grid-template-columns:repeat(2,minmax(0,1fr));box-shadow:none;padding:4px}
  .layout{display:block}
  .side{position:static;height:auto;display:flex;gap:6px;overflow-x:auto;padding:8px 12px;border-right:0;border-bottom:1px solid var(--rule);scrollbar-width:none}
  .side-title,.side-note{display:none}
  .side ul{display:flex;gap:6px;margin:0;flex:none}
  .side a{white-space:nowrap;min-height:38px;padding:6px 12px;font-size:14px;border:1px solid var(--rule)}
}
/* 모바일 */
@media (max-width:640px){
  body{font-size:16px}
  .wrap{padding:0 16px}
  .kicker{margin-top:26px}
  .row{grid-template-columns:62px 1fr;gap:0 12px}
  .count{grid-column:2;text-align:left;margin-top:6px;display:flex;gap:6px;align-items:baseline}
  .count br{display:none}
  .date .d{font-size:22px}
  .heads li{flex-wrap:wrap;gap:2px 8px;font-size:16px}
  .cat{min-width:0}
  .news-body table{table-layout:fixed;width:100%!important}
  .news-body td{overflow-wrap:anywhere}
  .news-body td:first-child,.news-body th:first-child{width:27%!important}
  .news-body th,.news-body td{padding:10px 8px 10px 0!important}
  .pager{width:100%;justify-content:space-between}
  .kpis{grid-template-columns:1fr 1fr}
  .kpi:nth-child(3){padding-left:0;border-left:0}
  .kpi:nth-child(n+3){border-top:1px solid var(--rule)}
  .panel-row{grid-template-columns:1fr}
  .list th:nth-child(5),.list td:nth-child(5),.list th:nth-child(3),.list td:nth-child(3){display:none}
  .dash-filters select{flex:1 1 40%}
  .list{table-layout:fixed}
  .list td{overflow-wrap:anywhere}
  .list th:nth-child(1),.list td:nth-child(1){width:46px}
  .list th:nth-child(2),.list td:nth-child(2){width:30%;white-space:normal}
  .news-body td:nth-child(3){max-width:92px;overflow-wrap:anywhere}
  .news-body td:nth-child(4){max-width:64px;overflow-wrap:anywhere}
  .news-body th:nth-child(n+3){width:auto!important}
}
"""
