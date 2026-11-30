# 소부장 주간 뉴스

반도체 소부장 협력사 73곳의 뉴스·공시를 매주 목요일 모아 보여 주는 정적 사이트입니다. 1월부터 주차별로 볼 수 있습니다.

- 수집·정리: `src/` (구글뉴스·네이버 뉴스 검색·DART 공시 RSS, 오탐 필터, 중복 묶기, 중요도 선정)
- 사이트: `site/` (주차 목록 `index.html`, 주차별 `news/YYYY-MM-DD.html`), GitHub Pages로 배포
- 매주 목요일 03:30(KST) `weekly-news-site.yml`이 이번 주 페이지를 만들고 04:30 `pages.yml`이 배포합니다. 05시에 Claude가 선정 뉴스를 검토해 병합하면 다시 배포되어 06시 전에 최종본이 올라갑니다.

## 이번 주 선정 뉴스
뉴스레터 맨 위에 직접 고르던 양식 그대로 세 표를 자동으로 만듭니다 (`src/newsletter_curation.py`).

| 표 | 칸 | 대상 |
|---|---|---|
| 상생준법(하도급/상생협력법) | 구분·분류·제목 | 공정위·하도급·상생협력 기사 (네이버 뉴스 검색 우선, 구글뉴스 보조) |
| 국내소부장1 | 구분·분류·협력사·제목 | 1~3그룹 |
| 국내소부장2 | 구분(원자재·설비부품·인프라)·분류·협력사·제목 | 4·5그룹 |

- 협력사당 1건(분류가 다른 큰 소식은 1건 더), 분류별 최대 3건, 상생준법은 분류별 2건·전체 7건
- 규칙과 보정 방법: `docs/newsletter-curation.md`, 표본 검사: `tests/test_curation.py`
- 직접 고른 지난 주차(10/22~11/26)는 `data/curated_weeks.json`에 두고 `python -m src.newsletter_curation`으로 각 주차에 반영합니다.
- 주차 화면은 검색만 제공합니다(관심 회사 기능은 삭제).

## 처음 한 번 설정
1. Settings → Pages → Source를 **GitHub Actions**로 바꿉니다.
2. (선택) Settings → Secrets → Actions에 `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET`, `OPENDART_KEY` 등록 — 없어도 동작합니다.

## 수집 소스 확대 및 품질 모니터링

기존 Google News 검색·Naver 뉴스·DART·기존 전문매체 RSS는 유지하면서
`src/news_source_catalog.py`에 보조 RSS 11개를 활성화했습니다. (Applied Materials IR 1개는 HTTP 403으로 비활성화)

- 국내 5개: 한국경제, 조선비즈, 연합뉴스(경제), 파이낸셜뉴스, 아시아경제
- 해외 반도체 전문매체 4개: Semiconductor Engineering, EE Times, SemiWiki, SemiAnalysis
- 공식 발표/IR 활성 2개: Lam Research, 삼성 반도체 뉴스룸
- 공식 발표/IR 보류 1개: Applied Materials (GitHub Actions에서 HTTP 403, 기존 Google News 검색으로 보완)

새로운 소스는 등록 기업의 뉴스만 대상으로 하며 기존 중복/품질 필터를 통과해야 화면에 표시됩니다.
공식 IR 피드는 확정된 회사에 직접 귀속하고, 일반 언론사 RSS는 기업명 매칭을 우선합니다.
실제 외부 피드의 가용성은 주간 실행 결과를 통해 확인하며, 실패한 소스는 별도 집계합니다.

정상 수집 이후 `site/quality.html` (메뉴: **수집 품질**)에서 수집 성공률, 출처별 기사 수,
최근 기사 확인 기업 수, AI 분석/미검토 수 등을 확인할 수 있습니다.
`data/news_collection_health.json`은 주간 상태 이력을 보관합니다.
이 수치들은 기사 정답 검수에 근거한 정확도/재현율이 아니며, 기사 적합률은 별도 검수가 필요합니다.

품질 확인용 CI: `python -m unittest discover -s tests -p "test_*.py" -v`.
아직 첫 주간 실행 결과가 없다면 품질 페이지는 **집계 준비 중**으로 표시합니다.
