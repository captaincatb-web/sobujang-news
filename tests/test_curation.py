from datetime import datetime, timedelta, timezone

from src.newsletter_curation import (
    build_curated_html, company_label, curate_companies, law_label, section_of, select_law,
)
from tests.curation_samples import COMPANY, LAW

NOW = datetime(2026, 11, 26, 6, tzinfo=timezone.utc)


def test_law_labels_match_samples():
    assert [law_label(t) for _, t in LAW] == [lab for lab, _ in LAW]


def test_company_labels_match_samples():
    assert [company_label({"title": t, "cat2": ""}) for *_, t in COMPANY] == [lab for _, _, lab, _ in COMPANY]


def test_gubun_matches_samples():
    assert [section_of(c)[1] for c, *_ in COMPANY] == [g for _, g, _, _ in COMPANY]
    assert section_of("피에스케이") == ("국내소부장1", "국내소부장1")
    assert section_of("삼성전기")[1] == "설비부품"


def _art(title, hours=10, source="전자신문"):
    return {"title": title, "link": "https://example.com/" + str(abs(hash(title))), "source": source,
            "pub_date": NOW - timedelta(hours=hours), "cat2": "", "cat3": "뉴스", "similar_articles": []}


def test_select_law_dedup_and_caps():
    arts = [_art("공정위, 하도급대금 지연 건설사 제재"), _art("공정위, 하도급대금 지연 건설사 제재 착수"),
            _art("공정위 담합 과징금 A"), _art("공정위 입찰 담합 B 과징금 부과"), _art("손보사 입찰담합 C 승소 공정위"),
            _art("오늘의 날씨"), _art("[특징주] 공정위 이슈에 급등")]
    picked = select_law(arts, NOW)
    titles = [a["title"] for a in picked]
    assert sum(a["label"] == "담합" for a in picked) == 2
    assert sum("하도급대금 지연" in t for t in titles) == 1
    assert "오늘의 날씨" not in titles and not any("특징주" in t for t in titles)
    assert picked[0]["label"] == "하도급"


def test_curate_one_per_company_and_render():
    sel = {
        "테스": {"shown": [_art("테스, 480억원 규모 SK하이닉스 장비 공급 계약"), _art("테스, 3분기 실적 개선")]},
        "예스티": {"shown": [_art("예스티, HPA 장비 공급사 선정"), _art("예스티, HPSP 특허분쟁 상고 기각")]},
        "위드텍": {"shown": [_art("위드텍, 130억원 규모 유지보수 단일계약 체결")]},
        "없는회사": {"shown": [_art("무관")]},
    }
    rows = curate_companies(sel, NOW)
    one = [(r["company"], r["label"]) for r in rows["국내소부장1"]]
    assert one.count(("테스", "수주·공급계약")) == 1 and ("테스", "사업전망") not in one
    assert ("예스티", "분쟁소송") in one  # 분류가 다른 큰 소식은 1건 더
    assert rows["국내소부장2"][0]["gubun"] == "인프라"
    html = build_curated_html(select_law([_art("공정위 담합 과징금 A")], NOW), rows, NOW)
    for text in ("상생준법", "국내소부장1", "국내소부장2", "인프라", "위드텍"):
        assert text in html
    assert "협성회" not in html


def test_insert_curated_idempotent():
    from src.newsletter_curation import insert_curated

    body = '<h2>t</h2><div style="margin:0 0 12px;font-size:13px">👉 x</div><h3>1그룹</h3>'
    once = insert_curated(body, "<!--curated-->A<!--/curated-->")
    assert once.index("A") < once.index("👉")
    twice = insert_curated(once, "<!--curated-->B<!--/curated-->")
    assert "A" not in twice and twice.count("<!--curated-->") == 1


def test_last_week_picks_are_excluded():
    from datetime import date
    from src.newsletter_curation import is_repeat, previous_picks

    prev = previous_picks(date(2026, 12, 3))
    assert any("프로텍" in p["title"] for p in prev)
    same = {"title": "프로텍, 삼성전자와 234억 규모 반도체 제조장비 공급계약", "link": "https://www.etnews.com/x"}
    assert is_repeat(same, prev, "프로텍")
    assert not is_repeat({"title": "프로텍, 베트남 신공장 착공", "link": "https://a.b/c"}, prev, "프로텍")
    sel = {"프로텍": {"shown": [_art("프로텍, 삼성전자와 234억 규모 반도체 제조장비 공급계약")]}}
    assert curate_companies(sel, NOW, prev)["국내소부장1"] == []


def test_same_article_listed_once_across_sections():
    a = _art("AI 데이터센터 투자 확대에 이수페타시스 수주 급증…삼성전기·대덕전자 눈여겨 봐라")
    rows = curate_companies({"대덕전자": {"shown": [a]}, "삼성전기": {"shown": [dict(a)]}}, NOW)
    assert len(rows["국내소부장1"]) + len(rows["국내소부장2"]) == 1


def test_reviewed_issue_retains_cutoff_and_source_dates(monkeypatch, tmp_path):
    import json

    from src import newsletter_curation as curation

    saved = tmp_path / "curation.json"
    saved.write_text(json.dumps({
        "2026-12-03": {"date": "2026-12-03", "reviewed": True,
                       "reviewed_at": "2026-12-02T07:30:00+09:00",
                       "law": [{"label": "하도급", "title": "공식 보도자료", "link": "https://example.com/source",
                                "published": "2026-12-01"}],
                       "국내소부장1": [], "국내소부장2": []},
        "2026-12-10": {"reviewed": False},
    }), encoding="utf-8")
    monkeypatch.setattr(curation, "CURATED_WEEKS_PATH", saved)
    html = curation.curated_week_html(curation.reviewed_week("2026-12-03"))
    assert "11/26~12/02 07:30" in html
    assert '<time datetime="2026-12-01">12-01</time>' in html
    assert curation.reviewed_week("2026-12-10") is None
    assert curation.reviewed_week("2026-12-17") is None


def test_repeat_same_title_different_date():
    """같은 제목이 날짜(일자 표기)만 바뀌어 다시 수집돼도 지난 선정분으로 보고 뺀다"""
    from src.newsletter_curation import is_repeat
    prev = [{"title": "[리스트] MVP 상위 20선...케이씨, 유니셈 등 - 3일", "link": "https://a.example/1", "company": "유니셈"}]
    art = {"title": "[리스트] MVP 상위 20선...GST, 케이씨 등 - 4일", "link": "https://a.example/2"}
    assert is_repeat({"title": "이천시, 유진테크 증설에 첫 패스트트랙…보름 만에 착공신고 처리", "link": "https://b.example/9"},
                     [{"title": "이천시, 유진테크 증설에 첫 패스트트랙…보름 만에 착공신고 처리", "link": "https://c.example/1", "company": "유진테크"}], "유진테크")
    assert is_repeat(art, prev, "유니셈")


def test_stock_list_articles_excluded():
    from src.newsletter_curation import STOCK_LIST_RE
    assert STOCK_LIST_RE.search("[리스트] MVP 상위 20선...케이씨, 유니셈 등 - 3일")
    assert STOCK_LIST_RE.search("[더페어 돋보기] 같은 소부장이어도 수익 구조와 멀티플이 다르다…3색 밸류에이션 해부")
    assert not STOCK_LIST_RE.search("테스, SK하이닉스에 184억원 규모 반도체 제조장비 공급계약")


def test_repeat_not_across_companies():
    from src.newsletter_curation import is_repeat
    prev = [{"title": "프로텍, 삼성전자와 234억 규모 반도체 제조장비 공급계약", "link": "https://p.example/1", "company": "프로텍"}]
    assert not is_repeat({"title": "미래컴퍼니, 삼성전자와 반도체 제조 장비 국내 공급 계약", "link": "https://m.example/1"}, prev, "미래컴퍼니")


def test_link_key_keeps_article_id():
    from src.newsletter_curation import _link_key
    assert _link_key("https://www.bloter.net/news/articleView.html?idxno=1") != _link_key("https://www.bloter.net/news/articleView.html?idxno=2")
    assert _link_key("https://x.kr/a?idxno=1&utm_source=n#top") == _link_key("https://x.kr/a?idxno=1")


def test_repeat_different_amount_or_foreign_title():
    from src.newsletter_curation import is_repeat
    prev = [{"title": "테스, 480억원 규모 SK하이닉스 반도체 제조장비 공급 계약", "link": "https://t.example/1", "company": "테스"}]
    assert not is_repeat({"title": "테스, SK하이닉스에 184억원 규모 반도체 제조장비 공급계약", "link": "https://t.example/2"}, prev, "테스")
    assert is_repeat({"title": "테스, SK하이닉스에 480억원 규모 반도체 제조장비 공급", "link": "https://t.example/3"}, prev, "테스")
    prev = [{"title": "從人才到研發 TEL台灣持續加碼南台灣半導體布局", "link": "https://tel.example/1", "company": "도쿄일렉트론"}]
    assert not is_repeat({"title": "Tokyo Electron keen to expand role in India semiconductor sector", "link": "https://e.example/1"}, prev, "도쿄일렉트론")


class AutoPickDateTest(__import__("unittest").TestCase):
    def test_auto_pick_shows_kst_date(self):
        from datetime import datetime, timezone
        from src.newsletter_curation import _link
        html = _link({"title": "t", "link": "https://x", "pub_date": datetime(2026, 12, 16, 16, 30, tzinfo=timezone.utc)})
        self.assertIn('<time datetime="2026-12-17">12-17</time>', html)


class DateDefaultTest(__import__("unittest").TestCase):
    def test_url_date_fallback(self):
        from src.newsletter_curation import _link, url_date
        self.assertEqual(url_date("https://biz.chosun.com/x/2026/11/23/ABC/"), "2026-11-23")
        self.assertEqual(url_date("https://www.newsis.com/view/NISX20261203_0003895053"), "2026-12-03")
        self.assertEqual(url_date("https://x.co.kr/news/articleView.html?idxno=240620"), "")
        self.assertIn("· <time", _link({"title": "t", "link": "https://www.newsis.com/view/NISX20261203_1"}))
