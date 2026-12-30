---
name: mcm-modeling-time-series
description: "为 MCM A、B、C 题按频率、预测起点和动态结构选择并验证时序模型，涵盖朴素基准、ARIMA、ETS、灰色、GARCH、VAR 与协整。"
---

# MCM 时序模型与未来验证

复验同一方法时，先查[历次目标时段的重叠](../mcm-result-verifier/references/previous-windows.md)。真值曾参与调参或评估时，另行标示同源和重复覆盖。

先按[递推式、发布时间与水平变化](references/recurrence-and-change.md)判断均值、波动、季节差分和长期差额。通勤型非负计数可在既有周基准旁比较连续多日的改变量，须保留未修正路径与退步时点。

零时起报、周内节律明显的非负计数，先读[通勤人流与周基准](references/calendar-transfer.md)。保留近四周同星期同小时中位数。周末和工作日分别验证，另列低估次数、末点和发生变化的时期。序列只有起始日期与压缩后的数值时，不能据行号指定星期。

选择[小时与年度入口](references/stable-paths.md)时先核时钟。完整小时与缺格小时分开验证，前者可按过去窗口组合，后者保持原时刻的空格。多年占比须把末值、漂移、阻尼、波动收缩和逐年偏离限额分开。优先保留同口径简单对照。

在每小时的中位数、全窗最大值和按容量作决策之间先选目标。见[峰值错位反例与分块估计](references/phase-bridge.md)。按同一评分交集保留原基准、短期失败、未出数时点和未覆盖群体。

当题目固定滞后规则或存在多重日历节律，参阅[配对日期与相位回归](references/path-forecast.md)。分别给真实零、未发报与不成熟标签的数量，比较最新值、固定周期和备选。前段、全程、末点与峰值要分别检查。

需要完整未来轨迹或小时负荷时使用[双周期、完整窗口和偏差上限](references/path-forecast.md)。首轮同时输出简单基准，备选表现和实际采用的路径分别保留。多步路径的损失限额不能解释为每个末点误差的上限。

比较预测路线时按[锁定权重与删期检验](../mcm-result-verifier/references/forecast-stability.md)分别核实逐跨度表现和可用验证期。先试简单尺度与历史基准，候选在成熟验证片上成立才固定。再对留出片如实报告同口径的胜负。若预测需逐级加总，先核分项与合计是否同单位、同覆盖。

将预测转成行动时，按[配对验证口径](../mcm-result-verifier/references/paired-evidence.md)拆开报价、可见时点、下单、成交、持有与最终变现。扰动未来真值，检查历史决策不变。分别核不交易、简单规则、交易费与延迟，终评期不继续选参。

按[提前期与区间检查](../mcm-result-verifier/references/forecast-evaluation.md)区分目标日误差和全程平均误差。滚动校准只纳入真值已发布的同跨度残差，另报区间宽度和区间分数。短期事件与连续数值分别建模，状态切换预警按[事件发生时点](../mcm-result-verifier/references/event-alerts.md)去重。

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
