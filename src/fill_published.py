"""검토된 선정 뉴스(data/curated_weeks.json) 중 날짜(published)가 빠진 기사를 채운다.
원문 주소 속 날짜 → 원문 페이지의 발행 시각(meta article:published_time, JSON-LD datePublished 등) 순.
확인하지 못하면 비워 둔다(지어내지 않음). 사용: python -m src.fill_published"""
import json
import re
from datetime import date, timedelta

import requests

from src.newsletter_curation import CURATED_WEEKS_PATH, url_date

META_RES = [
    re.compile(r'<meta[^>]+(?:property|name|itemprop)=["\'](?:article:published_time|og:article:published_time|pubdate|publishdate|datePublished|article.published|dable:published_time)["\'][^>]+content=["\'](20\d\d-\d\d-\d\d)', re.I),
    re.compile(r'<meta[^>]+content=["\'](20\d\d-\d\d-\d\d)[^"\']*["\'][^>]+(?:property|name|itemprop)=["\'](?:article:published_time|datePublished|pubdate)', re.I),
    re.compile(r'"datePublished"\s*:\s*"(20\d\d-\d\d-\d\d)'),
    re.compile(r'data-date-time=["\'](20\d\d-\d\d-\d\d)'),  # 네이버 뉴스 '입력' 시각
]


def page_date(link: str) -> str:
    try:
        r = requests.get(link, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        r.encoding = r.apparent_encoding or r.encoding
        html = r.text[:300000]
    except requests.RequestException:
        return ""
    for rx in META_RES:
        if m := rx.search(html):
            return m.group(1)
    return ""


def main() -> None:
    data = json.loads(CURATED_WEEKS_PATH.read_text(encoding="utf-8"))
    filled = missing = 0
    for key, week in data.items():
        for sec in ("law", "국내소부장1", "국내소부장2"):
            for a in week.get(sec, []):
                if a.get("published") or not a.get("link"):
                    continue
                day = url_date(a["link"]) or page_date(a["link"])
                lo = (date.fromisoformat(key) - timedelta(days=30)).isoformat()
                if day and lo <= day <= key:  # 발행일 이후이거나 한 달보다 오래된 날짜는 믿지 않는다
                    a["published"] = day
                    filled += 1
                else:
                    missing += 1
    CURATED_WEEKS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"날짜 채움 {filled}건 / 확인 못함 {missing}건")


if __name__ == "__main__":
    main()
