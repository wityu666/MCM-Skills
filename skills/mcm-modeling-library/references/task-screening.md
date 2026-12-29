# 逐问筛选与交接

可用字段新增 population_distinctness、report_error_odds、station_delay、linked_source_audit、conditional_program_return 和 protected_allocation。分别对应[六项输出](study-failures.md)，可用 --outputs 查定义，以 --facts 查布尔条件。短问补字段前先保存首次结果。

已有项目时，在套件的 `mcm-modeling-library` 目录执行下列命令。工具读取现有题目合同、题面副本和可选的模型合同，把 JSON 输出到标准输出。无需上传任何文件或填写额外表格。

```sh
python3 scripts/match_tasks.py --root "$MCM_PROJECT"
python3 scripts/match_tasks.py --root "$MCM_PROJECT" --brief
python3 scripts/match_tasks.py --facts
python3 scripts/match_tasks.py --outputs
python3 scripts/query_models.py --id disc-time-expanded-flow --full
```

将 `MCM_PROJECT` 设为项目根目录。新的简短任务也可以直接查 `query_models.py --query`。选题咨询只需说明目前可做的部分和能改变判断的首个检查。

`--brief` 输出中文 Markdown 简报。原文提到的方法保留在 `mentions`，包括未进入默认候选表的具名方法。核对指定、比较或禁止使用的语境。文本中的提及或排除理由不足以代替原题或真实数据。

## 先读原问题

从题面和附件逐条提取可独立验收的输出。保留已有 `id/request/deliverables/acceptance/dependencies`。在一个小问里，预测和调度若可分开检验则拆成两个任务，由后者引用前者。预处理、标定、求解可在同一任务内完成。将“还要写一页信”登记为独立交付，注明受众、篇幅与依赖。没有题面时不补造事实。

可选的 `source_anchor` 指题面页码或具体字段。`kind` 可为 `model`、`analysis`、`communication` 或 `mixed`。只写信或摘要时用 `communication`，不会增加模型章节。一个交付既需新计算也需行文时优先拆开，确有共同验收要求时用 `mixed`。未指定类型的混合文稿会提示人工核对，防止无意遗漏计算。

`dependencies` 中可以给任务 ID，也可以用对象保留上游 `task_id`、`artifact`、`unit`、`as_of` 和 `uncertainty`。同一份数据支撑两问不意味着两问串行。循环会单列在 `coupled_tasks` 中，需判断是否应联立求解、按期反馈或修正任务 ID。`affected_if_changed` 列出所有下游任务，结合真实字段变化决定重算范围。

## 如何使用可选前提

物理问题中，`physical_baselines` 列出有边界的局部方法。未证实的真实场景默认暂缓。若原文明确给出单个理想化关系的对象、输入和约束，`comparison_order` 可以列一项带 `limited_to=idealized_local_relation` 标记的条件推导。该项保留 `CONDITIONAL`、缺失输入与 `knowledge_gaps`。任何明确否决仍排除，不据此给真实预测。一个小问若还要排程或选形状，把这些决策列成独立下游，避免将提示的物理卡当作完整解。

| 交付 | 输出类型 | 需确认的前提 |
|---|---|---|
| 复杂边界上的热量和温度 | edge_temperature | planar_mesh、thermal_inputs_2d |
| 自由刚体法向冲量、转动与能量 | contact_transfer | free_impact、impact_inputs |
| 固定轴法向碰撞 | contact_transfer | pivot_impact、impact_inputs，使用支点惯量，不能同时声明自由体 |
| 光滑或高斯粗糙界面相干功率比 | coherent_power | lossless_interface、interface_inputs |
| 给定相对水位的连通范围 | connected_footprint | elevation_datum、static_inundation |
| 标定后表面退蚀的首次贯穿时间 | erosion_time | erosion_law、section_history |
| 权重区间、跨情景最大后悔 | weight_intervals、regret_profile | feasible_menu 或 full_scenarios，以及 common_scale |
| 按当前观测逐期选择有限档位 | local_action_menu | control_history、action_grid、stage_separable |
| 逐时行动和成本回放 | timed_actions | ordered_history、cost_calendar |

推演输入与实测输入分开。若用假设的无量纲情景，需在题目合同中声明其范围，不能据此报告实测量。进一步见[物理基准](../../mcm-modeling-mechanisms/references/physical-limits.md)、[权重切换](../../mcm-modeling-optimization/references/switching.md)和[配对检查](../../mcm-result-verifier/references/paired-evidence.md)。

优先明确需要给出的量。保留英文请求和具体交付，在 `structure` 写一句数学重述，不放算法名、结论和未确认事实。必要时填 `output_types` 字符串数组，可用值由 --outputs 列举。从原题抽取的标签只补充结构线索。保留空数组是合理的，遇到专用机理缺口不要为命中硬贴标签。一个任务的多个输出可以分别验收时应拆开。

| 题面真正要交付的量 | 可选输出类型 |
|---|---|
| 状态轨迹、首次触底、空间分布 | stock_trajectory、threshold_time、spatial_field |
| 地点选择、下一事件位置、轨迹估计 | facility_sites、region_of_future_event、location_trajectory |
| 每人或每时段指派、三维分箱、库存与费用 | finite_assignment、time_slots、packed_coordinates、cost_and_flow |
| 服务过程、最少设施、多个目标 | operating_performance、minimum_units、multiple_objectives |
| 总量预测、计数率、区间、事件风险 | numerical_forecast、count_rate、uncertainty_band、future_event |
| 各档占比、单项占比的影响因素、标签与泛化 | category_shares、explanatory_share、class_label、generalization |
| 有待识别的量、组间差异、仅描述其他发现 | unknown_parameters、between_group_effects、descriptive_evidence |
| 首次发生、干预效应、总量不变的构成变化 | first_occurrence、intervention_effect、fixed_budget_comparison |
| 变量关系、监测指标、同口径策略比较 | association_patterns、monitoring_measures、strategy_comparison |
| 历史首报与按期超限 | observed_onset、reported_threshold_time |
| 焦点群体响应、群体间作用、平衡点局部稳定 | population_response、interaction_dynamics、equilibrium_stability |
| 给定调查名额时的核查选择、同一对象的时间变化 | review_priority、within_unit_trend |

分类、排序和资源分配的交付各有不同。预测一个标签用 class_label，按已知分数在限定名额内选调查对象用 review_priority。前后时段比较用 within_unit_trend，识别后续要收集哪些指标用 monitoring_measures。分别见[部分标签和配对变化的核算](../../mcm-result-verifier/references/decision-checks.md)。服务点部署用 facility_sites，先验证对象到节点与节点到中心是否双向可达。地形基准只描述高度，不能据此启动水位影响分析。

纯汇总文稿明确写为 communication。分析标签和写信、写备忘录的开头冲突时，简报提示人工核对。确有独立计算时拆开，或用 mixed 并列出实际数学输出。不要把前问已经验证的结果交给一个新模型来改写。

历史记录中追溯“从何时、何地开始”，先[核对地区名单、分母与观察窗](../../mcm-data-researcher/references/panel.md)，区分首次可见与实际起源。题面、字典与观测范围不一致时写 `reporting_scope=false`。对已有缺报且无法判定风险期的任务写 `observation_window=false`，先报分组描述。观测到的季度越界按期处理，连续机理下求首次穿越另用 threshold_time。已否定的前提不能通过另一条检索路线恢复。

生态问题中的利弊常指同一条件下固定组成和可变组成的差异。先比较焦点群体，再比较系统总量。确有可控行动、相互冲突的目标和约束时才另列优化。平衡点稳定性按[连续与离散两类谱判据](../../mcm-modeling-numerical/references/stability.md)核对。矩阵未经确认时不把诊断结果写成定论。

首次获奖、首购等问题先识别截至起点尚未发生事件的主体。明确参与状态、历史覆盖和分组变化。只有需在流式记录中反复决定是否发报的任务才使用 future_event。题面说“可能由某措施导致”时，要求独立的实施对象、时间和同期间对照证据。缺这些条件时保留条件差额，不能用相关系数补因果解释。

已有明确上游的敏感性分析会附上直接来源 `upstream_task`，只考虑上游首条可用结构路线。事实、外发授权和已拒绝卡片不会从上游复制。实际采用的模型仍须回查模型合同。不进入循环依赖或纯文稿任务推断。若清单为空或只有辅助、对照项，说明缺少的机理、参数或可识别证据，再决定可回答的范围。未知物理领域不一定被自动识别。

查看 `comparison_order` 后，仍须检查每条原始路线。将“达到一个临界条件所需的时间”写作 threshold_time，将“哪些主体会从无到有”写作 first_occurrence。把设施的决策选址与未知事件地点的统计预测分开。纯描述任务可以只给分组图和有分母的观察，无需为了得到推荐清单加上不相干的计算。

例如同一份日报既要预测下一月的总量，又要预测构成并分级，先拆成总量、组成、类别三问，分别用相同提前期、同一分母下的历史组成和训练内众数作基准。只在第三问实际消费第二问时声明依赖。报告和建议单独作为 communication。参阅[评估规则](../../mcm-result-verifier/references/forecast-evaluation.md)。

只登记能用本题证据支撑的 `method_facts`。已确认写 true，已否定写 false，未知写 null 或省略。在 `decisions`、题面定位或来源表保留判断依据。程序不会从 A、B、C 字母、模型名称、检索命中或安装状态推断数据许可。用 `--facts` 查看字段解释。

以下片段演示同一项决策的交接。合成输入只用于说明接口。

```json
{
  "id": "D",
  "kind": "model",
  "request": "按容量做整数分配，比较尾部风险",
  "deliverables": ["整数排程", "可行性和压力情景"],
  "acceptance": ["逐期核容量", "用同一方案重算不利情景"],
  "dependencies": [
    {"task_id":"F","artifact":"demand_scenarios","unit":"items/day","as_of":"decision time","uncertainty":"unweighted scenarios"}
  ],
  "method_facts": {"integer_decisions":true,"linearizable":true,"scenario_probabilities":false}
}
```

该任务可比较 `opt-milp`，连续松弛只提供界。缺少有依据的联合概率时排除当前 CVaR 解释，保留压力情景表。若仅知道概率尚未核实，则保持条件待定。需求区间不自动转换为离散情景概率。

| 输出字段 | 如何使用 |
|---|---|
| `matched`、`patterns` | 仅标出触发词及 P01–P12 教学模式。检查语境和否定词，原题优先。 |
| `comparison_order` | 各路线轮流提供基准或主候选，前提待核者保留缺项。只供检索、对照、诊断及排除项不作主候选。 |
| `knowledge_gaps` | 已识别的专用机理缺口。通常不自动给优先比较顺序。有明确上游的逐段损耗分析可列条件递推，必须另核传递关系。空数组不保证资料齐备。 |
| `baseline`、`first_check`、`fallback` | 先核输入与硬约束，再决定是否执行小例。未执行的检查仍待执行。 |
| `REVIEW` | 目前没有触发已登记的排除项。仍须读卡、查假设与核验实际环境。 |
| `CONDITIONAL`、`REJECTED` | 分别查看 `missing` 和 `failed`。已否定的前提优先于缺项。 |
| `role` | `baseline` 是基准，`relaxation` 只作界，`integer_dispatch` 要核实逐弧车次和满载规则，`support_only` 辅助机理，`diagnostic` 用于复核，`lookup_only` 仅作检索。 |
| `NEEDS_REVIEW`、`CANDIDATES_ONLY` | 前者有合同、版本或映射缺口。后者仅输出候选，两者都不表示采用、冻结或验证成功。 |

结果记录实际问题合同、模型合同、目录和规则表的 SHA-256。只把实质选型及排除原因写入已有 `contracts/methods.md`。模型冻结仍用 `contracts/model.json`。局部学习草稿的 `validate_model_contract.py` 有不同的数据结构，不要把它当作正式合同检查器。

## 常见误配

- 候选数逐周改变时，`single_choice_probability` 需 `full_choice_sets`、`single_choice` 和有效训练标签。仅含一人的已知退出资格用 `rank_exit_support`，核 `rank_rule` 与 `focal_exit`。保持同一组输入比较计分方式用 `rule_replay` 和 `joint_shares`，跨组因素分析另标 `participant_effects`。见[四个任务的区别](../../mcm-modeling-inverse/references/rules-and-choices.md)。

- 优先服务和排班共存时先按时间重放。若行程有固定先后，`ordered_starts` 要核 `ordered_motion` 与 `shift_invariant`。不能从“顺序”一词直接推出相邻约束充分。
- 统一预约上限可用 `reservation_limit`，受 `attendance_model`、`recourse_terms` 与 `scenario_probabilities` 三项制约。两段式决策不可在看见当日到场人数后回改预售数量。
- `timed_actions` 要核 `ordered_history`、`cost_calendar` 与 `switching_account`。另有 `nonanticipative_law` 证明当时可用的状态转移时才把动态规划列为主方案。
- `successive_actions` 只说明反复决策。先核[逐期独立选择的条件和两步反例](../../mcm-modeling-control/references/local-actions.md)。`stage_separable` 为真才可据此取消跨期递推。若已知存在耦合，则标为假。缺乏依据时保留空值。一个有条件的候选只说明接下来需要哪些证据。
- `packed_coordinates` 的面积背包只作松弛。几何核验另查 `orthogonal_outline`。对 `episode_recall` 核 `event_clock` 和完整事件列表 `episode_list`。任一前提不成立时回到实际任务设计专用解。

- 题面明确要求连续模型时，保留机理方程、状态量与单位。数据模型只辅助估计或误差检查。
- 观察记录存在晚发布字段时，按可知时点重建每个预测起点。缺失期间不能用未来信息补齐。
- 若未知量只能识别为集合，把完整可行向量传给下游。分别取每一坐标的最大值会拼出不可行输入。
- 有负权边先查负环与可达性。最短路、最大流、最低费用流和跨期到货是四个不同目标。
- 现成规则只覆盖部分词汇。未命中、命中多种结构、指定版本不在库中或文本存在否定时，人工复核原文并查 [问题到模型协议](problem-to-model-protocol.md)，不要凭排序自动换模型。
