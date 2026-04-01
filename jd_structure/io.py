"""读取多段 JSON 拼接的 jsonl（与 scripts/rejudge_v31.py 一致）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator


def iter_json_objects(path: Path | str) -> Iterator[dict]:
    text = Path(path).read_text(encoding="utf-8")
    dec = json.JSONDecoder()
    i = 0
    n = len(text)
    while i < n:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break
        obj, j = dec.raw_decode(text, i)
        yield obj
        i = j
