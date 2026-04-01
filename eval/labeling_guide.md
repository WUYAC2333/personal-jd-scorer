# Golden 50 标注/建库指南

## 1. 目标

把 `eval/golden_50_template.jsonl` 里的每条 JD 都按照 `rubric_v3.1.md` 完成“证据驱动”的标注，保证后续离群点分析、相关性统计可复现。

## 2. JSONL 必须保持的结构

每行是一条记录，字段含义如下（请不要增删字段，只填内容）：

- `id`: 唯一编号，如 `jd_0001`
- `bucket`: 类型分桶（用于抽样分布）
- `jd_text`: JD 原文（必填；用于 `evidence_span` 对齐）
- `human.gatekeeper.*`: Gatekeeper 层标注（与结论上限相关，见 `rubric_v3.1.md`）
- `human.quality_veto`: 质量否决标注
- `human.final_decision`: 最终结论（`不投/冲刺/可投/强烈推荐`）
- `rubric_scores.*`: 评分维度标注
- `human_total_score`: 总分（按 7 个评分维度相加得到，并按阈值换算最终结论）

### 2.1 所有标注子项的四字段规则

任何一个子项（例如 `keyword_score`）都必须包含四个键：

- `evidence_span`：JD 原文引用（尽量用一句话或关键短语，避免口径漂移）
- `decision`：`hit` / `partial` / `miss`
- `score_delta`：该维度的数值分数（例如 `keyword_score` 只能是 0/15/22/26/30；`risk_score` 只能是 0/-10/-25/-50）
- `rationale`：一句话解释（必须和 evidence_span 指向同一事实）

## 3. 分桶建议（bucket）

本模板已内置 50 条记录的 bucket 分布，你填 JD 时尽量按 bucket 对应的类别来选/判断。

推荐桶含义：

- `A_目标LLM应用岗`（12条）Agent/RAG/服务化明确，偏主目标
- `B_边界混合岗`（10条）LLM + 后端/数据工程混合
- `C_算法训练导向岗`（8条）预训练/微调/推荐/CV/运维 为主
- `D_工具/运营导向岗`（6条）Coze/Dify/内容生产/轻技术
- `E_高风险信息不清岗`（8条）外包、JD很泛、责任不清
- `F_薪资边界样本`（6条）专门覆盖 <15k / 15-18k / 18-25k 和“正常公司不确定”场景

这个配比能同时测：匹配能力、误杀漏判、风险识别、工资维度有效性。

## 4. 评分维度对照（必须严格按 rubric_v3.1.md 的档位）

把下面的“档位值”直接填入 `score_delta`：

### 4.1 keyword_score（0-30）

- `30/26/22/15/0`：按 rubric_v3.1.md 的核心关键词与职责主导程度确定

### 4.2 tech_score（0-30）

- `30/26/20/10/0`：按 rubric_v3.1.md 的 Python + 核心能力数量确定

### 4.3 exp_score（0-20）

- `20/10/0`：按 rubric_v3.1.md 的年限/是否硬要求确定

### 4.4 landing_score（0-20）

- `20/16/10/5/0`：按 rubric_v3.1.md 的生产落地程度确定

### 4.5 salary_score（0-10）

- `10`：18-25K 且“正常公司”（需有 JD 证据支持非外包/非劳务/非不确定）
- `7`：15-18K 或 18-25K 但正常性不确定（证据不足按保守策略）
- `0`：<15K 或未明确给出薪资

### 4.6 risk_score（-50 到 0）

- `0/-10/-25/-50`：按 rubric_v3.1.md 的“显著风险数量”确定

### 4.7 bonus_score（0-10）

- `+3/+5/+7/+10`：按 rubric_v3.1.md 的命中评估体系/Agent闭环/服务化等加分项数量确定

## 5. human_total_score 与 final_decision

### 5.1 总分计算（rubric_v3.1）

七维求和得 `raw_total`；若 `quality_veto` 命中则 `human_total_score = 0`，否则对 `raw_total` 做 `0–100` 截断。最终 `final_decision` 还须满足量表第 4 节的 Gatekeeper / 薪资 / `role_purity` 等结论上限。

说明：

- `gatekeeper_weight` 为诊断字段，不直接乘入总分；与 `hard_reject` 等一并用于结论上限。
- 已不再使用 `is_match`。

### 5.2 final_decision

优先级：

1. 如果 `human.quality_veto.decision = hit`：final_decision 必须是 `不投`
2. 否则按 `human_total_score`：
  - > =75 强烈推荐
  - 70-74 可投
  - 65-69 冲刺
  - <65 不投

## 6. evidence_span 写法规范

- 直接复制 JD 原文短句，不要改写
- 一条证据最好只支撑一个结论（避免“证据复用”导致标注不可解释）
- 不确定就降档（decision 用 `partial` 或 `miss`，分数用更保守的档位）

