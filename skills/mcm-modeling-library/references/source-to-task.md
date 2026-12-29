# 原题要求怎样进入拆题和选模

在裸题入口运行 --breakdown 时会另给[每段原文的待核方法](study-failures.md)。method_review.direct 只看本句，VERIFY_CONTEXT 会显示可回读的上一句。相邻信息不改原问排名，未核实的指向不能自动成为依赖。

对于短咨询，先答目标、数据条件和第一个有区分力的检验。完整英文题、多方交付或复刻评估时，可用以下工具减少漏问，仍要人工对照题面，尤其是图示、表下注释、跨页句子和限制性从句。

## 一条原文可以对应多个任务

在本技能目录运行以下命令。输入为工作区内的 UTF-8 文本，PDF 转文本尽量保留换页符。不要把模板或参考论文并入题面。工具只列片段和位置，不直接替你决定要用什么模型。

```sh
python3 scripts/task_scope.py "$MCM_PROJECT/inputs/statement.txt" --breakdown
python3 scripts/match_tasks.py --root "$MCM_PROJECT" --related --brief
```

逐个核对动作、要求的量、对象与分母、刻度与单位、哪一刻可看到什么、比较条件、精度要求及受众。例如“预测下月客流，确定值班表，向经理说明”，原文可连到三个要求。客流预测输出可见的预测分布，排班读取同一次预测的整组情景，文稿从二者引用结果。报告不能成为自己的证据。一个约束适用于多问时可共享同一编号，不要重复计要求。若求的是临界值，核实自变量是可调参数还是时间，分别处理相切、跳变、多根与无根。

用原有 `contracts/problem.json` 即可。以下为可选字段片段，完整任务仍需 request、deliverables、acceptance、dependencies 等原有字段。遇到题目已拆得清楚而没有逐项台账时，不要求重填。

```json
{
  "requirements": [
    {"id":"R1","role":"model","anchor":"p.2 item 1","expected":"monthly demand by district","clause_ids":["C003"]},
    {"id":"R2","role":"model","anchor":"p.2 item 1","expected":"integer roster","clause_ids":["C003"]},
    {"id":"R3","role":"communication","anchor":"p.2 item 2","expected":"manager letter","clause_ids":["C004"]}
  ],
  "clause_source":{"path":"inputs/statement.txt","text_sha256":"replace with task_scope text_sha256","locator_sha256":"replace with task_scope locator_sha256"},
  "context_clauses":{"C001":"Heading only, verified against the page"}
}
```

- `clause_source` 只允许指向已登记且内容未变的文本。原字节的 SHA-256 放在 statement_files，解码后的指纹与片段编号取自 task_scope。审核原文后才在 context_clauses 写入可排除的背景行与理由。删改原文会影响编号，先重新认领。
- 每个任务的 `requirement_ids` 是要求编号数组。role 取 model、analysis、communication 或 constraint。文稿由 communication 或明确的 mixed 承接。分析可以由建模任务承接。约束可直接挂到受影响任务。无关或没有验收内容的任务不能填补缺口。
- `coverage` 按要求去重，给出已映射、漏项、类型冲突和仍需核对的题面片段。它无法判断要求内容是否真正得到回答。单独声明一条要求也不会自动使原题完整。
- 查看 `split_review`、`output_review` 和每个候选的角色及前提。某个输出没有直接主候选时，先查更明确的替代路线。一个能计算区间的方法不能代替全部点预测，简单仿真也不能证明因果效应。触发短语不能确认数据权限。
- 禁止方法可在本问 `excluded_methods` 列明有效卡号。明确的紧邻否定还会触发候选排除和复核。长距离否定、举例、双重否定和引用他人的要求都要读回原文。单纯检索命中不等于允许采用。
- 阈值比较可标 `parameter_threshold`，按 `difference_defined` 核单位和有效域，按 `continuous_bracket` 逐段核允许二分的连续异号区间。即便二分有一个根，仍需排查其他等效区间。
- 按连续时间或发布批次做预测时，用 `forecast_clock` 记录时点证据。目标按项加总时，`additive_series` 需先证实同单位、同口径、互斥完备。对未来假设只列条件结果。参阅[稳定性和回退](../../mcm-result-verifier/references/forecast-stability.md)。

## 同句有多个动作时

在原文定位工具或裸题入口添加 --breakdown，可以查看 draft_work。它保留每条草稿的原句编号、动词、在该句内从零开始的字符区间 [offset,stop)、限定词和验收提醒。多个动作可能来自同一句。未识别成独立交付的片段仍在 other_clauses。否定动词另见 negative_actions。工具不改写题面，也不会自动创建正式任务或推断正面事实。

例如“预测下周到达量，据此安排班次，并写一段说明给主管”。先核时点和预报误差，再按容量与未服务人数验收排班，最后看主管能否分清该数字是预测还是实测。possible_upstream 仅提示就近查阅，未必指向真正引用的上游。正式记录请按原句核实指代、依赖、单位和分支。问句、图注、单位、代词和未检测出的否定还需要逐项回读。改变拆分时核查原句编号和哈希，别把草稿项数视为覆盖率。

## 长题复核与迁移

- fixed_condition 标出固定配置和定义。data_check 定位题给量级或标定点。source_check 指向需要复看原件的图、工作表或附录。time_span 提醒核对历史跨度。section_hints 只帮助找到同一题头下的相邻段，不能直接当小问清单。
- extraction_checks 保留可能由水印、公式或折行形成的孤立字符，不自动删行。PDF 首尾、跨页续句与括号里的定义都应照原件核。无正文文字层时直接查图。
- locator_sha256 可锁定本次分句和待核标记。修改了规则或换了解码版本，即使题面原始字节没变，定位编号也可能变化。重新核对映射后再更新指纹。旧合同没有这个可选字段时仍可用。
- 上游条件不会转成已知事实。阅读[原文需求到可检验方案](decision-handoff.md)确定条件候选、验证缺口和具体交付。主候选仅在所列条件下适用。

## 问题已经做完时

逐个要求追到主结论、相同单位的原表、最关键的一项复核及失败条件。某项尚无数据支持时写出能给的界或应补的测量，保留“只能条件回答”的事实。专项材料的建议和例外都要在正文中有来源。当输入变化，按实际依赖重算受影响项。

可用[答案定位工具](../../mcm-result-verifier/references/answer-map.md)复查已登记要求的两版实际位置。未被题面清单包含的隐含交付仍须对照原件。
