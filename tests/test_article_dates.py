import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from src import article_dates, newsletter
from src.history import KST

NOW = datetime(2026, 12, 24, 8, tzinfo=KST)


def art(title, link, day, cat3="기업동향"):
    return {"title": title, "link": link, "source": "디일렉", "date_str": f"{day:%m-%d %H:%M}", "pub_date": day,
            "cat2": "투자·증설", "cat3": cat3, "similar_articles": []}


class ArticleDatesTest(unittest.TestCase):
    def test_past_dates_uses_earliest_issue(self):
        row = '<a href="https://x.kr/a?id=1&amp;n=2"><b>제목</b></a><br><span>디일렉 외 2건 · {}</span></div>'
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "2026-12-10.html").write_text(row.format("12-04"), encoding="utf-8")
            (Path(d) / "2026-12-17.html").write_text(row.format("12-10 09:00"), encoding="utf-8")
            (Path(d) / "2026-12-24.html").write_text(row.format("12-01"), encoding="utf-8")  # 이번 호는 보지 않는다
            self.assertEqual(article_dates.past_dates(date(2026, 12, 24), Path(d)), {"x.kr/a?id=1&n=2": date(2026, 12, 4)})

    def test_past_dates_across_new_year(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "2027-01-07.html").write_text('<a href="https://x.kr/1">t</a> <span>A · 12-30</span>', encoding="utf-8")
            self.assertEqual(article_dates.past_dates(date(2027, 1, 14), Path(d)), {"x.kr/1": date(2026, 12, 30)})

    def test_only_moves_earlier(self):
        a = art("가", "https://x.kr/1", datetime(2026, 12, 21, 17, tzinfo=KST))
        b = art("나", "https://x.kr/2", datetime(2026, 12, 21, 17, tzinfo=KST))
        c = art("다", "https://x.kr/3", datetime(2026, 12, 21, 17, tzinfo=KST))
        pages = {"https://x.kr/1": "2026-12-14", "https://x.kr/2": "2026-12-23", "https://x.kr/3": ""}
        self.assertEqual(article_dates.correct([a, b, c], NOW, {}, pages.get), [a])
        self.assertEqual([x["date_str"] for x in (a, b, c)], ["12-14", "12-21 17:00", "12-21 17:00"])

    def test_reindexed_old_article_is_dropped(self):
        old = art("옛 기사", "https://x.kr/old", NOW - timedelta(days=3))
        new = art("새 기사", "https://x.kr/new", NOW - timedelta(days=5))
        pages = {"https://x.kr/old": "2026-11-02", "https://x.kr/new": "2026-12-19"}
        real = article_dates.correct
        with patch.object(article_dates, "past_dates", return_value={}), \
             patch.object(article_dates, "correct", lambda arts, now, past: real(arts, now, past, pages.get)):
            sel = newsletter.finalize_links({"이엔에프테크놀로지": [old, new]}, NOW)
        self.assertEqual([a["title"] for a in sel["이엔에프테크놀로지"]["shown"]], ["새 기사"])


if __name__ == "__main__":
    unittest.main()
