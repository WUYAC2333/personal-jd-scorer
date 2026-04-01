"""端到端：预清洗 → 分段 → 抽取 → 噪声 → 置信度。"""

from __future__ import annotations

from jd_structure.confidence import annotate_notes, compute_parse_confidence
from jd_structure.extract import (
    extract_education_raw,
    extract_experience_raw,
    extract_header_title_location,
    extract_salary_raw,
    parse_company_block,
    salary_conflict,
)
from jd_structure.noise import extract_top_welfare_blob, ranges_to_noise_blocks, strip_trailing_noise_lines
from jd_structure.preprocess import preprocess
from jd_structure.schema import CompanyMeta, SourceSpan, StructuredJD
from jd_structure.segment import segment_normalized, span_in_full


def structure_jd_record(raw_jd_text: str, record_id: str | None = None) -> StructuredJD:
    norm = preprocess(raw_jd_text)
    top_blob = extract_top_welfare_blob(norm)

    trimmed, tail_ranges = strip_trailing_noise_lines(norm)
    seg = segment_normalized(trimmed)

    # 尾部 HR 从各段剥离：若段落在 trimmed 内，用 trimmed 中的子串定位
    def align(s: str | None) -> str | None:
        if not s:
            return None
        i = trimmed.find(s.strip())
        if i >= 0:
            return trimmed[i : i + len(s)].strip()
        return s.strip()

    resp = align(seg.responsibilities)
    req = align(seg.requirements)
    bonus = align(seg.bonus)

    sal, sal_span = extract_salary_raw(norm)
    exp, exp_span = extract_experience_raw(norm)
    edu, edu_span = extract_education_raw(norm)

    if salary_conflict(norm):
        seg.notes.append("salary_conflict")

    title, tspan, loc, lspan = extract_header_title_location(seg.header, norm)
    if not title:
        # 标题可能含薪资：整行
        first = norm.split("\n")[0].strip() if norm.strip() else None
        if first:
            title = first
            tspan = {"start": 0, "end": len(first), "text_preview": first[:120]}

    company_meta: CompanyMeta = {"funding": None, "scale": None, "industry": None}
    cmspan: SourceSpan | None = None
    if seg.company_block:
        company_meta, _ = parse_company_block(seg.company_block)
        sp = span_in_full(norm, seg.company_block)
        if sp:
            cmspan = {"start": sp[0], "end": sp[1], "text_preview": norm[sp[0] : sp[1]][:120]}

    rsp = span_in_full(norm, resp) if resp else None
    rq = span_in_full(norm, req) if req else None
    rb = span_in_full(norm, bonus) if bonus else None

    noise_blocks = ranges_to_noise_blocks(norm, tail_ranges)
    if top_blob:
        st, en = top_blob
        noise_blocks.insert(
            0,
            {
                "kind": "welfare",
                "text": norm[st:en],
                "source_span": {"start": st, "end": en, "text_preview": norm[st:en][:160]},
            },
        )

    row: StructuredJD = {
        "raw_jd_text": raw_jd_text,
        "normalized_text": norm,
        "title": title,
        "title_source_span": tspan,
        "location": loc,
        "location_source_span": lspan,
        "salary_raw": sal,
        "salary_source_span": sal_span,
        "experience_raw": exp,
        "experience_source_span": exp_span,
        "education_raw": edu,
        "education_source_span": edu_span,
        "company_meta": company_meta,
        "company_meta_source_span": cmspan,
        "responsibilities": resp,
        "responsibilities_source_span": (
            {"start": rsp[0], "end": rsp[1], "text_preview": norm[rsp[0] : rsp[1]][:120]} if rsp else None
        ),
        "requirements": req,
        "requirements_source_span": (
            {"start": rq[0], "end": rq[1], "text_preview": norm[rq[0] : rq[1]][:120]} if rq else None
        ),
        "bonus": bonus,
        "bonus_source_span": (
            {"start": rb[0], "end": rb[1], "text_preview": norm[rb[0] : rb[1]][:120]} if rb else None
        ),
        "noise_blocks": noise_blocks,
        "parse_confidence": "medium",
        "parse_notes": [],
    }
    if record_id is not None:
        row["id"] = record_id

    extra: list[str] = []
    if top_blob:
        extra.append("top_welfare_blob_detected")
    annotate_notes(row, seg.notes, extra)
    row["parse_confidence"] = compute_parse_confidence(row, seg.notes + extra)
    return row
