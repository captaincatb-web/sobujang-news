# 변경 기록

## 2026-11-30
- 주 메뉴의 프로필·책장·뉴스레터를 하위 메뉴로 (본 사이트와 같게)
- 주차 화면의 관심 회사(★) 기능 삭제
- 뉴스레터 맨 위에 '이번 주 선정 뉴스' 추가: 상생준법 · 국내소부장1 · 국내소부장2 원자재/설비부품/인프라
- 상생준법(공정위·하도급·상생협력) 기사 수집 신설, 13개 분류
- 협력사 기사 11개 분류, 회사당 1건 원칙, 분류별 최대 3건
- 대주전자재료·엑셀리스코리아·아스플로·위드텍 추가, 에이텍솔루션·네페스 표기 인식
- 직접 선정한 지난 6주(10/22~11/26)를 각 주차에 반영 (`data/curated_weeks.json`, `python -m src.newsletter_curation`)
- 규칙: `docs/newsletter-curation.md`, 표본 6주치로 검사(`tests/test_curation.py`)

## 2026-11-29
- 본 사이트(소부장 분석)와 같은 머리글·주 메뉴·왼쪽 메뉴·바닥글로 통일, 포인트 색 구리 → 청록 (#2)
- 주 메뉴에 종목 리포트 추가 (#3)
- 접근성: 주가 등락 색·수집 품질 보조 글자 대비 보강, 왼쪽 메뉴 이름 중복 해소 — 48주 전체 axe 위반 0건 (#4)
- 머리글은 `src/site.py`의 `_gnb()`·`_layout()`에서 만듭니다. 본 사이트 메뉴가 바뀌면 함께 바꿉니다.
- 전체 기록: https://github.com/captaincatb-web/Sangsaengnews/blob/claude/semiconductor-news-kakao-sender-1vfo23/docs/CHANGELOG.md
