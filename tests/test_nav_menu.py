"""주 메뉴: 모든 화면이 본 사이트 메뉴 사본(src/nav_menu.json)과 같아야 한다."""
import json
import re
import unittest
from html import unescape

from src import site


class NavMenuTest(unittest.TestCase):
    def test_every_page_has_the_shared_menu(self):
        expected = [i["label"] for m in site.NAV_MENU for i in m.get("items", [m])]
        pages = [p for p in site.SITE_DIR.rglob("*.html") if 'class="gnb"' in p.read_text(encoding="utf-8")]
        self.assertGreater(len(pages), 50)
        for p in pages:
            html = p.read_text(encoding="utf-8")
            nav = re.search(r'<nav class="gnb".*?</nav>', html, re.S).group(0)
            labels = [unescape(t) for a, t in re.findall(r"<a ([^>]*)>([^<]+)</a>", nav) if "data-nav-own" not in a]
            self.assertEqual(labels, expected, p.name)
            self.assertIn("shared-nav.js", html, p.name)

    def test_public_own_page_stays_in_menu(self):
        orig = site._ss_public
        try:
            site._ss_public = lambda: True
            self.assertIn('data-nav-own>상생협력 뉴스', site._gnb("", "sangsaeng"))
        finally:
            site._ss_public = orig


if __name__ == "__main__":
    unittest.main()
