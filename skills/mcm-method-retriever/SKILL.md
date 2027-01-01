---
name: mcm-method-retriever
description: "根据 MCM A、B、C 题的结构与数据匹配 baseline 和候选方法，解释适用假设、验证与降级；适用于赛时、练习及复现中的方法选择，不代替模型冻结或寻找当前赛题答案。"
---

# MCM 方法匹配

遇到少样本方法、稀疏树的内部操作、带隐状态的网络或累加方程时，用[低频方法的第二遍核查](references/special-operators.md)先检查漏读，再运行 [specialist.py](scripts/specialist.py) 取 comparison_first 作条件试算。保留原始排序，CHECK_ONLY 等提示不计命中。对未确认的预训练模型只能列比较方向，保留实际可执行基准。

同一份表可能支持多个解法。先按[换目标判别表](../mcm-modeling-library/references/question-switches.md)区分条件概率、各类退出、计数、占比、排名、门槛与执行名单。若原文换掉一个动作会改变最优解，用两种解释分别算一次。保留原始首项、人工改判和反例。

对陌生题先说明要产生的量和一个能淘汰近邻方法的反例，再运行[所求量与离散约束检查](../mcm-modeling-library/references/decision-structure.md)。读 operator_review、decision_structure 和原文位置。若识别出同一家族但约束方向、标签含义或目标函数不同，保留异议并独立重建可行域。

**按数学对象和验收量给一个优先尝试的方法。** 按[原文拆解](../mcm-problem-analyst/references/reasoned-intake.md)保存任务类型、所求量、可见信息、主关系、简单基准和反例，再按[独立提名与原序核对](../mcm-modeling-library/references/independent-routing.md)看自动列表。不要将原始首选、独立推导和最终采用的方案混为一项。

- 先用[陌生题的相邻方法对照](../mcm-modeling-library/references/first-choice.md)区分交付、约束和中间步骤。保留[片段与前提](../mcm-modeling-library/references/relation-evidence.md)以及被排除的方案。语言共现不能证明方法适用。查看 transfer_review、span_review、delivery_check 和 comparison_checks。
- 改变一项条件能否推翻首选？用[同背景错配反例](../mcm-modeling-library/references/study-failures.md)和[时点及量纲](../mcm-modeling-library/references/decision-handoff.md)检验。只用于诊断、上界、补数据的方法另列。长任务先查[每个输出对应的原句](../mcm-modeling-library/references/source-to-task.md)，不要用首个命中的方法覆盖全部问题。
- 首项缺失或分歧时按[提名复核](../mcm-modeling-library/references/compare-choices.md)先手算反例，必要时用[双语近例](../mcm-modeling-library/references/retrieval.md)查缺口。无合适卡时继续自行推导，并说明可识别范围。基准比复杂方案可靠时直接保留基准。

逐时决策先检查[两步反例和逐期可分条件](../mcm-modeling-control/references/local-actions.md)。重复收到新信号不代表需要递推价值函数。每次改变当前动作，核实未来资源、约束、收益和可观察信息是否随之变化。

遇到预约、排程、队列、轮廓或交易题，按[实战检验](references/solution-trials.md)先做最小反例，判断哪些约束会改变选择。选择模型时单列求解方法、用来查错的辅助工具和只能给出界的方法。

若简报显示 physical_baselines，先读[局部机理](../mcm-modeling-mechanisms/references/physical-limits.md)核对适用尺度和缺失输入。命中的局部关系不能补齐整道题。用一个可观测反例区分候选，比较证据见[对照试验](../mcm-model-designer/references/decision-experiments.md)。

长题先查 `match_tasks.py --outputs`，把每问交付量与具体类别对齐。先用题干单独筛一次，再复核重述后多出和消失的路线。词面命中不足、前提冲突或清单以诊断卡为主时，回到数学关系。缺专用机理时注明缺失的方程及验证数据。参阅[历年试用中的反例](references/practice-lessons.md)。

先读 [共享合同](../mcm-suite/references/contracts.md)；[问题到模型协议](../mcm-modeling-library/references/problem-to-model-protocol.md) 按当前疑问读对应节。从真实任务及数据边界抽取问题签名；需要模式匹配时再读 [原创方法卡](references/pattern-cards.md)，只选与当前任务有关的卡。默认先给可行动简报，可用 [简报模板](../mcm-modeling-library/assets/model-selection-brief.md)；[任务—方法旁表](../mcm-modeling-library/assets/task-method-analysis.json) 仅在详细机器交接确有需要时使用，它引用现有合同，不另造冻结链或新必填要求。

## 前置

核对 `context.json` 的 MCM A/B/C 范围、模式和年份，读取 `contracts/problem.json` 及实际可用数据。问题合同尚为 `DRAFT` 时可以提出条件性候选，明确其依赖；不得替它补造题面或宣称路线已冻结。A/B/C 默认标签不能直接决定算法。

已有多问合同时，按[逐问筛选说明](../mcm-modeling-library/references/task-screening.md)运行[匹配工具](../mcm-modeling-library/scripts/match_tasks.py)。按 `failed`、`missing` 和角色复查候选，不根据检索次序决定采用。核对原文否定和比较语境。对照[历年题拆解示例](references/contest-cases.md)检查连续时间、延迟、隐藏份额、数据限制及专项文稿。

## 默认建议与交接

完成必要前提筛选后，先说推荐的baseline/工作路线、当前可做程度及决定性的条件，再给任务/交付/关键数据与未决条件的首个具体检查；已有同版本有效检查就引用后交下一阶段，不造重复检查。信息不够可推荐取得证据的步骤或条件支线，不为了“有建议”强行选模型。明确失败/不支持时换哪条已许可路线或补哪项输入，不把未执行的检查写成通过。

推荐理由应让下一位能采取行动：保留会影响选择的因果/识别依据、信息可得时点、单位/硬约束、预算和验证条件；其他数据字典、公式全文、已排除的无关模型及来源细节按风险引用，不把完整检查清单反复打印。单一路线足够时不展开算法选秀；相近候选只有会改变决策时才详比。简报长短由任务风险决定，不用字数/页数评分，也不降低验收。

## 本角色必要行动

1. 引用当前问题合同的任务ID、验收、数据/来源版本，确认本次要作哪项选择。任务含义不清先回[协议§1](../mcm-modeling-library/references/problem-to-model-protocol.md)，数据角色/可用时点看§2；已确认事实不再次抄写或全量检索。
2. 按协议§4筛候选，再给可验收baseline与有必要的增强。必要前提不满足就标条件/淘汰并给具体依据，不以先进名称补输入或识别缺口；基线守硬约束，连续松弛不能直接当整数/逻辑方案。已授权路线不借检索换目标，诊断/建议/解析任务不强迫机器分数。
3. 对当前会改变决策的未决点按协议§5给具体首个检查和失败/切换动作；已有同版本有效检查直接引用，不能伪造通过或事后放宽判据。复合路线按§3给最小整体baseline、实际接口与传播风险，不能以局部模型已测代替整体可用。

复杂因果/估计识别、标签与泄漏、候选前提及多模型接口的完整分析按需读协议§1–5和相关[原模式卡](references/pattern-cards.md)，不在入口重复教学。决定性的识别、信息时点、单位、约束或验收依据仍须在当前推荐可见。

## 资料与模式边界

需要公式、算法性质或领域依据时，按许可检索公开方法/原始科学资料并登记到`sources/sources.csv`；未读出处保持待核，不虚构作者、DOI、页码或结论。`mode=live`时不检索、下载或套用当前赛题的同题解答、成品代码、队伍交流答案或泄露材料；允许在当年规则范围内检索通用算法和领域资料。practice/reproduce仅用用户授权的既有材料，参考结论与本次计算分开。年度AI政策、来源许可及停止工作边界继续适用，检索不产生新增授权。

## 输出与退出

输出工作区 `contracts/methods.md`：开头是“建议路线与条件、任务/交付/关键数据、首个具体检查及失败/切换条件”。问题合同SHA、任务ID、数据版本与来源定位完整保留；已在problem或来源表中的事实用准确引用承接，不全文重抄。详细候选比较、关键数学接口、识别/验证依据与预算只对影响选择或有高风险的部分展开；淘汰原因保留在原比较记录或简短定位，复合路线保留最小整体baseline、必要接口和传播风险。

采用后的正式变量/公式/参数/验证标准仍由model-designer写入 `contracts/model.json`，本报告引用其既有字段而不另写第二数学合同；来源仍登记共享来源表，没有检索时明确方法卡为套件原创提示。分析中的条件候选、可进入设计与正式FROZEN/结果PASS分别标明，简报交付不等于任何验证通过。

材料足以解释候选差异即交给 `$mcm-model-designer`，由其结合真实数据冻结合同；数据缺口交 `$mcm-data-researcher`。方法报告不自行改变 `contracts/problem.json` 或替代 `contracts/model.json`。

## 变更与失效

记录分析所依据的问题合同哈希和数据版本。目标、约束或可用数据变化后，复核受影响候选及其适用假设；共享合同版本匹配前不得把旧推荐写成已验证结论。

恢复/局部请求只更新受影响的任务、候选、首个检查或接口，引用继续有效的problem/model/来源记录，报告本次变化和下一动作；不把所有模式卡、数据字典和同一推理在问题/方法/设计三处再抄一遍。若目标、数据时点、硬约束或识别条件改变，依既有失效规则重新审查受影响链，不能以紧凑为由沿用旧判断。

## 细分模型知识

若需详细公式、假设、Python/MATLAB接口或验证边界，先确认实际 `$mcm-modeling-library` 路径，用其 `scripts/query_models.py --query 关键词` 或 `--family 家族` 定位，再以 `--id 模型ID --full` 读取完整实际卡。关键词命中只定位候选，不是适用性判定；只加载相关卡。把知识卡ID、任务适配、最低数据/信息集、排除/条件理由及知识等级写入methods.md，复合任务按真实依赖连接。卡的参考实现测试、模型/方法、求解器/辅助工具及本题验证分别记录；Python测试不说明MATLAB已跑，知识卡通过也不代表本题参数、性能或结论已验证。原材料路径不是默认读取授权。

## 推荐理由到论文说明

方法推荐保留“任务结构—适用条件—选择理由—预期证据”的推理，使模型角色和论文角色能解释为什么选它，而非复制方法名称或优点清单。知识卡的性质、文献中的结论与本题实测表现分别标明；无验证的改进保持候选，历史样稿句子与数值不进入本题证据。

需要调整相关段落的表达时按需调用[$mcm-modeling-paper-writing](../mcm-modeling-paper-writing/SKILL.md)。它只帮助表达当前证据；本技能的资料访问与比赛范围边界继续适用。
