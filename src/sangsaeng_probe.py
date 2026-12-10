"""수집 채널 점검(진단용): 응답 코드·건수·HTML 구조 일부를 로그로 남긴다. 데이터는 저장하지 않는다."""
import re
from urllib.parse import quote

import requests

from src.news_sources import BROWSER_HEADERS

Q = "SK하이닉스 협력사"
URLS = [
    ("daum", f"https://search.daum.net/search?w=news&q={quote(Q)}&sd=20260101000000&ed=20260131235959&period=u&sort=recency&p=1"),
    ("daum_p2", f"https://search.daum.net/search?w=news&q={quote(Q)}&sd=20261001000000&ed=20261031235959&period=u&sort=recency&p=2"),
    ("bing_rss", f"https://www.bing.com/news/search?q={quote(Q)}&format=rss&count=100"),
    ("sec_feed_s", f"https://news.samsung.com/kr/feed?s={quote('협력회사')}&paged=2"),
    ("sec_search", f"https://news.samsung.com/kr/?s={quote('협력회사')}"),
    ("skh_feed_s", f"https://news.skhynix.co.kr/feed/?s={quote('협력사')}&paged=2"),
    ("gnews_week", "https://news.google.com/rss/search?q=" + quote('"SK하이닉스" 협력사 after:2026-10-15 before:2026-10-22') + "&hl=ko&gl=KR&ceid=KR:ko"),
    ("gnews_year", "https://news.google.com/rss/search?q=" + quote('"삼성전자" 협력사 after:2026-01-01 before:2026-01-31') + "&hl=ko&gl=KR&ceid=KR:ko"),
    ("naver_web", f"https://search.naver.com/search.naver?where=news&query={quote(Q)}&sort=1&pd=3&ds=2026.01.01&de=2026.01.31&nso=so:dd,p:from20260101to20260131&start=1"),
]


def main():
    for name, url in URLS:
        try:
            r = requests.get(url, headers=BROWSER_HEADERS, timeout=25)
        except requests.RequestException as e:
            print(f"### {name} ERROR {type(e).__name__}")
            continue
        t = r.text
        print(f"### {name} {r.status_code} {r.headers.get('content-type')} len={len(t)} items={t.count('<item>')} links={t.count('<a ')}")
        for m in list(re.finditer(r"협력", t))[:3]:
            s = t[max(0, m.start() - 500): m.start() + 200]
            print("  ..." + re.sub(r"\s+", " ", s) + "...")
        if "<item>" in t:
            for x in re.findall(r"<item>.*?<title>(.*?)</title>.*?<pubDate>(.*?)</pubDate>", t, re.S)[:3]:
                print("  item:", x)


if __name__ == "__main__":
    main()
