---
name: mcm-modeling-simulation
description: "为 MCM A、B、C 题定义随机机制与决策时间，按分布、链、事件和队列结构选择仿真方法；用于模型设计及风险定向复核。"
---

# MCM 随机仿真

组内放行与末端服务串联时，先选定逐个离开还是等齐再走。任意子集都应通过的保证用[分组时限与失败证据](references/group-deadline.md)核查。区分已有记录的回放、参数假设与受控试验。

道路或通道有有限长度、分组、汇入和回堵时，读[混合车流与分组等待](references/corridor-flow.md)。将份额、相邻概率和实际配对分列。核组间转移与入口积压，未排空时完整行程平均延误留缺。

平行服务后有出口时先查[逐站负荷和等待](references/station-chain.md)。不稳定、车辆分型、分流受限或会堵回上游时，转同一到达流的配对事件检验。别用单站能力代替整段通过时间。

到达率与处理率是连续量时先核[净流量积分与队列反射](references/fluid-wait.md)。在仓容、共用出口或服务次序会改变可行性时，另用逐步或逐事件回放。

短时到达高峰与接收瓶颈采用[两级队列和回堵对照](references/receiving-queues.md)。区别服务速率和等待空间，分列在途、已到达、已接收及尚未完成。共同放行和独立去向用同一到达序列复核。

报价时点与成交时点不一致时先做[带费用的逐期账户回放](../mcm-modeling-library/references/decision-kernels.md)。逐个区分当期真实报价、旧价估值、未成交和最后变现。指定交易策略时无需先假定有策略性对手。

比较政策时给每个外生对象或机会固定随机输入，确保改队列顺序不会改变用来比较的需求。预定观察窗、热身和终止规则，未服务、放弃和期末积压都进入报告。用整次重复试验作配对单位，单列弱势组及尾部指标。见[决策对照](../mcm-model-designer/references/decision-experiments.md)。

对单次服务的事件轨迹可用 [Python](scripts/check_operations.py) 的 operation_window(arrival, release, departure, start, stop)，或 [MATLAB](scripts/check_operations.m) 的 check_operations([arrival, release, departure], startTime, stopTime)。每行按同一对象对齐到达、放行和离开，缺少的后续事件分别传 None 或 NaN。按左闭右开窗口计数，期初和期末取边界时刻事件之前，峰值取同时事件处理之后。Python 的 paired_changes 用同一随机种子键配对。多次访问或转站另建事件台账。

对关口、排队或流程改造，先对齐进入时点、服务、放行、完整路径和统计出口。相同输入配对，另用新种子评价。每次核期初存量加进入减退出等于期末存量。比较总量相同的平稳和集中输入，记录峰值、尾部等待与未完成量，撤掉对候选最有利的机制再测一次。参考[模拟试验](../mcm-method-retriever/references/practice-lessons.md)。

本技能用于 MCM A、B、C 题的赛时建模、历年题训练与指定材料复现。默认中文协作，完整中英两版论文交付沿用 `mcm-suite` 约定，英文版用于正式提交；Python 与 MATLAB 按当前主路线选择；年度规则、数据许可、冻结与交付由 `mcm-suite` 及当前题目合同负责。

先读 [共享合同](../mcm-modeling-library/references/contracts.md)，再按任务需要从 [模型卡](references/cards.json) 和[日历回放卡](references/supplemental-cards.json)中选择。Monte Carlo/方差缩减、observed Markov/MDP、MCMC/MH/Gibbs、事件、开放/有限源/有限容量队列、元胞/Brownian/主体。HMM主卡在machine-learning。

把情景与观测分开；平稳分布不等于任意初态的极限。明确源人口、容量、到达率，避免混套排队公式。

- 教学按用户深度解释并手核；实际解题把题设映射到变量/单位、数据与假设、目标/约束、baseline、输出和验证计划。已有上层合同直接承接，不重复造状态。
- 卡中API是实现方向。检查knowledge_level、references的实际核对范围和implementation_evidence；INDEXED_ONLY先补定义/来源，不能用目录名填出“已学会/已验证”。未确认的原始变体保留缺项，当前可继续已审清baseline。
- 需要代码时按冻结定义原创编写，并限当前工作区/依赖环境；教材错误、安装器、未知工具箱、网络/bridge调用不自动继承。Python或MATLAB按用户选择走一条分支，另一语言未运行明确标记。
- 按卡选择解析小例、枚举、独立目标/不变量、边界和敏感性；容差在看差异前按量纲与数值方法声明。不以重复运行同一求解对象替代独立验算。
- 交接模型卡ID/变体、变量单位与假设、来源/输入、参数/切分/求解器、结果/日志、验证证据与限制。上游定义、数据或代码变动使受影响结果/结论STALE，重验相关链。

模型知识、公式、实现方向和已有原创参考脚本随本技能集发布，无需作者机器或原资料目录。来源标签只作溯源；带 `HISTORICAL_METADATA_ONLY` 的旧证据不验收当前包，运行状态以当前源码对应的新报告为准。
