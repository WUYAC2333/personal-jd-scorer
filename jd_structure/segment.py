"""分段切块：标题词典 + 正则；句式兜底。"""

from __future__ import annotations

import re
from dataclasses import dataclass


COMPANY_START = re.compile(r"(?:^|\n)\s*(公司基本信息|公司介绍)\s*(?:\n|$)", re.I)
JOB_DESC = re.compile(r"(?:^|\n)\s*职位描述\s*(?:\n|$)", re.I)

RESP_START = re.compile(
    r"(?:^|\n)\s*(岗位职责|工作职责|核心职责|你将负责)\s*[:：]?\s*(?:\n|$)",
    re.I,
)
REQ_START = re.compile(
    r"(?:^|\n)\s*(任职要求|任职资格|岗位要求|我们希望你|教育背景与经验|专业要求)\s*[:：]?\s*(?:\n|$)",
    re.I,
)
BONUS_START = re.compile(
    r"(?:^|\n)\s*(加分项|优先条件|bonus)\s*[:：]?\s*(?:\n|$)",
    re.I,
)

# 无标准标题时：从「职位描述」后到第一个强要求句式的兜底切分
REQ_SOFT = re.compile(
    r"(?:^|\n)\s*(?:本科及以上学历|学历要求|教育背景|专业要求|技能要求)\s*[:：]?",
    re.I,
)


@dataclass
class Segments:
    header: str
    company_block: str | None
    job_intro: str | None
    responsibilities: str | None
    requirements: str | None
    bonus: str | None
    notes: list[str]


def _find(pattern: re.Pattern[str], text: str, pos: int = 0) -> re.Match[str] | None:
    return pattern.search(text, pos)


def segment_normalized(text: str) -> Segments:
    notes: list[str] = []
    m_c = _find(COMPANY_START, text)
    m_j = _find(JOB_DESC, text)
    m_r = _find(RESP_START, text)
    m_q = _find(REQ_START, text)
    m_b = _find(BONUS_START, text)

    header_end = 0
    if m_c:
        header_end = m_c.start()
    elif m_j:
        header_end = m_j.start()
    else:
        header_end = min(m_r.start() if m_r else len(text), m_q.start() if m_q else len(text))

    header = text[:header_end].strip()

    company_block = None
    job_desc_start = 0
    if m_c and m_j and m_j.start() > m_c.start():
        company_block = text[m_c.end() : m_j.start()].strip()
        job_desc_start = m_j.end()
    elif m_j:
        company_block = None
        job_desc_start = m_j.end()
    elif m_c:
        next_after_c = m_c.end()
        j2 = _find(JOB_DESC, text, next_after_c)
        if j2:
            company_block = text[m_c.end() : j2.start()].strip()
            job_desc_start = j2.end()
        else:
            next_cut = len(text)
            if m_r:
                next_cut = min(next_cut, m_r.start())
            if m_q:
                next_cut = min(next_cut, m_q.start())
            company_block = text[m_c.end() : next_cut].strip()
            notes.append("no_job_desc_anchor")
            job_desc_start = next_cut
    else:
        job_desc_start = header_end

    # 主内容起点
    body_start = job_desc_start if (m_j or m_c) else header_end

    if m_r and m_q and m_r.start() < m_q.start():
        resp = text[m_r.end() : m_q.start()].strip()
        req_end = m_b.start() if m_b and m_b.start() > m_q.start() else len(text)
        req = text[m_q.end() : req_end].strip()
        bonus = None
        if m_b and m_b.start() > m_q.start():
            bonus = text[m_b.end() :].strip()
        job_intro = None
        if body_start < m_r.start():
            job_intro = text[body_start:m_r.start()].strip()
        notes.append("anchor_split_resp_req")
        return Segments(
            header=header,
            company_block=company_block,
            job_intro=job_intro or None,
            responsibilities=resp or None,
            requirements=req or None,
            bonus=bonus,
            notes=notes,
        )

    # 无职责锚点：职位描述到要求锚点之间视为职责/混合
    if m_q and not m_r:
        mid = text[body_start : m_q.start()].strip()
        req_end = m_b.start() if m_b and m_b.start() > m_q.start() else len(text)
        req = text[m_q.end() : req_end].strip()
        bonus = (
            text[m_b.end() :].strip()
            if m_b and m_b.start() > m_q.start()
            else None
        )
        notes.append("fallback_no_resp_anchor")
        return Segments(
            header=header,
            company_block=company_block,
            job_intro=None,
            responsibilities=mid or None,
            requirements=req or None,
            bonus=bonus,
            notes=notes,
        )

    if m_r and m_q and m_r.start() >= m_q.start():
        notes.append("anchor_order_conflict")

    # 无要求锚点：句式兜底 — 含「熟悉/掌握/经验」比例高的段落为要求
    if m_r and not m_q:
        tail = text[m_r.end() :].strip()
        split = heuristic_split_resp_req(tail)
        if split:
            resp, req = split
            notes.append("heuristic_req_split")
        else:
            resp = tail
            req = None
            notes.append("missing_req_anchor")
        job_intro = None
        if body_start < m_r.start():
            job_intro = text[body_start:m_r.start()].strip()
        return Segments(
            header=header,
            company_block=company_block,
            job_intro=job_intro,
            responsibilities=resp,
            requirements=req,
            bonus=None,
            notes=notes,
        )

    # 全无：整段兜底
    notes.append("weak_structure")
    mid = text[body_start:].strip()
    split = heuristic_split_resp_req(mid)
    if split:
        return Segments(
            header=header,
            company_block=company_block,
            job_intro=None,
            responsibilities=split[0],
            requirements=split[1],
            bonus=None,
            notes=notes,
        )
    return Segments(
        header=header,
        company_block=company_block,
        job_intro=None,
        responsibilities=mid,
        requirements=None,
        bonus=None,
        notes=notes,
    )


def heuristic_split_resp_req(block: str) -> tuple[str, str] | None:
    """按编号/段落统计「负责/主导」vs「熟悉/掌握/经验」密度切一刀。"""
    paras = re.split(r"\n\s*\n+", block)
    if len(paras) < 2:
        return None
    resp_score = []
    req_score = []
    for p in paras:
        r = len(re.findall(r"(负责|主导|推进|建设|设计|开发|实现)", p))
        q = len(re.findall(r"(熟悉|掌握|经验|优先|及以上|本科|硕士|学历)", p))
        resp_score.append(r)
        req_score.append(q)
    # 找第一个 req 明显高于 resp 的段落索引
    for i in range(1, len(paras)):
        if sum(req_score[i:]) > sum(resp_score[i:]) and req_score[i] >= 2:
            head = "\n\n".join(paras[:i]).strip()
            tail = "\n\n".join(paras[i:]).strip()
            if len(head) > 20 and len(tail) > 20:
                return head, tail
    return None


def span_in_full(full: str, sub: str | None) -> tuple[int, int] | None:
    if not sub:
        return None
    idx = full.find(sub)
    if idx < 0:
        return None
    return idx, idx + len(sub)
