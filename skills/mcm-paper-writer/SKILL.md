---
name: mcm-paper-writer
description: "把已冻结并复核的 MCM A–C 结果写成完整中文与英文两版论文，交付可编辑源及 PDF；英文版用于正式提交，适用于起草、修订和结果到论文的交接。"
---

# MCM 中英两版论文

保留既定的中英两版结构。摘要优先写同一名册内的基准差、改变建议的限制和一个可执行动作。把条件、实测与情景分别用有依据的措辞标明。遇到跨期和容量决策，按[整题交付要点](../mcm-problem-analyst/references/whole-task.md)逐问核对，再让专项文稿使用相同数值。

参照[十四篇同题文章的取证差异](../mcm-modeling-paper-writing/references/eleven-readings.md)安排正文。弱项检验写入第六章，同时调整摘要、正文、结论和收件人建议。每个关键数字在两版有相同起点、单位、分母与排除条件。

完整训练先锁定首稿。复盘时按[同题分歧如何改写两版](../mcm-modeling-paper-writing/references/fifteen-comparisons.md)把补算结论同步到结果、误差分析、限定条件与摘要。专项材料另核读者的行动和受损对象，不能继承外部论文参数。

若参考同题文章，按[不同答案怎样对读](../mcm-modeling-paper-writing/references/outstanding-transfer.md)区分作者的做法与本题新增检验。正文保留没通过的关键校验，摘要及专项信件须同步写出何时应改选或暂缓。两种语言核同一分母、时间窗和改变决定的阈值。

每张图按单独截取后可读的标准复核。图注内交代实测、试算或预测，标明时间范围、单位、分母、线型和必要的条件。正文提过仍需在图注注明数据性质。定稿逐项查[中英文答案定位](../mcm-result-verifier/references/answer-map.md)。

动笔前对照[要求与受众映射](../mcm-modeling-library/references/source-to-task.md)。把主要结果、基准和失效边界同时写入摘要及对应专页。说明预测在哪些跨度有验证、在哪些跨度只能给情景，写明分母和误差单位。

交稿前按[同题之外的获奖稿示范](../mcm-modeling-paper-writing/references/outstanding-transfer.md)做一次读者检查。只读摘要与专项文稿能否说出行动、比较对象、数量级、代价和改选条件。再逐句核对正文中的图表、方程和数据。双语版本在丢失限制条件时也算不一致。

指令与讨论用中文，给用户完整中文与英文两版论文，英文版用于正式提交。先读[交接合同](../mcm-suite/references/contracts.md)、[年度规则](../mcm-suite/references/official-rules.md)和[双语交付约定](references/bilingual-delivery.md)，使用项目的 `context.json`、`rules.json` 与实际 A/B/C 题面。正式比赛默认采用用户指定的[论文结构](references/user-preferred-structure.md)及对应的[英文大纲](assets/paper-outline.md)、[中文大纲](assets/paper-outline-zh.md)；章节主线与论证功能保留，实际题数、专项交付和合并理由按当前任务记录。行文调用 [$mcm-modeling-paper-writing](../mcm-modeling-paper-writing/SKILL.md)，按其[论证协议](../mcm-modeling-paper-writing/references/narrative-protocol.md)组织证据；模板不提供可直接照搬的句子、结果或强制满页要求。

## 输入与写作

- 读取冻结的 `contracts/problem.json`、`contracts/model.json`、`results/run_manifest.json`、`results/numeric_bindings.json`、`verification/result_review.json`、`sources/sources.csv` 和实际 AI 日志。用[冻结工具](../mcm-suite/scripts/freeze_artifacts.py)执行 `verify --root PROJECT --manifest results/run_manifest.json`。结果定稿须 `result_review.status=PASS`，且绑定当前清单哈希；不满足时可写结构草稿，明确缺项，不填造数字。
- 依 `tasks` 逐项安排论证、模型、结果与验收证据；实际题面的 memo、letter 等放入任务映射。2026 的专项输出不能推断成其他年份要求。
- 使用[用户结构及整合规则](references/user-preferred-structure.md)、[英文大纲](assets/paper-outline.md)和[英文论证检查](references/english-argument-checks.md)。主线为 Introduction → Problem Description and Analysis → Basic Assumptions → Glossary and Symbols → Models → Error Analysis and Sensitivity Analysis → Model Evaluation and Extensions → Conclusions → References → Appendices。每个模型任务按 Preparation → Establishment → Results → Analysis of Results 展开；公共模型/数据引用而非重复。Summary Sheet 独立一页、置于第一物理页，最后定稿：尽早给任务相关的关键答案，说明必要的方法机制、比较对象、单位、验证程度与使用条件。没有已证实的优势或创新时如实报告 baseline，不凑亮点；摘要不能强于正文。
- 方法从对象、观测或决策结构解释选择，写明基础模型不足与必要改动；公式前交代用途，之后解释符号、单位、参数来源和下游输出。假设说明依据、影响和可检验性，“为简化”不是唯一理由，算法先进或复杂也不证明适用。
- 结果按实际任务解释对象、差异、意义和条件，明确观测、拟合、预测、模拟、反演及候选方案的区别。图表正文说明它支持哪个判断，保留有意义的失败结果。论文数字逐项绑定结果 ID，图表绑定真实数据与生成代码，显示取整另记；内部 ID 留在清单，正文用真实量、公式/图表编号和引文。
- 验证决定结论强度：训练拟合不写样本外准确，可行/最好已检方案不写保证全局最优，关联/SHAP贡献不写因果，未拒绝原假设不写证明不存在或存在。敏感性说明改变什么、怎样改变、重算哪些输出及何种范围；参数扫描、随机仿真、区间覆盖和数值收敛分别命名。指标或方程与模型名称矛盾时回查上游，不能润色为可靠。
- 局限落到受影响的参数、情景或建议；结论回收已回答的任务，不引入新结果。题设 memo/letter 把已支持的结果转为该受众能执行的动作、条件、代价和风险。旧获奖稿、译文和合辑只供获授权时学习组织方式，不带入原句、模型参数、数值或旧年规则。
- 按当届题面与 `rules.json` 分列总页数、正文、摘要和专门信件的上限，只有明确排除的内容可不计。混有正文时整页计入。按[历年计页示例](../mcm-suite/references/practice-pages.md)处理早期练习，未查到上限时保留待核。两版从同一批数据生成表格与图注，逐项核符号、分母、单位、案例时间与取整，给出会改变建议的失败例。
- 引用核查原始来源，外来数据、思想、图像和直接引语在使用处标明出处。按实际用途引用 AI 工具并填写[AI 报告](assets/ai-use-report.md)；包含翻译、内嵌 AI 与代码补全，生成内容与翻译/补全分别披露，不伪造日志或模型版本。

## 源稿与导出

在两版互校前，按[成稿数字核对](../mcm-result-verifier/references/reported-values.md)分别核对每一版和独立汇总的原始统计，特别是公式里的样本数、分母与平滑常数。完整表格逐行按主键查重、漏项、方向、单位、舍入和排序。中英文语序可以不同，发现相同的笔误仍须回到来源修正。

沿用用户选定的 Word 或 LaTeX 路线，为中文与英文各保留一份可编辑源和一份 PDF；不把“两版”理解为同时生成 Word 和 LaTeX。默认分开存于 `paper/zh/` 与 `paper/en/`，最终官方上传仅选择英文 `ControlNumber.pdf`。两版内容和图表依据同一冻结结果，译文不独立更改模型、数值、结论或限制。Word 使用当前可用的 documents/PDF 技能及导出工具。单独 `.tex` 默认保存并用 Codex `open_in_codex` 打开内置编辑器，调用 `compile_latex_document` 确认编译；内置预览成功不等于已经导出提交 PDF。多文件 TeX 用已存在且实际可用的编译工具。无可用导出工具时保留源稿，报告具体哪一版未导出/未验证，不安装工具或声称成功来掩盖缺口。

导出前检查所有页及 AI 报告的身份信息：正文、页眉、图中文字、链接、作者属性和 PDF 元数据都只保留允许的 Control Number 标识。所有解答页顶部加 Control Number 与页码，字体按当年规则易读且达最低字号。

## 交接与失效

在 `paper/paper_manifest.json` 写入合同规定的结果冻结 ID、结果清单与复核文件哈希、两版源稿/图/PDF 哈希、数字 ID、引用 ID、任务覆盖和 `ai_used`，并按双语约定登记语言对应关系。交给 `$mcm-layout-verifier` 英文提交 PDF、中文复核 PDF 及这些真实文件，另做[双语对应复核](assets/bilingual-review.json)；一版缺失或未复核时不能报告两版交付完成。

按[双语交付约定](references/bilingual-delivery.md)用原冻结工具把两版源/PDF及全部项目输入资源登记到 `paper/content_manifest.json`，将其哈希绑定到双语复核；多文件 TeX 的分文件、参考文献、共享图表与自定义样式必须登记。清单不含 review 或论文交接清单，避免哈希循环。完成人工对应检查和中文逐页记录后运行[双语静态预检](../mcm-suite/scripts/audit_bilingual_delivery.py)。`PRECHECK_PASS` 只查当前字节与记录，不证明翻译等价、视觉质量或模型正确。

交接前对照标题、Summary Sheet、任务正文、图表、结论及专项材料中的对象、数值、方向、单位和限定语。核对用户默认结构、各实际任务的四步功能及后半部分分工；目录由最终标题生成，模板旧页码、重复编号、错误标题级别和编辑提示清除。若因题面或共享模型调整章节，在任务覆盖/交接记录中给出结构映射与理由，不丢任务或凭空补验证。较大论文可沿用通用行文技能的内部主张表；语句长度、词频或 `CLAIM_PRECHECK_PASS` 只能帮助定位，不代替论证审阅、结果 PASS 或逐页视觉复核。

结果、模型解释或代码改变回到相应上游并同步两版；纯文字/引用/排版改变更新相应语言清单、该 PDF 版面和双语对应检查，未变字节的另一版页面证据保留。`mode=live` 到停止工作时间后不得再修改解答、翻译、引用、版式或 AI 报告，只能只读核验和交付已冻结文件。内部复现源码/数据、中文复核稿与英文上传 PDF 分开保存。
