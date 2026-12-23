"""상생협력 뉴스 비교 화면 (site/sangsaeng.html) — 삼성전자·SK하이닉스 2026년 상생협력 언론 보도·공식 발표
탭: 개요(지표·정의) · 시기별 · 분야별 · 언론사 · 홍보 이슈(병합·분리) · AI 홍보 전략 분석 · 보고서 · 기사 목록 · 수집 기준
지표는 src/sangsaeng_lib.js 한 곳에서 계산한다 (화면·보고서·테스트 공용)"""
import json
import re
from datetime import date, datetime
from html import escape

from src.config import ROOT_DIR
from src import sangsaeng_issues as si
from src import sangsaeng_news as sn

SITE_DIR = ROOT_DIR / "site"
SRC_DIR = ROOT_DIR / "src"
CO_COLORS = {"삼성전자": "#1f4e9c", "SK하이닉스": "#c2410c", "공동": "#6b6f76",
             "S:DS": "#1f4e9c", "S:삼성전자": "#0f766e", "S:DX": "#7c3aed", "S:삼성": "#64748b"}
REVIEW = sn.DATA_DIR / "review.json"

# 삼성 쪽 기사의 제목 구분 (복수 해당 가능). DX·DS는 제목에 삼성이 있을 때만
SAMSUNG_SEGMENTS = [
    ("삼성", re.compile(r"삼성|Samsung", re.I)),
    ("삼성전자", re.compile(r"삼성전자|Samsung Electronics", re.I)),
    ("DX", re.compile(r"DX|디바이스\s*경험|가전|모바일|스마트폰|갤럭시|\bTV\b|MX\s*사업|VD\s*사업|Device eXperience", re.I)),
    ("DS", re.compile(r"DS\s*부문|\bDS\b|디바이스\s*솔루션|반도체|파운드리|메모리|HBM|semiconductor|chip|foundry|memory", re.I)),
]
KW_RE = re.compile(r"상생|협력\s*(?:사|회사|업체)|win-win|suppliers?|partner (?:firms|companies)", re.I)  # '상생' 또는 '협력사'


def segments(title: str, co: str) -> list:
    if co not in ("삼성전자", "공동"):
        return []
    g = [k for k, rx in SAMSUNG_SEGMENTS[:2] if rx.search(title)]
    if g:
        g += [k for k, rx in SAMSUNG_SEGMENTS[2:] if rx.search(title)]
    return g


def dataset(data: dict) -> dict:
    """기사(언론+공식)·이슈·기사 유형을 화면용으로 정리"""
    rows = data.get("rows", [])
    assign, issues = si.group(rows)
    press_by_issue, start_by_issue = {}, {i["id"]: i["start"] for i in issues}
    for r in rows:
        a = assign.get(si.art_id(r))
        if a and not sn.official_of(r):
            press_by_issue.setdefault(a["issue"], set()).add(sn.press_key(r["press"]))
    arts = []
    for r in rows:
        aid = si.art_id(r)
        a = assign.get(aid)
        if not a:
            continue
        off = bool(sn.official_of(r))
        days = (date.fromisoformat(r["d"]) - date.fromisoformat(start_by_issue[a["issue"]])).days
        arts.append({"id": aid, "d": r["d"], "co": r["co"], "cat": r["cat"], "t": r["title"], "u": r["link"],
                     "s": ("공식 뉴스룸" if off else (r["press"] or "(언론사 미상)")), "iss": a["issue"], "conf": a["conf"],
                     "off": off, "g": segments(r["title"], r["co"]) or (["삼성", "삼성전자"] if off and r["co"] == "삼성전자" else []),
                     "kw": bool(KW_RE.search(r["title"])), "k": si.article_kind(r, len(press_by_issue.get(a["issue"], ())), days)})
    return {"A": arts, "I": issues}


def _review() -> dict:
    try:
        return json.loads(REVIEW.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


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
        <tr><th scope="row">공식 발표</th><td>삼성전자 뉴스룸·SK하이닉스 뉴스룸 게시물은 공식 발표로 따로 세고 언론 보도 건수에는 넣지 않습니다.</td></tr>
        <tr><th scope="row">제외</th><td>주가·특징주·시황, 노사 쟁의, 인사·부고·포토, 두 회사 이름만 걸린 기사</td></tr>
      </tbody></table>
      <h3 class="ss-h3">최근 수집 ({escape(last.get("at", "-"))}, {"전체" if last.get("mode") == "backfill" else "정기"})</h3>
      <table class="list ss-src"><thead><tr><th scope="col">수집 사이트</th><th scope="col" class="num">검색 수</th><th scope="col" class="num">채택 기사</th></tr></thead><tbody>{site_rows}</tbody></table>
      <p class="panel-sub">채택 기사는 중복 제거 전 건수입니다. 같은 기사가 여러 검색 채널에서 오거나 같은 매체가 수정·재게시하면 한 번만 세고, 다른 언론사가 같은 보도자료를 받아 쓴 기사는 각각 셉니다.</p>
    </section>"""


# 공개 여부. False면 화면(site/sangsaeng.html)을 만들지 않고 지우며 메뉴에서도 뺀다.
# 수집(data/sangsaeng)은 그대로 계속한다. 다시 공개하려면 True로 바꾼다.
PUBLIC = False


def build(layout, year: int) -> None:
    if not PUBLIC:
        (SITE_DIR / "sangsaeng.html").unlink(missing_ok=True)
        return
    data = sn.load(year)
    ds = dataset(data)
    upd = data.get("updated", "")
    until = (upd[:10] if upd else datetime.now(sn.KST).date().isoformat())
    until = min(until, f"{year}-12-31")
    cats = [c for c, _ in sn.CATEGORIES] + [sn.OTHER]
    review = _review()
    runs = data.get("runs") or []
    payload = json.dumps({"A": ds["A"], "I": ds["I"], "year": str(year), "until": until, "colors": CO_COLORS, "cats": cats,
                          "sources": sn.SOURCE_LABELS, "runs": [{"at": r.get("at"), "mode": r.get("mode")} for r in runs[-3:]]},
                         ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    rows = [{"d": a["d"], "co": a["co"], "cat": a["cat"], "t": a["t"], "u": a["u"], "s": a["s"], "g": a.get("g") or []} for a in sorted(ds["A"], key=lambda a: a["d"], reverse=True)]
    list_payload = json.dumps({"rows": rows, "colors": CO_COLORS, "cos": ["삼성전자", "SK하이닉스", "공동"],
                               "segs": [["S:DS", "삼성전자 DS부문"], ["S:DX", "삼성전자 DX부문"], ["S:삼성전자", "삼성전자(제목)"], ["S:삼성", "삼성(제목)"]]}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    n_press = sum(1 for a in ds["A"] if not a["off"])
    n_off = len(ds["A"]) - n_press
    pend = sum(1 for i in ds["I"] if i["status"] == "검증 대기")
    rv = ""
    if review.get("sections"):
        rv = (f'<section class="panel an-review"><h2>Claude 검토 의견 <span class="panel-sub">{escape(review.get("as_of", ""))} 기준 · {escape(review.get("period", ""))}</span></h2>'
              f'<p class="panel-sub">{escape(review.get("basis", ""))}</p>'
              + "".join(f'<h3 class="ss-h3">{escape(s["title"])}</h3><ul>' + "".join(f"<li>{escape(x)}</li>" for x in s["items"]) + "</ul>" for s in review["sections"])
              + "</section>")
    tabs = [("ov", "개요·지표"), ("pd", "시기별"), ("fd", "분야별"), ("pr", "언론사 확산"), ("is", "홍보 이슈"), ("ai", "AI 홍보 전략 분석"), ("rp", "보고서"), ("ls", "기사 목록"), ("cr", "수집 기준")]
    tab_btns = "".join(f'<button type="button" role="tab" data-t="{k}" aria-selected="false">{v}</button>' for k, v in tabs)
    main = f"""
    <style>{CSS}</style>
    <section class="hero">
      <p class="kicker">{year}년 1월 1일 ~ {int(until[5:7])}월 {int(until[8:])}일 수집 · 갱신 {escape(upd[:16].replace("T", " ") or "-")}</p>
      <h1>삼성전자·SK하이닉스 상생협력 <em>뉴스</em> 비교</h1>
      <p class="sub">기본 비교는 <b style="color:#1f4e9c">삼성전자 DS부문</b>(제목에 DS부문·반도체 등) vs <b style="color:#c2410c">SK하이닉스</b>이며, 제목에 '상생' 또는 '협력사'가 있는 기사로 집계합니다. 누가 더 많이 했는지가 아니라, 상생협력을 얼마나 <b>다양하게·자주·지속적으로</b> 언론에 알렸는지 봅니다. 언론 보도 {n_press:,}건 · 공식 발표 {n_off:,}건 · 홍보 이슈 {len(ds["I"]):,}개 (검증 대기 {pend}개).</p>
    </section>
    <div class="dash-filters ss-f" role="search">
      <label>기간 <select id="f-from"></select></label><span>~</span><label><span class="sr">끝 월</span><select id="f-to"></select></label>
      <label><span class="sr">활동 분야</span><select id="f-cat"><option value="">전체 홍보 분야</option></select></label>
      <label class="kwt"><input type="checkbox" id="f-kw" checked> 제목에 '상생'·'협력사' 있는 기사만</label>
      <span class="panel-sub" id="f-label"></span>
    </div>
    <div class="segs" id="seg-top" aria-label="삼성 구분 선택"></div>
    <nav class="tabs" role="tablist" aria-label="분석 화면">{tab_btns}</nav>

    <div class="tabp" id="tab-ov" hidden>
      <section class="panel"><h2>5개 관점 비교 <span class="panel-sub" id="ov-period"></span></h2>
        <p class="ov-legend" id="ov-legend"></p>
        <div class="vs-grid" id="ov-cards"></div>
        <p class="panel-sub">홍보량·다양성·확산력·빈도·지속성은 따로 비교합니다. 임의 가중치로 종합 점수나 순위를 매기지 않습니다.</p></section>
      <section class="panel"><h2>핵심 지표 · 산출 기준과 분모</h2><div class="segs" id="seg-tbl"></div><p class="panel-sub">숫자를 누르면 세부 데이터와 설명이 열립니다.</p><div class="xwrap"><table class="list ss-m" id="ov-table"></table></div>
        <p class="panel-sub">회사별 집계에는 양사를 함께 다룬 기사를 각각 넣고, 양사 합계(고유 기사)에서는 한 번만 셉니다. 미수집(수집일 이후)과 실제 0건은 구분해 표시합니다.</p></section>
      <section class="panel"><h2>기사 유형</h2><table class="list sm" id="ov-kinds"></table>
        <p class="panel-sub">공식 발표=기업 뉴스룸, 통신사=연합뉴스·뉴시스·뉴스1. 보도자료 기반은 3곳 이상이 첫 보도 3일 안에 함께 낸 기사, 독자 취재는 [단독]·분석·인터뷰 표시가 있거나 다른 매체와 겹치지 않는 기사로 <b>추정</b>했습니다. 모두 전체 기사 수에 들어갑니다.</p></section>
    </div>

    <div class="tabp" id="tab-pd" hidden>
      <div class="panel-row">
        <section class="panel"><h2>월별 기사 수</h2><div class="chart" id="ch-m-art"></div></section>
        <section class="panel"><h2>월별 고유 홍보 이슈 수</h2><div class="chart" id="ch-m-iss"></div></section>
      </div>
      <div class="panel-row">
        <section class="panel"><h2>월별 보도 언론사 수</h2><div class="chart" id="ch-m-out"></div></section>
        <section class="panel"><h2>월별·누적 언론 점유율(SOV)</h2><div class="chart" id="ch-sov"></div><p class="panel-sub">실선 월별, 점선 누적. 분모는 양사 기사 합.</p></section>
      </div>
      <section class="panel"><h2>분기별 요약</h2><table class="list sm" id="t-quarter"></table></section>
      <section class="panel"><h2>일자별 기사 타임라인 · 홍보 공백</h2><p class="panel-sub">원 크기=그날 기사 수. 음영=최장 공백(14일 이상일 때). 회색 띠=미수집. 원을 누르면 그날 기사.</p><div class="chart" id="ch-tl"></div></section>
      <section class="panel"><h2>일자별 기사 캘린더</h2><div id="ch-cal"></div></section>
      <section class="panel"><h2>주차별 홍보 빈도</h2><div class="chart" id="ch-week"></div></section>
      <section class="panel"><h2>홍보 이슈별 발표 시점·보도 지속기간 <span class="panel-sub">기사 많은 30개</span></h2><p class="panel-sub">막대=첫~마지막 언론 보도, ◆=공식 뉴스룸 발표일. 누르면 이슈 기사 목록.</p><div class="chart" id="ch-gantt"></div></section>
    </div>

    <div class="tabp" id="tab-fd" hidden>
      <section class="panel"><h2>분야별 비교 (12개 분야)</h2><div class="xwrap"><table class="list ss-m" id="t-field"></table></div><p class="panel-sub">분야 필터와 상관없이 전체 분야를 보여 줍니다. 분야 이름을 누르면 기사 원문 목록.</p></section>
      <section class="panel"><h2>기업별 홍보 분야 구성비</h2><div id="ch-comp"></div></section>
      <section class="panel"><h2>월 × 활동 분야</h2><div id="t-cross"></div></section>
    </div>

    <div class="tabp" id="tab-pr" hidden>
      <section class="panel"><h2>언론사 분포</h2><div class="vs-grid" id="pr-split"></div><p class="panel-sub">언론사 수는 실제 독자 도달률과 같은 개념이 아니므로 별도 지표로만 봅니다.</p></section>
      <div class="panel-row" id="pr-top"></div>
      <section class="panel"><h2>최다 보도 이슈 TOP 10</h2><div class="xwrap"><table class="list sm" id="pr-iss"></table></div><p class="panel-sub">기사/언론사가 1에 가까우면 여러 매체로 퍼진 것, 크면 소수 매체에 몰린 것입니다.</p></section>
      <section class="panel"><h2>이슈별 기사 확산 추이 <span class="panel-sub">상위 6개 · 첫 보도(공식 발표가 먼저면 발표일) 기준 누적</span></h2><div class="chart" id="ch-spread"></div></section>
      <section class="panel"><h2>공식 발표 이후 언론 보도</h2><div class="xwrap"><table class="list sm" id="pr-lag"></table></div></section>
      <section class="panel"><h2>언론사별 양사 기사 수</h2><div class="xwrap tall"><table class="list sm" id="pr-table"></table></div></section>
    </div>

    <div class="tabp" id="tab-is" hidden>
      <section class="panel"><h2>홍보 이슈 <span class="panel-sub" id="iss-n"></span></h2>
        <p class="panel-sub">제목이 달라도 같은 홍보 소재면 하나의 Issue ID로 묶었습니다(회사·프로그램명·지원 규모·협약 기관·핵심어·날짜). 같은 사업의 발표·협약·성과는 별개 이슈이되 같은 Program ID로 잇습니다. 판단이 애매하면 '검증 대기'입니다.</p>
        <div class="dash-filters"><label><span class="sr">회사</span><select id="iss-co"><option value="">전체 회사</option><option>삼성전자</option><option>SK하이닉스</option></select></label>
          <label><span class="sr">상태</span><select id="iss-st"><option value="">전체 상태</option><option>검증 대기</option><option>자동</option><option>확인</option><option>수동</option></select></label>
          <label class="search"><span class="sr">이슈 검색</span><input id="iss-q" type="search" placeholder="이슈·프로그램 검색"></label></div>
        <div class="ed-box" id="ed-box" hidden><h3 class="ss-h3" id="ed-title"></h3><div id="ed-list" class="ed-list"></div>
          <div class="ed-act"><button type="button" class="wbtn" id="ed-split">선택 기사를 새 이슈로 분리</button>
            <input id="ed-to" placeholder="대상 Issue ID (I-...)" aria-label="대상 Issue ID"><button type="button" class="wbtn" id="ed-move">선택 기사를 대상 이슈로 이동</button><button type="button" class="wbtn" id="ed-merge">이 이슈 전체를 대상 이슈에 병합</button></div>
          <p class="panel-sub">편집은 이 브라우저에 바로 반영됩니다(편집 <b id="ed-n">0</b>건). 모두에게 반영하려면 <button type="button" class="lnk" id="ed-export">편집 내역 내려받기(JSON)</button> 후 data/sangsaeng/issue_overrides.json 에 합칩니다. <button type="button" class="lnk" id="ed-reset">편집 지우기</button></p></div>
        <div class="xwrap tall"><table class="list sm" id="iss-table"></table></div></section>
    </div>

    <div class="tabp" id="tab-ai" hidden>
      <section class="panel"><h2>AI 홍보 전략 분석</h2><p class="panel-sub">선택한 기간·분야의 집계 수치로 자동 작성합니다(숫자는 다른 탭과 같은 계산). 이슈 이름을 누르면 근거 기사 원문 목록이 열립니다.</p><div id="ai-out"></div></section>
      {rv}
    </div>

    <div class="tabp" id="tab-rp" hidden>
      <section class="panel"><h2>정리 보고서 <span class="panel-sub">선택 기간·분야 기준</span></h2>
        <div class="rp-act"><button type="button" class="wbtn" id="rp-copy">복사</button><button type="button" class="wbtn" id="rp-md">Markdown</button><button type="button" class="wbtn" id="rp-csv">CSV</button><button type="button" class="wbtn" id="rp-doc">Word</button><span class="panel-sub" id="rp-msg"></span></div>
        <pre class="rp" id="rp-text"></pre></section>
    </div>

    <div class="tabp" id="tab-ls" hidden>
    <div class="dash-filters" role="search">
      <label class="search"><span class="sr">기사 검색</span><input id="lf-q" type="search" placeholder="키워드로 찾기 (예: 상생펀드, 협력사 안전)" autocomplete="off"></label>
      <label><span class="sr">회사</span><select id="lf-co"><option value="">전체 회사</option></select></label>
      <label><span class="sr">활동 유형</span><select id="lf-cat"><option value="">전체 활동 유형</option></select></label>
      <label><span class="sr">월</span><select id="lf-m"><option value="">전체 월</option></select></label>
      <button type="button" id="lf-reset" class="wbtn">초기화</button>
    </div>
    <section class="kpis" aria-label="요약">
      <div class="kpi"><span class="kpi-l">기사</span><b id="lk-n">0</b><span class="kpi-u">건</span></div>
      <div class="kpi"><span class="kpi-l">삼성</span><b id="lk-sec">0</b><span class="kpi-u">건</span></div>
      <div class="kpi"><span class="kpi-l">SK하이닉스</span><b id="lk-skh">0</b><span class="kpi-u">건</span></div>
      <div class="kpi kpi-wide"><span class="kpi-l">가장 많은 활동 유형</span><b id="lk-top">-</b><span class="kpi-u" id="lk-top-n"></span></div>
    </section>
    <section class="panel"><h2>월별 기사 수</h2><div class="ss-legend" id="l-legend"></div><div class="chart" id="l-month"></div></section>
    <div class="panel-row">
      <section class="panel"><h2>활동 유형별</h2><div class="hbars" id="l-cat"></div></section>
      <section class="panel"><h2>회사별</h2><div class="hbars" id="l-co"></div></section>
    </div>
    <section class="panel">
      <h2>전체 기사 <span class="panel-sub" id="l-list-n"></span></h2>
      <table class="list"><thead><tr><th scope="col">날짜</th><th scope="col">회사</th><th scope="col">활동 유형</th><th scope="col">제목</th><th scope="col">언론사</th></tr></thead><tbody id="l-list"></tbody></table>
      <p><button type="button" id="l-more" class="wbtn" hidden>더 보기</button></p>
    </section>
    </div>

    <div class="tabp" id="tab-cr" hidden>
    {_criteria(data)}
      <section class="panel"><h2>수집 한계</h2><ul>
        <li>Google News RSS는 오래된 기간의 검색 결과가 적어 1~2월 기사가 실제보다 적게 잡힐 수 있습니다(누락 가능). 네이버 뉴스 API 키가 설정되면 보완됩니다.</li>
        <li>갈등·비판 분야(협력사 반발·갑질 의혹·성과급 요구 등)는 홍보 기사가 아니므로 홍보 분석 지표에서 빼고 기사 목록에만 둡니다.</li>
        <li>{escape(until)} 이후는 미수집 기간이며 0건과 구분해 표시합니다.</li>
        <li>홍보 이슈 묶기는 자동 규칙 + Claude 검토(issue_overrides.json)로 하며, 새로 들어온 기사는 다음 검토 전까지 자동 판정 상태입니다.</li>
      </ul></section>
    </div>

    <aside class="drawer" id="drawer" hidden aria-label="기사 목록"><div class="dr-h"><div><b id="dr-t"></b><p class="panel-sub" id="dr-n"></p></div><button type="button" class="wbtn" id="dr-x" aria-label="닫기">닫기</button></div><ul class="dr-l" id="dr-l"></ul></aside>
    <div class="pop" id="pop" hidden role="dialog" aria-modal="true" aria-labelledby="pop-t"><div class="pop-in"><div class="pop-h"><b id="pop-t"></b><button type="button" class="pop-x" id="pop-x" aria-label="닫기">✕</button></div><div class="pop-b" id="pop-b"></div></div></div>
    <div class="tip" id="tip" role="tooltip" hidden></div>"""
    lib = (SRC_DIR / "sangsaeng_lib.js").read_text(encoding="utf-8")
    page_js = (SRC_DIR / "sangsaeng_page.js").read_text(encoding="utf-8")
    script = ("<script>var SS=" + list_payload + ";</script>\n<script>" + LIST_JS + "</script>\n<script>SS=" + payload + ";</script>\n<script>"
              + lib + "</script>\n<script>" + page_js + "</script>")
    (SITE_DIR / "sangsaeng.html").write_text(
        layout(prefix="", title=f"{year}년 상생협력 뉴스 비교 · 소부장 주간 동향", main=main, script=script),
        encoding="utf-8")


CSS = """
.ss-f{align-items:center}.ss-f label{display:flex;gap:6px;align-items:center}
.tabs{display:flex;gap:4px;flex-wrap:wrap;border-bottom:1px solid var(--rule);margin:8px 0 16px}
.tabs button{border:0;background:none;padding:10px 12px;font:inherit;font-size:14px;color:var(--sub);border-bottom:2px solid transparent;cursor:pointer}
.tabs button[aria-selected=true]{color:var(--ink,#111);border-bottom-color:#1f4e9c;font-weight:700}
.vs-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-top:10px}
.vs{border:1px solid var(--rule);border-radius:10px;padding:10px 12px}.vs-l{display:block;font-size:12px;color:var(--sub)}
.vs-r{display:flex;gap:8px;align-items:baseline}.vs b{font-size:20px}.vs-r span{font-size:12px;color:var(--sub)}
.list .num{text-align:right;white-space:nowrap}.list.sm td,.list.sm th{font-size:13px;padding:6px 8px}
.ss-m td.def{font-size:12px;color:var(--sub);max-width:380px}.den{display:block;color:#8a8f98}.pv{font-size:12px;color:var(--sub);white-space:nowrap}
.sub2{display:block;font-size:11px;color:#8a8f98;font-weight:400}.na{color:#8a8f98;font-size:12px}
.neg{color:#c2410c}.pos{color:#1f4e9c}.nw{white-space:nowrap}
.xwrap{overflow-x:auto}.xwrap.tall{max-height:560px;overflow-y:auto}
.chart svg .grid{stroke:var(--rule,#e5e7eb)}.chart svg .ax{font-size:11px;fill:var(--sub,#6b6f76)}.chart svg .lbl{font-size:12px;fill:var(--ink,#222)}
.chart svg .unc{fill:#9aa0a6;fill-opacity:.18}.chart svg .gap{fill:#f59e0b;fill-opacity:.16}.chart svg .hit,.chart svg .dot{cursor:pointer}
.sw{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px}
.cal-row{display:flex;gap:8px;align-items:center;margin:6px 0}.cal-l{width:72px;font-size:12px;font-weight:700;flex:none}
.cal{display:grid;grid-template-rows:repeat(7,11px);gap:2px;flex:1;min-width:0}.cd{display:block;border-radius:2px;min-width:3px}
.cd.zero{background:var(--rule,#eceef1)}.cd.unc{background:repeating-linear-gradient(45deg,#d7dade 0 2px,transparent 2px 4px)}.cd.out{visibility:hidden}.cd[data-d]{cursor:pointer}
.legend2{font-size:12px;color:var(--sub);display:flex;gap:10px;flex-wrap:wrap;align-items:center}.legend2 .cd{width:10px;height:10px;display:inline-block;vertical-align:-1px}
.comp{display:flex;gap:8px;align-items:center;margin:8px 0}.comp-l{width:80px;font-size:13px;font-weight:700;flex:none}.comp-b{display:flex;flex:1;height:22px;border-radius:4px;overflow:hidden}
.xt{border-collapse:collapse;font-size:12px;width:100%}.xt th,.xt td{border:1px solid var(--rule);padding:4px 6px;text-align:center;white-space:nowrap}.xt tbody th{text-align:left;font-weight:500}.xc{cursor:pointer;color:#111}
.tops{font-size:12px;max-width:320px}.lnk{border:0;background:none;padding:0;font:inherit;color:inherit;text-decoration:underline;text-decoration-color:#bbb;cursor:pointer;text-align:left}
.st{font-size:11px;padding:2px 6px;border-radius:999px}.st-w{background:#fef3c7;color:#92400e}.st-ok{background:#e8eef9;color:#1f4e9c}
.wbtn.sm{font-size:12px;padding:3px 8px}.ed-box{border:1px solid #f59e0b;border-radius:10px;padding:10px 12px;margin:10px 0;background:rgba(245,158,11,.05)}
.ed-list{max-height:280px;overflow:auto;font-size:13px}.ed-row{display:block;padding:3px 0}.ed-act{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}.ed-act input{padding:4px 8px;font:inherit;font-size:13px}
.an h3{font-size:15px;margin:18px 0 6px}.an p,.an li{font-size:14px;line-height:1.6}.an-review li{font-size:14px;line-height:1.6}.ext{font-size:12px}
.rp-act{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:10px}.rp{white-space:pre-wrap;font:13px/1.65 inherit;font-family:inherit;background:var(--card,#fafafa);border:1px solid var(--rule);border-radius:8px;padding:14px}
.drawer[hidden]{display:none}
.drawer{position:fixed;top:0;right:0;width:min(560px,100vw);height:100vh;background:var(--bg,#fff);box-shadow:-8px 0 30px rgba(0,0,0,.15);z-index:50;display:flex;flex-direction:column}
.dr-h{display:flex;justify-content:space-between;gap:10px;padding:14px 16px;border-bottom:1px solid var(--rule)}.dr-l{list-style:none;margin:0;padding:8px 16px;overflow:auto;flex:1}
.dr-l li{padding:7px 0;border-bottom:1px solid var(--rule);font-size:14px}.dr-d{color:var(--sub);font-size:12px;margin-right:6px}.dr-s{display:block;font-size:12px;color:var(--sub)}
.co-dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
.ss-legend{display:flex;gap:14px;flex-wrap:wrap;margin-top:8px;font-size:13px;color:var(--sub)}.ss-legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}
.ss-crit th{width:180px;font-size:14px;color:var(--sub);text-align:left;vertical-align:top;padding:10px 10px 10px 0;border-bottom:1px solid var(--rule);font-weight:600}
.ss-h3{font-size:15px;margin:18px 0 6px}.co-tag{display:inline-block;padding:1px 7px;border-radius:999px;font-size:12px;font-weight:700;color:#fff}
.segs{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:8px 0}.seg-l{font-size:13px;font-weight:700;margin-right:4px}
.chip{display:inline-flex;gap:5px;align-items:center;border:1px solid var(--rule);border-radius:999px;padding:4px 10px;font-size:13px;cursor:pointer}
.chip.on{border-color:var(--c);color:var(--c);background:color-mix(in srgb,var(--c) 8%,transparent);font-weight:700}.chip input{accent-color:var(--c)}
.kwt{font-size:13px}.ov-legend{display:flex;gap:14px;font-size:13px;color:var(--sub);margin:6px 0 0}
.cellbtn{border:0;background:none;font:inherit;color:inherit;padding:0;cursor:pointer;text-align:inherit;border-bottom:1px dashed #9aa0a6}.cellbtn:hover{color:#1f4e9c}
.vs .cellbtn{border-bottom:0}
.pop[hidden]{display:none}.pop{position:fixed;inset:0;background:rgba(0,0,0,.35);z-index:60;display:flex;align-items:center;justify-content:center;padding:16px}
.pop-in{background:var(--bg,#fff);border-radius:12px;max-width:720px;width:100%;max-height:85vh;display:flex;flex-direction:column;box-shadow:0 20px 50px rgba(0,0,0,.25)}
.pop-h{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:14px 16px;border-bottom:1px solid var(--rule)}.pop-x{border:0;background:none;font-size:20px;cursor:pointer;line-height:1;padding:4px 8px}
.pop-b{padding:12px 16px;overflow:auto}.pop-def{font-size:14px;line-height:1.6;margin:0 0 6px}.pop-l{padding:0}.pop-chips{display:flex;flex-wrap:wrap;gap:6px;font-size:12px}.pop-chips span{border:1px solid var(--rule);border-radius:6px;padding:2px 6px}
.pop .list th{text-align:left;font-weight:500;color:var(--sub)}
@media (max-width:640px){.ss-crit th{width:110px}.tabs button{padding:8px;font-size:13px}}
"""


LIST_JS = r"""
(function(){
var R=SS.rows||[],C=SS.colors,COS=SS.cos,SEGS=SS.segs||[],LBL={'삼성전자':'삼성(전체)'},f={q:'',co:'',cat:'',m:''},shown=100;
var $=function(id){return document.getElementById(id)};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function count(l,k){var m={};l.forEach(function(r){var x=k(r);m[x]=(m[x]||0)+1});return m}
function sorted(m){return Object.entries(m).sort(function(a,b){return b[1]-a[1]||(a[0]<b[0]?-1:1)})}
SEGS.forEach(function(x){LBL[x[0]]=x[1]});
function lb(c){return LBL[c]||c}
COS.forEach(function(c){$('lf-co').insertAdjacentHTML('beforeend','<option value="'+esc(c)+'">'+esc(lb(c))+'</option>');$('l-legend').insertAdjacentHTML('beforeend','<span><i style="background:'+C[c]+'"></i>'+esc(lb(c))+'</span>')});
SEGS.forEach(function(x){$('lf-co').insertAdjacentHTML('beforeend','<option value="'+esc(x[0])+'">└ '+esc(x[1])+'</option>')});
sorted(count(R,function(r){return r.cat})).forEach(function(e){$('lf-cat').insertAdjacentHTML('beforeend','<option>'+esc(e[0])+'</option>')});
for(var i=1;i<=12;i++){var mm=(R[0]?R[0].d.slice(0,4):'2026')+'-'+(i<10?'0':'')+i;$('lf-m').insertAdjacentHTML('beforeend','<option value="'+mm+'">'+i+'월</option>')}
function pass(r,skip){
  if(f.q){var v=f.q.toLowerCase();if((r.t+' '+r.s+' '+r.cat).toLowerCase().indexOf(v)<0)return false}
  if(f.co&&skip!=='co'){if(f.co.slice(0,2)==='S:'){if(r.co==='SK하이닉스'||(r.g||[]).indexOf(f.co.slice(2))<0)return false}else if(r.co!==f.co)return false}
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
  var el=$('l-month'),wd=el.clientWidth||900,h=200,pad=30,bw=(wd-pad)/12,gap=Math.max(6,bw*.3);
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
    g.addEventListener('click',function(){f.m=f.m===k?'':k;$('lf-m').value=f.m;shown=100;render()})});
}
function hbars(id,entries,key){
  var el=$(id),max=Math.max.apply(null,entries.map(function(e){return e[1]}).concat([1])),out='';
  entries.forEach(function(e){var on=f[key]===e[0];    out+='<button type="button" class="hb'+(on?' on':'')+'" data-k="'+esc(e[0])+'" aria-pressed="'+on+'"><span class="hb-l">'+esc(key==='co'?lb(e[0]):e[0])+'</span><span class="hb-t"><span class="hb-b" style="width:'+(e[1]/max*100).toFixed(1)+'%'+(key==='co'?';background:'+C[e[0]]:'')+'"></span></span><span class="hb-v">'+e[1]+'</span></button>'});
  el.innerHTML=out||'<p class="panel-sub">해당하는 기사가 없습니다.</p>';
  el.querySelectorAll('.hb').forEach(function(b){b.addEventListener('click',function(){f[key]=f[key]===b.dataset.k?'':b.dataset.k;$('lf-'+key).value=f[key];shown=100;render()})});
}
function render(){
  var list=R.filter(function(r){return pass(r)}),cc=count(list,function(r){return r.co});
  $('lk-n').textContent=list.length.toLocaleString();
  $('lk-sec').textContent=((cc['삼성전자']||0)+(cc['공동']||0)).toLocaleString();
  $('lk-skh').textContent=((cc['SK하이닉스']||0)+(cc['공동']||0)).toLocaleString();
  var top=sorted(count(list,function(r){return r.cat}))[0];$('lk-top').textContent=top?top[0]:'-';$('lk-top-n').textContent=top?top[1]+'건':'';
  monthChart(R.filter(function(r){return pass(r,'m')}));
  hbars('l-cat',sorted(count(R.filter(function(r){return pass(r,'cat')}),function(r){return r.cat})),'cat');
  hbars('l-co',sorted(count(R.filter(function(r){return pass(r,'co')}),function(r){return r.co})),'co');
  $('l-list-n').textContent=list.length.toLocaleString()+'건 · 최신순';
  $('l-list').innerHTML=list.slice(0,shown).map(function(r){return '<tr><td class="nw">'+r.d.slice(5).replace('-','.')+'</td><td class="nw"><span class="co-tag" style="background:'+(C[r.co]||'#6b6f76')+'">'+esc(lb(r.co))+'</span></td><td class="nw cat">'+esc(r.cat)+'</td><td><a href="'+esc(r.u)+'" target="_blank" rel="noopener">'+esc(r.t)+'</a></td><td class="src">'+esc(r.s)+'</td></tr>'}).join('')||'<tr><td colspan="5" class="panel-sub">조건에 맞는 기사가 없습니다.</td></tr>';
  $('l-more').hidden=list.length<=shown;
}
$('lf-q').addEventListener('input',function(){f.q=this.value.trim();shown=100;render()});
['co','cat','m'].forEach(function(k){$('lf-'+k).addEventListener('change',function(){f[k]=this.value;shown=100;render()})});
$('lf-reset').addEventListener('click',function(){f={q:'',co:'',cat:'',m:''};['lf-q','lf-co','lf-cat','lf-m'].forEach(function(i){$(i).value=''});shown=100;render()});
$('l-more').addEventListener('click',function(){shown+=200;render()});
var rt;addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){monthChart(R.filter(function(r){return pass(r,'m')}))},150)});
render();
})();
"""
