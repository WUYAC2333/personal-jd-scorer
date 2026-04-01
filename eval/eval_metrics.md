# Golden 50 评测指标

## 1. 评测输入

- `eval/golden_50_template.jsonl`：人工标注（human_total_score + 各维度分数）
- 通过 `JD_data/local_server.py` 批量得到模型输出，并解析其中 JSON 字段：
  - `keyword_score/tech_score/exp_score/landing_score/salary_score/risk_score/bonus_score`
  - `score`（模型最终输出分数；当前弱门控版本不再做 `raw_total * weight`）

## 2. 推荐对齐方式（弱门控版）

当前版本中，模型总分与人工总分都以“7维求和 + 质量否决”为主，`gatekeeper_weight` 仅作风险参考：

- `human_raw_total`：直接相加（与 rubric 一致）
- `model_raw_total`：按模型返回的 7 个维度字段相加
- `model_final_total`：使用接口返回的 `score`（与当前逻辑基本等价，仅保留质量否决影响）

建议你在报告中都展示出来：

- 相关性可用 `human_raw_total` vs `model_final_total`（主推荐）
- 也可同时展示 `human_raw_total` vs `model_raw_total` 作为一致性校验

## 3. 连续指标（Continuous Metrics）

1. 相关性
  - Pearson r：线性一致性
  - Spearman rho：排序一致性（对非线性更稳）
2. 误差
  - MAE：平均绝对误差（单位：分）
  - RMSE：对大偏差更敏感
3. 稳定性（若能对同一 JD 重跑）
  - 计算每条 JD 的模型分数方差（variance）或标准差（std）

## 4. 分类指标（Decision Metrics）

把最终结论按桶转为标签后算一致性：

- 二分类（推荐 vs 不推荐）：例如 `total >= 65` 记为推荐，否则不推荐
  - Precision / Recall / F1
- 多分类（强烈推荐/可投/冲刺/不投）
  - Accuracy（准确率）
  - 每类的 Precision（可选）

## 5. 离群点分析（Outlier Analysis，最面试加分）

定义离群点：

- `abs(model_raw_total - human_raw_total) >= 20`

对每条离群点做“根因标签”（根因只打 1-2 个最主要原因）：

- `keyword_miss`：关键词/职责识别漏判
- `context_misread`：对 JD 关键上下文误读
- `risk_underestimated`：风险项低估
- `gatekeeper_conflict`：Gatekeeper 风险信号（如 `hard_reject_hit`/`soft_reject_override_hit`/`gatekeeper_weight`）与人工结论不一致
- `prompt_json_noise`：模型输出噪声或字段解析异常
- `salary_misread`：薪资字段识别/正常性判断错误

## 6. 报告输出建议（1页足够）

最终建议输出这几块内容：

- Golden 50 的总体相关性（Pearson + Spearman）
- MAE（平均偏差几分）
- 分类一致性（F1 或多分类 Accuracy）
- Top 5 离群点的根因 + 你做过的改进方向

