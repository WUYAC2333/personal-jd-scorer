# JD Scorer（LLM 应用岗匹配度）

## 布局

| 路径 | 说明 |
|------|------|
| `rubric_v3.1.md` | 当前主量表（人工标注与 `JD_data/local_server.py` 对齐） |
| `jd_structure/` | JD 结构化抽取管线 |
| `schemas/` | JSON Schema |
| `scripts/` | 一次性脚本（如 `rejudge_v31.py`、`run_jd_structure.py`） |
| `tools/` | Excel ↔ JSONL、复核表生成等 |
| `eval/` | 评测说明、模板、`gloden_50_labeled_v3.1.jsonl`（主 gold） |
| `JD_data/` | 本地评分服务 `local_server.py`、`jd_groups/` 等 |
| `docs/archive/` | 旧版 rubric / gold / 中间跑分文件 |

## 运行

- 评分服务：见 `JD_data/local_server.py`（需配置 `DASHSCOPE_API_KEY`）。
- 结构化：`python scripts/run_jd_structure.py --help`

详见 `ROADMAP.md`。
