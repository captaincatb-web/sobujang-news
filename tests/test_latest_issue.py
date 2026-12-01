import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import site


class LatestIssueTests(unittest.TestCase):
    def test_latest_route_and_menu_follow_published_week(self):
        previous = "2026-11-26"
        current = "2026-12-03"
        summary = {"fresh_news": 1, "fresh_dart": 0, "fresh_companies": 1, "total": 73, "highlights": []}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weeks = root / "weeks"
            weeks.mkdir()
            metadata = root / "weeks.json"
            metadata.write_text(json.dumps({previous: summary, current: summary}), encoding="utf-8")
            (weeks / f"{previous}.html").write_text("<p>지난 주 소식</p>", encoding="utf-8")
            with patch.multiple(site, SITE_DIR=root / "site", NEWS_DIR=root / "site" / "news",
                                WEEKS_DIR=weeks, META_PATH=metadata), patch("src.dashboard.build"):
                site.rebuild_all()
                route = site.SITE_DIR / "latest.html"
                self.assertIn(f'content="0; url=news/{previous}.html"', route.read_text(encoding="utf-8"))

                (weeks / f"{current}.html").write_text("<p>이번 주 발행 본문</p>", encoding="utf-8")
                site.rebuild_all()
                redirect = route.read_text(encoding="utf-8")
                self.assertIn(f'content="0; url=news/{current}.html"', redirect)
                self.assertIn(f'href="news/{current}.html">이번 주 소식 열기', redirect)

                home = (site.SITE_DIR / "index.html").read_text(encoding="utf-8")
                self.assertEqual(home.count('<ul><li><a href="latest.html">이번 주 소식</a></li>'), 1)
                self.assertEqual(home.count('<ul class="site-subnav"><li><a href="latest.html">이번 주 소식</a></li>'), 1)
                self.assertIn(f'<h1 id="latest"><a href="news/{current}.html">', home)

                issue = (site.NEWS_DIR / f"{current}.html").read_text(encoding="utf-8")
                self.assertEqual(issue.count('<a href="../latest.html" aria-current="page">이번 주 소식</a>'), 2)
                self.assertIn("이번 주 발행 본문", issue)
                old_issue = (site.NEWS_DIR / f"{previous}.html").read_text(encoding="utf-8")
                self.assertNotIn('<a href="../latest.html" aria-current="page">', old_issue)
