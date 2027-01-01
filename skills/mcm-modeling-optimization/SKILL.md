---
name: mcm-modeling-optimization
description: "为 MCM A、B、C 题比较数学规划与随机搜索，先定义目标、决策域和硬约束，再核最优性依据；用于模型设计和风险定向复核。"
---

# MCM 优化与不确定性决策

先问可提前安排哪些位置、哪些改变必须等信息公布后再做。任意组合保证、固定可行名单与完全信息的最优解是三种数。相邻动作可用[闭环试算](../mcm-modeling-discrete/references/cyclic-menu.md)，内部服务延迟可用[失败见证](../mcm-modeling-simulation/references/group-deadline.md)。

先用[同表量词反例](../mcm-modeling-library/references/decision-structure.md)检查至多、至少、恰好、同时选取、固定费用和可分数量。若同一整数规划程序能表达多个结构，分别核对实际目标和可行集。条件不同的两条模型建议不能因求解器相同就合并。

资源分配先做[半单位试解与逐行核算](../mcm-modeling-library/references/resource-domain.md)。分清连续量、整批、启用费和混合池的未知乘积。核查每个资源的方向与未列系数，给连续界和实际可行值。

启用开关与平方费用同时出现时查[混合整数二次规划](references/activation-quadratic.md)。只有可分成本和一条总需求等式时才用随包并联分配小例。

几何覆盖要先核连续可行域、网格误差和目标优先级。对于半径比为二的两类球，查[球心外包、整数计价和上界证明](references/sphere-cover.md)。同一可行布局给下界，有限搜索失败不能证明连续无解。

每个固定名额等成本、整组可能失效时，可用[前缀和扫描与独立整数核验](references/protected-slots.md)。先确认失效组数和边际增益，再分开报告原案、承诺成本与允许重选的结果。

遇到先决定、再看到需求、最后调整时，先查[单期损失和两阶段补救](references/stock-and-recourse.md)。不要把情景知情上界当成可以执行的收益，也不要把全局网络决策缩成各地独立订货。

名额与需求不确定时，比较[统一预约上限和事后补救](../mcm-modeling-library/references/decision-kernels.md)。若有尺寸约束，按同页的布局核验函数查轮廓、朝向和间隙，再区别可行值与上界。

两个目标随偏好变化时，通过[闭区间求交与最小最大后悔](references/switching.md)找切换点和共同可行方案。候选打分要用同一尺度，非支配但不受加权和支持的点另列。求解器给可行整数解后，核原约束、目标、剩余间隙和上下界方向。

对固定候选的联合扰动使用余量复核的 [Python 版](scripts/stress_menu.py)或 [MATLAB 版](scripts/stress_menu.m)。对总量与子项均受限的计数，区分均值、逐项中位数和[整数决策表](scripts/coherent_counts.py)。两者的输入、公式与可验证范围见[决策检查](references/decision-checks.md)。

先区分事前固定的方案、可依据当时观测调整的策略和已知情景后重新求出的界。无概率只报告情景通过数和最小约束余量。名义方案贴边时，事先拟定同预算下最大化最小余量的对照，再用未参与选择的联合扰动复核。见[固定方案与重新选优](../mcm-method-retriever/references/practice-lessons.md)。

本技能用于 MCM A、B、C 题的赛时建模、历年题训练与指定材料复现。默认中文协作，完整中英两版论文交付沿用 `mcm-suite` 约定，英文版用于正式提交；Python 与 MATLAB 按当前主路线选择；年度规则、数据许可、冻结与交付由 `mcm-suite` 及当前题目合同负责。

先读 [共享合同](../mcm-modeling-library/references/contracts.md)，再按任务需要从 [模型卡](references/cards.json) 选择，按需读取补充卡与公式。LP/MILP/QP/NLP、KKT、多目标、随机/模糊/鲁棒规划；GA/SA/PSO/ACO/ABC/鱼群/GP/NSGA-II以及训练/局部优化方法。

[风险决策补充卡](references/supplemental-cards.json)区分带概率的联合情景与有依据的成本盒。前者可用 CVaR 的 [Python](scripts/scenario_cvar.py) 和 [MATLAB](scripts/scenario_cvar.m) 实现，后者可用最坏成本的 [Python](scripts/robust_box.py) 和 [MATLAB](scripts/robust_box.m) 实现。两者只比较给定方案，硬约束需分别核验。

把求解器状态、启发式最好值、可行性和全局最优性分开。参考检查器不默认非负变量，不以相对容差放宽整数性。

- 教学按用户深度解释并手核；实际解题把题设映射到变量/单位、数据与假设、目标/约束、baseline、输出和验证计划。已有上层合同直接承接，不重复造状态。
- 卡中API是实现方向。检查knowledge_level、references的实际核对范围和implementation_evidence；INDEXED_ONLY先补定义/来源，不能用目录名填出“已学会/已验证”。未确认的原始变体保留缺项，当前可继续已审清baseline。
- 需要代码时按冻结定义原创编写，并限当前工作区/依赖环境；教材错误、安装器、未知工具箱、网络/bridge调用不自动继承。Python或MATLAB按用户选择走一条分支，另一语言未运行明确标记。
- 按卡选择解析小例、枚举、独立目标/不变量、边界和敏感性；容差在看差异前按量纲与数值方法声明。不以重复运行同一求解对象替代独立验算。
- 交接模型卡ID/变体、变量单位与假设、来源/输入、参数/切分/求解器、结果/日志、验证证据与限制。上游定义、数据或代码变动使受影响结果/结论STALE，重验相关链。

本库原创 [Python参考](assets/optimization_reference.py) 与 [测试](tests/test_reference.py) 可作小规模起点；仅测试记录列明的Python范围通过，不代表真实案例或所有算法通过。

模型知识、公式、实现方向和已有原创参考脚本随本技能集发布，无需作者机器或原资料目录。来源标签只作溯源；带 `HISTORICAL_METADATA_ONLY` 的旧证据不验收当前包，运行状态以当前源码对应的新报告为准。
