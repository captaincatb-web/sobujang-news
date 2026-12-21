"""'이번 주 선정 뉴스' — 선정 뉴스 6주치(2026-10-21~11-26) 양식을 따라 고르고 정리한다.

양식 (docs/newsletter-curation.md 참고)
- ■ 상생준법(하도급/상생협력법): 구분 | 분류 | 제목   (공정위·하도급·상생협력 관련 일반 기사)
- ■ 국내소부장1: 구분(국내소부장1) | 분류 | 협력사 | 제목   (1~3그룹)
- ■ 국내소부장2: 구분(원자재·설비부품·인프라) | 분류 | 협력사 | 제목   (4그룹·5그룹)
제목은 기사 원제목 그대로 원문 링크를 건다. 협력사 기사는 회사당 1건이 원칙이다.
"""
import json
import re
from datetime import datetime, timedelta, timezone
from html import escape

from src.news_sources import google_news_url
from src.newsletter_config import FRESH_DAYS, TARGET_GROUPS, TRUSTED_SOURCES, get_display_name
from src.newsletter_extra_groups import EXTRA_ALIAS, EXTRA_RAW
from src.newsletter_rank import _low_trust, age_days, score

# ── 협력사 기사 분류 (선정 뉴스의 분류명) ──────────────────────────────
# 제목에서 먼저 판단하고, 안 맞으면 수집 단계 분류(cat2)로 정한다.
TITLE_LABELS = [
    ("분쟁소송", re.compile(r"소송|분쟁|특허\s*(침해|무효|법원)|특허.{0,8}무효|무효\s*확정|특허법원|제소|판결|패소|승소|상고|가처분|기각")),
    ("거버넌스", re.compile(r"지배\s*구조.{0,6}(선진화|개편|개선)|노사.{0,15}(정상화|협약|타결)")),  # 수주가 함께 나와도 지배구조·노사가 주제
    ("기술혁신", re.compile(r"이노비즈|지식\s*재산.{0,8}(표창|상\b)|기술.{0,4}(대상|표창)")),  # 기술 관련 수상은 기술혁신
    ("기타동향", re.compile(r"훈장|표창|수상|시상|공채|채용|지원자|보조금")),
    ("거버넌스", re.compile(r"자기\s*주식|자사주|상장\s*폐지|상폐|경영권\s*매각")),
    ("사업전망", re.compile(r"호실적|역대\s*최대.{0,10}실적|실적\s*why|어닝\s*서프라이즈")),
    ("ESG", re.compile(r"ESG|탄소\s*중립|RE100|태양광\s*에너지|재생\s*에너지|사회\s*공헌|봉사|기부|나눔|상생")),
    ("사업재편", re.compile(r"사업\s*재편|법인\s*정리|거점\s*통합|청산|분할|합병|매각|구조\s*조정|흡수|통합\s*법인")),
    ("자금확보", re.compile(r"^(?:(?!신공장|공장|증설|투자).)*?(?:유상\s*증자|전환\s*사채|\bCB\b|\bBW\b)")),  # 조달이 먼저 나오면 자금확보 (투자·증설이 먼저면 사업확대)
    ("사업확대", re.compile(r"(본격|첫)\s*양산|양산\s*(출하|공급)")),  # 양산 시작은 공급 계약보다 사업 확대
    ("수주·공급계약", re.compile(r"수주|발주\s*(확보|따|획득)|공급\s*계약|공급사\s*선정|단일\s*판매|계약\s*체결|납품|공급.{0,10}(타진|시작|개시)|유지\s*보수.{0,10}계약|억\S*\s.{0,20}공급|배관\s*공급|장비\s*공급|\S+\s*공급$")),
    ("사업전망", re.compile(r"검토|될\s*것|전망")),
    ("사업확대", re.compile(r"사업\s*확대|증설|신공장|공장|착공|준공|인수(전)?|진출|고객\s*확보|생산\s*(능력|확대)|거점|캐파|신설|확장|투자(?!\s*유치)")),
    ("자금확보", re.compile(r"유상\s*증자|전환\s*사채|투자\s*유치|출자|펀드.{0,10}(유치|받|조성)|자금\s*조달|\bCB\b|\bBW\b")),
    ("사업협력", re.compile(r"협력|MOU|NDA|업무\s*협약|맞손|제휴|파트너십|공동\s*개발|지분\s*확보|연계")),
    ("사업전망", re.compile(r"실적|영업\s*이익|영업익|매출|순이익|흑자|적자|수익성|분기|가이던스|성장세|조달.{0,6}확대")),
    ("기술혁신", re.compile(r"국산화|세계\s*최초|신기술|기술\s*개발|양산|R\s*&\s*D|R＆D|연구\s*(센터|소)|신제품|출시|개발|공개|솔루션")),
    ("거버넌스", re.compile(r"노사|임단협|교섭|대표\s*이사|CEO|최대\s*주주|지배\s*구조|이사회|선임|취임|경영권|승계")),
    ("기타동향", re.compile(r"선정|방문|간담회")),
]
CAT2_LABEL = {
    "사업재편": "사업재편", "수주·협력": "수주·공급계약", "자금조달": "자금확보", "실적": "사업전망",
    "투자·증설": "사업확대", "분쟁·소송": "분쟁소송", "기술·제품": "기술혁신", "경영·인사": "거버넌스",
    "지분변동": "거버넌스", "시장·전망": "사업전망", "행사·방문": "기타동향", "ESG·사회": "ESG",
}
# 표에 싣는 순서 (선정 뉴스에서 자주 쓰인 순)
LABEL_ORDER = ["사업확대", "사업전망", "수주·공급계약", "사업협력", "분쟁소송", "사업재편", "기술혁신",
               "자금확보", "거버넌스", "ESG", "기타동향"]
# 선정 비중이 낮은 분류는 점수를 깎아 자리가 남을 때만 오르게 한다
LABEL_BONUS = {"수주·공급계약": 1.0, "분쟁소송": 1.0, "사업확대": 0.8, "사업재편": 0.8, "사업전망": 0.4,
               "사업협력": 0.3, "기술혁신": 0.2, "자금확보": 0.2, "거버넌스": -0.3, "ESG": -0.8, "기타동향": -1.0}


def company_label(article: dict) -> str:
    title = article["title"]
    for label, pattern in TITLE_LABELS:
        if pattern.search(title):
            return label
    return CAT2_LABEL.get(article.get("cat2", ""), "기타동향")


# ── 구분: 국내소부장1 / 국내소부장2(원자재·설비부품·인프라) ──────
XIEPSUNG_GROUPS = {1, 2, 3}  # 국내소부장1 = 1~3그룹
LETTER_GUBUN = {"A": "설비부품", "B": "설비부품", "C": "원자재", "E": "인프라"}
MATERIAL_RE = re.compile(r"소재|재료|화학|케미|머티|가스|실트론|첨단재료")
INFRA_RE = re.compile(r"일렉트릭|중공업|에너지|파워시스템|플랜트|엔지니어링")  # 원본 D 목록의 전력·설비 회사
GUBUN_OVERRIDE = {  # 선정 뉴스에서 원본 A~E 목록과 다르게 분류된 회사
    "네패스": "원자재", "시노펙스": "설비부품", "한화비전": "설비부품", "에프엔에스테크": "인프라",
    "램리서치": "설비부품", "인테그리스": "원자재", "이비덴": "원자재", "한솔아이원스": "설비부품",
    "하나마이크론": "OSAT", "창성에이스산업": "인프라", "멜콘": "설비부품", "씨앤지하이테크": "인프라",
}
_LETTER = {}
for _letter, _raw in EXTRA_RAW.items():
    for _name in (x.strip() for x in _raw.split(",")):
        _LETTER.setdefault(_name, _letter)
_GROUP = {c: g["group_id"] for g in TARGET_GROUPS for c in g["companies"]}


def section_of(company: str) -> tuple:
    """→ ('국내소부장1', '국내소부장1') 또는 ('국내소부장2', '원자재'|'설비부품'|'인프라'|'OSAT')"""
    if _GROUP.get(company) in XIEPSUNG_GROUPS:
        return "국내소부장1", "국내소부장1"
    if company in GUBUN_OVERRIDE:
        return "국내소부장2", GUBUN_OVERRIDE[company]
    letter = _LETTER.get(company)
    if letter in LETTER_GUBUN:
        return "국내소부장2", LETTER_GUBUN[letter]
    if MATERIAL_RE.search(company):
        return "국내소부장2", "원자재"
    return "국내소부장2", "인프라" if INFRA_RE.search(company) else "설비부품"


GUBUN_ORDER = ["국내소부장1", "원자재", "설비부품", "인프라", "OSAT"]
SECTION_LIMIT = {"국내소부장1": 8, "국내소부장2": 7}
LABEL_CAP = 3
HANGUL_RE = re.compile(r"[가-힣]")
# 반도체 외 사업이 큰 회사: 제목에 반도체 맥락이 있을 때만 싣는다 (예: 삼성물산 비료 사업, 에스원 은행 협약 제외)
BROAD_COMPANIES = {"삼성물산", "삼성에스디에스", "삼성이앤에이", "에스원", "효성중공업", "엘지화학", "엘지이노텍", "삼성전기",
                   "삼성에스디아이", "고려아연", "에이치디현대일렉트릭", "엘에스일렉트릭", "한화에너지", "한화파워시스템",
                   "롯데정밀화학", "오씨아이", "아이마켓코리아", "에스케이스페셜티", "귀뚜라미범양냉방", "한화비전", "파나소닉"}
# 회사가 주인공이 아닌 주식 목록·순위·밸류에이션 기사 (예: "[리스트] MVP 상위 20선...케이씨, 유니셈 등 - 3일")
AMOUNT_RE = re.compile(r"\d[\d,.]*\s*(?:조|억|만)")
STOCK_LIST_RE = re.compile(r"\[리스트\]|MVP\s*상위|상위\s*\d+\s*선|특징주|목표\s*주가|밸류에이션|멀티플|투자\s*심리|테마\s*집중\s*매수|수급\s*(포착|동향)")
SEMI_RE = re.compile(r"반도체|팹|HBM|D램|낸드|웨이퍼|칩|파운드리|데이터\s*센터|AI|소부장|클린룸|패키징|EUV|노광|식각|증착")


# ── 선정 우선순위가 낮은 기사 (2026-12-17 주 검토 반영) ───────────────
# 아예 싣지 않음: IR 개최 공시, 다른 회사가 주어인 기사, 이름만 비슷한 다른 회사
IR_RE = re.compile(r"기업\s*설명회|\(IR\)|IR\s*개최|\bNDR\b")
PARTICLES = set("은는이가을를의에와과도로만,·…'\"‘’“” ")
# 점수를 깎고, 표에 확실한 소식이 3건 미만일 때만 채움
WEAK_PATTERNS = [
    (re.compile(r"[?？]|잡나|될까|눈높이|기대감|수혜|주목"), 2.0),  # 전망·관측성 기사
    (re.compile(r"\[Invest\]|펀드.{0,6}결성|재투자"), 2.0),  # 투자자(사모펀드) 이야기
    (re.compile(r"(?<!기재)정정"), 2.0),  # 기사로 나온 계약 정정 (DART '기재정정' 공시는 제외)
    (re.compile(r"수주.{0,15}목표"), 1.5),  # 수주 목표치
    (re.compile(r"변수|우려|리스크|빨간불"), 1.5),  # 부정적 관측
    (re.compile(r"\[[^\]]*(점검|보고서|인사이드|분석)[^\]]*\]"), 1.5),  # 기획·분석 연재
    (re.compile(r"수주\s*잔고.{0,30}실적|실적.{0,10}레벨\s*업"), 1.5),  # 실적 논평
]
MIN_STRONG_ROWS = 3
COOP_RE = re.compile(r"협력|MOU|맞손|제휴|합작|공동\s*개발")  # 두 회사가 함께 주인공인 기사


def _names(company: str) -> list:
    return sorted({company, get_display_name(company), *EXTRA_ALIAS.get(company, [])}, key=len, reverse=True)


def skip_reason(article: dict, company: str) -> str:
    """싣지 않을 기사면 사유, 아니면 빈 문자열"""
    title = article["title"]
    if IR_RE.search(title):
        return "IR"
    names = [n for n in _names(company) if n in title]
    if names:
        # '디아이티'처럼 회사명 뒤에 다른 글자가 붙으면 다른 회사
        ok = any(i + len(n) >= len(title) or title[i + len(n)] in PARTICLES or not HANGUL_RE.match(title[i + len(n)])
                 for n in names for i in [m.start() for m in re.finditer(re.escape(n), title)])
        if not ok:
            return "다른 회사"
        # '한솔PNS, 이엔에프테크놀로지 …' / '태성, 심텍에 …' : 다른 회사가 주어
        subj = re.match(r"^(?:\[[^\]]*\]\s*)?([^,…·\s]{1,15}),\s*(\S+)", title)
        if subj and subj.group(1) not in names and any(
                subj.group(2).startswith(n) and not subj.group(2)[len(n):].startswith("·") for n in names):
            return "다른 회사가 주어"
    return ""


def weak_penalty(article: dict, company: str) -> float:
    title = article["title"]
    pen = sum(w for pat, w in WEAK_PATTERNS if pat.search(title))
    # 'A·B' 처럼 여러 회사를 나열한 기사 (회사가 주인공이 아님)
    if not COOP_RE.search(title) and any(
            re.search(rf"[가-힣A-Za-z0-9]·{re.escape(n)}|{re.escape(n)}·[가-힣A-Za-z0-9]", title) for n in _names(company)):
        pen += 2.0
    return pen


# ── 지난주에 이미 선정한 기사 제외 ────────────────────────────────────
DATA_DIR = __import__("pathlib").Path(__file__).resolve().parent.parent / "data"
HISTORY_PATH = DATA_DIR / "curated_history.json"
REPEAT_WEEKS = 12  # 지난 선정분(최근 12주)과 같은 기사·같은 소식은 다시 싣지 않는다 — 같은 제목이 날짜만 바뀌어 다시 수집되는 경우가 있다


def _link_key(link: str) -> str:
    """링크 비교용 키 — #조각과 utm_ 추적값만 뺀다 (articleView.html?idxno=… 처럼 쿼리가 기사 번호인 언론사가 많다)"""
    s = re.sub(r"#.*$", "", (link or "").strip())
    s = re.sub(r"([?&])utm_[^&]*&?", r"\1", s).rstrip("?&")
    return s.rstrip("/").lower()


def previous_picks(issue, weeks: int = REPEAT_WEEKS) -> list:
    """issue(발행 목요일) 이전 weeks 주 동안 선정한 기사 [{title, link, company}] — 직접 선정분(curated_weeks.json)과 자동 선정 기록"""
    from datetime import date

    day = issue.date() if hasattr(issue, "date") else issue
    out = []
    for path in (DATA_DIR / "curated_weeks.json", HISTORY_PATH):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for key, week in data.items():
            gap = (day - date.fromisoformat(key)).days
            if not 0 < gap <= weeks * 7:
                continue
            items = week if isinstance(week, list) else week.get("law", []) + week.get("국내소부장1", []) + week.get("국내소부장2", [])
            out += [{"title": x.get("title", ""), "link": x.get("link", ""), "company": x.get("company", "")} for x in items]
    return out


def is_repeat(article: dict, exclude: list | None, company: str = "") -> bool:
    """지난 선정분과 링크가 같거나 제목이 거의 같은 소식이면 True"""
    if not exclude:
        return False
    from src.newsletter_collector import similarity  # 순환 import 방지

    key = _link_key(article.get("link", ""))
    for p in exclude:
        if key and key == _link_key(p["link"]):
            return True
        if (p.get("company") or "") != (company or ""):
            continue  # 제목 비교는 같은 회사(상생준법은 상생준법)끼리만 — 다른 회사의 비슷한 수주 제목을 중복으로 보지 않는다
        if len(HANGUL_RE.findall(p["title"])) + len(re.findall(r"[A-Za-z]", p["title"])) < 8:
            continue  # 한자·일어 제목 등 비교할 글자가 거의 없는 제목은 링크로만 비교
        amt_a, amt_b = set(AMOUNT_RE.findall(article["title"])), set(AMOUNT_RE.findall(p["title"]))
        if amt_a and amt_b and not amt_a & amt_b:
            continue  # 금액이 다른 계약(예: 테스 480억 → 184억)은 다른 소식
        if similarity(article["title"], p["title"], company) >= 0.5:
            return True
    return False


def record_picks(issue, law: list, companies: dict) -> None:
    """이번 주 자동 선정분을 data/curated_history.json 에 남긴다 (다음 주 중복 제외용, 최근 12주만 보관)"""
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    key = (issue.date() if hasattr(issue, "date") else issue).isoformat()
    data[key] = [{"title": a["title"], "link": a["link"], "company": ""} for a in law] + [
        {"title": r["article"]["title"], "link": r["article"]["link"], "company": r["company"]}
        for sec in ("국내소부장1", "국내소부장2") for r in companies.get(sec, [])]
    data = dict(sorted(data.items())[-12:])
    HISTORY_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def curate_companies(selections: dict, now: datetime, exclude: list | None = None) -> dict:
    """회사별 선정 기사 → {'국내소부장1': [row], '국내소부장2': [row]}; row = {gubun, label, company, article}
    회사당 1건. 단, 같은 회사에 분류가 다른 큰 소식(수주·분쟁·사업확대)이 또 있으면 1건 더 싣는다."""
    pool = {"국내소부장1": [], "국내소부장2": []}
    for company, sel in selections.items():
        if company not in _GROUP:
            continue
        shown = [a for a in sel["shown"] if HANGUL_RE.search(a["title"]) and age_days(now, a) <= FRESH_DAYS
                 and (company not in BROAD_COMPANIES or SEMI_RE.search(a["title"]))
                 and not STOCK_LIST_RE.search(a["title"])
                 and not skip_reason(a, company)
                 and not is_repeat(a, exclude, company)]
        if not shown:
            continue
        section, gubun = section_of(company)
        first = shown[0]
        picks = [first]
        for a in shown[1:]:
            lab = company_label(a)
            if lab != company_label(first) and lab in ("수주·공급계약", "분쟁소송", "사업확대", "자금확보"):
                picks.append(a)
                break
        for i, a in enumerate(picks):
            label = company_label(a)
            weak = weak_penalty(a, company)
            pts = score(a, now) + LABEL_BONUS.get(label, 0) - i * 1.5 - weak
            pool[section].append({"gubun": gubun, "label": label, "company": company, "article": a, "score": pts,
                                  "weak": weak > 0})
    # 여러 회사 이름이 든 같은 기사는 점수가 가장 높은 한 곳에만 싣는다 (표 사이 중복 방지)
    best = {}
    for rows in pool.values():
        for r in rows:
            k = _link_key(r["article"]["link"]) or r["article"]["title"]
            if k not in best or r["score"] > best[k]["score"]:
                best[k] = r
    keep = {id(r) for r in best.values()}
    out = {}
    for section, rows in pool.items():
        rows = [r for r in rows if id(r) in keep]
        if sum(not r["weak"] for r in rows) >= MIN_STRONG_ROWS:  # 확실한 소식이 충분하면 약한 기사는 뺀다
            rows = [r for r in rows if not r["weak"]]
        rows.sort(key=lambda r: r["score"], reverse=True)
        top, per, seen = [], {}, set()
        for r in rows:  # 한 분류가 표를 다 차지하지 않게 분류별 최대 3건 (자리가 남으면 나중에 채운다)
            if per.get(r["label"], 0) < LABEL_CAP and len(top) < SECTION_LIMIT[section]:
                per[r["label"]] = per.get(r["label"], 0) + 1
                top.append(r)
                seen.add(id(r))
        top += [r for r in rows if id(r) not in seen][: SECTION_LIMIT[section] - len(top)]
        top.sort(key=lambda r: (GUBUN_ORDER.index(r["gubun"]), LABEL_ORDER.index(r["label"]), -r["score"]))
        out[section] = top
    return out


# ── 상생준법(하도급/상생협력법) ───────────────────────────────────────
LAW_QUERIES = [
    "하도급 공정위", "하도급대금", "상생협력법", "납품대금 연동제", "공정위 담합 과징금", "공정위 현장조사",
    "대규모유통업법", "가맹사업법 공정위", "기술탈취 하도급", "기술유용 공정위", "시장지배적 지위 남용 공정위",
    "공정거래법 개정", "공정위 부당광고", "부당한 고객유인 공정위", "공정위 제재", "납품대금 미지급", "불법하도급", "공정위 부당지원",
    "대리점법 공정위", "재판매가격유지 공정위", "기술유출 반도체", "기술탈취 중기부",
]
LAW_NAVER_TERMS = ["하도급", "공정위", "공정거래위원회", "상생협력법", "납품대금", "담합", "가맹사업법", "대규모유통업법", "기술탈취", "대리점법", "기술유출"]
LAW_LABELS = [
    ("기타동향", re.compile(r"(AI|인공지능)로\s*잡|(AI|인공지능).{0,10}(적발|감시)\s*시스템|시스템\s*구축")),
    ("입법동향", re.compile(r"(제재|규제|도입|시행|개선)하기로|개정안|입법\s*예고|시행령|법안")),
    ("기술유출·탈취", re.compile(r"기술.{0,4}(유용|탈취|유출|빼돌)|기술자료")),
    ("대리점법", re.compile(r"대리점")),
    ("재판매가격유지", re.compile(r"싸게\s*팔면|재판매\s*가격|최저\s*(판매)?\s*가격|판매\s*가격.{0,6}(강제|통제|유지)")),
    ("납품대금 연동제", re.compile(r"납품\s*대금\s*연동|연동제")),
    ("불공정거래", re.compile(r"부당\s*감액|미지급.{0,6}감액|불공정\s*거래.{0,6}(점검|조사)")),
    ("하도급", re.compile(r"하도급|하청|수급\s*사업자|무계약|대금\s*(지연|미지급|체불|늑장)|늑장\s*지급|지급\s*지연")),
    ("대규모유통업법", re.compile(r"대규모\s*유통|유통업법|납품업체|판촉비")),
    ("가맹사업법", re.compile(r"가맹|프랜차이즈|강매|필수\s*품목")),
    ("담합", re.compile(r"담합|짬짜미|짠\s*듯|입찰.{0,6}(합의|들러리)")),
    ("부당광고", re.compile(r"부당\s*광고|표시\s*광고|허위\s*광고|기만\s*광고|성능.{0,10}숨")),
    ("부당한 고객 유인", re.compile(r"고객\s*유인")),
    ("부당지원", re.compile(r"부당\s*지원|일감\s*몰아|사익\s*편취|전속\s*고발")),
    ("시장지배적지위 남용", re.compile(r"시장\s*지배|지배적\s*지위|독과점|배민|쿠팡|플랫폼.{0,10}(제재|과징금)")),
    ("불공정거래", re.compile(r"불공정|갑질|끼워\s*팔|부당\s*(감액|반품|거래)")),
    ("입법동향", re.compile(r"개정|입법|법안|시행령|국회|과태료|제도|규정|가이드라인|영장|60일\s*결제|바뀌나|추진")),
]
LAW_RELEVANT_RE = re.compile(r"공정위|공정거래|하도급|하청|상생\s*협력|상생협약|납품\s*대금|담합|짬짜미|짠\s*듯|가맹|대리점|대규모\s*유통|기술\s*(탈취|유용|유출)|과징금")
LAW_DROP_RE = re.compile(r"\[(포토|사진|인사|부고|게시판)\]|특징주|목표주가|주가")
LAW_LABEL_ORDER = ["하도급", "납품대금 연동제", "담합", "부당지원", "대리점법", "기술유출·탈취", "재판매가격유지",
                   "대규모유통업법", "가맹사업법", "부당광고", "부당한 고객 유인", "시장지배적지위 남용", "불공정거래",
                   "입법동향", "기타동향"]
# 12-10·12-17 검토: 담합·대리점법·기술유출·재판매가격유지·부당지원 위주로 선정, 하도급·연동제 실태조사성 기사는 빠짐
LAW_LABEL_BONUS = {"담합": 1.2, "기술유출·탈취": 1.2, "대리점법": 1.0, "재판매가격유지": 1.0, "부당지원": 0.8,
                   "하도급": 0.8, "납품대금 연동제": 0.3, "입법동향": 0.3}
LAW_LIMIT, LAW_PER_LABEL = 7, 2


def law_label(title: str) -> str:
    for label, pattern in LAW_LABELS:
        if pattern.search(title):
            return label
    return "기타동향"


def law_sources(asof: datetime | None = None) -> list:
    """상생준법 수집 소스 (구글뉴스 검색, 과거 주차는 날짜 범위 검색)"""
    from src.newsletter_collector import _range_url  # 순환 import 방지

    if asof:
        start, end = asof - timedelta(days=FRESH_DAYS), asof + timedelta(days=1)
        return [{"kind": "google", "url": _range_url(q, start, end), "company": "", "law": True} for q in LAW_QUERIES]
    # 정기 실행에서는 본 수집 직후라 구글뉴스가 요청 제한(503)을 걸 수 있어 네이버 뉴스 제목검색을 먼저 쓴다
    naver = [{"kind": "naver_web", "term": t, "company": "", "law": True} for t in LAW_NAVER_TERMS]
    naver.append({"kind": "rss", "url": "https://www.korea.kr/rss/dept_ftc.xml", "company": "", "law": True})  # 정책브리핑 공정위 보도자료
    return naver + [{"kind": "google", "url": google_news_url(q, FRESH_DAYS), "company": "", "law": True} for q in LAW_QUERIES]


def _law_score(article: dict, now: datetime) -> float:
    age = age_days(now, article)
    recency = 2 if age <= 1 else 1.5 if age <= 3 else 1
    trust = 0.6 if any(t in article["source"] for t in TRUSTED_SOURCES) else (-1.5 if _low_trust(article["source"]) else 0)
    exclusive = 0.4 if "[단독]" in article["title"] else 0
    return recency + trust + exclusive + LAW_LABEL_BONUS.get(article["label"], 0) + min(article.get("dups", 0), 3) * 0.5


def select_law(articles: list, now: datetime, exclude: list | None = None) -> list:
    """수집한 상생준법 기사 → 같은 소식은 하나로 묶고 분류별 최대 2건, 전체 7건"""
    from src.newsletter_collector import similarity  # 순환 import 방지

    items = []
    for a in articles:
        title = a["title"]
        if not LAW_RELEVANT_RE.search(title) or LAW_DROP_RE.search(title) or age_days(now, a) > FRESH_DAYS:
            continue
        if is_repeat(a, exclude):
            continue
        dup = next((b for b in items if similarity(b["title"], title) >= 0.45), None)
        if dup:
            dup["dups"] = dup.get("dups", 0) + 1
            continue
        items.append({**a, "label": law_label(title), "dups": 0})
    for a in items:
        a["score"] = _law_score(a, now)
    items.sort(key=lambda a: a["score"], reverse=True)
    picked, per = [], {}
    for a in items:
        if per.get(a["label"], 0) >= LAW_PER_LABEL:
            continue
        per[a["label"]] = per.get(a["label"], 0) + 1
        picked.append(a)
        if len(picked) >= LAW_LIMIT:
            break
    picked.sort(key=lambda a: (LAW_LABEL_ORDER.index(a["label"]), -a["score"]))
    return picked


KST = timezone(timedelta(hours=9))

# ── 메일·사이트용 HTML ────────────────────────────────────────────────
CTABLE = ('<table border="1" cellspacing="0" cellpadding="8" width="100%" '
          'style="border-collapse:collapse;border:1px solid #b9bfc7;border-color:#b9bfc7;font-size:14px;color:#191f28;margin-bottom:16px">')
HEAD = 'bgcolor="#e9edf1" style="color:#191f28;font-weight:700;font-size:13px"'


URL_DATE_RES = (
    re.compile(r"/(20\d\d)[/-](\d\d)[/-](\d\d)(?:/|$)"),          # /2026/11/23/
    re.compile(r"(?<!\d)(20\d\d)(\d\d)(\d\d)\d{0,10}(?!\d)"),  # NISX20261203..., AKR20261123155733, 20261203000123
)


def url_date(link: str) -> str:
    """기사 주소에 들어 있는 날짜(YYYY-MM-DD). 실제 날짜가 아니면 빈 값"""
    for rx in URL_DATE_RES:
        for m in rx.finditer(link or ""):
            try:
                return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).strftime("%Y-%m-%d")
            except ValueError:
                continue
    return ""


def article_date(a: dict) -> str:
    if a.get("published"):
        return a["published"]
    if isinstance(a.get("pub_date"), datetime):  # 자동 선정본: 수집 시각(UTC)을 한국 날짜로
        pd = a["pub_date"]
        return (pd.astimezone(KST) if pd.tzinfo else pd).strftime("%Y-%m-%d")
    return url_date(a.get("link", ""))


def _link(a: dict) -> str:
    title = escape(a["title"])
    if a.get("link"):
        title = (f'<a href="{escape(a["link"])}" style="color:#191f28;text-decoration:underline;'
                 f'text-decoration-color:#b9bfc7">{title}</a>')
    if day := article_date(a):  # 날짜는 기본 표시(검토본 published → 수집 시각 → 원문 주소 속 날짜)
        title += f' <small style="white-space:nowrap;color:#4e5968">· <time datetime="{escape(day)}">{escape(day[5:])}</time></small>'
    if detail := a.get("detail"):
        title += f'<br><small style="color:#4e5968">{escape(detail)}</small>'
    return title


def _spans(keys: list) -> list:
    """같은 값이 이어지는 칸을 rowspan으로 묶기 위한 길이 목록 (첫 행에만 길이, 나머지는 0)"""
    spans, i = [0] * len(keys), 0
    while i < len(keys):
        j = i
        while j < len(keys) and keys[j] == keys[i]:
            j += 1
        spans[i] = j - i
        i = j
    return spans


def _td(text: str, span: int, extra: str = "", cls: str = "") -> str:
    if not span:
        return ""
    rs = f' rowspan="{span}"' if span > 1 else ""
    cl = f' class="{cls}"' if cls else ""
    return f'<td{rs}{cl} valign="top" style="white-space:nowrap;color:#333d4b;font-weight:600{extra}">{escape(text)}</td>'


def _law_table(law: list) -> str:
    head = '<h3 style="margin:20px 0 8px;font-size:16px">■ 상생준법(하도급/상생협력법)</h3>'
    if not law:
        return head + '<div style="font-size:12px;color:#8b95a1;margin-bottom:12px">이번 주 수집된 관련 기사가 없습니다.</div>'
    labels = [a["label"] for a in law]
    sp = _spans(labels)
    rows = []
    for i, a in enumerate(law):
        first = _td("상생준법", len(law), cls="c-g") if i == 0 else ""
        rows.append(f"<tr>{first}{_td(a['label'], sp[i], cls='c-l')}<td class=\"c-t\">{_link(a)}</td></tr>")
    return (head + CTABLE + f'<tr {HEAD}><th class="c-g" width="12%">구분</th><th width="16%">분류</th><th>제목</th></tr>'
            + "".join(rows) + "</table>")


def _company_table(title: str, rows: list) -> str:
    head = f'<h3 style="margin:20px 0 8px;font-size:16px">■ {title}</h3>'
    if not rows:
        return head + '<div style="font-size:12px;color:#8b95a1;margin-bottom:12px">이번 주 선정 기사가 없습니다.</div>'
    g = _spans([r["gubun"] for r in rows])
    lab = _spans([(r["gubun"], r["label"]) for r in rows])
    body = []
    for i, r in enumerate(rows):
        body.append(
            f"<tr>{_td(r['gubun'], g[i], cls='c-g')}{_td(r['label'], lab[i], cls='c-l')}"
            f'<td class="c-co" valign="top" style="white-space:nowrap"><b>{escape(get_display_name(r["company"]))}</b></td>'
            f"<td class=\"c-t\">{_link(r['article'])}</td></tr>"
        )
    return (head + CTABLE + f'<tr {HEAD}><th class="c-g" width="10%">구분</th><th width="14%">분류</th>'
            '<th width="15%">협력사</th><th>제목</th></tr>' + "".join(body) + "</table>")


def build_curated_html(law: list, companies: dict, now: datetime, *, reviewed_at: str = "") -> str:
    review_note = ""
    if reviewed_at:
        cutoff = datetime.fromisoformat(reviewed_at)
        start = now - timedelta(days=7)
        review_note = (f'<p style="margin:4px 0;font-size:12px;color:#4e5968">'
                       f'원문 검토 범위 {start:%m/%d}~{cutoff:%m/%d %H:%M} (한국시간)</p>')
    return (
        "<!--curated-->"
        '<div class="curated" style="border:2px solid #191f28;border-radius:8px;padding:6px 16px 8px;margin:14px 0 20px">'
        f'<h2 style="font-size:19px;margin:12px 0 2px">이번 주 선정 뉴스 (\'{now:%y.%m.%d})</h2>'
        '<div style="font-size:12px;color:#4e5968">상생준법 · 국내소부장1 · 국내소부장2(원자재/설비부품/인프라) · 협력사당 1건</div>'
        + review_note
        + _law_table(law)
        + _company_table("국내소부장1", companies.get("국내소부장1", []))
        + _company_table("국내소부장2", companies.get("국내소부장2", []))
        + "</div><!--/curated-->"
    )


# ── 직접 선정한 지난 주차 반영 (data/curated_weeks.json) ──────────────
CURATED_WEEKS_PATH = __import__("pathlib").Path(__file__).resolve().parent.parent / "data" / "curated_weeks.json"
CURATED_RE = re.compile(r"<!--curated-->.*?<!--/curated-->", re.S)
INSERT_MARKERS = ('<div style="margin:0 0 6px;font-size:14px"><b>이번 주 핵심', '<div style="margin:0 0 12px;font-size:13px">👉',
                  '<div style="border:1px solid #f0b9bd', "<h3")


def insert_curated(body: str, block: str) -> str:
    """뉴스레터 본문의 머리글 바로 아래에 선정 뉴스 블록을 넣는다 (이미 있으면 바꾼다)"""
    if CURATED_RE.search(body):
        return CURATED_RE.sub(lambda _: block, body, count=1)
    spots = [i for i in (body.find(m) for m in INSERT_MARKERS) if i > 0]
    i = min(spots) if spots else len(body)
    return body[:i] + block + body[i:]


def reviewed_week(key: str) -> dict | None:
    """재수집 시에도 같은 발행 주차의 검토본을 사용한다."""
    try:
        week = json.loads(CURATED_WEEKS_PATH.read_text(encoding="utf-8")).get(key)
    except (OSError, ValueError):
        return None
    return week if isinstance(week, dict) and week.get("reviewed") else None


def reviewed_headlines(week: dict) -> list:
    """주차 목록에 쓰는 요약도 검토된 선정 뉴스에서 고른다."""
    rows = week["국내소부장1"] + week["국내소부장2"]
    return [(r["company"], {"title": r.get("detail") or r["title"],
                            "link": r["link"], "cat2": r["label"]})
            for r in rows if r["link"]][:3]


def curated_week_html(week: dict) -> str:
    law = week["law"]
    companies = {
        sec: [{"gubun": r["gubun"], "label": r["label"], "company": r["company"],
               "article": r} for r in week[sec]]
        for sec in ("국내소부장1", "국내소부장2")
    }
    return build_curated_html(law, companies, datetime.fromisoformat(week["date"]),
                              reviewed_at=week.get("reviewed_at", ""))


def apply_curated_weeks() -> list:
    """data/curated_weeks.json 의 주차를 data/weeks/*.html 에 반영 → 반영한 주차 목록"""
    from src.site import WEEKS_DIR

    done = []
    for key, week in json.loads(CURATED_WEEKS_PATH.read_text(encoding="utf-8")).items():
        path = WEEKS_DIR / f"{key}.html"
        if path.exists():
            path.write_text(insert_curated(path.read_text(encoding="utf-8"), curated_week_html(week)), encoding="utf-8")
            done.append(key)
    return done


if __name__ == "__main__":  # python -m src.newsletter_curation → 지난 주차 반영 후 사이트 재생성
    from src import site

    from src import collection_quality

    print("반영:", apply_curated_weeks())
    site.rebuild_all()
    collection_quality.rebuild_page()  # 품질 화면의 '선정 뉴스 검토' 수치 갱신


def collect_law(asof: datetime | None = None, exclude: list | None = None) -> list:
    """상생준법 기사 수집 → 원문 링크로 바꾼 뒤 select_law 로 고른 목록"""
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timezone

    from src import gnews_decoder
    from src.newsletter_collector import BLOCKED_LINK_RE, _fetch_feed, get_clean_title, is_stale

    now = asof.astimezone(timezone.utc) if asof else datetime.now(timezone.utc)
    sources = law_sources(asof)
    with ThreadPoolExecutor(max_workers=8) as pool:
        feeds = list(pool.map(_fetch_feed, sources))
    articles, seen = [], set()
    for items in feeds:
        for item in items:
            title, link, pub = item.get("title"), item.get("link"), item.get("pub_date")
            if not title or not link or not pub or pub > now or (now - pub).days > FRESH_DAYS:
                continue
            clean = title.strip() if item.get("clean") else get_clean_title(title, link)
            if clean in seen:
                continue
            seen.add(clean)
            articles.append({"title": clean, "link": link, "source": item.get("source", ""), "pub_date": pub})
    for _ in range(3):  # 고른 기사만 원문 링크로 바꾸고, 못 바꾸거나 옛 기사이면 빼고 다시 고른다
        picked = select_law(articles, now, exclude)
        pending = [a for a in picked if "news.google.com" in a["link"]]
        if not pending:
            return picked
        mapping = gnews_decoder.decode_all(a["link"] for a in pending)
        bad = set()
        for a in pending:
            new = mapping.get(a["link"], a["link"])
            if "news.google.com" in new or BLOCKED_LINK_RE.search(new) or is_stale(a["title"], new, now):
                bad.add(a["title"])
            else:
                for b in articles:
                    if b["title"] == a["title"]:
                        b["link"] = new
        articles = [a for a in articles if a["title"] not in bad]
    return [a for a in select_law(articles, now, exclude) if "news.google.com" not in a["link"]]
