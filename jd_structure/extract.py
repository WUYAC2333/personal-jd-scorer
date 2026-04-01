"""字段抽取：薪资、年限、学历、公司属性（规则 + 容错）。"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jd_structure.schema import CompanyMeta, SourceSpan


# 薪资：x-yK、xK·13薪、年薪、元/天
SALARY_PATS = [
    re.compile(
        r"((?:年薪\s*)?\d+(?:\.\d+)?\s*[-~至]\s*\d+(?:\.\d+)?\s*(?:万|元|K|k|W|w)(?:/年)?(?:\s*·\s*\d+薪)?)"
    ),
    re.compile(r"(\d+(?:\.\d+)?\s*(?:K|k|万)\s*·\s*\d+薪)"),
    re.compile(r"(\d+\s*[-~至]\s*\d+\s*(?:K|k))"),
]

EXP_PATS = re.compile(
    r"(经验不限|不限经验|\d+\s*[-~至]\s*\d+\s*年|\d+\s*年及以上|\d+\s*年以上|"
    r"\d+\s*年\s*以上|应届|在校生)",
    re.I,
)

EDU_PATS = re.compile(
    r"(博士|硕士(?:研究生)?|本科(?:及以上)?|大专(?:及以上)?|专科(?:及以上)?|学历不限|统招(?:本科|硕士))",
    re.I,
)

# 融资阶段
FUNDING_PATS = re.compile(
    r"(未融资|天使轮|A轮|B轮|C轮|D轮及以后|已上市|上市公司|战略融资|Pre-[AB]|并购)",
    re.I,
)

# 规模
SCALE_PATS = re.compile(r"(\d+\s*[-~至]\s*\d+\s*人|(?:少于|超过)?\d+\s*人|几万人|万人以上)", re.I)


def first_match_span(text: str, pattern: re.Pattern[str]) -> tuple[str | None, SourceSpan | None]:
    m = pattern.search(text)
    if not m:
        return None, None
    span: SourceSpan = {
        "start": m.start(),
        "end": m.end(),
        "text_preview": m.group(0)[:120],
    }
    return m.group(0), span


def extract_salary_raw(text: str) -> tuple[str | None, SourceSpan | None]:
    best: tuple[str, int, int] | None = None
    for pat in SALARY_PATS:
        for m in pat.finditer(text):
            seg = m.group(1) if m.lastindex else m.group(0)
            if best is None or len(seg) > len(best[0]):
                best = (seg, m.start(), m.end())
    if not best:
        return None, None
    span: SourceSpan = {
        "start": best[1],
        "end": best[2],
        "text_preview": best[0][:120],
    }
    return best[0], span


def extract_experience_raw(text: str) -> tuple[str | None, SourceSpan | None]:
    m = EXP_PATS.search(text)
    if not m:
        return None, None
    span: SourceSpan = {"start": m.start(), "end": m.end(), "text_preview": m.group(0)[:120]}
    return m.group(0), span


def extract_education_raw(text: str) -> tuple[str | None, SourceSpan | None]:
    m = EDU_PATS.search(text)
    if not m:
        return None, None
    span: SourceSpan = {"start": m.start(), "end": m.end(), "text_preview": m.group(0)[:120]}
    return m.group(0), span


def parse_company_block(company_text: str) -> tuple[CompanyMeta, SourceSpan | None]:
    lines = [ln.strip() for ln in company_text.split("\n") if ln.strip()]
    funding = scale = industry = None
    candidates_industry: list[str] = []
    for ln in lines:
        fm = FUNDING_PATS.search(ln)
        if fm and funding is None:
            funding = fm.group(0)
        sm = SCALE_PATS.search(ln)
        if sm and scale is None:
            scale = sm.group(0)
        if not fm and not sm and 2 <= len(ln) <= 40:
            if "人" not in ln and "融资" not in ln:
                candidates_industry.append(ln)
    # 行业：取最后一个像行业的候选（避开公司名单独一行）
    if candidates_industry:
        industry = candidates_industry[-1]
    meta: CompanyMeta = {
        "funding": funding,
        "scale": scale,
        "industry": industry,
        "raw_lines": lines[:12],
    }
    return meta, None


def extract_header_title_location(
    header: str, full_text: str
) -> tuple[str | None, SourceSpan | None, str | None, SourceSpan | None]:
    """首段非空行作 title；次行常见「城市 年限 学历」。"""
    lines = [ln.strip() for ln in header.split("\n") if ln.strip()]
    title = loc = None
    tspan = lspan = None
    if lines:
        first = lines[0]
        idx = full_text.find(first)
        if idx >= 0:
            title = first
            tspan = {"start": idx, "end": idx + len(first), "text_preview": first[:120]}
    if len(lines) >= 2:
        second = lines[1]
        if re.search(r"(年|本科|硕士|大专|博士|专科|学历)", second) or re.search(
            r"^(北京|上海|广州|深圳|杭州|成都|南京|武汉|苏州|西安|厦门|重庆|天津)", second
        ):
            idx = full_text.find(second)
            if idx >= 0:
                loc = second
                lspan = {"start": idx, "end": idx + len(second), "text_preview": second[:120]}
    return title, tspan, loc, lspan


def salary_conflict(text: str) -> bool:
    """多段冲突薪资区间（简单启发）。"""
    nums = []
    for m in re.finditer(r"(\d+)\s*[-~至]\s*(\d+)\s*[Kk万]", text):
        nums.append((int(m.group(1)), int(m.group(2))))
    if len(nums) <= 1:
        return False
    # 若两组区间中心差距过大
    def mid(a: tuple[int, int]) -> float:
        return (a[0] + a[1]) / 2.0

    mids = [mid(x) for x in nums]
    return max(mids) / max(min(mids), 1) > 2.5
