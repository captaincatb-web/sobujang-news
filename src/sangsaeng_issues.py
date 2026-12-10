"""상생협력 홍보 이슈 그룹화 — 제목이 달라도 같은 홍보 소재인 기사를 하나의 Issue ID로 묶는다.

1단계(자동, 매 수집): 같은 회사·가까운 날짜·핵심어(프로그램명, 지원 규모, 협약 기관, 주제어) 겹침으로 묶는다.
   애매한 경우(점수가 경계 구간)는 '검증 대기'로 표시한다.
2단계(Claude 검토): data/sangsaeng/issue_overrides.json 에 병합·분리·이슈명·Program ID를 기록하면 자동 결과보다 우선한다.
   화면의 '이슈 편집'에서 만든 병합·분리 내역도 같은 파일 형식이다.

동일 사업의 신규 발표·협약·실행·성과는 별개 이슈로 두고 같은 Program ID로 잇는다.
"""
import hashlib
import json
import re
from datetime import date

from src import sangsaeng_news as sn

OVERRIDES = sn.DATA_DIR / "issue_overrides.json"
WINDOW_DAYS = 10        # 이슈의 마지막 기사로부터 이 기간 안의 기사만 같은 이슈 후보
JOIN, GRAY = 0.42, 0.30  # 점수 ≥ JOIN 같은 이슈, GRAY~JOIN 은 묶되 검증 대기

# 프로그램(사업) 사전 — 같은 사업의 다른 단계(발표·협약·성과)를 잇는 Program ID
PROGRAMS = [
    ("P-FUND", "상생펀드·납품대금 지원", r"상생\s*펀드|동반\s*성장\s*펀드|납품\s*대금|대금\s*지원|물대|조기\s*지급|상생\s*결제|저리|무이자|금리|대출|보증"),
    ("P-TRINITY", "트리니티 팹(소부장 실증 팹)", r"트리니티|Trinity|시험장|실증\s*팹|공동\s*팹|테스트\s*팹|개방형"),
    ("P-RND", "협력사 R&D·기술개발 지원", r"R&D|연구\s*개발|개발비|실패.{0,6}보상|기술\s*혁신|공동\s*개발"),
    ("P-PATENT", "기술나눔·특허 무상 이전", r"기술\s*나눔|특허.{0,10}(?:무상|이전|나눔)|무상\s*이전"),
    ("P-SMART", "스마트공장·제조 AI 전환", r"스마트\s*(?:공장|팩토리)|제조\s*혁신|AI\s*전환|AX|AI transformation"),
    ("P-INCENT", "협력사 성과공유·인센티브", r"인센티브|성과\s*공유|장려금|격려금|생산\s*장려"),
    ("P-INDEX", "동반성장지수 평가", r"동반\s*성장\s*지수|S\s*등급|최우수\s*등급|shared growth index"),
    ("P-AWARD", "협력사 시상·우수 협력사", r"우수\s*협력|협력\s*(?:사|업체)\s*상|시상|어워드|award"),
    ("P-DAY", "협력사 초청·소통 행사", r"ThanksFULL|서울랜드|가족|Together|감사\s*의?\s*날|데이|DAY|Day|간담회|총회|협의회|워크숍|"
                                  r"한마음|초청"),
    ("P-SAFETY", "협력사 안전·환경·ESG", r"안전|ESG|탄소|RE100|재생\s*에너지|PPA|공급망\s*실사"),
    ("P-HR", "협력사 채용·교육", r"채용|박람회|아카데미|교육|인재|취업"),
    ("P-STARTUP", "스타트업·C랩", r"C랩|스타트업|창업"),
    ("P-LOCAL", "지역 상생(상생마켓·상품권 등)", r"상생\s*마켓|농특산물|온누리|상품권|골목|지역"),
]
PROGRAM_RE = [(pid, name, re.compile(rx, re.I)) for pid, name, rx in PROGRAMS]

_STOP = set("삼성전자 삼성 sk하이닉스 하이닉스 sk samsung hynix electronics 협력사 협력업체 협력회사 상생 상생협력 동반성장 지원 확대 강화 "
            "함께 위해 나선다 나서 추진 개최 진행 the and for to of in with its on a 기업 중소기업 반도체 종합 단독 속보 사장 대표".split())
_AMOUNT_RE = re.compile(r"\d[\d,.]*\s*(?:조|억|만)\s*원?|\$\s*[\d.]+\s*(?:billion|bn|million|B\b)|[\d.]+\s*(?:billion|trillion)\s*won", re.I)
_QUOTED_RE = re.compile(r"['‘’\"“”「」『』<>《》]([^'‘’\"“”「」『』<>《》]{2,25})['‘’\"“”「」『』<>《》]")
_ORG_RE = re.compile(r"[가-힣A-Za-z]{2,10}(?:부|청|처|원|회|은행|銀|재단|공사|대학교|대학|대|시|도|군)(?=[,·와과\s]|$)")


def art_id(row: dict) -> str:
    return "A-" + hashlib.sha1((sn._link_key(row["link"]) or row["title"]).encode()).hexdigest()[:10]


def _tokens(title: str) -> set:
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", title.lower())
    toks = set(re.findall(r"[가-힣]{2,}|[a-z][a-z0-9&]{1,}", t)) - _STOP
    out = set()
    for w in toks:  # 한글 조사 대충 떼기
        w = re.sub(r"(?:에게|에서|으로|와|과|의|에|를|을|은|는|이|가|도|로)$", "", w) if re.match(r"[가-힣]", w) and len(w) > 2 else w
        if w and w not in _STOP:
            out.add(w)
    return out


def _amounts(title: str) -> set:
    return {re.sub(r"[\s,원]", "", m.group(0)).lower() for m in _AMOUNT_RE.finditer(title)}


def _program(title: str) -> tuple:
    for pid, name, rx in PROGRAM_RE:
        if rx.search(title):
            return pid, name
    return "", ""


def features(row: dict) -> dict:
    t = row["title"]
    return {"tok": _tokens(t), "amt": _amounts(t), "q": {q.strip().lower() for q in _QUOTED_RE.findall(t)},
            "org": set(_ORG_RE.findall(t)), "prog": _program(t)[0]}


def score(f: dict, g: dict) -> float:
    """두 기사(또는 이슈 대표 특징)의 같은 소재 점수 0~1"""
    if not f["tok"] or not g["tok"]:
        return 0.0
    inter = len(f["tok"] & g["tok"])
    s = inter / min(len(f["tok"]), len(g["tok"]))  # 짧은 제목 기준 겹침
    s = 0.6 * s + 0.4 * (inter / len(f["tok"] | g["tok"]))
    if f["amt"] and g["amt"]:
        s += 0.25 if f["amt"] & g["amt"] else -0.25   # 지원 규모가 다르면 다른 소재일 가능성
    if f["q"] & g["q"]:
        s += 0.25                                      # 같은 행사·프로그램명(따옴표)
    if f["org"] & g["org"]:
        s += 0.1                                       # 같은 협약 기관
    if f["prog"] and g["prog"]:
        s += 0.1 if f["prog"] == g["prog"] else -0.15
    return max(0.0, min(1.0, s))


def load_overrides() -> dict:
    try:
        d = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d.setdefault("assign", {})   # 기사 ID → 이슈 ID (병합·분리)
    d.setdefault("issues", {})   # 이슈 ID → {title, program, program_name, kind, status, note}
    d.setdefault("exclude", [])  # 홍보 기사가 아닌 것으로 확인된 기사 ID (집계에서만 제외, 데이터는 보존)
    return d


def _co_keys(co: str) -> list:
    return ["삼성전자", "SK하이닉스"] if co == "공동" else [co]


def group(rows: list, overrides: dict | None = None) -> tuple:
    """rows(언론 기사+공식 발표) → (기사별 {id, issue, conf, score}, 이슈 목록)"""
    ov = overrides if overrides is not None else load_overrides()
    excl = set(ov["exclude"])
    order = sorted((r for r in rows if art_id(r) not in excl), key=lambda r: (r["d"], r["title"]))
    issues, assign = [], {}
    for r in order:
        aid = art_id(r)
        f = features(r)
        if aid in ov["assign"]:
            assign[aid] = {"issue": ov["assign"][aid], "conf": "확인", "score": 1.0}
            continue
        d = date.fromisoformat(r["d"])
        best, bs = None, 0.0
        for iss in reversed(issues[-300:]):
            if iss["co"] != r["co"] or (d - iss["last"]).days > WINDOW_DAYS:
                continue
            s = max(score(f, m) for m in iss["members"][-12:])
            if s > bs:
                best, bs = iss, s
        if best is not None and bs >= GRAY:
            best["members"].append(f)
            best["last"] = max(best["last"], d)
            assign[aid] = {"issue": best["id"], "conf": "자동" if bs >= JOIN else "검증 대기", "score": round(bs, 2)}
        else:
            iid = "I-" + aid[2:]
            issues.append({"id": iid, "co": r["co"], "last": d, "members": [f]})
            assign[aid] = {"issue": iid, "conf": "자동", "score": 1.0}
    # 이슈 요약
    by_issue = {}
    for r in order:
        a = assign[art_id(r)]
        by_issue.setdefault(a["issue"], []).append((r, a))
    out = []
    for iid, members in by_issue.items():
        members.sort(key=lambda x: x[0]["d"])
        rs = [m[0] for m in members]
        meta = ov["issues"].get(iid, {})
        press_rows = [x for x in rs if not sn.official_of(x)]
        lead = (sorted(press_rows or rs, key=lambda x: (x["d"], -len(_tokens(x["title"]))))[0])
        pid, pname = meta.get("program") or "", meta.get("program_name") or ""
        fixed = bool(pid)
        if not pid:
            for x in rs:
                pid, pname = _program(x["title"])
                if pid:
                    break
        cos = {x["co"] for x in rs}
        co = "공동" if "공동" in cos or len(cos) > 1 else next(iter(cos))
        cats = {}
        for x in rs:
            cats[x["cat"]] = cats.get(x["cat"], 0) + 1
        pending = any(m[1]["conf"] == "검증 대기" for m in members)
        out.append({
            "id": iid, "co": co, "title": meta.get("title") or lead["title"], "start": rs[0]["d"], "end": rs[-1]["d"],
            "cat": meta.get("cat") or max(cats.items(), key=lambda kv: (kv[1], kv[0] != sn.OTHER))[0],
            "program": pid if fixed else ((co_prefix(co) + pid) if pid else "P-" + iid[2:]), "program_name": pname or (meta.get("title") or lead["title"])[:40],
            "kind": meta.get("kind") or "", "status": meta.get("status") or ("검증 대기" if pending else "자동"),
            "note": meta.get("note") or "",
        })
    out.sort(key=lambda i: i["start"])
    return assign, out


def co_prefix(co: str) -> str:
    return {"삼성전자": "SEC-", "SK하이닉스": "SKH-"}.get(co, "JNT-")


ARTICLE_KINDS = ("공식 발표", "통신사", "보도자료 기반(추정)", "독자 취재(추정)")
_OWN_RE = re.compile(r"\[(?:단독|기획|분석|심층|진단|인터뷰|르포|현장|칼럼|사설|기자수첩|Field Report|이슈)[^\]]*\]|단독|인터뷰|르포|사설|칼럼|분석\]|기자수첩", re.I)


def article_kind(row: dict, issue_press_n: int, days_from_start: int) -> str:
    """기사 유형 추정. 공식 뉴스룸 > 통신사 > 독자 취재 표시 > 여러 매체가 같은 날 앞뒤로 받은 기사는 보도자료 기반"""
    if sn.official_of(row):
        return "공식 발표"
    if sn.press_name(row.get("press")) in sn.WIRE_PRESS or sn.press_key(row.get("press")) in {sn.press_key(p) for p in sn.WIRE_PRESS}:
        return "통신사"
    if _OWN_RE.search(row["title"]):
        return "독자 취재(추정)"
    if issue_press_n >= 3 and days_from_start <= 3:
        return "보도자료 기반(추정)"
    return "독자 취재(추정)"
