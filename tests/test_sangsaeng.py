"""상생협력 뉴스 수집: 판정·분류·중복 병합"""
from src import sangsaeng_news as sn


def test_keep_and_company():
    assert sn.keep("삼성전자, 협력사에 상생펀드 1조 지원")
    assert sn.company_tag("SK하이닉스, 협력사 안전 교육 강화") == "SK하이닉스"
    assert sn.company_tag("삼성전자·SK하이닉스, 소부장 협력사와 동반성장 협약") == "공동"
    assert sn.keep("Samsung Electronics expands support for suppliers")
    assert not sn.keep("삼성전자 주가, 협력사 기대에 상승")          # 주가 기사
    assert not sn.keep("SK하이닉스, HBM4 양산 돌입")                 # 상생 표현 없음
    assert not sn.keep("LG전자, 협력사 상생펀드 확대")               # 대상 회사 아님
    assert not sn.keep("[리스트] MVP 상위 20선...삼성전자 협력사 등")


def test_classify():
    assert sn.classify("삼성전자, 명절 앞두고 협력사 물대 1조 조기 지급") == "금융지원"
    assert sn.classify("SK하이닉스, 동반성장지수 최우수 등급") == "동반성장 평가·포상"
    assert sn.classify("삼성전자, 중소기업 스마트공장 구축 지원") == "스마트공장·AI 전환"
    assert sn.classify("SK하이닉스, 협력사와 기술 협력 확대") == "기술·R&D 지원"
    assert sn.classify("삼성전자, 협력사 채용박람회 개최") == "인력·교육·채용"
    assert sn.classify("SK하이닉스, 협력사에 생산성 격려금 지급") in ("성과공유·인센티브", "스마트공장·AI 전환")


def test_merge_keeps_each_outlet_but_drops_channel_duplicates():
    a = {"d": "2026-03-02", "co": "삼성전자", "cat": "금융지원", "title": "삼성전자, 협력사 물대 조기 지급", "link": "https://a.kr/view?idxno=1", "press": "A", "src": "google"}
    a2 = dict(a, src="naver")                                                            # 같은 기사, 다른 채널
    a3 = dict(a, d="2026-03-03", title="삼성전자, 협력사 물대 조기 지급 (종합)", link="https://a.kr/view?idxno=9", src="rss")  # 같은 매체 재게시
    b = dict(a, link="https://b.kr/1", press="B", src="naver")                           # 같은 보도자료, 다른 매체 → 별개 기사
    d = dict(a, link="https://a.kr/view?idxno=2", title="삼성전자, 협력사 안전 교육", cat="안전·환경·ESG")  # 같은 매체 다른 기사
    out = sn.merge([a], [a2, a3, b, d])
    assert len(out) == 3
    first = [r for r in out if r["press"] == "A" and "물대" in r["title"]][0]
    assert set(first["srcs"]) == {"google", "naver", "rss"}


def test_press_alias_and_official():
    assert sn.press_name("THE ELEC, Korea Electronics Industry Media") == "디일렉"
    assert sn.press_name("Chosunbiz") == "조선비즈"
    assert sn.official_of({"link": "https://news.skhynix.co.kr/post/x", "press": ""}) == "SK하이닉스"
    assert sn.official_of({"link": "https://x.kr", "press": "SK hynix"}) == "SK하이닉스"


def test_month_ranges():
    from datetime import date
    r = sn.month_ranges(2026, date(2026, 3, 15))
    assert r[0] == (date(2026, 1, 1), date(2026, 1, 31)) and r[-1] == (date(2026, 3, 1), date(2026, 3, 15)) and len(r) == 3


def test_strong_filter_cases():
    assert sn.keep("SK하이닉스, 협력사 자금 부담 낮춰…납품대금지원펀드 2배 확대")
    assert sn.keep("SK Hynix eyes $1.05B investment to support chip suppliers")
    assert not sn.keep("삼성전자, 매출·영업익 동반 성장…3분기 영업익 107조")
    assert not sn.keep("SK Hynix taps TSMC, Japanese suppliers in race for custom HBM")
    assert sn.classify("충남경제진흥원·삼성전자, 농특산물 상생마켓") == "지역·사회 상생"


def test_google_adaptive_split(monkeypatch):
    from datetime import date
    calls = []

    def fake(url):
        from urllib.parse import unquote
        url = unquote(url)
        calls.append(url)
        n = 100 if "after:2026-09-30" in url and "before:2026-11-01" in url else 10
        return [{"title": "t", "link": "l", "pub_date": None}] * n
    monkeypatch.setattr(sn, "_fetch_rss", fake)
    items, n = sn._fetch_google("q", date(2026, 10, 1), date(2026, 10, 31))
    assert n == 3 and len(items) == 120
