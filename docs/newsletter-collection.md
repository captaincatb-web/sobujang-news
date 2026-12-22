# 뉴스레터 수집 기준

> 이 문서는 `python -m scripts.collection_criteria`로 코드 설정에서 자동 생성한다. 직접 고치지 말고 설정을 바꾼 뒤 다시 만든다.
> 선정(편집) 기준은 [newsletter-curation.md](newsletter-curation.md) 참고.

## 1. 대상 기업

| 그룹 | 회사 수 | 비고 |
|---|---:|---|
| 1그룹 (장비/설비/인프라) | 18 | AP시스템, 국제엘렉트릭코리아, 글로벌스탠다드테크놀로지, 버슘머트리얼즈한양기공, 신성이엔지, 에드워드코리아, 에스티아이, 에이에스엠케이, 엘오티베큠, 원익IPS, 유니셈, 유진테크, 케이씨, 테스, 테키스트, 피에스케이, 한국알박, 한양이엔지 |
| 2그룹 (부품/테스트/소모품) | 21 | 금강쿼츠, 뉴파워프라즈마, 디아이, 새솔다이아몬드공업, 신한다이아몬드공업, 싸이노스, 아드반테스트코리아, 엠이케이, 영신쿼츠, 예스티, 와이씨, 원익큐엔씨, 이오테크닉스, 제이티, 코리아인스트루먼트, 코미코, 코세스, 티에스이, 프로텍, 피엠티, 하나머티리얼즈 |
| 3그룹 (소재/기판/화학) | 25 | 대덕전자, 동우화인켐, 동진쎄미켐, 디엔에프, 린데코리아, 머크퍼포먼스머티리얼즈, 삼영순화, 솔브레인, 신성전자정밀, 심텍, 아데카코리아, 에어프로덕츠코리아, 에프에스티, 엔씨케이, 엠이엠씨코리아, 엠케이전자, 원익머트리얼즈, 이엔에프테크놀로지, 케이씨텍, 코스탯아이앤씨, 티엘비, 티오케이첨단재료, 한솔케미칼, 해성디에스, 후성 |
| 4그룹 (글로벌 핵심 장비/소재) | 9 | ASML, 어플라이드머티어리얼즈, 램리서치, 도쿄일렉트론, KLA, 에바라, 인테그리스, 이비덴, 레이저텍 |
| 5그룹 (추가 협력사 258개사) | 258 | 간략 표시(추가 협력사) |
| **합계** | **331** | 회사명·별칭 406개로 제목 매칭 |

- DART 고유번호 등록: 64개사 (회사별 공시 RSS를 그 회사로 바로 귀속)
- 영문 검색어 사용: ASML, 어플라이드머티어리얼즈, 램리서치, 도쿄일렉트론, KLA, 에바라, 인테그리스, 이비덴, 레이저텍

## 2. 수집 소스 (우선순위 순)

| 순위 | 종류 | 요청 수 |
|---:|---|---:|
| 1 | DART 회사별 공시 RSS | 64 |
| 2 | 기업 공식 보도자료 RSS | 2 |
| 3 | 네이버 뉴스 검색 API (키 있을 때만) | 0 |
| 4 | 국내 언론 RSS | 22 |
| 5 | 해외 반도체 전문지 RSS | 4 |
| 6 | 구글 뉴스 검색 (국문) | 350 |
| 7 | 구글 뉴스 검색 (영문, 해외 9개사) | 9 |
| 8 | 네이버 뉴스 제목 검색 (회사명·별칭별) | 347 |
| | **합계** | **798** |

- 같은 기사가 여러 소스에서 오면 우선순위가 높은 소스의 것을 남긴다.
- 회사별 구글 뉴스 검색은 OR 묶음 검색의 100건 한도로 작은 회사가 빠지는 문제를 막기 위해 회사마다 따로 요청한다.
- 네이버 뉴스 검색 API는 `NAVER_CLIENT_ID`가 설정된 경우에만 쓴다. 키는 환경변수(Secrets)로만 읽는다.

### 2-1. 고정 RSS·검색 피드

- <https://rss.etnews.com/Section902.xml>
- <http://www.thelec.kr/rss/allArticle.xml>
- <https://feeds.feedburner.com/zdkorea>
- <http://rss.etnews.com/06064.xml>
- <http://rss.etnews.com/06062.xml>
- <http://rss.etnews.com/06061.xml>
- <https://www.kipost.net/rss/allArticle.xml>
- <https://www.epnc.co.kr/rss/allArticle.xml>
- <https://www.mk.co.kr/rss/50100032/>
- <https://www.ebn.co.kr/rss/allArticle.xml>
- 구글 뉴스: `(반도체 기술개발 OR 신제품 OR 양산 OR 국산화 OR 공급계약 OR 수주 OR 투자 OR 증설) when:14d`
- 구글 뉴스: `(반도체 사업재편 OR 합병 OR 인수 OR 거버넌스 OR ESG) when:14d`
- 구글 뉴스: `(AP시스템 OR 국제엘렉트릭 OR 글로벌스탠다드테크놀로지 OR 버슘머트리얼즈 OR 신성이엔지 OR 에드워드코리아 OR 에스티아이) when:30d`
- 구글 뉴스: `(에이에스엠케이 OR 엘오티베큠 OR 원익IPS OR 유니셈 OR 유진테크 OR 케이씨 OR 테스 OR 테키스트 OR 피에스케이 OR 한국알박 OR 한양이엔지) when:30d`
- 구글 뉴스: `(금강쿼츠 OR 뉴파워프라즈마 OR 디아이 OR 새솔다이아몬드공업 OR 신한다이아몬드공업 OR 싸이노스 OR 아드반테스트코리아 OR 엠이케이 OR 영신쿼츠 OR 예스티) when:30d`
- 구글 뉴스: `(와이씨 OR 원익큐엔씨 OR 이오테크닉스 OR 제이티 OR 코리아인스트루먼트 OR 코미코 OR 코세스 OR 티에스이 OR 프로텍 OR 피엠티 OR 하나머티리얼즈) when:30d`
- 구글 뉴스: `(대덕전자 OR 동우화인켐 OR 동진쎄미켐 OR 동진세미켐 OR 디엔에프 OR 린데코리아 OR 머크퍼포먼스머티리얼즈 OR 삼영순화 OR 솔브레인 OR 신성전자정밀 OR 심텍 OR 아데카코리아) when:30d`
- 구글 뉴스: `(에어프로덕츠코리아 OR 에프에스티 OR 엔씨케이 OR 엠이엠씨코리아 OR 엠케이전자 OR 원익머트리얼즈 OR 이엔에프테크놀로지 OR 케이씨텍 OR 코스탯아이앤씨) when:30d`
- 구글 뉴스: `(티엘비 OR 티오케이첨단재료 OR 한솔케미칼 OR 해성디에스 OR 후성) when:30d`
- 구글 뉴스: `(ASML OR 어플라이드머티어리얼즈 OR 램리서치 OR 도쿄일렉트론 OR KLA OR 에바라 OR 인테그리스 OR 이비덴 OR 레이저텍) when:30d`
- 구글 뉴스: `(site:thelec.kr OR site:etnews.com OR site:ddaily.co.kr OR site:zdnet.co.kr) 반도체 when:7d`
- 구글 뉴스: `(site:elec4.co.kr OR site:kipost.net OR site:e4ds.com OR site:epnc.co.kr) 반도체 when:7d`
- 구글 뉴스: `(site:thebell.co.kr OR site:dealsite.co.kr OR site:theguru.co.kr OR site:businesspost.co.kr) 반도체 when:7d`
- 구글 뉴스: `(site:hankyung.com OR site:mk.co.kr OR site:sedaily.com OR site:edaily.co.kr) 반도체 (장비 OR 소재 OR 부품) when:7d`
- 구글 뉴스: `site:dynews.co.kr (반도체 OR 소부장 OR 글로벌기업 OR 충북기업) when:30d`
- 구글 뉴스: `site:dynews.co.kr (심텍 OR 하나머티리얼즈 OR 솔브레인 OR 티엘비 OR 이엔에프테크놀로지 OR 후성) when:30d`
- 구글 뉴스: `Ebara (semiconductor OR CMP OR pump) when:30d`
- 구글 뉴스: `Entegris (semiconductor OR materials) when:30d`
- 구글 뉴스: `Lasertec (semiconductor OR EUV OR mask) when:30d`

### 2-2. 추가 언론 RSS

- 한국경제: <https://www.hankyung.com/feed/all-news>
- 조선비즈: <https://biz.chosun.com/arc/outboundfeeds/rss/?outputType=xml>
- 연합뉴스 경제: <https://www.yna.co.kr/rss/economy.xml>
- 파이낸셜뉴스: <https://www.fnnews.com/rss/r20/fn_realnews_all.xml>
- 아시아경제: <https://www.asiae.co.kr/rss/all.htm>
- 이데일리: <http://rss.edaily.co.kr/edaily_news.xml>
- 머니투데이: <https://rss.mt.co.kr/mt_news.xml>
- 뉴시스 경제: <https://newsis.com/RSS/economy.xml>
- 디지털투데이: <https://www.digitaltoday.co.kr/rss/allArticle.xml>
- 톱스타뉴스: <https://www.topstarnews.net/rss/allArticle.xml>
- 핀포인트뉴스: <https://www.pinpointnews.co.kr/rss/allArticle.xml>
- 한국증권신문: <https://www.ksdaily.co.kr/rss/allArticle.xml>
- Semiconductor Engineering: <https://semiengineering.com/feed/>
- EE Times: <https://www.eetimes.com/feed/>
- SemiWiki: <https://semiwiki.com/feed/>
- SemiAnalysis: <https://newsletter.semianalysis.com/feed>

### 2-3. 기업 공식 RSS

- Lam Research IR → 램리서치: <https://investor.lamresearch.com/index.php?pagetemplate=rss&s=43>
- Samsung Semiconductor Newsroom: <https://news.samsung.com/global/category/products/semiconductors/feed>
- (비활성) Applied Materials IR → 어플라이드머티어리얼즈: 접속 차단(403)으로 제외

## 3. 기간

- 수집 기간: 최근 **30일** (그보다 오래되거나 미래 날짜인 기사는 제외)
- '이번 주 소식': 최근 **7일**, 그 이전은 '지난 소식'으로 분리
- 영문 검색: 최근 14일
- 옛 기사 재게시 제외: 제목에 5년 이상 지난 연도가 있거나, 주소의 작성일이 37일보다 오래된 기사

## 4. 제외 기준

### 4-1. 모든 기사·공시

- 차단 제목: 김보라 시장, 첨단 반도체 소부장 기업 ㈜이오테크닉스 방문
- 사진 캡션: `(사진)`·`[포토]` 표기, 'OOO 회사 팀장.' 같은 인물 캡션, 기념촬영·앞줄·왼쪽부터 등 단체사진 설명
- 블로그·유료: 네이버 블로그·프리미엄콘텐츠, 티스토리, 브런치
- DART 첨부서류만 추가·정정한 재제출 공시(`[첨부추가]`, `[첨부정정]`)

### 4-2. 일반 기사 (회사별 공시 피드 제외)

| 사유 | 기준 키워드 |
|---|---|
| 주가·증시 | 특징주, 테마주, 수혜주, 관련주, 주도주, 대장주, 고래사냥, 내일장, 주식민원, 투자전략, 테마 상승, 투자분석, 주달, 52주, 신고가, 신저가, 외국인 대량, 순매도, 순매수, 코스닥, 코스피, 급등, 급락, 상한가, 하한가, 증시일정, 리포트, 총정리, 상승여력, 목표가, 올릴 종목, 폭등, 반도체주, 장비주, 동반 상승, 동반 폭등, 주목을, 방긋, 초고수, `사고.*팔았다`, 질주, 가격 부담, 상쇄, 자신감, 헬로스톡, 주목할 종목, 싸다, 증권, 실적 감안, 기대감도, 차익실현, 매수 추천, 칩칩폭폭, 딸깍, 전량매도, 전량매수, 매수일지, 투자일지, 매매일기, 매매복기, 추천부터, 손절, 존버, 물타기, 줍줍, 영끌, 풀매수, 풀매도, 시선강탈, 공략법, 불타오르네, `% [↑↓]`, 장중, 현재가, 원선에서, `만원대 (상승/하락)`, `% (올라/뛰어/내려/빠져/하락에)`, 기술적 분석, 지지선, 저항선, 움직였습니다, `주식 \d선`, 기판주, 소재주, 부품주, 장비주, 강세, 약세, 최선호주, 선호주, 탑픽, 애널리스트, 투자 포인트, 저평가, 고평가, 증시, 투자 캘린더, 프리뷰, 체크포인트, 월가, 株, 재주목, 애프터마켓, 프리마켓, 상승폭, 하락폭, 장 마감, 마감 시황, 매수세, 매도세, 주요 공시, 경제 일정, 주간 일정, `(?:상승/하락) vi`, `\d+만 \d* 원(?:대/으로/에/선/[…·,])`, etf, 골라 담, `% 대 (?:상승/하락/강세/약세)`, 가격 내역, 과거 데이터, tokenized, xstock, 마감 분석, 기업 주식 정보, `원 마감(?!재)` |
| 시황 표현 | `\d+(?:\.\d+)? % (?:하락/상승/조정/반등/떨어/올라/뛰/내려/빠지/줄어/감소/증가)`, 약보합, 강보합, 보합세, 보합권, 거래량, 거래대금, `투자 (?:주의/경고/위험) 종목`, `종목은\?`, 명예의 전당, `매도 (?:촉발/폭탄/행렬)`, 반토막, `\d+배 뛴`, earnings report, what to expect, `stock (?:price/forecast)` |
| 증시 말머리 | [강세], [약세], [특징], [종목], [테마], [시황] 등 대괄호 말머리 |
| 증권사·주가 | 한국투자, nh투자, kb증권, 삼성증권, 미래에셋, 대신증권, 키움증권, 신한투자, 하나증권, 메리츠증권, 유안타, 리서치센터, 목표주가, 투자의견, 상승 마감, 하락 마감, 주가 전망, 주가 추이, 주가 |
| 영문 주가 | stock, shares, nasdaq, nyse, tse:, price target, buy rating, sell rating, hold rating, downgrade, upgrade, analyst, earnings per share, eps, dividend, market cap, short interest, hedge fund, institutional invest, results beat, p/e ratio, valuation, trading at, 52-week, moving average, zacks, motley fool, seeking alpha, `why .* stock`, should you buy, undervalued, overvalued, fair value, intrinsic value, `narrative\?`, investors, initiated at, initiates, reiterat, outperform, underperform, overweight, underweight, rating, margin trading, earnings preview, wall street, better buy, `vs\.?\s`, etf, `research reports?`, market is going to, market size, cagr, `(?:loses/gains/rises/falls/drops/jumps/climbs/slides) \d+(?:\.\d+)? (?:percent/%)`, `pre-?market`, after-hours, lobbying, lobbyist |
| 스팸·채용 | 토토, 카지노, 바카라, 슬롯, 채용, 인턴, 신입, 공채, 경력직, 뽑는다, 일자리 박람회, 취업 박람회, 현장 면접 |
| 차단 매체 | seeking alpha, simply wall, marketbeat, zacks, tipranks, motley fool, benzinga, gurufocus, stocktitan, smartkarma, ad hoc news, tradingview, moomoo, coinmarketcap, openpr |
| 차단 주소 | `job-post\.co\.kr`, view_photo, image_popup, /photo/, `simplywall\.st`, `tradersunion\.com`, `tradingkey\.com`, `calgaryroughnecks\.com` |

- 영문 제목 기사는 해외 기업(4그룹) 칸에만 넣는다. 국내사로 매칭되면 '영문 국내사'로 제외.

### 4-3. 동명이인·오탐 (회사별)

회사명이 제목에 있어도 아래 단어가 함께 있으면 그 회사 기사로 보지 않는다. '제2의 ASML'처럼 다른 회사를 빗댄 표현도 제외.

| 회사 | 제외 키워드 |
|---|---|
| AP시스템 | 중국, 거버넌스 강화, esg 보고서, 우드맥킨지, woodmac, 태양광, 인버터, solar, inverter |
| ASML | 니콘, 캐논, 재도전장, 도전장, 장악한 |
| KLA | 코소보, kosovo, 해방군, liberation army, 전쟁 범죄, 헤이그 |
| 교세라 | 교세라 돔, 돔서, 르세라핌, 콘서트, 공연, 팬미팅, 월드 투어, 내한, 걸그룹, 아이돌, 오릭스, 한신, 야구, 야마가타 |
| 교세라한국 | 교세라 돔, 돔서, 르세라핌, 콘서트, 공연, 팬미팅, 월드 투어, 내한, 걸그룹, 아이돌, 오릭스, 한신, 야구 |
| 동우화인켐 | 옛 동우화인켐, 부지 |
| 디아이 | 디아이홀딩스, 디아이텍, 디아이지, 어드밴텍, advantech, 디아이에프엠, difm, 디아이동일, 디아이씨, adi, 아나로그디바이스, sdi, 배터리, holding, asml, 디바인, divine, 변동 원인, 주식 마감, nvidia, 슈퍼마이크로, 3di, 도쿄일렉트론, 디아이랩, 디아이파워, 디아이건설, 엑스디아이 |
| 디엔에프 | 서경디엔에프, 서경dnf |
| 머크퍼포먼스머티리얼즈 | 제약, 의약, 신약, 임상, 바이오, 치료제 |
| 솔브레인 | 솔브레인홀딩스, 홀딩스 |
| 에바라 | jitsugyo, 에바라실업 |
| 에스티아이 | 여론조사, 지지, 응답, 복당, 대통령, 정당, 찬성, 반대, 국힘, 민주당, 후보 |
| 에프에스티 | 에프에스티코리아, 제네텍, 보안, cctv |
| 와이씨 | 예측, 가상자산, 블록체인, 스타트업, 달바, 성과보수 |
| 유진테크 | 유진테크놀로지 |
| 제이티 | 제이티에코, 걸그룹, 아이돌, 데뷔, 엔터, 제이티 코리아, 저축은행, 캐피탈, jtbc, 제이티비씨, jt방송, jt비씨, 제이티시스템, 제이티넷, 제이티이엔지, 제이티전자 |
| 케이씨 | kc 인증, kc 마크, `[가-힣]케이씨`, 케이씨지, kcg, 케이씨씨, kcc, 케이씨에스, 케이씨티, 선박, 방식, 방오, 조선, `^pkc`, pkc, 케이씨피드, hkc, 케이씨텍, 제이케이씨, `케이씨(?:산업/모터스/엠씨/컴퍼니/삼호/글라스/인더스트리얼/파워/안전기술/코트렐/피/그룹)`, `kc (?:그린/인더스트리얼/글라스/산업/모터스)`, 엔베스터, 트루블루, 아스트라, 영실업, 미래엔, 조선 기자재, 조선 부품 |
| 테스 | 테스티노, 테스터, 미용, 의료기기, 강소기업, 바이오, 두산테스나, 비공개, 베타, 스트레스, 게임, nasa, 나사, 망원경, `테스\W*형`, 필라테스, 요가, 골대체재, 드퓨신테스, 시지바이오, 노보시스, 테스토닉, 사이테스, cites, 야생동물, 멸종위기, 파충류, 희귀동물, 밀수, 밀매, 테스티파이, 테스토스, 테스코, `t\.e\.s\.s`, 아크리테스, 테스라, 넥슨, 마비노기, 테스트, 신테스, tplo, 정형외과, 동물병원, 수의, cbt, obt, biff, 영화, 배우, 감독, 바르텔레미, 드라마, 테스나 |
| 텔레트론 | 가든그로브, 지점, teletron, 라디오 |
| 티에스이 | 엘디티 |
| 파나소닉 | 산요, sanyo |
| 프로텍 | 세아프로텍, 프로텍티브, 코리아프로텍, 화장품, 뷰티, 쿠션, 선크림, 케이스, 보호필름, 아이폰, 갤럭시, 프로텍트, protect, 사이버작전, 프로텍션, 프로텍터, 아세아프로텍, 시큐어, 코나아이, 카드, 버노바, 아카데미, 요하네스버그, 남아공, 수료 |
| 피에스케이 | 피에스케이홀딩스, 홀딩스, `sgc (?:e & c/이앤씨)(?:가/는)?[^.]{0,120}수주` |
| 한국알박 | 알박크라이오, 크라이오, cryogenics |
| 후성 | 후성유전, 유전체, 유전학, 유전 편집, 에피크리스퍼, 심포지엄 |

- 더 긴 다른 회사명 안에 든 이름은 매칭하지 않는다 (예: '디아이텍' 안의 '디아이').
- 제목이 'A사, …'로 시작하면 A사(·로 이어진 회사 포함)의 소식으로 본다.

## 5. 중복 제거·보관 한도

- 회사별로 같은 제목(정규화 기준)은 한 번만. DART 공시는 접수번호가 다르면 제목이 같아도 별개 공시.
- 잘린 네이버 제목은 같은 회사의 더 긴 제목이 있으면 생략.
- 유사 기사 묶음: 유사도 0.55 이상이면 같은 소식으로 묶고, 기사당 유사기사 최대 1건 표시. 금액만 같은 것은 같은 사건으로 보지 않는다.
- 회사별 보관: 국문 최신 30건 + 영문 최신 5건
- 회사별 표시: 최대 2건
- 수집 0건이면 이전 발행본을 지키기 위해 새 발행을 중단한다.

## 6. 분류·중요도

| 분류 | 가중치 |
|---|---:|
| 수주·협력 | 5 |
| 사업재편 | 5 |
| 실적 | 4 |
| 투자·증설 | 4 |
| 기술·제품 | 4 |
| 자금조달 | 3 |
| 분쟁·소송 | 3 |
| 경영·인사 | 2 |
| 시장·전망 | 2 |
| 공시 | 2 |
| ESG·사회 | 1 |
| 행사·방문 | 1 |
| 기타동향 | 1 |
| 지분변동 | -3 |

- 분류 판정 순서: 사업재편 → 지분변동 → 수주·협력 → 자금조달 → 실적 → 투자·증설 → 분쟁·소송 → 기술·제품 → 경영·인사 → 시장·전망 → 행사·방문 → ESG·사회 (먼저 맞는 분류 적용, 없으면 기타동향)
- 낮은 비중 분류(ESG·사회, 기타동향, 행사·방문)는 회사당 1건만, 중요 소식이 있으면 양보
- '이번 주 주요 소식': 가중치 4 이상 중 6건
- 의견·전망성 제목 감점 키워드: 주목, 관건, 가능성, 기대감, 전망이다, 수혜, 전략, 분석, 리포트, 칼럼, 인터뷰, 질문, 리스크, 변수, 엇갈, 갈 종목
- 신뢰 매체 우대: 전자신문, 디일렉, 더벨, 한국경제, 매일경제, 서울경제, 조선비즈, 연합뉴스, 이데일리, 아시아경제, 머니투데이, 파이낸셜뉴스, 뉴시스, 대한경제, 지디넷코리아, 딜사이트
- 저신뢰 매체 후순위: 제주교통복지신문, 잡포스트, 비건뉴스, 후생신보, 금융소비자뉴스
