---
name: mcm-modeling-time-series
description: "为 MCM A、B、C 题按频率、预测起点和动态结构选择并验证时序模型，涵盖朴素基准、ARIMA、ETS、灰色、GARCH、VAR 与协整。"
---

# MCM 时序模型与未来验证

年度预测先按[九条同口径路径与两个趋势情景](references/strong-references.md)确定强参考。用[整条路径的多项预算](references/trajectory-budget.md)核最差额外损失，再按[已成熟窗口](../mcm-result-verifier/references/matured-release.md)决定是否替换。不要按短跨度胜负或事后最优对手切换长期方案。

对同一方法的多个目标，逐个保留原单位和同一长度的真实留出，按[逐领域损失比](../mcm-result-verifier/references/domain-transfer.md)报告尾部退化、零基准与不可评分项。先看主要对照，再查看原先指定的每一个简单基准。

遇到多个可比实体的长期外推，先按[共同发布日、面板回归和受限调整](references/panel-scenarios.md)冻结名册、尺度与基准。若目标跨度与验证窗不匹配，维持基准并另列情景。跨领域不得混合原单位误差，先看受损的末期与地区。

先确认所求量、发出年或小时、观测年、最早公布时点、统计口径、版本、单位和分母。用[递推关系](references/recurrence-and-change.md)区分水平、增量、波动、联合预测与预设情景。复验时先查[以往使用过的目标时段](../mcm-result-verifier/references/previous-windows.md)。

- **多年外推。** 按[年度发出与额外误差限制](references/annual-issue.md)准备 annual_issue 输入。保留原始末值、近期均值与有依据的周期基准。若迟报 d 年，先推 d+h 步，交付最后 h 步。路径长度改变时共同年份须逐值核对。事先给定多个误差限额可用 path_limits。若互相冲突，报告冲突提前期和最小放宽量。
- **成熟窗口不足。** 先写领域基准和选择理由，按[参照比较与最坏额外误差](references/reference-center.md)检验。守恒、长期水平、周期、末值分别给可证伪条件。可比较的连续量允许折中时才用 reference_center 形成情景，同时有多个硬限额仍用 path_limits。
- **逐小时预测。** 按[时钟与缺格](references/stable-paths.md)、[多重周期与完整窗口](references/path-forecast.md)决定是否可发。通勤型非负计数比较[同星期基准](references/calendar-transfer.md)，单列工作日、周末和水平变化。全窗峰值与逐时点估计查[峰值错位](references/phase-bridge.md)。真实零、缺报、尚未成熟的真值必须分列。
- **选择与验收。** 多年完整路径用[同跨度到期窗](../mcm-result-verifier/references/long-validation.md)，逐点权重用[冻结与删期](../mcm-result-verifier/references/forecast-stability.md)。保留固定候选和每次实际选择。全程、最后五期、末点、最差地区分别报告。政策、统计口径或模型变更不得回写原始得分。检验不过时给基准和情景，避免把短窗优势外推。
- [区间、提前期](../mcm-result-verifier/references/forecast-evaluation.md)和[预警时点](../mcm-result-verifier/references/event-alerts.md)分别评分。转化为行动时按[时点与配对](../mcm-result-verifier/references/paired-evidence.md)核报价、下单、成交、费用和延迟，扰动未来真值确保历史决定不变。

本技能用于 MCM A、B、C 题的赛时建模、历年题训练与指定材料复现。默认中文协作，完整中英两版论文交付沿用 `mcm-suite` 约定，英文版用于正式提交；Python 与 MATLAB 按当前主路线选择；年度规则、数据许可、冻结与交付由 `mcm-suite` 及当前题目合同负责。

先读[共享合同](../mcm-modeling-library/references/contracts.md)，按当前问题读取[相关模型卡](references/cards.json)。INDEXED_ONLY的灰色变体/来源不冒充已核验模型；卡中API方向未运行不升级为实现通过。

多步预测优先跑[按可知时间滚动回测](scripts/forecast_check.py)，同步对齐最后值、季节基准及可选 Chronos-3 Tiny。参见[输入、合成试验与可选权重](references/chronos-check.md)和[完整模型卡](references/supplemental-cards.json)。只使用当前起点可获数据，对迟报值做扰动复查。

先冻结观测频率、发生时间/可知时间、预测起点、跨度、对象群组与数据边界。原序列、差分、对数、季节/外生变量及缺期处理各有单位与还原规则。预测只能消费该起点可用信息，未来外生量未知时给条件情景，不用事后实际值。

- 建立naive/seasonal-naive；历史移动平均不同于ARMA的MA创新项。再按均值、方差、季节、多序列或协整目标选ARMA/ARIMA/SARIMA、ETS、GARCH、VAR/VECM等，不单凭AIC或p值决定。
- 平稳/可逆、协整秩、滞后、确定项、季节长度和有效样本量进入合同。GARCH有限二阶矩与严格平稳不同；灰色模型短样本不意味着可靠长外推，高阶/多变量变体要先读完整原式。
- 使用expanding/rolling起点和任务匹配的留出，调参及缩放/插补/特征选择只用各训练窗口。报告逐跨度误差、区间与baseline，区别一步拟合和真正多步闭环预测；需要群组隔离时同时执行。
- ADF/Ljung–Box是条件诊断，零假设、lag/model_df和确定项要一致；不拒绝不证明模型或独立性。

可用[原创朴素与划分辅助函数](scripts/seasonal_naive.py)并运行[手核/边界测试](scripts/test_seasonal_naive.py)。它们只覆盖该函数与数字时点分割检查，不证明全套时序模型或每个特征的可知时间。[MATLAB 滚动基准](scripts/forecast_baselines.m)可对齐发布时点，预训练推理仅提供 Python 接口。

交付公式、符号域、基准、预测信息集、拟合/预测步骤和验收证据。Kalman/状态空间主卡归control，NARX/LSTM/HMM主卡归ML，MDP/MCMC/观测Markov归simulation，通过引用交接。输入、切分、参数或代码改变后按上层合同使受影响验证失效。

模型知识、公式、实现方向和已有原创参考脚本随本技能集发布，无需作者机器或原资料目录。来源标签只作溯源；带 `HISTORICAL_METADATA_ONLY` 的旧证据不验收当前包，运行状态以当前源码对应的新报告为准。
