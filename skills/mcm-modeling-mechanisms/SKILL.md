---
name: mcm-modeling-mechanisms
description: "为 MCM A、B、C 题建立动力系统、守恒、分室、热扩散及电池等效电路模型，连接假设、方程、参数与验证；用于机理建模和复现。"
---

# MCM 机理与动力系统建模

涉及空间差异先做整体系特例，再划分区域并检验内部通量成对抵消。随容积变化用总存量求导，首次充满、溢流、切换与动作前后分别检查。均值和最大同时差分开报告。用独立积分或解析解查数值误差，参数标定另需实测。见[恒定流入练习](../mcm-method-retriever/references/practice-lessons.md)。

本技能用于 MCM A、B、C 题的赛时建模、历年题训练与指定材料复现。默认中文协作，完整中英两版论文交付沿用 `mcm-suite` 约定，英文版用于正式提交；Python 与 MATLAB 按当前主路线选择；年度规则、数据许可、冻结与交付由 `mcm-suite` 及当前题目合同负责。

先读 [共享合同](../mcm-modeling-library/references/contracts.md)。按任务读取 [模型卡](references/cards.json)，由守恒关系、可观测量和尺度选择模型；题型标签或现成求解器不决定机理。

模型知识、公式、实现方向和已有原创参考脚本随本技能集发布，无需作者机器或原资料目录。来源标签只作溯源；带 `HISTORICAL_METADATA_ONLY` 的旧证据不验收当前包，运行状态以当前源码对应的新报告为准。

[补充卡](references/supplemental-cards.json)包括首次截止事件和弱形式方程辨识。分段放电可用 [Python](scripts/battery_cutoff.py) 或 [MATLAB](scripts/battery_cutoff.m) 解析传播，分别报告电压先截止、容量耗尽、观测结束仍未触发。由状态数据发现方程时，用 [Python](scripts/weak_sindy.py) 或 [MATLAB](scripts/weak_sindy.m) 核候选列秩和独立轨迹，保留低阶守恒基准。

## 选择与建模

- 定义状态、输入、通量、参数、单位、初边值、观察方程与输出；原资料示例参数只能作情景。分清ODE、PDE、代数平衡及观测误差。
- Logistic增长、Lotka–Volterra、SIR/SEIR等先核对闭合假设、相互作用或迁移机制、参数可识别性；不凭曲线相似推断因果。生态链、疾病传播等应用用同一主卡的应用映射，不重复计数。
- 电池SOC/RC模型明确电流正号、容量单位、OCV–SOC关系、温度与参数范围；不能用“输出好看”替代电荷平衡和电压误差检查。
- PDE先推导无量纲步长比，再离散。1D热方程的比例是`r=C*dt/dx²`；显式稳定条件不套给所有隐式方法，隐式可算也不等于精度足够。
- 给出低复杂度baseline、候选新增价值和边界。实质路线已有授权则继续；影响目标或解释且未获授权的选择再请求反馈。

## 实现与验证

按卡中Python/MATLAB方向实现可配置接口；记录求解终止、误差容差、步长/网格和参数来源。选解析特例、单位、非负性、守恒、边界及网格收敛等独立检查，不以原程序复跑充当正确性证明。

热方程卡可用 [原创Python参考实现](scripts/heat_cn.py) 及 [MATLAB对应实现](scripts/heat_cn.m)。Python测试的范围以实际报告为准，MATLAB未运行时保持静态未验证。

复杂TEOS-10、量子、光声等工具箱未完成领域数学审阅时只保留索引与来源边界，不补造参数或通用模型。

## 输出与失效

教学输出假设—方程—解法—验证链；实际任务交付符合上层或共享格式的模型合同、参数/单位表、运行与独立检查证据。知识等级不能高于卡中实际证据。改变输入、机理假设、初边值、参数或代码时使相关结果/验证/结论失效，重新冻结并复核受影响链。

[历史核验记录](references/validation_report.json)只对应当时版本。当前来源与实现范围按所选卡的 references 和 implementation_evidence 查看。
