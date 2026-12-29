# 预测依据与题目关系

先按[原文到方案](../../mcm-problem-analyst/references/reasoned-intake.md)作独立判断。裸题快捷工具会标记提示，遇到没有命中的题，手写状态、观测方程、目标和能推翻结论的例子。脚本对自然语言有漏检，不能替团队定性。尤其不能将普通名词的匹配当成预测已经可做的证据。

## 最少需要的证据

用题面自己的量来写清楚以下几句。仅有未来日期并不说明一定在做预测。

- **观察任务。** 目标是历史事实、样本描述、估计量、因果效应、预报还是计划？按出现顺序逐项写。把一条预测转为决策时，需要把完整概率或情景路径交给下一项。上游转述、表格核对、重排版不重算。已给两组精确计数时按各自分母直接求比率。
- **可估对象。** 钟从何时开始、知道了哪些初态和驱动？唯一键是什么？谁有机会发生目标事件，谁在样本里消失了？如何构造负样本？预测发出后才出现的变量明确排除。
- **证据足以估计。** 给定的规律、状态与未来驱动支持解方程，或可构造同口径的训练与留出对象。仍需检验误差，不能把有记录当成准确率。多日承诺以整段路径计，至少发生一次对应最大值或并集，不拿单日分位数相加。
- **仅能按分支预报。** 未定项必须在题面中存在，且不同选择有对应驱动、约束或可比历史。每个分支写出具体名称、可见信息、产出和何时更新。没有方案权重只给分别的结果或可行范围。
- **证据不足。** 发生过的正例、产能、成本上界、一次截面、无时间标定的照片、只有整体损失或外部总体缺规模，都不能单独确定需要的全部未来值。指出不能估的具体对象、能估的另一部分、最少应怎样补采；挑一组观测相同而真实目标不同的反例。

## 配套工具

原有工作区用 match_tasks.py --root。只有一小问或一批原文、还没有完整项目时，可在本技能目录运行以下命令。供比赛训练和选模，未创建正式任务或提交记录。

~~~sh
python3 scripts/intake.py --text "Forecast weekly arrivals and set the number of support shifts." --brief
python3 scripts/intake.py --file questions.jsonl
~~~

JSONL 每行给 id、text。单个 JSON 可用 text、request、problem_text、questions 或 tasks。每项还可声明 forecast_evidence、structure、output_types、method_facts、dependencies、excluded_methods、source_anchor、deliverables、acceptance 及 kind。未识别字段会报错，整批背景仅保留为 shared_background，不将其自动分派为每一项已知事实。原文线索、明确填入的证据和最后的判断分开存。输出只能用于复核。本地判别没有语言模型，不保证读懂所有否定、跨句指代或混合计算。

默认输出 JSON。加 --brief 可直接阅读中文选模简报。可选字段 forecast_evidence 是对象。kind 为 observation、design、communication 时不启动预测，单独的预报要拆出。kind 为 forecast 时需写 target、issue、basis、support。support 为 supported 时说明足够的事实，branches 需给出同名列表，含至少两个互异的 name 与各自的 basis，insufficient 需给 missing、obtain、can_answer。见[输入示例](../assets/intake-example.json)。题面和手填证据冲突时以复核为先，不自动越过明确的历史或发布时钟否决。

## 保留模型的依赖

每一项支持链写明 输入 → 状态或经验样本 → 目标 → 决策 → 回放。对仅能给条件结果的上游，下一问分别代入，不能先合成一条假想“最可能”的路径。对后半段缺数据的题，报告前半段，明确指出下游断在哪。一个同样的卡片标题下，主要目标、可执行约束或证据状态不符时就不能采用。

## 读懂三种互不替代的输出

- work_review 标识本问是沿用或复核（REUSE）、专项成文（COMMUNICATION）、混合复核（MIXED_REVIEW）、有候选（CANDIDATES）、证据不足（INSUFFICIENT）或需独立判别（MANUAL_REVIEW）。复核任务也可能需要按原公式求根、计算上下界或反证。
- forecast_review 标识特定预报对象。NOT_REQUESTED 没有独立预报要求。CHECK_TARGET 要先确认目标。CONDITIONAL 仍须核时序和可见证据，CLOCK_DECLARED 只是声明了历史及可见时钟。ELIGIBLE 表示所述资料可支持构造估计，BRANCHES 表示只能逐分支预报，INSUFFICIENT 需补数据或列可识别范围。后三类应给具体依据。它们都没有保证数值准确。预测不足时，前半问的实测汇总、比较和可行性推断仍应保留。
- conditional_projection 单列按初态、驱动、可行域和演化律做的条件推演。回答给定初值下的放行时刻，与评估一个统计模型明天的误差分开。CHECK_CONDITIONS 提醒检查，NOT_FLAGGED 只表示未命中。判别题意以原文为准。

候选的 disposition 标明前提是否缺失或已否决。一个都未命中时直接写变量、关系、目标和基准。一次出现多个预报对象或一问中有多种角色，应拆成独立任务分别声明。输入示例中的依据仅供演示。
