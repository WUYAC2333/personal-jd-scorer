"""parse_confidence：高 / 中 / 低。"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jd_structure.schema import ParseConfidence, StructuredJD


def compute_parse_confidence(row: StructuredJD, segment_notes: list[str]) -> ParseConfidence:
    has_sal = bool(row.get("salary_raw"))
    has_resp = bool(row.get("responsibilities") and len(row["responsibilities"] or "") > 30)
    has_req = bool(row.get("requirements") and len(row["requirements"] or "") > 30)

    missing = sum(1 for x in (has_sal, has_resp, has_req) if not x)

    if "weak_structure" in segment_notes or "salary_conflict" in segment_notes:
        return "low"
    if missing == 0:
        return "high"
    if missing <= 2:
        return "medium"
    return "low"


def annotate_notes(row: StructuredJD, segment_notes: list[str], extra: list[str]) -> None:
    base = list(segment_notes) + extra
    row["parse_notes"] = base
