---
name: mcm-modeling-discrete
description: "为 MCM A、B、C 题按状态、图与容量选择离散方法，保留零权边、孤点和约束语义；用于方法学习、模型设计及风险定向复核。"
---

# MCM 离散与图建模

同一顺序不断重复时，须核末项回到下一轮首项。只有相邻限制且代价可加，才用[闭环选择与独立最优性检查](references/cyclic-menu.md)。先分别试出可行动作，合并后重算关联对象与未处理损失。

有多档冲突距离或编号下限时，先核[最小跨度、正整数最大号和实际色数](references/label-span.md)。给可行构造、独立下界与边界见证，计算预算用尽时按区间报告。表格题另读[覆盖、指派和互斥](../mcm-modeling-library/references/decision-structure.md)。

总量够用时仍要核对送达能力。按[双层网络的可达供给](references/delivery-cut.md)核对通道瓶颈、损耗阈值和分配见证。直达、单期或共同损耗不成立时改写约束。

行程沿固定次序前进时，先检验保序、相邻充分性和日期平移，再考虑[最早启动递推](../mcm-modeling-library/references/decision-kernels.md)。若与非相邻任务争用资源，改用显式冲突约束或增加在途状态。

排程与网络可行性需要逐日逐地点的可重放见证。把起止边界、相遇、缺席和例外日放回原单位检查，用另一个小实例枚举验证冲突条件。总容量界、放松界和确有排程的下界分列，按目标方向报告差距。

本技能用于 MCM A、B、C 题的赛时建模、历年题训练与指定材料复现。默认中文协作，完整中英两版论文交付沿用 `mcm-suite` 约定，英文版用于正式提交；Python 与 MATLAB 按当前主路线选择；年度规则、数据许可、冻结与交付由 `mcm-suite` 及当前题目合同负责。

先读 [共享合同](../mcm-modeling-library/references/contracts.md)，再按任务需要从 [模型卡](references/cards.json) 选择，按需读取补充卡与公式。背包/阶段DP、Dijkstra/Floyd/Bellman–Ford、生成树、流/匹配、图指标/社区与组合图。

多段到货、设施停运与中转库存查 [disc-time-expanded-flow](references/supplemental-cards.json)。[Python](scripts/timed_flow.py) 支持稀疏 LP 和整数车次 MILP，[MATLAB](scripts/timed_flow.m) 显式区分 linprog 和 intlinprog，也可显式选 GLPK 做 Octave 兼容性检查。区分连续货流、整数发车和必须满载。接收端停运时按到达时刻回推禁发时段，另核暂存权限和共享车队约束。

先区分有向/无向、成本/强度、缺边/零边；原材料的回溯和不可达路径不能直接继承。

- 教学按用户深度解释并手核；实际解题把题设映射到变量/单位、数据与假设、目标/约束、baseline、输出和验证计划。已有上层合同直接承接，不重复造状态。
- 卡中API是实现方向。检查knowledge_level、references的实际核对范围和implementation_evidence；INDEXED_ONLY先补定义/来源，不能用目录名填出“已学会/已验证”。未确认的原始变体保留缺项，当前可继续已审清baseline。
- 需要代码时按冻结定义原创编写，并限当前工作区/依赖环境；教材错误、安装器、未知工具箱、网络/bridge调用不自动继承。Python或MATLAB按用户选择走一条分支，另一语言未运行明确标记。
- 按卡选择解析小例、枚举、独立目标/不变量、边界和敏感性；容差在看差异前按量纲与数值方法声明。不以重复运行同一求解对象替代独立验算。
- 交接模型卡ID/变体、变量单位与假设、来源/输入、参数/切分/求解器、结果/日志、验证证据与限制。上游定义、数据或代码变动使受影响结果/结论STALE，重验相关链。

本库原创 [Python参考](assets/discrete_reference.py) 与 [测试](tests/test_reference.py) 可作小规模起点；仅测试记录列明的Python范围通过，不代表真实案例或所有算法通过。

模型知识、公式、实现方向和已有原创参考脚本随本技能集发布，无需作者机器或原资料目录。来源标签只作溯源；带 `HISTORICAL_METADATA_ONLY` 的旧证据不验收当前包，运行状态以当前源码对应的新报告为准。
