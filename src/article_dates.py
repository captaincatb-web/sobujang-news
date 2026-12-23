"""표시할 기사의 게재일 바로잡기.

수집 소스가 주는 날짜가 실제보다 늦은 경우가 있다.
- 구글 뉴스: 옛 기사를 다시 색인하면서 새 날짜로 내보낸다 (2026-12-24호: 11/2 기사가 12/21로 표시)
- 네이버 검색: '1주 전'은 7~13일 전인데 7일 전으로 환산된다
→ 원문 페이지의 게재일, 지난 호에 같은 주소로 실었던 날짜 중 더 이른 날로 고친다. 확인하지 못하면 그대로 둔다.
"""
import html
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

from src.config import ROOT_DIR
from src.fill_published import page_date
from src.history import KST
from src.newsletter_collector import is_dart_link
from src.newsletter_config import MAX_AGE_DAYS

WEEKS_DIR = ROOT_DIR / "data" / "weeks"
SHOWN_RE = re.compile(r'<a href="([^"]+)"[^>]*>(?:(?!</a>).)*</a>(?:(?!<a |</div>).){0,260}?· (\d\d)-(\d\d)', re.S)


def _key(link: str) -> str:
    return re.sub(r"^https?://", "", (link or "").split("#")[0]).rstrip("/")


def past_dates(before: date, weeks_dir=None, weeks: int = 12) -> dict:
    """before 이전 weeks 주 동안 발행한 본문에서 {기사 주소: 가장 이른 표시 날짜}"""
    out = {}
    for path in (weeks_dir or WEEKS_DIR).glob("*.html"):
        try:
            issue = date.fromisoformat(path.stem)
        except ValueError:
            continue
        if not 0 < (before - issue).days <= weeks * 7:
            continue
        for link, mm, dd in SHOWN_RE.findall(path.read_text(encoding="utf-8")):
            try:
                day = date(issue.year, int(mm), int(dd))
                if day > issue + timedelta(days=1):  # 1월호에 실린 12월 기사
                    day = day.replace(year=issue.year - 1)
            except ValueError:
                continue
            k = _key(html.unescape(link))
            out[k] = min(day, out.get(k, day))
    return out


def correct(articles: list, now: datetime, past: dict, fetch=page_date) -> list:
    """아직 확인하지 않은 기사의 날짜를 고치고, 날짜가 바뀐 기사 목록을 돌려준다"""
    todo = [a for a in articles if not a.get("date_checked") and not is_dart_link(a["link"])]
    with ThreadPoolExecutor(max_workers=12) as pool:
        pages = list(pool.map(lambda a: fetch(a["link"]), todo))
    changed = []
    for a, page in zip(todo, pages):
        a["date_checked"] = True
        days = [past.get(_key(a["link"]))]
        try:
            days.append(date.fromisoformat(page) if page else None)
        except ValueError:
            pass
        days = [d for d in days if d]
        if not days or min(days) >= a["pub_date"].astimezone(KST).date():
            continue  # 더 이른 날짜가 확인될 때만 고친다
        day = min(days)
        print(f"[날짜 수정] {a['date_str']} → {day:%m-%d} {a['title'][:40]}")
        a["pub_date"] = datetime(day.year, day.month, day.day, 12, tzinfo=KST)
        a["date_str"] = f"{day:%m-%d}"
        changed.append(a)
    return changed


def too_old(article: dict, now: datetime) -> bool:
    return article["pub_date"] < now - timedelta(days=MAX_AGE_DAYS)
