"""Structured JD schema: fields, source spans, parse confidence."""

from __future__ import annotations

from typing import Literal, TypedDict

try:
    from typing import NotRequired
except ImportError:
    from typing_extensions import NotRequired  # type: ignore[misc]


class SourceSpan(TypedDict):
    """Character offsets in **preprocessed** canonical text (`normalized_text`)."""

    start: int
    end: int
    text_preview: NotRequired[str]


class CompanyMeta(TypedDict):
    """融资、规模、行业等（规则抽取，可空）。"""

    funding: str | None
    scale: str | None
    industry: str | None
    raw_lines: NotRequired[list[str]]


class NoiseBlock(TypedDict):
    kind: Literal["welfare", "hr_signature", "slogan", "duplicate_short", "other"]
    text: str
    source_span: SourceSpan


ParseConfidence = Literal["high", "medium", "low"]


class StructuredJD(TypedDict):
    """单条 JD 结构化输出（与 jd_structured.schema.json 对齐）。"""

    id: NotRequired[str]
    raw_jd_text: str
    normalized_text: str
    title: str | None
    title_source_span: SourceSpan | None
    location: str | None
    location_source_span: SourceSpan | None
    salary_raw: str | None
    salary_source_span: SourceSpan | None
    experience_raw: str | None
    experience_source_span: SourceSpan | None
    education_raw: str | None
    education_source_span: SourceSpan | None
    company_meta: CompanyMeta
    company_meta_source_span: SourceSpan | None
    responsibilities: str | None
    responsibilities_source_span: SourceSpan | None
    requirements: str | None
    requirements_source_span: SourceSpan | None
    bonus: str | None
    bonus_source_span: SourceSpan | None
    noise_blocks: list[NoiseBlock]
    parse_confidence: ParseConfidence
    parse_notes: list[str]
    """人工可读说明：缺段、冲突、兜底分段等。"""
