"""뉴스레터 수집 기준 문서(docs/newsletter-collection.md)를 코드 설정에서 만든다.

수집 설정(src/newsletter_config.py, src/newsletter_collector.py, src/news_source_catalog.py)을
바꾸면 아래 명령으로 문서를 다시 만든다. 테스트(tests/test_collection_criteria.py)가
문서가 최신인지 검사하므로 설정과 문서가 어긋난 채로 병합되지 않는다.

    python -m scripts.collection_criteria          # 문서 갱신
    python -m scripts.collection_criteria --check  # 최신 여부만 검사 (다르면 종료코드 1)
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import news_source_catalog as catalog  # noqa: E402
import newsletter_collector as col  # noqa: E402
import newsletter_config as cfg  # noqa: E402

DOC_PATH = ROOT / "docs" / "newsletter-collection.md"

KIND_LABEL = {
    "dart": "DART 회사별 공시 RSS",
    "press": "기업 공식 보도자료 RSS",
    "naver": "네이버 뉴스 검색 API (키 있을 때만)",
    "rss": "국내 언론 RSS",
    "rss_global": "해외 반도체 전문지 RSS",
    "google": "구글 뉴스 검색 (국문)",
    "google_en": "구글 뉴스 검색 (영문, 해외 9개사)",
    "naver_web": "네이버 뉴스 제목 검색 (회사명·별칭별)",
}


def _words(pattern) -> str:
    """정규식을 사람이 읽을 키워드 목록으로 (구분자 | 기준)"""
    src = pattern.pattern if hasattr(pattern, "pattern") else str(pattern)
    if src.startswith("(") and src.endswith(")") and _top_split(src[1:-1]) != [src[1:-1]]:
        src = src[1:-1]
    out = []
    for p in _top_split(src):
        p = p.replace("\\s*", " ").replace("\\s+", " ").replace("\\b", "").strip()
        if not p:
            continue
        # 정규식 기호가 남은 항목은 원문 그대로 코드 표기 (| 는 표 깨짐 방지로 치환)
        out.append(f"`{p.replace('|', '/')}`" if re.search(r"[\\()\[\]*+?{}^$]", p) else p.replace(".", ""))
    return ", ".join(out)


def _top_split(src: str) -> list:
    """괄호·대괄호 밖의 | 로만 나눈다"""
    parts, depth, cur, i = [], 0, "", 0
    while i < len(src):
        ch = src[i]
        if ch == "\\" and i + 1 < len(src):
            cur += src[i:i + 2]
            i += 2
            continue
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "|" and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    return parts + [cur]


def _feed_label(url: str) -> str:
    if "news.google.com" in url:
        q = unquote(re.search(r"q=([^&]+)", url).group(1)).replace("+", " ")
        return f"구글 뉴스: `{q}`"
    return f"<{url}>"


def build() -> str:
    sources = col.build_sources()
    by_kind = Counter(s["kind"] for s in sources)
    companies = col.all_company_names()
    lines = [
        "# 뉴스레터 수집 기준",
        "",
        "> 이 문서는 `python -m scripts.collection_criteria`로 코드 설정에서 자동 생성한다. 직접 고치지 말고 설정을 바꾼 뒤 다시 만든다.",
        "> 선정(편집) 기준은 [newsletter-curation.md](newsletter-curation.md) 참고.",
        "",
        "## 1. 대상 기업",
        "",
        "| 그룹 | 회사 수 | 비고 |",
        "|---|---:|---|",
    ]
    for g in cfg.TARGET_GROUPS:
        note = "간략 표시(추가 협력사)" if g.get("compact") else ", ".join(g["companies"])
        lines.append(f"| {g['group_name']} | {len(g['companies'])} | {note} |")
    lines += [
        f"| **합계** | **{len(companies)}** | 회사명·별칭 {sum(len(v) for v in cfg.COMPANY_ALIAS_RAW.values())}개로 제목 매칭 |",
        "",
        f"- DART 고유번호 등록: {sum(1 for v in cfg.DART_CORP_CODES.values() if v)}개사 (회사별 공시 RSS를 그 회사로 바로 귀속)",
        f"- 영문 검색어 사용: {', '.join(cfg.ENGLISH_SEARCH_TERMS)}",
        "",
        "## 2. 수집 소스 (우선순위 순)",
        "",
        "| 순위 | 종류 | 요청 수 |",
        "|---:|---|---:|",
    ]
    for kind, prio in sorted(col.SOURCE_PRIORITY.items(), key=lambda x: x[1]):
        lines.append(f"| {prio + 1} | {KIND_LABEL.get(kind, kind)} | {by_kind.get(kind, 0)} |")
    lines += [
        f"| | **합계** | **{len(sources)}** |",
        "",
        "- 같은 기사가 여러 소스에서 오면 우선순위가 높은 소스의 것을 남긴다.",
        "- 회사별 구글 뉴스 검색은 OR 묶음 검색의 100건 한도로 작은 회사가 빠지는 문제를 막기 위해 회사마다 따로 요청한다.",
        "- 네이버 뉴스 검색 API는 `NAVER_CLIENT_ID`가 설정된 경우에만 쓴다. 키는 환경변수(Secrets)로만 읽는다.",
        "",
        "### 2-1. 고정 RSS·검색 피드",
        "",
    ]
    for url in cfg.RSS_LIST:
        lines.append(f"- {_feed_label(url)}")
    lines += ["", "### 2-2. 추가 언론 RSS", ""]
    for name, url in catalog.KOREAN_INDUSTRY_RSS + catalog.GLOBAL_SEMICON_RSS:
        lines.append(f"- {name}: <{url}>")
    lines += ["", "### 2-3. 기업 공식 RSS", ""]
    for name, url, company in catalog.COMPANY_OFFICIAL_RSS:
        lines.append(f"- {name}{f' → {company}' if company else ''}: <{url}>")
    for name, url, company in catalog.DISABLED_OFFICIAL_RSS:
        lines.append(f"- (비활성) {name} → {company}: 접속 차단(403)으로 제외")
    lines += [
        "",
        "## 3. 기간",
        "",
        f"- 수집 기간: 최근 **{cfg.MAX_AGE_DAYS}일** (그보다 오래되거나 미래 날짜인 기사는 제외)",
        f"- '이번 주 소식': 최근 **{cfg.FRESH_DAYS}일**, 그 이전은 '지난 소식'으로 분리",
        "- 영문 검색: 최근 14일",
        f"- 옛 기사 재게시 제외: 제목에 5년 이상 지난 연도가 있거나, 주소의 작성일이 {cfg.MAX_AGE_DAYS + 7}일보다 오래된 기사",
        "",
        "## 4. 제외 기준",
        "",
        "### 4-1. 모든 기사·공시",
        "",
        "- 차단 제목: " + (", ".join(cfg.HARD_BLACK_TITLES) or "없음"),
        "- 사진 캡션: `(사진)`·`[포토]` 표기, 'OOO 회사 팀장.' 같은 인물 캡션, 기념촬영·앞줄·왼쪽부터 등 단체사진 설명",
        "- 블로그·유료: 네이버 블로그·프리미엄콘텐츠, 티스토리, 브런치",
        "- DART 첨부서류만 추가·정정한 재제출 공시(`[첨부추가]`, `[첨부정정]`)",
        "",
        "### 4-2. 일반 기사 (회사별 공시 피드 제외)",
        "",
        "| 사유 | 기준 키워드 |",
        "|---|---|",
        f"| 주가·증시 | {_words(col.STOCK_NOISE_RE)} |",
        f"| 시황 표현 | {_words(col.MARKET_MOVE_RE)} |",
        "| 증시 말머리 | [강세], [약세], [특징], [종목], [테마], [시황] 등 대괄호 말머리 |",
        f"| 증권사·주가 | {_words(col.BROKER_RE)} |",
        f"| 영문 주가 | {_words(col.ENGLISH_STOCK_RE)} |",
        f"| 스팸·채용 | {_words(col.GENERAL_NOISE_RE)} |",
        f"| 차단 매체 | {_words(col.BLOCKED_SOURCE_RE)} |",
        f"| 차단 주소 | {_words(col.BLOCKED_LINK_RE)} |",
        "",
        "- 영문 제목 기사는 해외 기업(4그룹) 칸에만 넣는다. 국내사로 매칭되면 '영문 국내사'로 제외.",
        "",
        "### 4-3. 동명이인·오탐 (회사별)",
        "",
        "회사명이 제목에 있어도 아래 단어가 함께 있으면 그 회사 기사로 보지 않는다. '제2의 ASML'처럼 다른 회사를 빗댄 표현도 제외.",
        "",
        "| 회사 | 제외 키워드 |",
        "|---|---|",
    ]
    for company, pattern in sorted(col.FALSE_POSITIVE_PATTERNS.items()):
        lines.append(f"| {company} | {_words(pattern)} |")
    lines += [
        "",
        "- 더 긴 다른 회사명 안에 든 이름은 매칭하지 않는다 (예: '디아이텍' 안의 '디아이').",
        "- 제목이 'A사, …'로 시작하면 A사(·로 이어진 회사 포함)의 소식으로 본다.",
        "",
        "## 5. 중복 제거·보관 한도",
        "",
        "- 회사별로 같은 제목(정규화 기준)은 한 번만. DART 공시는 접수번호가 다르면 제목이 같아도 별개 공시.",
        "- 잘린 네이버 제목은 같은 회사의 더 긴 제목이 있으면 생략.",
        f"- 유사 기사 묶음: 유사도 {cfg.SIMILARITY_THRESHOLD} 이상이면 같은 소식으로 묶고, 기사당 유사기사 최대 {cfg.MAX_SIM}건 표시. 금액만 같은 것은 같은 사건으로 보지 않는다.",
        f"- 회사별 보관: 국문 최신 {cfg.MAX_STORED_PER_COMPANY}건 + 영문 최신 {cfg.MAX_FOREIGN_PER_COMPANY}건",
        f"- 회사별 표시: 최대 {cfg.FIXED_COMPANY_LIMIT}건",
        "- 수집 0건이면 이전 발행본을 지키기 위해 새 발행을 중단한다.",
        "",
        "## 6. 분류·중요도",
        "",
        "| 분류 | 가중치 |",
        "|---|---:|",
    ]
    for cat, w in sorted(cfg.CATEGORY_WEIGHT.items(), key=lambda x: -x[1]):
        lines.append(f"| {cat} | {w} |")
    lines += [
        "",
        f"- 분류 판정 순서: {' → '.join(name for name, _ in cfg.NEWS_CATEGORIES)} (먼저 맞는 분류 적용, 없으면 기타동향)",
        f"- 낮은 비중 분류({', '.join(sorted(cfg.LOW_VALUE_CATEGORIES))})는 회사당 1건만, 중요 소식이 있으면 양보",
        f"- '이번 주 주요 소식': 가중치 {cfg.HIGHLIGHT_MIN_WEIGHT} 이상 중 {cfg.HIGHLIGHT_COUNT}건",
        f"- 의견·전망성 제목 감점 키워드: {_words(cfg.OPINION_RE)}",
        f"- 신뢰 매체 우대: {', '.join(cfg.TRUSTED_SOURCES)}",
        f"- 저신뢰 매체 후순위: {', '.join(cfg.LOW_TRUST_SOURCES)}",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = build()
    if args.check:
        current = DOC_PATH.read_text(encoding="utf-8") if DOC_PATH.exists() else ""
        if current != text:
            print("docs/newsletter-collection.md가 최신이 아닙니다: python -m scripts.collection_criteria 실행")
            return 1
        print("수집 기준 문서 최신")
        return 0
    DOC_PATH.write_text(text, encoding="utf-8")
    print(f"작성: {DOC_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
