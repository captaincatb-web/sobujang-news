"""삼성전자·SK하이닉스 상생협력 뉴스 — 2026년 전체 수집

모니터링 대상: 삼성전자, SK하이닉스 (두 회사가 협력사·중소기업과 함께 한 상생협력 활동)
수집 사이트: Google News(국문·영문), 네이버 뉴스 API, 네이버 뉴스 웹 검색, 국내 언론사 RSS
수집 방식:
- 전체(backfill): 1월~이번 달을 월별 날짜 범위로 나눠 검색 (구글 뉴스 검색 1회 100건 한도를 피한다)
- 정기(weekly): 최근 14일 + 언론사 RSS
결과는 data/sangsaeng/<연도>.json 에 누적한다 (이미 모은 기사는 지우지 않는다).

사용: python -m src.sangsaeng_news [--backfill] [--year 2026] [--build-only]
"""
import argparse
import html
import json
import os
import re
import time
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

from src.config import ROOT_DIR

KST = timezone(timedelta(hours=9))
DATA_DIR = ROOT_DIR / "data" / "sangsaeng"

# ── 모니터링 대상 ──────────────────────────────────────────────
COMPANIES = {
    "삼성전자": {"terms": ["삼성전자"], "match": r"삼성|Samsung", "en": '"Samsung Electronics"'},  # 삼성 그룹·계열사도 모아 화면에서 삼성/삼성전자/DX/DS로 나눈다
    "SK하이닉스": {"terms": ["SK하이닉스"], "match": r"SK\s*하이닉스|하이닉스|SK hynix|SK Hynix", "en": '"SK hynix"'},
}

# ── 수집 키워드 (상생협력 활동) ────────────────────────────────
KEYWORDS = ["상생", "상생협력", "동반성장", "협력사", "상생펀드", "상생결제", "납품대금 조기지급", "기술지원",
            "스마트공장", "성과공유", "협력사 안전", "협력사 ESG", "협력사 채용", "중소기업 지원", "공급망 상생"]
EN_KEYWORDS = ['suppliers', '"win-win"', '"shared growth"', '"partner companies"', '"small and medium"']

# 검색 묶음: 구글 뉴스는 OR 검색이 되므로 키워드를 몇 묶음으로 나눠 회사명과 함께 검색한다
GOOGLE_GROUPS = [
    "상생 OR 상생협력 OR 동반성장",
    "협력사 지원 OR 협력사 상생 OR 협력회사",
    "상생펀드 OR 상생결제 OR 대금 조기지급 OR 물대",
    "기술지원 OR 스마트공장 OR 기술나눔 OR 특허 개방",
    "성과공유 OR 인센티브 OR 협력사 안전 OR 협력사 ESG OR 탄소중립 지원",
    "협력사 채용 OR 채용박람회 OR 협력사 교육 OR 아카데미",
]
# 회사명 그룹으로 안 잡히는 기사(‘삼성’, ‘하이닉스’만 쓴 제목, 행사·프로그램명 중심 제목)를 위한 추가 검색
PROGRAM_QUERIES = [
    "땡스풀 OR ThanksFULL", '"상생협력 DAY" OR "상생협력데이" OR "상생협력 데이"', "동반성장지수 (삼성 OR 하이닉스)",
    '"트리니티 팹" OR 트리니티팹 OR "Trinity Fab"', "무역금융 하이닉스 협력사", "채용박람회 (삼성 OR 하이닉스) 협력사",
    "파트너스데이 하이닉스", "도전보상제 OR \"도전 보상제\"", "EHS 협력사 삼성", "기술나눔 삼성",
    "납품대금 (삼성 OR 하이닉스)", "물대 조기 지급 삼성", "협력회사 삼성", "협력사 하이닉스", "협력사 삼성 반도체",
    '"2차 협력사" OR "3차 협력사" OR "2·3차 협력사" (삼성 OR 하이닉스)', "스마트공장 삼성 중소기업", "C랩 스타트업 삼성",
    "상생 하이닉스", "상생 삼성 반도체", "삼성 협력사", "삼성 상생", '"DS부문" 협력사', '"DS부문" 상생', '"DX부문" 협력사',
    '"DX부문" 상생', "삼성 반도체 협력사", "삼성전자 반도체 상생", "동반성장 하이닉스", "동반성장 삼성", "중소기업 지원 (삼성 OR 하이닉스)",
]
GOOGLE_CAP = 95  # 구글 뉴스 RSS는 검색 한 번에 최대 100건 → 이만큼 차면 기간을 반으로 나눠 다시 검색
NEWSROOM_TERMS = ["협력회사", "협력사", "상생", "동반성장", "중소기업", "스마트공장", "파트너"]

# 네이버는 OR 검색이 안 되므로 키워드를 하나씩
NAVER_QUERIES = ["상생", "상생협력", "동반성장", "협력사 지원", "상생펀드", "상생결제", "대금 조기지급",
                 "기술지원 협력사", "스마트공장", "성과공유", "협력사 안전", "협력사 ESG", "협력사 채용", "중소기업 상생"]

# 제목에 이 중 하나가 있어야 상생협력 기사로 본다
SANGSAENG_RE = re.compile(
    r"상생|동반\s*성장|협력\s*(?:사|회사|업체)|파트너사|중소\s*(?:기업|협력)|소부장\s*(?:기업|협력)|1차사|2차사|"
    r"조기\s*지급|물대|납품\s*대금|상생\s*(?:펀드|결제)|성과\s*공유|기술\s*(?:지원|나눔|이전)|특허\s*(?:개방|나눔|무상)|"
    r"스마트\s*공장|제조\s*혁신|win-win|shared growth|suppliers?|partner (?:firms|companies)|SMEs?",
    re.I)
# '협력사'만 걸린 기사(예: "삼성전자 협력사 ○○, 신제품 출시")는 빼고, 상생 활동 표현이 함께 있어야 한다
_PARTNER = r"(?:협력\s*(?:사|회사|업체)|파트너사|파트너스|하청|중소\s*(?:기업|협력사)|소부장\s*(?:기업|협력사)?|1차사|2차사|suppliers?|SMEs?)"
_ACTION = (r"(?:지원|돕|도움|함께|위해|감사|초청|교육|채용|안전|육성|키우|키운|키워|금융|대출|보증|펀드|자금|돈줄|기술|협약|협력|소통|간담회|"
           r"데이|DAY|Day|격려|상생|혁신|컨설팅|투자|동반|공유|나눔|개방|보상|원팀|생태계|강화|확대|수상|최우수|우수|선정|테스트|실증|팹|"
           r"R&D|AX|AI\s*전환|커피|선물|가족|시험장|장려금|인센티브|출연|푼다|돈\s*푼|헌신|신뢰|낮춘|낮춰|공동\s*구매|스마트\s*공장|Together|partnership|support|program|fund|guarantee|financ|help|aid|loan|pay|invest|cooperat|network|test)")
STRONG_RE = re.compile(
    r"상생|동반\s*성장|스마트\s*공장|트리니티|Trinity Fab|기술\s*나눔|특허.{0,15}무상|조기\s*지급|물대|납품\s*대금|성과\s*공유|win-win|shared growth|"
    r"(?:for|to|with|behind)\s+(?:[\w$.,-]+\s+){0,4}(?:suppliers|SMEs|partner (?:firms|companies))|"
    + _PARTNER + r".{0,40}" + _ACTION + "|" + _ACTION + r".{0,40}" + _PARTNER, re.I)
# 상생협력 활동이 아닌 기사 (주가·실적·노사 쟁의·채용 일반 등)
EXCLUDE_RE = re.compile(
    r"특징주|목표\s*주가|주가|시총|순매수|순매도|코스피|ETF|\[리스트\]|MVP\s*상위|밸류에이션|"
    r"파업|노조|노사|임금\s*(?:협상|교섭)|협상\s*결렬|성과급\s*(?:갈등|논란)|영업\s*익|영업이익|매출.{0,6}동반|가격\s*인상|점유율|수혜|"
    r"suppliers?\s+(?:rally|stocks?|shares)|race for|\bsell(?:off|s)?\b|\bstocks?\b|\bshares\b|traders|"
    r"부고|인사\]|\[인사|포토\]|\[포토|사진\]|날씨|운세", re.I)

# ── 활동 유형 분류 (위에서부터 먼저 맞는 것) ───────────────────
CATEGORIES = [
    ("갈등·비판", re.compile(r"파기|반발|규탄|촉구|차별|멸시|난감|눈물|투쟁|논란|비판|갑질|불공정|철회|과로|위협|사망|숨진|산재|중대재해", re.I)),
    ("금융지원", re.compile(r"상생\s*펀드|상생\s*결제|조기\s*지급|물대|납품\s*대금|무이자|저금리|저리|대출|금융|자금|돈줄|펀드|유동성|보증|"
                         r"\d[\d.,]*\s*(?:조|억|천억)[^…]{0,8}(?:지원|투입|푼|쏟|출연|규모)|(?:지원|투입)\s*\d[\d.,]*\s*(?:조|억)|"
                         r"협력\s*(?:사|업체).{0,10}\d[\d.,]*\s*(?:조|억)|상생\s*투자|guarantee|financ|credit|loan|\$\s*[\d.]+\s*(?:billion|bn|million|B\b)|대금\s*지원|Expands? Support|won", re.I)),
    ("동반성장 평가·포상", re.compile(r"동반\s*성장\s*지수|최우수|우수\s*(?:등급|협력|기업)|협력\s*(?:사|업체)\s*상|S\s*등급|평가\s*결과|공정\s*거래\s*협약\s*평가|동반위|수상|shared growth index|top rating", re.I)),
    ("스타트업·창업 육성", re.compile(r"스타트업|C랩|창업|벤처|start-?up", re.I)),
    ("기술·R&D 지원", re.compile(r"기술\s*(?:지원|나눔|이전|협력|개발|혁신|공유|로드맵|설명회)|공동\s*개발|특허|R&D|연구\s*개발|국산화|테스트베드|테스트\s*팹|"
                              r"실증|양산\s*(?:평가|검증)|실험실|팹|\bfab\b|개발비|fail|소부장|팹리스|신소재|과제|tech|test", re.I)),
    ("스마트공장·AI 전환", re.compile(r"스마트\s*(?:공장|팩토리)|제조\s*혁신|생산성|컨설팅|자동화|AX|AI\s*(?:전환|혁신)|Shift to AI|AI transformation|Manufacturing Innovation", re.I)),
    ("성과공유·인센티브", re.compile(r"성과\s*공유|인센티브|격려금|성과급|장려금|보상", re.I)),
    ("안전·환경·ESG", re.compile(r"안전|ESG|탄소|온실가스|RE100|재생\s*에너지|환경|공급망\s*실사|인권", re.I)),
    ("인력·교육·채용", re.compile(r"채용|박람회|교육|아카데미|인력|일자리|인재|훈련|취업|면접", re.I)),
    ("지역·사회 상생", re.compile(r"지역|소상공인|상품권|상생\s*마켓|농특산물|농사랑|골목|상권|소비|복지|어르신|시니어|농어촌|해피에이징|도시\s*숲|특례시|[가-힣]{1,3}시[-·와]|"
                               r"이천|청주|용인|여주|원삼|주민|학부모|농민|기부|나눔|봉사|사회\s*공헌|전통\s*시장|청년", re.I)),
    ("협약·소통·행사", re.compile(r"협약|MOU|맞손|손잡|간담회|데이|DAY|Day|소통|협의회|총회|워크숍|세미나|포럼|방문|감사|초청|가족|행사|파트너스|축제|"
                               r"원팀|결속|다짐|선언|약속|전략\s*(?:제시|공유)|커피|선물|partner|teams? with", re.I)),
]
OTHER = "기타 상생"

SOURCE_LABELS = {"google": "Google News", "google_en": "Google News 영문", "naver": "네이버 뉴스 API",
                 "naver_web": "네이버 웹 검색", "rss": "국내 언론사 RSS", "newsroom": "기업 공식 뉴스룸", "newsroom_search": "뉴스룸 검색"}


# ── 판정·분류 ────────────────────────────────────────────────
NEWSROOMS = {"삼성전자": ("https://news.samsung.com/kr/feed", "news.samsung.com/kr"),
             "SK하이닉스": ("https://news.skhynix.co.kr/feed/", "news.skhynix.co.kr")}


def companies_in(title: str) -> list:
    return [c for c, v in COMPANIES.items() if re.search(v["match"], title, re.I)]


def classify(title: str) -> str:
    for name, rx in CATEGORIES:
        if rx.search(title):
            return name
    return OTHER


def keep(title: str) -> bool:
    """두 회사 중 하나가 제목에 있고, 상생협력 표현이 있으며, 주가·쟁의 등이 아닌 기사"""
    return bool(title and companies_in(title) and SANGSAENG_RE.search(title) and STRONG_RE.search(title)
                and not EXCLUDE_RE.search(title))


def company_tag(title: str) -> str:
    cos = companies_in(title)
    return "공동" if len(cos) > 1 else (cos[0] if cos else "")


# ── 소스 목록 ────────────────────────────────────────────────
def month_ranges(year: int, today: date) -> list:
    out = []
    for m in range(1, 13):
        start = date(year, m, 1)
        if start > today:
            break
        end = date(year, m, monthrange(year, m)[1])
        out.append((start, min(end, today)))
    return out


def half_month_ranges(year: int, today: date) -> list:
    """구글 뉴스는 검색 1회 결과가 100건으로 묶여 반 달씩 나눠 검색한다"""
    out = []
    for start, end in month_ranges(year, today):
        mid = start.replace(day=15)
        out.append((start, min(mid, end)))
        if mid < end:
            out.append((mid + timedelta(days=1), end))
    return out


def google_range_url(query: str, start: date, end: date, lang: str = "ko") -> str:
    q = f"{query} after:{start - timedelta(days=1):%Y-%m-%d} before:{end + timedelta(days=1):%Y-%m-%d}"
    hl = "hl=en-US&gl=US&ceid=US:en" if lang == "en" else "hl=ko&gl=KR&ceid=KR:ko"
    return f"https://news.google.com/rss/search?q={quote(q)}&{hl}"


def build_sources(year: int, today: date, backfill: bool, naver_only: bool = False) -> list:
    ranges = month_ranges(year, today) if backfill else [(max(date(year, 1, 1), today - timedelta(days=14)), today)]
    sources = []
    for co, v in COMPANIES.items():
        for start, end in ranges:
            if not naver_only:
                for grp in GOOGLE_GROUPS:
                    sources.append({"kind": "google", "q": f'"{v["terms"][0]}" ({grp})', "start": start, "end": end})
                en_q = f'{v["en"]} (' + " OR ".join(EN_KEYWORDS) + ")"
                sources.append({"kind": "google_en", "q": en_q, "start": start, "end": end, "lang": "en"})
            if naver_only or not backfill:
                for q in NAVER_QUERIES:  # 웹 검색은 간격을 두고 차례로, 기간 지정·2페이지까지
                    for page in range(2 if backfill else 1):
                        sources.append({"kind": "naver_web", "term": f"{v['terms'][0]} {q}", "start": start, "end": end, "page": page})
        if os.environ.get("NAVER_CLIENT_ID") and not naver_only:
            for q in NAVER_QUERIES:
                sources.append({"kind": "naver", "query": f"{v['terms'][0]} {q}", "pages": 10 if backfill else 1})
    if naver_only:
        return sources
    for start, end in ranges:
        for q in PROGRAM_QUERIES:
            sources.append({"kind": "google", "q": q, "start": start, "end": end})
    for co, (feed, host) in ({} if os.environ.get("SANGSAENG_NO_NEWSROOM") else NEWSROOMS).items():  # 공식 뉴스룸: 최신 피드 + 검색 피드(페이지) + 구글 site: 검색
        sources.append({"kind": "newsroom", "url": feed, "co": co})
        for t in NEWSROOM_TERMS:
            sources.append({"kind": "newsroom_search", "co": co, "feed": feed, "term": t, "year": year, "pages": 15 if backfill else 2})
        for start, end in ranges:
            sources.append({"kind": "newsroom", "co": co, "q": f"site:{host} (협력사 OR 협력회사 OR 상생 OR 동반성장 OR 중소기업 OR 파트너)", "start": start, "end": end})
    from src.news_source_catalog import KOREAN_INDUSTRY_RSS
    for _name, url in KOREAN_INDUSTRY_RSS:
        sources.append({"kind": "rss", "url": url})
    return sources


# ── 조회 ─────────────────────────────────────────────────────
def _fetch_rss(url: str) -> list:
    import feedparser
    import requests

    from src.newsletter_collector import _entry_pub_date, _entry_source, rss_request_headers

    try:
        resp = requests.get(url, headers=rss_request_headers(url), timeout=20)
        if resp.status_code != 200:
            return [{"error": f"HTTP {resp.status_code}"}]
        parsed = feedparser.parse(resp.content)
    except requests.RequestException as e:
        return [{"error": type(e).__name__}]
    return [{"title": e.get("title"), "link": e.get("link"), "pub_date": _entry_pub_date(e), "source": _entry_source(e, e.get("link") or "")}
            for e in parsed.entries]


def _fetch_naver_api(query: str, pages: int, year: int) -> list:
    import requests

    from src.newsletter_collector import NAVER_NEWS_URL, _press_from_link

    headers = {"X-Naver-Client-Id": os.environ.get("NAVER_CLIENT_ID", ""), "X-Naver-Client-Secret": os.environ.get("NAVER_CLIENT_SECRET", "")}
    out = []
    for p in range(pages):  # 네이버 API는 start 최대 1000
        try:
            resp = requests.get(NAVER_NEWS_URL, headers=headers, params={"query": query, "display": 100, "start": 1 + p * 100, "sort": "date"}, timeout=20)
            resp.raise_for_status()
            items = resp.json().get("items", [])
        except (requests.RequestException, ValueError) as e:
            return out + [{"error": type(e).__name__}]
        older = False
        for it in items:
            try:
                pub = parsedate_to_datetime(it["pubDate"])
            except (KeyError, TypeError, ValueError):
                continue
            if pub.year < year:
                older = True
                continue
            link = it.get("originallink") or it.get("link")
            out.append({"title": html.unescape(re.sub(r"</?b>", "", it.get("title", ""))), "link": link, "pub_date": pub, "source": _press_from_link(link or "")})
        if older or len(items) < 100:
            break
    return out


_NAVER_STRIKES = [0]


def _fetch_naver_web(term: str, start: date, end: date, page: int = 0) -> list:
    import requests

    from src.news_sources import BROWSER_HEADERS, NAVER_HOSTS, _naver_pacer, parse_naver_news

    url, where = NAVER_HOSTS[0]
    _naver_pacer.interval = max(_naver_pacer.interval, float(os.environ.get("SANGSAENG_NAVER_INTERVAL", "2.5")))
    if url in _naver_pacer.blocked:
        return [{"error": "차단"}]
    _naver_pacer.wait()
    params = {"where": where, "query": term, "sort": "1", "pd": "3",
              "ds": f"{start:%Y.%m.%d}", "de": f"{end:%Y.%m.%d}", "nso": f"so:dd,p:from{start:%Y%m%d}to{end:%Y%m%d}", "start": 1 + page * 15}
    try:
        resp = requests.get(url, params=params, headers=BROWSER_HEADERS, timeout=20)
    except requests.RequestException as e:
        return [{"error": type(e).__name__}]
    if resp.status_code in (403, 429):  # 잠시 쉬었다가 한 번 더, 연속 3번이면 이번 실행에서는 멈춤
        _NAVER_STRIKES[0] += 1
        if _NAVER_STRIKES[0] >= 3:
            _naver_pacer.blocked.add(url)
            return [{"error": f"HTTP {resp.status_code}"}]
        time.sleep(90)
        return _fetch_naver_web(term, start, end, page)
    _NAVER_STRIKES[0] = 0
    return parse_naver_news(resp.text, datetime.now(timezone.utc)) if resp.status_code == 200 else [{"error": f"HTTP {resp.status_code}"}]


def _fetch_google(q: str, start: date, end: date, lang: str = "ko", depth: int = 0) -> tuple:
    """결과가 상한(100건)에 닿으면 기간을 반으로 나눠 다시 검색 → (기사, 실제 검색 횟수)"""
    items = _fetch_rss(google_range_url(q, start, end, lang))
    n = 1
    ok = [x for x in items if not x.get("error")]
    if len(ok) >= GOOGLE_CAP and start < end and depth < 6:
        mid = start + (end - start) // 2
        a, na = _fetch_google(q, start, mid, lang, depth + 1)
        b, nb = _fetch_google(q, mid + timedelta(days=1), end, lang, depth + 1)
        return items + a + b, n + na + nb
    return items, n


def _fetch_newsroom_search(feed: str, term: str, year: int, pages: int) -> list:
    """뉴스룸(워드프레스) 검색 피드를 페이지마다 읽는다. 그 해보다 오래된 글이 나오면 멈춘다"""
    out = []
    sep = "&" if "?" in feed else "?"
    for p in range(1, pages + 1):
        items = _fetch_rss(f"{feed}{sep}s={quote(term)}&paged={p}")
        ok = [x for x in items if not x.get("error")]
        out += items
        if not ok or all(x.get("pub_date") and x["pub_date"].year < year for x in ok):
            break
    return out


def fetch(source: dict, year: int) -> list:
    k = source["kind"]
    if "q" in source:
        items, n = _fetch_google(source["q"], source["start"], source["end"], source.get("lang", "ko"))
        source["_n"] = n
        return items
    if k == "newsroom_search":
        return _fetch_newsroom_search(source["feed"], source["term"], source["year"], source["pages"])
    if k == "naver":
        return _fetch_naver_api(source["query"], source["pages"], year)
    if k == "naver_web":
        return _fetch_naver_web(source["term"], source["start"], source["end"], source.get("page", 0))
    return _fetch_rss(source["url"])


# ── 정리·누적 ────────────────────────────────────────────────
def _link_key(link: str) -> str:
    s = re.sub(r"#.*$", "", (link or "").strip())
    s = re.sub(r"([?&])utm_[^&]*&?", r"\1", s).rstrip("?&")
    return s.rstrip("/").lower()


def _norm_title(t: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣]", "", t or "").lower()


def normalize(item: dict, kind: str, year: int) -> dict | None:
    from src.newsletter_collector import get_clean_title

    if item.get("error") or not item.get("title") or not item.get("pub_date"):
        return None
    title = get_clean_title(html.unescape(item["title"]), item.get("link") or "")
    d = item["pub_date"].astimezone(KST).date()
    off = official_of({"link": item.get("link") or "", "press": item.get("source") or ""}) or (kind in ("newsroom", "newsroom_search") and item.get("co"))
    if d.year != year:
        return None
    if off:
        if not (keep(title) or (STRONG_RE.search(title) and not EXCLUDE_RE.search(title))):
            return None
        co = company_tag(title) if companies_in(title) else off
    elif keep(title):
        co = company_tag(title)
    else:
        return None
    return {"d": d.isoformat(), "co": co, "cat": classify(title), "title": title,
            "link": item.get("link") or "", "press": item.get("source") or "", "src": kind}


PRESS_ALIAS = {"chosunbiz": "조선비즈", "조선비즈": "조선비즈", "매경": "매일경제", "mk": "매일경제", "연합뉴스": "연합뉴스", "yna": "연합뉴스",
               "yonhap": "연합뉴스", "yonhapnewsagency": "연합뉴스", "theelec": "디일렉", "디일렉": "디일렉", "the elec": "디일렉",
               "thekoreaherald": "코리아헤럴드", "koreaherald": "코리아헤럴드", "thekoreatimes": "코리아타임스", "koreajoongangdaily": "코리아중앙데일리",
               "businesskorea": "비즈니스코리아", "zdnetkorea": "지디넷코리아", "지디넷코리아": "지디넷코리아"}
OFFICIAL_HOSTS = {"news.samsung.com": "삼성전자", "semiconductor.samsung.com": "삼성전자", "news.skhynix.co.kr": "SK하이닉스", "news.skhynix.com": "SK하이닉스"}
OFFICIAL_PRESS = {"skhynix": "SK하이닉스", "sk하이닉스뉴스룸": "SK하이닉스", "samsungnewsroom": "삼성전자", "삼성전자뉴스룸": "삼성전자",
                  "samsungglobalnewsroom": "삼성전자", "samsungsemiconductor": "삼성전자", "samsungnewsroomkorea": "삼성전자"}
WIRE_PRESS = {"연합뉴스", "뉴시스", "뉴스1", "연합인포맥스", "연합뉴스tv"}


def press_key(press: str) -> str:
    k = re.sub(r"[^0-9a-z가-힣]", "", (press or "").lower())
    k = re.sub(r"(korea)?electronicsindustrymedia$", "", k)
    return re.sub(r"[^0-9a-z가-힣]", "", PRESS_ALIAS.get(k, PRESS_ALIAS.get((press or "").strip().lower(), k)).lower())


def press_name(press: str) -> str:
    k = re.sub(r"[^0-9a-z가-힣]", "", (press or "").lower())
    k = re.sub(r"(korea)?electronicsindustrymedia$", "", k)
    return PRESS_ALIAS.get(k) or PRESS_ALIAS.get((press or "").strip().lower()) or re.sub(r",.*$", "", (press or "").strip())


def official_of(row: dict) -> str:
    """기업 공식 뉴스룸 게시물이면 그 회사, 아니면 ''"""
    host = re.sub(r"^https?://", "", row.get("link") or "").split("/")[0].lower().removeprefix("www.")
    if host in OFFICIAL_HOSTS:
        return OFFICIAL_HOSTS[host]
    return OFFICIAL_PRESS.get(re.sub(r"[^0-9a-z가-힣]", "", (row.get("press") or "").lower()), "")


def merge(old: list, new: list) -> list:
    """같은 기사만 하나로 합친다: 링크가 같거나, 같은 언론사의 같은(거의 같은) 제목(검색 채널 중복·수정 재게시).
    다른 언론사가 같은 보도자료를 받아 쓴 기사는 각각 남긴다 (자동 삭제 없음)"""
    from src.newsletter_collector import similarity

    out, by_link, by_title = [], {}, {}
    for r in old + new:
        lk, pk, tk = _link_key(r["link"]), press_key(r.get("press")), _norm_title(r["title"])
        hit = by_link.get(lk) if lk and "news.google.com" not in lk else None
        hit = hit or by_title.get((pk, tk))
        if hit is None and pk:  # 같은 언론사, ±2일, 거의 같은 제목 → 수정·재게시
            for o in out[-600:]:
                if press_key(o.get("press")) == pk and abs((date.fromisoformat(o["d"]) - date.fromisoformat(r["d"])).days) <= 2 \
                        and similarity(o["title"], r["title"], r["co"]) >= 0.85:
                    hit = o
                    break
        if hit is not None:
            hit["srcs"] = sorted(set(hit.get("srcs") or [hit["src"]]) | set(r.get("srcs") or [r["src"]]))
            if hit["link"].startswith("https://news.google.com") and not r["link"].startswith("https://news.google.com"):
                hit["link"] = r["link"]
                by_link[_link_key(r["link"])] = hit
            continue
        r = dict(r, press=press_name(r.get("press")), srcs=sorted(set(r.get("srcs") or [r["src"]])))
        out.append(r)
        if lk:
            by_link[lk] = r
        by_title[(pk, tk)] = r
    out.sort(key=lambda r: (r["d"], r["title"]), reverse=True)
    return out


def collect(year: int, backfill: bool, today: date | None = None, naver_only: bool = False) -> dict:
    today = today or datetime.now(KST).date()
    sources = build_sources(year, today, backfill, naver_only)
    stats = {k: {"queries": 0, "raw": 0, "kept": 0, "errors": 0} for k in SOURCE_LABELS}
    new = []

    def run(s):
        return s, fetch(s, year)

    seq = [s for s in sources if s["kind"] == "naver_web"]  # 네이버 웹 검색은 간격을 두고 차례로
    par = [s for s in sources if s["kind"] != "naver_web"]
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(run, par))
    results += [run(s) for s in seq]
    for s, items in results:
        st = stats[s["kind"]]
        st["queries"] += s.get("_n", 1)
        for it in items:
            if it.get("error"):
                st["errors"] += 1
                continue
            st["raw"] += 1
            row = normalize(dict(it, co=s.get("co")), s["kind"], year)
            if row:
                st["kept"] += 1
                new.append(row)
    # 구글 뉴스 링크는 원문 주소로 바꾼다 (실패하면 그대로)
    try:
        from src.gnews_decoder import decode_all

        gl = [r["link"] for r in new if "news.google.com" in r["link"]]
        if gl:
            m = decode_all(gl)
            for r in new:
                r["link"] = m.get(r["link"], r["link"])
    except Exception as e:  # noqa: BLE001 — 링크 변환은 부가 기능
        print(f"[sangsaeng] 구글 링크 변환 생략: {e}")
    return {"rows": new, "stats": stats, "sources": len(sources)}


def data_path(year: int):
    return DATA_DIR / f"{year}.json"


def load(year: int) -> dict:
    try:
        return json.loads(data_path(year).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"year": year, "rows": [], "runs": []}


def save(year: int, data: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    data_path(year).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="삼성전자·SK하이닉스 상생협력 뉴스 수집")
    ap.add_argument("--year", type=int, default=datetime.now(KST).year)
    ap.add_argument("--backfill", action="store_true", help="1월부터 이번 달까지 월별로 전체 수집")
    ap.add_argument("--naver", action="store_true", help="네이버 웹 검색만 1월부터 천천히(차단 회피) 보강")
    ap.add_argument("--no-newsroom", action="store_true", help="기업 뉴스룸은 빼고 언론 기사만 수집")
    ap.add_argument("--build-only", action="store_true", help="수집 없이 화면만 다시 만든다")
    a = ap.parse_args()
    data = load(a.year)
    # 판정·분류 기준을 고치면 이미 모은 기사에도 다시 적용한다 (상생협력 기사가 아니게 된 것은 뺀다)
    data["rows"] = [dict(r, cat=classify(r["title"]), press=press_name(r.get("press")),
                         co=company_tag(r["title"]) if companies_in(r["title"]) else (official_of(r) or r["co"]))
                    for r in data.get("rows", []) if keep(r["title"]) or (official_of(r) and STRONG_RE.search(r["title"]))]
    if a.no_newsroom:
        os.environ["SANGSAENG_NO_NEWSROOM"] = "1"
    if not a.build_only:
        res = collect(a.year, a.backfill or a.naver, naver_only=a.naver)
        before = len(data["rows"])
        data["rows"] = merge(data["rows"], res["rows"])
        now = datetime.now(KST)
        data["updated"] = now.isoformat(timespec="minutes")
        data["runs"] = (data.get("runs") or [])[-19:] + [{
            "at": now.isoformat(timespec="minutes"), "mode": "naver" if a.naver else (("press" if a.no_newsroom else "backfill") if a.backfill else "weekly"), "sources": res["sources"],
            "added": len(data["rows"]) - before, "stats": res["stats"]}]
        save(a.year, data)
        print(f"[sangsaeng] {a.year}: {before} → {len(data['rows'])}건 (+{len(data['rows']) - before})")
        for k, st in res["stats"].items():
            print(f"  {SOURCE_LABELS[k]}: 검색 {st['queries']} · 원본 {st['raw']} · 채택 {st['kept']} · 오류 {st['errors']}")
    from src import sangsaeng_page, site

    sangsaeng_page.build(site._layout, a.year)


if __name__ == "__main__":
    main()
