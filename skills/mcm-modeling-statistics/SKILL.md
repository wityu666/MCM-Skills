---
name: mcm-modeling-statistics
description: "为 MCM A、B、C 题依据响应域、抽样结构与估计目标选择统计模型，涵盖回归、GLM、计数、区间、潜变量及面板空间方法。"
---

# MCM 统计模型与推断

先看[相同数据换目标的五个数值检查](references/target-checks.md)。对县、单位或人群的计数预报，将模型选择和[校准及分层漏失检查](references/count-bands.md)分开。覆盖率与宽度同报，整体改善后再查高量组和漏失方向。

有整组留出和多个发出日时，先用[多类概率和成对增量](references/cohort-scores.md)固定同一批标签。把时间、客群组成和新增文字的作用分别算出。若分母来自特定有记录群体，在行动建议中说明漏掉的群体和漏报成本。

先辨别[全体互异、一次误报与报告后赔率](references/distinct-and-report.md)各自的分母。涉及资助、录取或新项目效果时，先看[人群与条件增量](references/programme.md)，明确哪些数仅为假设。

固定分数转成有限名额行动时，按[阈值与超额审查](references/cutoff-rule.md)核误报和漏报。新批核验不能重选阈值或事后截掉超限对象。

先检查[分母、分层、未决结果与风险集](references/denominators.md)。从样本描述推到目标总体必须有抽样与跟踪依据。对已知构成下缺失的二元标签，先给无假设上下界。

区域画像和组成变化先查[分母与组内贡献](references/share-account.md)。把原始量、比率、结构变化与排名分列。遇到统计修订，分别在每个版本内回算基期与后段。

同一届或同一时间窗中的大量样本不能扩大独立预测期的数量。参考[按期复核](../mcm-result-verifier/references/forecast-stability.md)，区分删一期诊断、实体权重与重叠起点，未见人群另外给组外验证。

如果每组名单不同且仅一名对象被选，用[条件选择与整组评分](../mcm-modeling-inverse/references/rules-and-choices.md)处理组内归一。未发生、退赛或多选组须单列。解释因素时分开结果、估计隐变量和未来预报。

有完整事件清单时，按[整段事件核对](../mcm-modeling-library/references/decision-kernels.md)分别列全事件与可预警事件的召回率。只有窗口标签时保留分母限制。不要把每个重叠窗口当作一次独立试验。

同一对象多条记录时按真正独立的单位或同长度时间块[检查配对损失](../mcm-result-verifier/references/paired-evidence.md)。先报告原单位差和有效样本数，再给适用条件下的不确定性。若组内与总体方向相反，先核权重和人群变化。

比例、计数或多档组成先核[分母、舍入、团队计数与首次事件](../mcm-result-verifier/references/forecast-evaluation.md)。随机性检验先按产生数据的机制写出零假设。分层、曝光机会、合法停止规则与目标时间需保留，不能随意置换整列。未拒绝零假设仍须讨论功效和未识别量。

本技能用于 MCM A、B、C 题的赛时建模、历年题训练与指定材料复现。默认中文协作，完整中英两版论文交付沿用 `mcm-suite` 约定，英文版用于正式提交；Python 与 MATLAB 按当前主路线选择；年度规则、数据许可、冻结与交付由 `mcm-suite` 及当前题目合同负责。

先读[共享合同](../mcm-modeling-library/references/contracts.md)。从[模型卡](references/cards.json)按名称/id选择相关条目，读取公式、假设、最低输入和来源证据；不全量加载无关模型。卡的知识层级、reference_only与实现状态保持原意，理论指南不等于运行通过。

[联合共形预测卡](references/supplemental-cards.json)有 [Python](scripts/conformal_box.py) 和 [MATLAB](scripts/conformal_box.m) 实现。先确认可交换单元和独立校准集。逐行最大分数同时覆盖一个新向量，不能把逐维区间直接相乘或当作跨时段保证。样本不足时保留无有限界的结论。

先明确要估计条件均值、概率、计数率、相对能力、事件风险，还是比较效应/作检验。记录观测单位、单位、群组/时点、缺失/删失、响应支持集及当前数据边界。无完整数据可讲解数学或给条件设计，不生成假数字。

- 回归先查截距、rank/病态和误差依赖；岭/套索/PLS的缩放、选择与参数只在训练内估计。GLM按响应与观测机制选择family/link，计数的exposure、NB参数化和二项试验数不可省略。
- 推断先定estimand、零假设、单/双侧、抽样或配对结构。区分SD、SE、系数区间、新均值区间、新观测预测区间。统计显著、拟合好或变量贡献都不自动给出因果解释。
- ANOVA处理交互/contrast/平方和类型；混合与面板方法处理组内相关，空间方法冻结W和单位对齐。EM检查观测似然、局部解与识别；Bootstrap保留实际抽样单位/依赖。
- Pearson/Spearman、VIF、KS与分布族是有条件的诊断，不设通用p值/VIF阈值。KS若同样本估参数需专门校准；不把不拒绝写成已证明假设。

交付可检查的数学与实现方向：变量/参数域、baseline、估计步骤、分割及验证预期。结果实际运行后才能附证据；阈值由任务预定。将潜参数不可识别/不收敛/域不符按影响范围写清，选择简化回退。PCA主卡归evaluation，EM与ML GMM模型分工不同；时序诊断转time-series。任何输入、假设或拟合方案变化使受影响的结果结论失效，按上层合同更新。

模型知识、公式、实现方向和已有原创参考脚本随本技能集发布，无需作者机器或原资料目录。来源标签只作溯源；带 `HISTORICAL_METADATA_ONLY` 的旧证据不验收当前包，运行状态以当前源码对应的新报告为准。
