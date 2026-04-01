"""预清洗：全角半角、空白归一、去重短句、小范围错别字（保守）。"""

from __future__ import annotations

import re
import unicodedata


# 常见错别字：仅小范围替换，避免误伤专业词
TYPO_MAP: tuple[tuple[str, str], ...] = (
    ("帐", "账"),  # 财税场景常见
    ("帐号", "账号"),
)


def normalize_unicode(s: str) -> str:
    return unicodedata.normalize("NFKC", s)


def normalize_whitespace(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[ \t\u3000]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def apply_typo_map(s: str) -> str:
    for a, b in TYPO_MAP:
        s = s.replace(a, b)
    return s


def dedupe_consecutive_short_lines(s: str, max_len: int = 40) -> str:
    """去掉连续重复短行（如「在线」「刚刚活跃」重复出现）。"""
    lines = s.split("\n")
    out: list[str] = []
    prev_norm: str | None = None
    for line in lines:
        stripped = line.strip()
        if (
            len(stripped) <= max_len
            and stripped
            and prev_norm is not None
            and stripped == prev_norm
        ):
            continue
        out.append(line)
        if stripped:
            prev_norm = stripped
    return "\n".join(out)


def preprocess(raw: str) -> str:
    """轻清洗，不改变语义；输出 canonical 文本供分段与 span 使用。"""
    s = normalize_unicode(raw)
    s = normalize_whitespace(s)
    s = apply_typo_map(s)
    s = dedupe_consecutive_short_lines(s)
    return s


def span_slice(text: str, start: int, end: int) -> str:
    return text[max(0, start) : min(len(text), end)]
