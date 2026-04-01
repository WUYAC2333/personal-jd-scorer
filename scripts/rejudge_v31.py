# 本文件用于重新评估 golden_50_labeled_v3.1.jsonl 中的 JD，并输出到 gloden_50_labeled_v3.1.jsonl
from __future__ import annotations

import copy
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "archive" / "golden" / "gloden_50_labeled_v3_codex_judged.jsonl"
DST = ROOT / "eval" / "gloden_50_labeled_v3.1.jsonl"
RUBRIC = ROOT / "rubric_v3.1.md"


HIT = "hit"
MISS = "miss"

REC_STRONG = "\u5f3a\u70c8\u63a8\u8350"
REC_GO = "\u53ef\u6295"
REC_TRY = "\u51b2\u523a"
REC_NO = "\u4e0d\u6295"

LV_HIGH = "\u9ad8"
LV_MED = "\u4e2d"
LV_LOW = "\u4f4e"


def parse_multi_json(text: str) -> list[dict]:
    objs = []
    dec = json.JSONDecoder()
    i = 0
    n = len(text)
    while i < n:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break
        obj, j = dec.raw_decode(text, i)
        objs.append(obj)
        i = j
    return objs


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"[\n\r]+|[。；;]", text)
    return [p.strip() for p in parts if p.strip()]


def pick_evidence(text: str, keywords: list[str], fallback: str) -> str:
    for sentence in split_sentences(text):
        low = sentence.lower()
        for kw in keywords:
            if kw.lower() in low:
                return sentence[:220]
    return fallback[:220]


def parse_salary_lower(s: str) -> int | None:
    m = re.search(r"(\d+)\s*-\s*(\d+)K", s, flags=re.I)
    if not m:
        return None
    return int(m.group(1))


def decision_rank(label: str) -> int:
    order = {
        REC_NO: 0,
        REC_TRY: 1,
        REC_GO: 2,
        REC_STRONG: 3,
    }
    return order[label]


def min_decision(a: str, b: str) -> str:
    return a if decision_rank(a) <= decision_rank(b) else b


def base_decision(total: int) -> str:
    if total >= 75:
        return REC_STRONG
    if total >= 70:
        return REC_GO
    if total >= 65:
        return REC_TRY
    return REC_NO


def role_reason(level: str, evidence: str) -> str:
    if level == LV_HIGH:
        return (
            f"\u4ece\u201c{evidence}\u201d\u53ef\u89c1\uff0c"
            "\u5c97\u4f4d\u4e3b\u8d23\u5c31\u662f Agent/RAG/LLM \u5e94\u7528\u7cfb\u7edf\u5efa\u8bbe\u4e0e\u843d\u5730\uff0c"
            "\u4e3b\u8d23\u7eaf\u5ea6\u5224\u4e3a\u9ad8\u3002"
        )
    if level == LV_MED:
        return (
            f"\u4ece\u201c{evidence}\u201d\u53ef\u89c1\uff0c"
            "\u5c97\u4f4d\u867d\u5305\u542b LLM \u5e94\u7528\u5f00\u53d1\uff0c"
            "\u4f46\u540c\u65f6\u6df7\u5165\u5e73\u53f0/\u5168\u6808/\u884c\u4e1a\u573a\u666f/\u81ea\u52a8\u5316\u7b49\u804c\u8d23\uff0c"
            "\u4e3b\u8d23\u7eaf\u5ea6\u5224\u4e3a\u4e2d\u3002"
        )
    return (
        f"\u4ece\u201c{evidence}\u201d\u53ef\u89c1\uff0c"
        "\u5c97\u4f4d\u4e3b\u8d23\u66f4\u504f\u5e73\u53f0/\u8fd0\u7ef4/\u8bad\u7ec3/\u5de5\u5177\u7f16\u6392/\u8d4b\u80fd/\u5185\u5bb9\u6216\u591a\u6a21\u6001\u65b9\u5411\uff0c"
        "LLM \u5e94\u7528\u5de5\u7a0b\u4e0d\u662f\u6700\u6838\u5fc3\u4e3b\u8d23\uff0c\u4e3b\u8d23\u7eaf\u5ea6\u5224\u4e3a\u4f4e\u3002"
    )


ROLE_OVERRIDES = {
    "jd_0001": (LV_HIGH, ["AI \u8d22\u7a0e\u4ea7\u54c1\u7684\u5168\u6d41\u7a0b\u6280\u672f\u7814\u53d1\u4e0e\u843d\u5730", "RAG \u68c0\u7d22\u589e\u5f3a\u67b6\u6784"]),
    "jd_0003": (LV_MED, ["AI\u5e73\u53f0\u53ca\u6838\u5fc3\u5e94\u7528\u7cfb\u7edf\u7684\u540e\u7aef\u67b6\u6784\u8bbe\u8ba1\u4e0e\u6a21\u5757\u5f00\u53d1", "AI\u4f5c\u56fe", "\u5185\u5bb9\u751f\u6210"]),
    "jd_0004": (LV_MED, ["\u5168\u6808", "React", "Vue", "Dify"]),
    "jd_0005": (LV_HIGH, ["AI\u667a\u80fd\u4f53\uff08AI Agent\uff09 \u7684\u6574\u4f53\u67b6\u6784\u8bbe\u8ba1", "\u8907\u6742\u4efb\u52a1\u7684\u81ea\u52a8\u5316\u62c6\u89e3"]),
    "jd_0006": (LV_HIGH, ["Agent \u5e73\u53f0\u4e0e\u5e94\u7528", "RAG \u4e0e\u77e5\u8bc6\u5de5\u7a0b"]),
    "jd_0008": (LV_MED, ["AI\u89c6\u89c9\u5927\u6a21\u578b", "LoRA", "\u5177\u8eab\u667a\u80fd"]),
    "jd_0010": (LV_MED, ["YOLO", "SAM", "Jetson"]),
    "jd_0011": (LV_HIGH, ["\u4f01\u4e1a\u7ea7 AI Agent \u5e94\u7528\u7684\u8bbe\u8ba1\u4e0e\u5f00\u53d1", "\u591a\u667a\u80fd\u4f53\u5de5\u4f5c\u6d41"]),
    "jd_0013": (LV_HIGH, ["AI Agent \u7cfb\u7edf\u7684\u8bbe\u8ba1\u4e0e\u5f00\u53d1", "RAG"]),
    "jd_0014": (LV_HIGH, ["AI Agent\u67b6\u6784\u8bbe\u8ba1", "RAG\u94fe\u8def\u4f18\u5316"]),
    "jd_0016": (LV_LOW, ["LLMOps", "\u540e\u53f0\u914d\u7f6e\u7ba1\u7406\u7cfb\u7edf"]),
    "jd_0019": (LV_LOW, ["AI\u5e73\u53f0", "\u6a21\u578b\u670d\u52a1\u5e73\u53f0", "\u5e94\u7528\u4f7f\u80fd\u5e73\u53f0"]),
    "jd_0020": (LV_LOW, ["LLMOps", "\u540e\u53f0\u914d\u7f6e\u7ba1\u7406\u7cfb\u7edf"]),
    "jd_0021": (LV_MED, ["LoRA", "RLHF", "\u6a21\u578b\u5fae\u8c03"]),
    "jd_0022": (LV_MED, ["LoRA", "\u5fae\u8c03"]),
    "jd_0023": (LV_LOW, ["\u6570\u636e\u96c6\u5e73\u53f0", "LoRA", "QLoRA", "\u63a8\u7406\u4f18\u5316"]),
    "jd_0025": (LV_LOW, ["AI\u5e73\u53f0", "\u6a21\u578b\u670d\u52a1\u5e73\u53f0", "\u5e94\u7528\u4f7f\u80fd\u5e73\u53f0"]),
    "jd_0026": (LV_LOW, ["\u9884\u8bad\u7ec3", "\u5fae\u8c03", "\u591a\u6a21\u6001"]),
    "jd_0027": (LV_LOW, ["SFT", "DPO", "Diffusion", "\u8425\u9500\u6587\u6848"]),
    "jd_0029": (LV_LOW, ["\u79c1\u6709\u5316\u90e8\u7f72", "\u91cf\u5316\u4f18\u5316", "LoRA", "vLLM"]),
    "jd_0031": (LV_LOW, ["\u63a8\u7406\u6027\u80fd\u8bca\u65ad", "AI\u6027\u80fd\u5206\u6790", "\u8fd0\u7ef4"]),
    "jd_0034": (LV_MED, ["RPA+AI", "\u5185\u90e8\u7814\u53d1\u6d41\u7a0b"]),
    "jd_0036": (LV_LOW, ["\u5168\u5458AI\u57f9\u8bad\u4e0e\u8d4b\u80fd", "\u5ca1\u4f4d\u4e13\u5c5e\u7684AI\u64cd\u4f5c\u6307\u5357"]),
    "jd_0037": (LV_LOW, ["Claude Code", "Cursor", "Copilot", "\u667a\u80fd\u7f16\u7a0b\u52a9\u624b"]),
    "jd_0038": (LV_LOW, ["Coze", "Dify", "n8n"]),
    "jd_0040": (LV_LOW, ["Dify", "Coze"]),
    "jd_0046": (LV_HIGH, ["LangChain", "RAG"]),
    "jd_0047": (LV_LOW, ["Cursor", "Copilot", "\u7814\u53d1\u6548\u80fd\u5e73\u53f0"]),
    "jd_0048": (LV_LOW, ["Coze", "Dify", "\u5e94\u7528\u5f00\u53d1\u5e73\u53f0"]),
    "jd_0049": (LV_LOW, ["Coze", "Dify", "\u5e94\u7528\u5f00\u53d1\u5e73\u53f0"]),
    "jd_0050": (LV_LOW, ["\u4e91\u539f\u751f\u5e73\u53f0", "\u5bb9\u5668\u4e91", "\u5fae\u670d\u52a1\u6cbb\u7406", "\u53ef\u89c2\u6d4b\u6027"]),
}


LOW_HINTS = [
    "coze",
    "dify",
    "n8n",
    "llmops",
    "\u6a21\u578b\u670d\u52a1\u5e73\u53f0",
    "\u5e94\u7528\u4f7f\u80fd\u5e73\u53f0",
    "\u4e91\u539f\u751f\u5e73\u53f0",
    "\u5bb9\u5668\u4e91",
    "\u5fae\u670d\u52a1\u6cbb\u7406",
    "\u53ef\u89c2\u6d4b\u6027",
    "\u8fd0\u7ef4",
    "\u9884\u8bad\u7ec3",
    "sft",
    "dpo",
    "rlhf",
    "lora",
    "qlora",
    "vllm",
    "tensorrt",
    "diffusion",
    "\u591a\u6a21\u6001",
    "\u89c6\u89c9\u5927\u6a21\u578b",
    "\u5177\u8eab\u667a\u80fd",
    "\u6570\u636e\u96c6\u5e73\u53f0",
    "\u8d4b\u80fd",
    "\u57f9\u8bad",
    "\u5185\u90e8\u63a8\u5e7f",
    "cursor",
    "copilot",
]

MED_HINTS = [
    "\u5168\u6808",
    "react",
    "vue",
    "\u524d\u7aef",
    "iot",
    "\u5de5\u4e1a",
    "rpa",
]


def role_level(obj: dict) -> tuple[str, str]:
    jd_id = obj["id"]
    fallback = obj["human"]["quality_veto"]["evidence_span"]
    text = obj["jd_text"]
    if jd_id in ROLE_OVERRIDES:
        level, keywords = ROLE_OVERRIDES[jd_id]
        evidence = pick_evidence(text, keywords, fallback)
        return level, evidence

    low = text.lower()
    if any(k in low for k in LOW_HINTS):
        evidence = pick_evidence(text, LOW_HINTS, fallback)
        return LV_LOW, evidence
    if any(k in low for k in MED_HINTS) or obj["human"]["gatekeeper"]["hard_reject"]["decision"] == HIT:
        evidence = pick_evidence(text, MED_HINTS, fallback)
        return LV_MED, evidence
    evidence = obj["rubric_scores"]["keyword_score"]["evidence_span"]
    return LV_HIGH, evidence[:220]


def set_field_score(item: dict, score: int, rationale: str, evidence: str | None = None) -> None:
    item["score_delta"] = score
    item["rationale"] = rationale
    if evidence:
        item["evidence_span"] = evidence


def gate_rationale(kind: str) -> str:
    mapping = {
        "pure_app": "\u4e3b\u8d23\u4ecd\u4ee5 Agent/RAG/LLM \u5e94\u7528\u7cfb\u7edf\u5efa\u8bbe\u4e3a\u4e3b\uff0c\u4e0d\u89e6\u53d1 hard_reject\u3002",
        "mixed": "\u5c97\u4f4d\u5b58\u5728\u6df7\u5408\u4fe1\u53f7\uff0c\u4f46 LLM \u5e94\u7528\u5f00\u53d1\u4ecd\u5360\u4e3b\u4f53\uff0c\u6682\u4e0d\u76f4\u63a5 hard_reject\u3002",
        "platform": "\u4e3b\u8d23\u660e\u663e\u504f AI \u5e73\u53f0/LLMOps/\u8fd0\u7ef4/\u4f7f\u80fd\uff0c\u6309 v3.1 \u8bb0\u4e3a hard_reject=hit\u3002",
        "tool": "\u4e3b\u8d23\u4ee5 Coze/Dify/\u5de5\u5177\u7f16\u6392/\u4f4e\u4ee3\u7801\u667a\u80fd\u4f53\u4e3a\u4e3b\uff0c\u6309 v3.1 \u8bb0\u4e3a hard_reject=hit\u3002",
        "train": "\u4e3b\u8d23\u540c\u65f6\u547d\u4e2d\u8bad\u7ec3/\u5fae\u8c03/\u63a8\u7406\u4f18\u5316/\u591a\u6a21\u6001\u7ec4\u5408\u504f\u79fb\uff0c\u6309 v3.1 \u8bb0\u4e3a hard_reject=hit\u3002",
        "enablement": "\u4e3b\u8d23\u504f\u4f01\u4e1a\u8d4b\u80fd/\u57f9\u8bad/\u5185\u90e8\u652f\u6301\uff0c\u6309 v3.1 \u8bb0\u4e3a hard_reject=hit\u3002",
        "coding_tool": "\u4e3b\u8d23\u504f AI \u7f16\u7a0b\u5de5\u5177/\u7814\u53d1\u6548\u80fd\u5de5\u5177\uff0c\u4e0d\u5c5e\u4e8e\u7eaf LLM \u5e94\u7528\u5de5\u7a0b\u4e3b\u8d23\uff0c\u6309 v3.1 \u8bb0\u4e3a hard_reject=hit\u3002",
    }
    return mapping[kind]


MANUAL = {
    "jd_0004": {
        "role": LV_MED,
        "soft_hit": True,
        "soft_keywords": ["AI 原生应用开发", "数据治理与 RAG", "工具链集成 (Function Calling)"],
    },
    "jd_0006": {"role": LV_HIGH},
    "jd_0008": {
        "role": LV_MED,
        "keyword": 22,
        "tech": 26,
        "landing": 16,
        "bonus": 3,
        "risk_level": LV_HIGH,
        "soft_hit": True,
        "soft_keywords": ["AI智能体开发", "知识增强型问答系统（RAG）", "数字员工智能体"],
    },
    "jd_0010": {
        "role": LV_MED,
        "soft_hit": True,
        "soft_keywords": ["设计工业Agent工作流", "搭建筑唯造物AI引擎", "精通Prompt工程和RAG技术"],
    },
    "jd_0016": {"role": LV_LOW, "gate": "platform", "risk_level": LV_HIGH, "landing": 10, "tech": 20, "keyword": 15},
    "jd_0019": {"role": LV_LOW, "gate": "platform", "risk_level": LV_HIGH, "landing": 10, "tech": 20, "keyword": 15},
    "jd_0020": {"role": LV_LOW, "gate": "platform", "risk_level": LV_HIGH, "landing": 10, "tech": 20, "keyword": 15},
    "jd_0023": {"role": LV_LOW, "gate": "train", "risk_level": LV_HIGH, "landing": 5, "tech": 20, "keyword": 15},
    "jd_0025": {"role": LV_LOW, "gate": "platform", "risk_level": LV_HIGH, "landing": 10, "tech": 20, "keyword": 15},
    "jd_0026": {"role": LV_LOW, "gate": "train", "risk_level": LV_HIGH, "landing": 5, "tech": 20, "keyword": 15},
    "jd_0027": {"role": LV_LOW, "gate": "train", "risk_level": LV_HIGH, "landing": 10, "tech": 26, "keyword": 15, "risk_score": -50},
    "jd_0029": {"role": LV_LOW, "gate": "platform", "risk_level": LV_HIGH, "landing": 10, "tech": 20, "keyword": 15, "risk_score": -25, "bonus": 0},
    "jd_0031": {"role": LV_LOW, "gate": "platform", "risk_level": LV_HIGH, "landing": 10, "tech": 20, "keyword": 15, "bonus": 0},
    "jd_0034": {
        "role": LV_MED,
        "landing": 16,
        "bonus": 3,
        "soft_hit": True,
        "soft_keywords": ["负责核心AI智能体（Agent）的架构设计与实现", "构建基于⼤语言模型（LLM）的工作流", "建立并维护企业级知识库通过RAG技术"],
    },
    "jd_0036": {
        "role": LV_LOW,
        "gate": "enablement",
        "risk_level": LV_HIGH,
        "keyword": 15,
        "tech": 20,
        "landing": 10,
        "risk_score": -50,
        "bonus": 0,
        "growth": LV_LOW,
    },
    "jd_0037": {"role": LV_LOW, "gate": "coding_tool", "risk_level": LV_HIGH, "keyword": 15, "tech": 20, "landing": 10, "bonus": 0},
    "jd_0045": {
        "role": LV_MED,
        "hard_rationale": "\u5c97\u4f4d\u4e3b\u8d23\u662f\u667a\u80fd\u51b3\u7b56\u5927\u6a21\u578b\u76f8\u5173\u7b97\u6cd5\u7814\u7a76\u4e0e\u6a21\u578b\u5efa\u8bbe\uff0c\u4e0d\u662f Agent/RAG \u4e3a\u4e3b\u7684 LLM \u5e94\u7528\u5de5\u7a0b\u5c97\uff0c\u6309 rubric_v3.1 \u8bb0\u4e3a hard_reject=hit\u3002",
        "soft_rationale": "\u867d\u7136\u63d0\u5230\u5927\u6a21\u578b\u3001AIGC \u7b49\u8bcd\uff0c\u4f46 JD \u7f3a\u5c11 Agent\u3001RAG\u3001Prompt\u3001API \u96c6\u6210\u6216\u670d\u52a1\u5316\u4ea4\u4ed8\u7b49\u6838\u5fc3 LLM \u5e94\u7528\u5de5\u7a0b\u4fe1\u53f7\uff0c\u4e0d\u89e6\u53d1 soft_reject_override\u3002",
    },
    "jd_0046": {"role": LV_HIGH},
    "jd_0047": {"role": LV_LOW, "gate": "coding_tool", "risk_level": LV_HIGH, "keyword": 15, "landing": 10, "bonus": 0},
    "jd_0048": {
        "role": LV_LOW,
        "gate": "tool",
        "tech_depth": LV_LOW,
        "growth": LV_LOW,
        "risk_level": LV_HIGH,
        "keyword": 15,
        "tech": 20,
        "landing": 10,
        "bonus": 0,
    },
    "jd_0049": {
        "role": LV_LOW,
        "gate": "tool",
        "tech_depth": LV_LOW,
        "growth": LV_LOW,
        "risk_level": LV_HIGH,
        "keyword": 15,
        "tech": 20,
        "landing": 10,
        "bonus": 0,
    },
    "jd_0050": {"role": LV_LOW, "gate": "platform", "risk_level": LV_HIGH, "keyword": 15, "tech": 20, "landing": 10, "bonus": 0},
}


def recalc_quality_veto(obj: dict, evidence: str) -> None:
    qv = obj["human"]["quality_veto"]
    hard = obj["human"]["gatekeeper"]["hard_reject"]["decision"]
    tech_depth = qv["tech_depth"]
    growth = qv["growth"]
    risk = qv["risk_level"]
    role = qv["role_purity"]

    direct = role == LV_LOW and hard == HIT
    flags = 0
    if tech_depth == LV_LOW:
        flags += 1
    if growth == LV_LOW:
        flags += 1
    if risk == LV_HIGH:
        flags += 1
    if role == LV_LOW:
        flags += 1

    qv["evidence_span"] = evidence
    if direct:
        qv["decision"] = HIT
        qv["score_delta"] = -100
        qv["rationale"] = (
            "\u4e3b\u8d23\u7eaf\u5ea6=\u4f4e \u4e14 Gatekeeper \u547d\u4e2d hard_reject\uff0c"
            "\u6309 rubric_v3.1 \u76f4\u63a5\u89e6\u53d1\u8d28\u91cf\u5426\u51b3\u3002"
        )
        return

    if flags >= 2:
        qv["decision"] = HIT
        qv["score_delta"] = -100
        qv["rationale"] = (
            f"\u6280\u672f\u6df1\u5ea6={tech_depth}\uff0c\u6210\u957f\u6027={growth}\uff0c"
            f"\u98ce\u9669\u7b49\u7ea7={risk}\uff0c\u4e3b\u8d23\u7eaf\u5ea6={role}\uff0c"
            f"\u547d\u4e2d {flags} \u9879\u5426\u51b3\u6761\u4ef6\uff0c\u89e6\u53d1\u8d28\u91cf\u5426\u51b3\u3002"
        )
        return

    qv["decision"] = MISS
    qv["score_delta"] = 0
    qv["rationale"] = (
        f"\u6280\u672f\u6df1\u5ea6={tech_depth}\uff0c\u6210\u957f\u6027={growth}\uff0c"
        f"\u98ce\u9669\u7b49\u7ea7={risk}\uff0c\u4e3b\u8d23\u7eaf\u5ea6={role}\uff0c"
        "\u672a\u8fbe\u5230\u8d28\u91cf\u5426\u51b3\u89e6\u53d1\u9608\u503c\u3002"
    )


def apply_caps(obj: dict, decision: str) -> str:
    jd_id = obj["id"]
    human = obj["human"]
    qv = human["quality_veto"]
    if qv["decision"] == HIT:
        return REC_NO

    result = decision

    hard = human["gatekeeper"]["hard_reject"]["decision"]
    soft = human["gatekeeper"]["soft_reject_override"]["decision"]
    strong_shift_ids = {
        "jd_0016",
        "jd_0019",
        "jd_0020",
        "jd_0023",
        "jd_0025",
        "jd_0026",
        "jd_0027",
        "jd_0029",
        "jd_0031",
        "jd_0036",
        "jd_0037",
        "jd_0047",
        "jd_0048",
        "jd_0049",
        "jd_0050",
    }
    if hard == HIT and soft == MISS:
        result = min_decision(result, REC_TRY)
    if hard == HIT and soft == HIT:
        result = min_decision(result, REC_GO)
    if jd_id in strong_shift_ids:
        result = min_decision(result, REC_NO)

    lower = parse_salary_lower(obj["rubric_scores"]["salary_score"]["evidence_span"])
    if lower is not None:
        if lower < 13:
            result = min_decision(result, REC_NO)
        elif lower < 15:
            result = min_decision(result, REC_TRY)
        elif 15 <= lower < 18 and qv["role_purity"] != LV_HIGH:
            result = min_decision(result, REC_GO)

    if qv["role_purity"] == LV_LOW and qv["risk_level"] == LV_HIGH:
        result = min_decision(result, REC_NO)
    elif qv["role_purity"] == LV_LOW:
        result = min_decision(result, REC_TRY)

    return result


def update_manual(obj: dict) -> None:
    jd_id = obj["id"]
    if jd_id not in MANUAL:
        return

    rule = MANUAL[jd_id]
    text = obj["jd_text"]
    human = obj["human"]
    qv = human["quality_veto"]
    gate = human["gatekeeper"]
    scores = obj["rubric_scores"]

    if "gate" in rule:
        category = rule["gate"]
        evidence = pick_evidence(text, ROLE_OVERRIDES[jd_id][1], gate["hard_reject"]["evidence_span"])
        gate["hard_reject"]["decision"] = HIT
        gate["hard_reject"]["evidence_span"] = evidence
        gate["hard_reject"]["score_delta"] = 0
        gate["hard_reject"]["rationale"] = gate_rationale(category)
        gate["soft_reject_override"]["decision"] = MISS
        gate["soft_reject_override"]["evidence_span"] = evidence
        gate["soft_reject_override"]["score_delta"] = 0
        gate["soft_reject_override"]["rationale"] = (
            "\u867d\u6709 Agent/RAG \u76f8\u5173\u5185\u5bb9\uff0c"
            "\u4f46\u4e3b\u8d23\u504f\u79fb\u4ecd\u7136\u660e\u663e\uff0c\u4e0d\u8db3\u4ee5\u89e6\u53d1 soft_reject_override\u3002"
        )

    if rule.get("soft_hit"):
        soft_keywords = rule.get("soft_keywords", [])
        soft_evidence = pick_evidence(text, soft_keywords, gate["soft_reject_override"]["evidence_span"])
        gate["soft_reject_override"]["decision"] = HIT
        gate["soft_reject_override"]["evidence_span"] = soft_evidence
        gate["soft_reject_override"]["score_delta"] = 0
        gate["soft_reject_override"]["rationale"] = (
            "\u867d\u7136\u5c97\u4f4d\u547d\u4e2d hard_reject \u7684\u6df7\u5408/\u504f\u79fb\u4fe1\u53f7\uff0c"
            "\u4f46 JD \u4ecd\u7136\u660e\u786e\u628a Agent/RAG/LLM \u5e94\u7528\u7cfb\u7edf\u5efa\u8bbe\u4f5c\u4e3a\u4e3b\u8d23\uff0c"
            "\u6309 rubric_v3.1 \u8bb0\u4e3a soft_reject_override=hit\u3002"
        )

    if "hard_rationale" in rule:
        gate["hard_reject"]["rationale"] = rule["hard_rationale"]
    if "soft_rationale" in rule:
        gate["soft_reject_override"]["rationale"] = rule["soft_rationale"]

    if "keyword" in rule:
        evidence = scores["keyword_score"]["evidence_span"]
        if jd_id in {"jd_0048", "jd_0049"}:
            rationale = (
                "\u867d\u6709 Agent/RAG/Prompt \u7b49\u8bcd\uff0c"
                "\u4f46\u4e3b\u8d23\u4ee5 Coze/Dify \u5f0f\u5e94\u7528\u7f16\u6392\u4e3a\u4e3b\uff0c"
                "\u6309 v3.1 \u4e0d\u6309\u7eaf LLM \u5e94\u7528\u5f00\u53d1\u7ed9\u9ad8\u6863\uff0ckeyword_score=15\u3002"
            )
        elif jd_id in {"jd_0026", "jd_0027", "jd_0029", "jd_0031", "jd_0023"}:
            rationale = (
                "\u4e3b\u8d23\u540c\u65f6\u547d\u4e2d\u8bad\u7ec3/\u5fae\u8c03/\u90e8\u7f72/\u63a8\u7406\u4f18\u5316/\u591a\u6a21\u6001\u7b49\u7ec4\u5408\u504f\u79fb\uff0c"
                "\u6309 v3.1 \u81f3\u5c11\u964d\u4e00\u6863\uff0ckeyword_score=15\u3002"
            )
        elif jd_id in {"jd_0036", "jd_0037", "jd_0047", "jd_0016", "jd_0019", "jd_0020", "jd_0025", "jd_0050"}:
            rationale = (
                "\u867d\u6709 LLM/Agent/RAG \u76f8\u5173\u8bcd\uff0c"
                "\u4f46\u5c97\u4f4d\u4e3b\u8d23\u66f4\u504f\u5e73\u53f0/\u8d4b\u80fd/\u5de5\u5177/\u4e91\u539f\u751f\u4f7f\u80fd\uff0c"
                "\u4e0d\u6309\u7eaf LLM \u5e94\u7528\u5de5\u7a0b\u7ed9\u9ad8\u6863\uff0ckeyword_score=15\u3002"
            )
        else:
            rationale = (
                "\u867d\u6709 Agent/RAG \u8bcd\u547d\u4e2d\uff0c"
                "\u4f46\u4e3b\u8d23\u5df2\u51fa\u73b0\u8bad\u7ec3/CV/\u5de5\u5177\u5316\u6df7\u5408\uff0c"
                "\u6309 v3.1 \u964d\u4e00\u6863\uff0ckeyword_score="
                f"{rule['keyword']}\u3002"
            )
        set_field_score(scores["keyword_score"], rule["keyword"], rationale, evidence)

    if "tech" in rule:
        evidence = scores["tech_score"]["evidence_span"]
        if jd_id in {"jd_0048", "jd_0049"}:
            rationale = (
                "\u5c97\u4f4d\u4ee5 Coze/Dify \u5f0f\u5de5\u5177\u5e73\u53f0\u5e94\u7528\u642d\u5efa\u4e3a\u4e3b\uff0c"
                "\u6309 v3.1 `tech_score` \u4e0d\u5f97\u9ad8\u4e8e 20\u3002"
            )
        elif jd_id in {"jd_0016", "jd_0019", "jd_0020", "jd_0025", "jd_0050", "jd_0031"}:
            rationale = (
                "\u5c97\u4f4d\u867d\u6709 Python/\u67b6\u6784/\u5f00\u53d1\u8981\u6c42\uff0c"
                "\u4f46\u4e3b\u8d23\u504f\u5e73\u53f0/\u8fd0\u7ef4/\u4f7f\u80fd/\u4e91\u539f\u751f\uff0c"
                "\u6309 v3.1 \u4e0d\u518d\u7ed9\u6ee1\u6863\uff0ctech_score="
                f"{rule['tech']}\u3002"
            )
        else:
            rationale = (
                "\u867d\u6709 Python \u4e0e\u76f8\u5173 AI \u6846\u67b6\u8981\u6c42\uff0c"
                "\u4f46\u5c97\u4f4d\u4e3b\u8d23\u504f\u8bad\u7ec3/\u5fae\u8c03/\u90e8\u7f72/\u63a8\u7406\u4f18\u5316\u6216\u5de5\u5177\u5316\uff0c"
                "\u6309 v3.1 \u4e0d\u6309\u7eaf LLM \u5de5\u7a0b\u7ed9\u9ad8\u6863\uff0ctech_score="
                f"{rule['tech']}\u3002"
            )
        set_field_score(scores["tech_score"], rule["tech"], rationale, evidence)

    if "landing" in rule:
        evidence = scores["landing_score"]["evidence_span"]
        if jd_id in {"jd_0034"}:
            rationale = (
                "\u867d\u7136\u6709 Agent/RAG \u843d\u5730\uff0c"
                "\u4f46\u540c\u65f6\u6df7\u5165 RPA+\u5185\u90e8\u6d41\u7a0b\u81ea\u52a8\u5316\uff0c"
                "\u6309 v3.1 \u4e0d\u6309\u7eaf Agent \u7cfb\u7edf\u843d\u5730\u7ed9 20 \u5206\uff0clanding_score=16\u3002"
            )
        elif jd_id in {"jd_0016", "jd_0019", "jd_0020", "jd_0025", "jd_0031", "jd_0050"}:
            rationale = (
                "\u5c97\u4f4d\u6709\u5b9e\u9645\u843d\u5730\uff0c"
                "\u4f46\u4e3b\u8d23\u504f\u5e73\u53f0/\u8fd0\u7ef4/\u4f7f\u80fd/\u4e91\u539f\u751f\uff0c"
                "\u6309 v3.1 `landing_score` \u4e0d\u7ed9\u7eaf Agent/RAG \u9ad8\u6863\uff0clanding_score="
                f"{rule['landing']}\u3002"
            )
        elif jd_id in {"jd_0048", "jd_0049"}:
            rationale = (
                "\u4e3b\u8d23\u66f4\u504f Coze/Dify \u5f0f\u5de5\u5177\u7f16\u6392\u4e0e\u5ba2\u7fa4\u5b9a\u5236\uff0c"
                "\u6309 v3.1 `landing_score` \u4e0d\u5f97\u9ad8\u4e8e 16\uff0c\u672c\u6761\u6309 10 \u5206\u5904\u7406\u3002"
            )
        elif jd_id in {"jd_0026", "jd_0023"}:
            rationale = (
                "\u4e3b\u8d23\u660e\u663e\u504f\u6570\u636e/\u8bad\u7ec3/\u5fae\u8c03/\u5e73\u53f0\uff0c"
                "\u5e94\u7528\u843d\u5730\u4e0d\u662f\u6838\u5fc3 ownership\uff0clanding_score=5\u3002"
            )
        else:
            rationale = (
                "\u5c97\u4f4d\u867d\u6709\u843d\u5730\u573a\u666f\uff0c"
                "\u4f46\u4e3b\u8d23\u6df7\u5165\u5de5\u5177/\u8bad\u7ec3/\u8d4b\u80fd/\u7f16\u7a0b\u6548\u80fd\u6216\u591a\u6a21\u6001\u4efb\u52a1\uff0c"
                "\u6309 v3.1 \u964d\u6863\u8ba1\u5165 landing_score="
                f"{rule['landing']}\u3002"
            )
        set_field_score(scores["landing_score"], rule["landing"], rationale, evidence)

    if "risk_score" in rule:
        evidence = scores["risk_score"]["evidence_span"]
        rationale = (
            "\u5c97\u4f4d\u4e3b\u8d23\u540c\u65f6\u51fa\u73b0\u5e73\u53f0/\u8fd0\u7ef4/\u8bad\u7ec3/\u63a8\u7406\u4f18\u5316/\u591a\u6a21\u6001/\u8d4b\u80fd\u7b49\u9ad8\u4f18\u5148\u7ea7\u98ce\u9669\u9879\uff0c"
            f"\u6309 v3.1 \u6620\u5c04 risk_score={rule['risk_score']}\u3002"
        )
        set_field_score(scores["risk_score"], rule["risk_score"], rationale, evidence)

    if "bonus" in rule:
        evidence = scores["bonus_score"]["evidence_span"]
        if rule["bonus"] == 0:
            rationale = (
                "\u8be5\u6761\u5c97\u4f4d\u4e3b\u8d23\u66f4\u504f\u5e73\u53f0/\u57f9\u8bad/\u8fd0\u7ef4/\u5de5\u5177\u5316\u6216\u6f14\u793a\u4ea4\u4ed8\uff0c"
                "\u6309 v3.1 \u4e0d\u8ba1 bonus\u3002"
            )
        elif rule["bonus"] == 3:
            rationale = (
                "\u4fdd\u7559\u5c11\u91cf bonus\uff0c"
                "\u4f46\u4e0d\u518d\u628a\u6df7\u5408\u578b\u5de5\u4f5c\u5185\u5bb9\u6309\u7eaf LLM \u5de5\u7a0b\u4eae\u70b9\u9ad8\u4f30\u3002"
            )
        else:
            rationale = scores["bonus_score"]["rationale"]
        set_field_score(scores["bonus_score"], rule["bonus"], rationale, evidence)

    evidence = pick_evidence(text, ROLE_OVERRIDES.get(jd_id, (None, []))[1], qv["evidence_span"])
    if "risk_level" in rule:
        qv["risk_level"] = rule["risk_level"]
        qv["risk_reason"] = (
            f"\u4ece\u201c{evidence}\u201d\u53ef\u89c1\uff0c"
            "\u5c97\u4f4d\u5b58\u5728\u5e73\u53f0/\u8fd0\u7ef4/\u5de5\u5177\u5316/\u8bad\u7ec3/\u591a\u6a21\u6001/\u8d4b\u80fd\u7b49\u504f\u79fb\u95ee\u9898\uff0c"
            "\u98ce\u9669\u7b49\u7ea7\u5224\u4e3a\u9ad8\u3002"
        )
    if "tech_depth" in rule:
        qv["tech_depth"] = rule["tech_depth"]
        qv["tech_depth_reason"] = (
            f"\u4ece\u201c{evidence}\u201d\u53ef\u89c1\uff0c"
            "\u5c97\u4f4d\u66f4\u504f\u5de5\u5177\u4f7f\u7528/\u7f16\u6392/\u5ba2\u7fa4\u5b9a\u5236\uff0c"
            "\u7f3a\u5c11\u660e\u786e\u7684\u7cfb\u7edf\u8bbe\u8ba1\u4e0e\u6838\u5fc3\u5de5\u7a0b ownership\uff0c\u6280\u672f\u6df1\u5ea6\u5224\u4e3a\u4f4e\u3002"
        )
    if "growth" in rule:
        qv["growth"] = rule["growth"]
        if rule["growth"] == LV_LOW:
            qv["growth_reason"] = (
                f"\u4ece\u201c{evidence}\u201d\u53ef\u89c1\uff0c"
                "\u5c97\u4f4d\u66f4\u504f\u57f9\u8bad/\u8d4b\u80fd/\u5de5\u5177\u652f\u6301\u6216\u4f4e\u590d\u6742\u5ea6\u4ea4\u4ed8\uff0c"
                "\u5bf9 LLM \u5e94\u7528\u5de5\u7a0b\u957f\u671f\u6210\u957f\u7684\u63d0\u5347\u6709\u9650\uff0c\u6210\u957f\u6027\u5224\u4e3a\u4f4e\u3002"
            )


def compute_changed_ids(before: dict[str, dict], after: dict[str, dict]) -> list[str]:
    changed = []
    for jd_id, old in before.items():
        new = after[jd_id]
        if old["human"]["final_decision"] != new["human"]["final_decision"]:
            changed.append(jd_id)
            continue
        if old["human_total_score"] != new["human_total_score"]:
            changed.append(jd_id)
            continue
        if old["human"]["gatekeeper"]["hard_reject"]["decision"] != new["human"]["gatekeeper"]["hard_reject"]["decision"]:
            changed.append(jd_id)
            continue
        if old["human"]["gatekeeper"]["soft_reject_override"]["decision"] != new["human"]["gatekeeper"]["soft_reject_override"]["decision"]:
            changed.append(jd_id)
            continue
        old_qv = old["human"]["quality_veto"]
        new_qv = new["human"]["quality_veto"]
        for key in ["decision", "tech_depth", "growth", "risk_level"]:
            if old_qv.get(key) != new_qv.get(key):
                changed.append(jd_id)
                break
        else:
            for key in ["keyword_score", "tech_score", "landing_score", "risk_score", "bonus_score"]:
                if old["rubric_scores"][key]["score_delta"] != new["rubric_scores"][key]["score_delta"]:
                    changed.append(jd_id)
                    break
    return changed


def write_pretty_multi_json(path: Path, objs: list[dict]) -> None:
    content = "\n\n".join(json.dumps(obj, ensure_ascii=False, indent=2) for obj in objs) + "\n"
    path.write_text(content, encoding="utf-8")


def update_rubric_appendix(changed_ids: list[str]) -> None:
    marker = "## 8）受影响样本列表（id list）"
    text = RUBRIC.read_text(encoding="utf-8")
    if marker in text:
        text = text.split(marker)[0].rstrip() + "\n\n"
    appendix = marker + "\n\n" + ", ".join(changed_ids) + "\n"
    RUBRIC.write_text(text + appendix, encoding="utf-8")


def main() -> None:
    objs = parse_multi_json(SRC.read_text(encoding="utf-8"))
    before = {obj["id"]: copy.deepcopy(obj) for obj in objs}

    for obj in objs:
        jd_id = obj["id"]
        qv = obj["human"]["quality_veto"]
        role, evidence = role_level(obj)
        if jd_id in MANUAL and "role" in MANUAL[jd_id]:
            role = MANUAL[jd_id]["role"]
            role_keywords = ROLE_OVERRIDES.get(jd_id, (None, []))[1]
            if role_keywords:
                evidence = pick_evidence(obj["jd_text"], role_keywords, evidence)
        qv["role_purity"] = role
        qv["role_purity_reason"] = role_reason(role, evidence)
        qv["rationale"] = (
            f"\u6280\u672f\u6df1\u5ea6={qv['tech_depth']}\uff0c\u6210\u957f\u6027={qv['growth']}\uff0c"
            f"\u98ce\u9669\u7b49\u7ea7={qv['risk_level']}\uff0c\u4e3b\u8d23\u7eaf\u5ea6={role}\u3002"
        )

    for obj in objs:
        update_manual(obj)
        qv = obj["human"]["quality_veto"]
        evidence = pick_evidence(
            obj["jd_text"],
            ROLE_OVERRIDES.get(obj["id"], (None, []))[1] if obj["id"] in ROLE_OVERRIDES else [],
            qv["evidence_span"],
        )
        recalc_quality_veto(obj, evidence)

        raw_total = sum(
            obj["rubric_scores"][k]["score_delta"]
            for k in [
                "keyword_score",
                "tech_score",
                "exp_score",
                "landing_score",
                "salary_score",
                "risk_score",
                "bonus_score",
            ]
        )
        if obj["human"]["quality_veto"]["decision"] == HIT:
            total = 0
        else:
            total = max(0, min(100, int(raw_total)))
        obj["human_total_score"] = total
        base = base_decision(total)
        obj["human"]["final_decision"] = apply_caps(obj, base)

    after = {obj["id"]: obj for obj in objs}
    changed_ids = compute_changed_ids(before, after)
    write_pretty_multi_json(DST, objs)
    update_rubric_appendix(changed_ids)
    print(json.dumps({"changed_ids": changed_ids, "count": len(changed_ids)}, ensure_ascii=True))


if __name__ == "__main__":
    main()
