"""噪声识别：福利串、HR 签名、宣传语；写入 noise_blocks。"""

from __future__ import annotations

import re

from jd_structure.schema import NoiseBlock, SourceSpan


WELFARE_DENSE = re.compile(
    r"(五险一金|下午茶|团建|带薪年假|股票期权|年终奖|定期体检|补充医疗保险|"
    r"交通补助|节日福利|生日福利|高温补贴|餐补|员工旅游|工龄|夜班补助|零食|通讯补贴|全勤奖|保底工资|季度调薪)",
    re.I,
)

HR_LINE = re.compile(
    r"^(?:.*(?:先生|女士))\s*$|"
    r"^(?:在线|刚刚活跃|今日活跃)\s*$|"
    r"^(?:[\s·]*HRBP\s*)$|"
    r"^(?:招聘者)\s*$",
    re.I,
)

SLOGAN_HINT = re.compile(
    r"^(?:我们致力于|愿景是|使命是|企业文化).{0,120}$",
    re.I,
)


def classify_line_noise(line: str) -> str | None:
    t = line.strip()
    if not t:
        return None
    if HR_LINE.match(t):
        return "hr_signature"
    if SLOGAN_HINT.match(t):
        return "slogan"
    if len(t) > 60 and WELFARE_DENSE.search(t):
        if not re.search(r"(负责|主导|推进|熟悉|掌握|经验|优先|及以上)", t):
            return "welfare"
    return None


def extract_top_welfare_blob(text: str, search_limit: int = 2000) -> tuple[int, int] | None:
    """首段连续福利关键词密集且无动词职责句的长行。"""
    head = text[:search_limit]
    for m in re.finditer(r"[^\n]+", head):
        seg = m.group(0).strip()
        if len(seg) < 50:
            continue
        hits = len(WELFARE_DENSE.findall(seg))
        if hits >= 3 and not re.search(r"(负责|岗位职责|任职要求|你将)", seg):
            return m.start(), m.end()
    return None


def _line_byte_offset(lines: list[str], line_idx: int) -> int:
    o = 0
    for j in range(line_idx):
        o += len(lines[j]) + 1
    return o


def _prev_nonempty_line(lines: list[str], idx: int) -> str | None:
    j = idx - 1
    while j >= 0:
        s = lines[j].strip()
        if s:
            return s
        j -= 1
    return None


def strip_trailing_noise_lines(text: str) -> tuple[str, list[tuple[int, int, str]]]:
    """从末尾剥离 HR/状态/附属短行，返回 (trimmed, ranges on **original** text)."""
    if not text:
        return text, []
    lines = text.split("\n")
    last_keep = len(lines) - 1
    while last_keep >= 0:
        t = lines[last_keep].strip()
        if not t:
            last_keep -= 1
            continue
        k = classify_line_noise(t)
        if k:
            last_keep -= 1
            continue
        if t in ("·", "—", "-", "…"):
            last_keep -= 1
            continue
        prev_n = _prev_nonempty_line(lines, last_keep)
        if prev_n and classify_line_noise(prev_n):
            # 公司名/短行跟在「刚刚活跃」等噪声后
            last_keep -= 1
            continue
        break
    if last_keep >= len(lines) - 1:
        return text, []
    tail_start = last_keep + 1
    st = _line_byte_offset(lines, tail_start)
    tail_text = text[st:].strip()
    if not tail_text:
        return text[:st].rstrip(), []
    # 精确到原文末尾
    en = len(text)
    return text[:st].rstrip(), [(st, en, "hr_signature")]


def ranges_to_noise_blocks(text: str, ranges: list[tuple[int, int, str]]) -> list[NoiseBlock]:
    blocks: list[NoiseBlock] = []
    for st, en, kind in ranges:
        snippet = text[st:en]
        span: SourceSpan = {
            "start": st,
            "end": en,
            "text_preview": snippet[:160],
        }
        k = kind if kind in ("welfare", "hr_signature", "slogan", "duplicate_short", "other") else "other"
        blocks.append(NoiseBlock(kind=k, text=snippet, source_span=span))  # type: ignore[arg-type]
    return blocks
