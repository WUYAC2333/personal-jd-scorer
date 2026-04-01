"""
从 eval/gloden_50_labeled_v3.1.jsonl 读取 jd_text，输出结构化 JSONL。

用法:
  python scripts/run_jd_structure.py
  python scripts/run_jd_structure.py --input eval/gloden_50_labeled_v3.1.jsonl --output eval/jd_structured_v1.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jd_structure.io import iter_json_objects
from jd_structure.pipeline import structure_jd_record


def main() -> None:
    ap = argparse.ArgumentParser(description="JD 规则结构化清洗")
    ap.add_argument(
        "--input",
        type=Path,
        default=ROOT / "eval" / "gloden_50_labeled_v3.1.jsonl",
        help="输入 jsonl（含 jd_text）",
    )
    ap.add_argument(
        "--output",
        type=Path,
        default=ROOT / "eval" / "jd_structured_v1.jsonl",
        help="输出 jsonl（每行一条结构化结果）",
    )
    ap.add_argument("--limit", type=int, default=0, help="仅处理前 N 条，0 表示全部")
    args = ap.parse_args()

    n = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as out:
        for obj in iter_json_objects(args.input):
            if args.limit and n >= args.limit:
                break
            raw = obj.get("jd_text") or ""
            rid = obj.get("id")
            row = structure_jd_record(raw, record_id=rid)
            # 可选：保留原记录部分键供对齐评测
            row["_bucket"] = obj.get("bucket")
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    print(f"wrote {n} records -> {args.output}")


if __name__ == "__main__":
    main()
