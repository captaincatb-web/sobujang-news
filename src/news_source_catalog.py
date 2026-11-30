"""추가 뉴스 RSS/Atom 목록.

기존 포털/공시 검색의 보조 소스. 기사 제목에 등록 기업이 확인된 항목만
기존 회사별 필터·중복 제거·AI 검증을 거친다. 유료 기사 본문은 수집하지 않는다.

URL 참고:
- 국내 RSS: 한국경제, 조선비즈, 연합뉴스, 파이낸셜뉴스, 아시아경제, 이데일리, 머니투데이, 뉴시스, 디지털투데이, 톱스타뉴스, 핀포인트뉴스, 한국증권신문
- 해외 RSS: Semiconductor Engineering, EE Times, SemiWiki, SemiAnalysis
- 2026-11-02 검증: SemiWiki는 기본 UA에서 403, Chrome UA에서는 정상; Applied Materials 공식 RSS는 403으로 비활성화
RSS 제공·접속 정책은 변경될 수 있어 실행 시 상태를 별도로 기록한다.
"""

KOREAN_INDUSTRY_RSS = [
    ("한국경제", "https://www.hankyung.com/feed/all-news"),
    ("조선비즈", "https://biz.chosun.com/arc/outboundfeeds/rss/?outputType=xml"),
    ("연합뉴스 경제", "https://www.yna.co.kr/rss/economy.xml"),
    ("파이낸셜뉴스", "https://www.fnnews.com/rss/r20/fn_realnews_all.xml"),
    ("아시아경제", "https://www.asiae.co.kr/rss/all.htm"),
    # 2026-11-30 보강: 공시·수주 단신과 소부장 기업 기사가 많은 매체 (접속 상태는 수집 품질 화면에 기록)
    ("이데일리", "http://rss.edaily.co.kr/edaily_news.xml"),
    ("머니투데이", "https://rss.mt.co.kr/mt_news.xml"),
    ("뉴시스 경제", "https://newsis.com/RSS/economy.xml"),
    ("디지털투데이", "https://www.digitaltoday.co.kr/rss/allArticle.xml"),
    ("톱스타뉴스", "https://www.topstarnews.net/rss/allArticle.xml"),
    ("핀포인트뉴스", "https://www.pinpointnews.co.kr/rss/allArticle.xml"),
    ("한국증권신문", "https://www.ksdaily.co.kr/rss/allArticle.xml"),
]

GLOBAL_SEMICON_RSS = [
    ("Semiconductor Engineering", "https://semiengineering.com/feed/"),
    ("EE Times", "https://www.eetimes.com/feed/"),
    ("SemiWiki", "https://semiwiki.com/feed/"),
    ("SemiAnalysis", "https://newsletter.semianalysis.com/feed"),
]

# 가동 결과를 확인한 뒤 변경할 수 있도록 출처명·URL을 함께 관리.
ADDITIONAL_RSS_URLS = [url for _name, url in KOREAN_INDUSTRY_RSS + GLOBAL_SEMICON_RSS]
GLOBAL_RSS_URLS = frozenset(url for _name, url in GLOBAL_SEMICON_RSS)

# 공식 기업/IR 발표. 공식 피드로 확인한 기업은 제목에 법인명이 없어도
# 해당 기업의 공시·발표로 귀속한다 (언론 보도와 달리 신뢰 가능한 출처).
# Applied Materials 공식 RSS는 2026-11-02 GitHub Actions에서 403.
# 확인 전에는 활성 요청 목록에서 제외한다. 기존 Google News 검색은 유지된다.
DISABLED_OFFICIAL_RSS = [
    ("Applied Materials IR", "https://ir.appliedmaterials.com/rss/news-releases.xml", "어플라이드머티어리얼즈"),
]
COMPANY_OFFICIAL_RSS = [
    ("Lam Research IR", "https://investor.lamresearch.com/index.php?pagetemplate=rss&s=43", "램리서치"),
    ("Samsung Semiconductor Newsroom", "https://news.samsung.com/global/category/products/semiconductors/feed", ""),
]
