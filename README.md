# MCM Skills

这套技能只处理 **MCM A、B、C**。用中文协作，支持 Python 与 MATLAB 两条实现路线，正式成稿交付完整中文版和英文版，英文版用于正式提交。模型卡、选型规则、论文模板、原创参考代码和测试都在仓库内，克隆后无需原始资料盘。

26 个技能覆盖 13 个数学方法家族。252 张卡中有 188 张理论指南，另有 64 张附带在特定范围内测试过的 Python 参考实现。每张卡列出适用条件、最低数据、数学定义、求解思路、可行基准和验证方法。实际题目的参数和结论仍由本题证据决定。

| 需要解决的问题 | 从这里开始 |
|---|---|
| 遇到陌生长题，或只改最后一问 | 先做[整题拆解](skills/mcm-problem-analyst/references/whole-task.md)，再看[同背景换目标](skills/mcm-modeling-library/references/question-switches.md)。原句核查与自动首项分开 |
| 低频方法首次漏选 | 先区分[隐藏状态、稀疏树、先验与累加边界](skills/mcm-method-retriever/references/special-operators.md)。用专项脚本读出可试算的条件首项，保留原判与未获准的组件 |
| 计数、概率、排序与干预共用一张表 | 用[五个目标量核算](skills/mcm-modeling-statistics/references/target-checks.md)和[分组区间](skills/mcm-modeling-statistics/references/count-bands.md)检验，另报高量组和缺失名册 |
| 局部操作会把问题转移给别处 | 用[闭环调度](skills/mcm-modeling-discrete/references/cyclic-menu.md)检查相邻动作，用[组内等待与失败见证](skills/mcm-modeling-simulation/references/group-deadline.md)验证最坏位置 |
| 长期外推能否换掉现行方案 | [九条同钟基准](skills/mcm-modeling-time-series/references/strong-references.md)、[整条路径预算](skills/mcm-modeling-time-series/references/trajectory-budget.md)、[已到期名册](skills/mcm-result-verifier/references/matured-release.md)逐项核验 |
| 怎样辨认覆盖、互斥和恰好一次 | 看[同表四种答案](skills/mcm-modeling-library/references/decision-structure.md)，逐一检查原文量词、决策域与推翻当前选择的小例 |
| 外推在其他领域还可靠吗 | 用[逐领域损失比](skills/mcm-result-verifier/references/domain-transfer.md)检查全程、尾段和末点，区分弱参照、强参照和缺失的领域。用[龄期曲线](skills/mcm-modeling-inverse/references/maturity-profile.md)测试给定长期极限形式是否有实测支持 |
| 怎样标定真实参数 | 用[有界剖面](skills/mcm-modeling-inverse/references/profile-calibration.md)核可识别性，用[有理式与量程空档](skills/mcm-modeling-inverse/references/rational-calibration.md)核预测支持。附离线数值例子 |
| 怎样检验跨领域迁移 | 从[年度面板](skills/mcm-modeling-time-series/references/panel-scenarios.md)发出同表路径，用[多基准复核](skills/mcm-result-verifier/references/all-references.md)检查每一个对照和删组后增益 |
| 三类补充模型的边界是什么 | [分段守恒](skills/mcm-modeling-mechanisms/references/storage-chain.md)、[标号跨度](skills/mcm-modeling-discrete/references/label-span.md)、[分组概率](skills/mcm-modeling-statistics/references/cohort-scores.md)。[同题论文比较](skills/mcm-modeling-paper-writing/references/eleven-readings.md)说明如何把额外检验写回两版 |
| 怎样提高陌生题首选的可信度 | [从任务原句到第一条关系](skills/mcm-modeling-library/references/first-choice.md)。新结果、复核和成文分别处理。查看原句证据、受限候选和否决条件后再做独立判断 |
| 多年目标有延迟、短历史和口径变动 | [按发布年份发出与多基准偏移限制](skills/mcm-modeling-time-series/references/annual-issue.md)和[用成熟窗口比较整条路径](skills/mcm-result-verifier/references/long-validation.md)。保留所有基准、实际采用方案和每个未发窗口 |
| 机理、几何和仿真怎样验证 | [接触包络](skills/mcm-modeling-mechanisms/references/contact-envelope.md)、[两种半径的连续覆盖界](skills/mcm-modeling-optimization/references/sphere-cover.md)、[多段混合车流与回堵](skills/mcm-modeling-simulation/references/corridor-flow.md)，含 Python 和 MATLAB 算例 |
| 同题论文结论相反如何改进 | [15 篇逐项对读](skills/mcm-modeling-paper-writing/references/fifteen-comparisons.md)。先核评价对象、边界和输入，再做一次能改变建议的试验 |
| 题中已经给出预测公式，或通勤计数发生连续多日的变化 | [辨认递推、保留预测时钟与原通勤路径](skills/mcm-modeling-time-series/references/recurrence-and-change.md)，再做[重叠起点删除检验](skills/mcm-result-verifier/references/forecast-stability.md) |
| 盲测换了日期、原文件或归档版本，如何查历史重复 | [比较新旧任务实际使用的目标时段](skills/mcm-result-verifier/references/previous-windows.md)，按摘要、来源、对象与时标核对重叠，分别报告重复和未覆盖窗口 |
| 同一组读数要求变化率、累计量，或固定方案复核后又要重算 | [从运算和约束选择方法](skills/mcm-modeling-library/references/operation-checks.md)，在自动候选下查看具体区分检验和未通过的条件 |
| 希望读懂问法并保留自动排序的失误 | [独立读题与逐问复核](skills/mcm-modeling-library/references/independent-routing.md)。遇到漏选要核对实际方程、限制与反例。默认由调用技能的助手处理，不需要手填标签 |
| 怎样处理“这是否成立”和“在什么条件下更好” | [按原句拆解与核实指代](skills/mcm-modeling-library/references/study-failures.md)，[主候选的依据和反例](skills/mcm-modeling-library/references/relation-evidence.md) |
| 背景相似，改变一个条件是否要换模型 | [两问逐项对照](skills/mcm-modeling-library/references/independent-routing.md)，用 `--contrast A B` 核对独立推导与自动首选的变化 |
| 每周通勤节律明显，或者跨地区的优势只靠一地 | [周中位数与工作日修正](skills/mcm-modeling-time-series/references/calendar-transfer.md)，[删除一个地区后的最小改善](skills/mcm-result-verifier/references/forecast-stability.md) |
| 想做 48 小时或多年占比预测 | [完整前缀、保留缺格的时钟与波动收缩](skills/mcm-modeling-time-series/references/stable-paths.md)，可分别限制全程平均和每一年的额外损失 |
| 一对与全体，等待和容量，投入和真实效果 | [条件赔率](skills/mcm-modeling-statistics/references/distinct-and-report.md)，[服务台](skills/mcm-modeling-simulation/references/station-chain.md)，[增量核算](skills/mcm-modeling-statistics/references/programme.md)，[组别失效](skills/mcm-modeling-optimization/references/protected-slots.md) |
| 词面与实际数学问题不一致 | [独立推导和冲突复核](skills/mcm-modeling-library/references/compare-choices.md)，[中英近例](skills/mcm-modeling-library/references/retrieval.md)，保留没有命中的问题 |
| 删一个月份、一个站点或隔日取样后是否仍有优势 | [完整日历和成组误差](skills/mcm-result-verifier/references/path-audit.md)，[峰值与逐步预测](skills/mcm-modeling-time-series/references/phase-bridge.md) |
| 长题中计算与文稿混在一起，或模型前提不清 | [原题片段、要求与任务对应](skills/mcm-modeling-library/references/source-to-task.md)，含明确禁用和临界参数检查 |
| 预测平均变好，换一年或换权重就变差 | [验证期锁权重、不同提前期与删期检查](skills/mcm-result-verifier/references/forecast-stability.md)，含 Python 与 MATLAB 代码 |
| 每次观测后选择档位，需要动态规划吗 | [逐期可分条件、两步反例、独立枚举与停机分母](skills/mcm-modeling-control/references/local-actions.md) |
| 反推得票、比较计分方式、预报变长名单中的单一选择 | [名次可行性、固定名单回放与条件 Logit](skills/mcm-modeling-inverse/references/rules-and-choices.md) |
| 预约、排班、摆放、交易和预警的实现 | [带小例的五种方法](skills/mcm-modeling-library/references/decision-kernels.md)和[五道完整练习留下的检查](skills/mcm-method-retriever/references/solution-trials.md) |
| 题目中的阈值、算例、质疑和后续动作 | [任务与证据对照](skills/mcm-modeling-library/references/decision-handoff.md) |
| 预测多期路径，或小时数据同时有日、周节律 | [完整窗口、偏差约束与小时对照](skills/mcm-modeling-time-series/references/path-forecast.md) |
| 比较运动配置、下游瓶颈或区域目标 | [同轨迹分段功差](skills/mcm-modeling-mechanisms/references/route-work.md)、[两级队列](skills/mcm-modeling-simulation/references/receiving-queues.md)、[分母迁移](skills/mcm-modeling-statistics/references/share-account.md)和[交付能力](skills/mcm-modeling-discrete/references/delivery-cut.md) |
| 想查同类优秀论文怎样论证 | [逐篇阅读记录](skills/mcm-modeling-paper-writing/references/award-reading-ledger.json)包含 127 篇稿件的定位与建议，不含原文。先保留独立解，再作同题比较 |
| 决定新增机制能否改变建议 | [能推翻建议的对照试验](skills/mcm-model-designer/references/decision-experiments.md)与[带原稿页码的 O 奖论证示范](skills/mcm-modeling-paper-writing/references/outstanding-transfer.md) |
| 传热、冲量、界面反射、岸线和侵蚀 | [五种有适用界限的物理基准](skills/mcm-modeling-mechanisms/references/physical-limits.md) |
| 多目标权重变化，或固定行动面对多种情景 | [权重切换区间与最小最大后悔](skills/mcm-modeling-optimization/references/switching.md) |
| 预测和行动的改进能否迁移 | [真实时间与独立单位上的配对检查](skills/mcm-result-verifier/references/paired-evidence.md) |
| 一道题含预测、决策、解释和专项文稿 | [逐问筛选与交接](skills/mcm-modeling-library/references/task-screening.md)，可直接读取问题合同，输出中文简报 |
| 需要判断假设和数据限制 | [2025、2026 年 A–C 六道历史题示例](skills/mcm-method-retriever/references/contest-cases.md) |
| 需要可运行的样例 | [Python 和 MATLAB 接口](skills/mcm-modeling-library/references/reference-examples.md)，覆盖弱形式方程辨识、电池截止、时空运输、份额反推、尾部风险、预测盒和稳健成本 |
| 比较近期预测模型与简单基准 | [按可知时间回测](skills/mcm-modeling-time-series/references/chronos-check.md)，默认本地基准，可选 Chronos-3 Tiny。TabPFN-4 提供选型指南，未运行其托管服务 |
| 报警是否真有用，联动窗口会不会重复算命中 | [事件去重与阈值复核](skills/mcm-result-verifier/references/event-alerts.md)，验证组定阈值，整组留出，比较同等提示预算 |
| 要交区间、分类、占比或首次获奖概率 | [指标与分母核查](skills/mcm-result-verifier/references/forecast-evaluation.md)，含 Python 和 MATLAB 函数 |
| 训练中遇到模型失效或旧年份计页不同 | [五题复盘](skills/mcm-method-retriever/references/practice-lessons.md)和[历史分段计页](skills/mcm-suite/references/practice-pages.md) |
| 优化策略贴近约束边界，或整数预测加总错误 | [固定方案的联合扰动和整数决策表](skills/mcm-modeling-optimization/references/decision-checks.md) |
| 两种语言可能抄错同一个公式或样本数 | [从真实 CSV 复算并检查两版成稿](skills/mcm-result-verifier/references/reported-values.md) |
| 题面地区和实表不同，或长表重复列出分母 | [逐期计数与首报检查](skills/mcm-data-researcher/references/panel.md)，逐对象区分缺报、首期已达和完整未达 |
| 比较局部稳定性和离散更新时间步 | [局部稳定性检查](skills/mcm-modeling-numerical/references/stability.md)，核平衡残差、谱余量与数值临界点 |
| 已有分类分数，需分配复核名额或辨明评价趋势 | [名额、未知标签与配对变化](skills/mcm-result-verifier/references/decision-checks.md)，含 Python 与 MATLAB 示例 |

## 安装

需要 Python 3.11 或更高版本。安装 skill 文件本身仅用 Python 标准库。

```sh
git clone https://github.com/wityu666/MCM-Skills.git
cd MCM-Skills
python3 scripts/install.py --check
python3 scripts/install.py
```

默认安装到 `$CODEX_HOME/skills`，未设置 `CODEX_HOME` 时使用 `~/.codex/skills`。指定其他位置：

```sh
python3 scripts/install.py --destination /path/to/skills
```

安装器一次安装完整 26 模块，复用字节相同的版本，保留已有不同版本和其他技能。安装后在下一轮对话使用 `$mcm-suite`。应整套安装，以保持兄弟技能调用和资源链接完整。

如果要运行本包 Python 参考实现和验证工具：

```sh
python3 -m pip install -r requirements.txt
```

各模型卡另列出相应方法的可选依赖；MATLAB 需要用户自己的运行环境及模型所需工具箱。

## 使用

建议从 **$mcm-suite** 开始。先让解题者判断每问要交的量，写一个能验算的关系，核对限制，接着查卡片和反例。纯文本脚本提供辅助检索。若它漏掉已推导的关系，按[独立提名与自动候选对照](skills/mcm-modeling-library/references/compare-choices.md)记录分歧，保留数学上成立的解法。工具不会把额外提名回填成首轮命中。

```text
使用 $mcm-suite 分析这道 MCM C 题，先拆解任务、数据许可和输入输出，
给出 baseline 与候选模型，再落实代码、验证和完整中英两版论文。

使用 $mcm-modeling-library 比较季节朴素预测、ARIMA 和灰色预测，
根据我的数据长度与预测目标排除不适用的方法。

使用 $mcm-modeling-paper-writing 改写英文摘要；
只使用我已经提供并复核的模型、数字和结论。
```

短题可直接运行以下命令，无需先建立比赛项目。先独立读原文，核[问题与数学关系](skills/mcm-modeling-library/references/relationship-checks.md)和[预测证据](skills/mcm-modeling-library/references/forecast-evidence.md)。初筛结合本地数学关系、工作类型和稀疏词项排序，可能漏项或误解否定、指代和专业关系。NEEDS_REVIEW 需要继续求解与验算。完整论文可用[按原题要求定位两版答案](skills/mcm-result-verifier/references/answer-map.md)核查遗漏。

```sh
python3 skills/mcm-modeling-library/scripts/intake.py --text "估计当前样本中位数。只有一个时点，明年是否可预测？" --brief
python3 skills/mcm-modeling-library/scripts/intake.py --file skills/mcm-modeling-library/assets/intake-example.json --related --brief
python3 skills/mcm-modeling-library/scripts/intake.py --text "预测下周到达量，据此安排班次，并写一段说明给主管。" --breakdown --brief
```

套件附有 [252 对中英例题](skills/mcm-modeling-library/assets/question-examples.json)。[双语查找与使用说明](skills/mcm-modeling-library/references/retrieval.md)区分主候选、辅助查找、预测对象和证据状态。默认本地运行，不依赖外部模型。可选的 E5 只供翻阅近例，不能证明适用。需要真正作答时，请从数学关系推导目标并逐项核前提，缺重要信息时给可识别的窄结论及反例。

手算对照另见[分段导热](skills/mcm-modeling-mechanisms/references/steady-bar.md)、[连续队列](skills/mcm-modeling-simulation/references/fluid-wait.md)、[阈值与超额](skills/mcm-modeling-statistics/references/cutoff-rule.md)和[小时路径与峰值](skills/mcm-modeling-time-series/references/phase-bridge.md)。

运行示例可参阅[观察分母和缺失界](skills/mcm-modeling-statistics/references/denominators.md)、[单期损失与两阶段补救](skills/mcm-modeling-optimization/references/stock-and-recourse.md)、[一步滞后与多期路径](skills/mcm-modeling-time-series/references/path-forecast.md)。在仓库根目录还可运行检索和内置季度预测。

```sh
python3 skills/mcm-modeling-library/scripts/query_models.py --query "整数规划"
python3 skills/mcm-modeling-library/scripts/query_models.py --query "time series forecasting"
python3 skills/mcm-modeling-library/scripts/query_models.py --id ts-gm1n --full
python3 skills/mcm-modeling-library/scripts/query_models.py --query "中转仓停运，按整车发运"
python3 skills/mcm-modeling-time-series/scripts/forecast_check.py skills/mcm-modeling-time-series/assets/quarterly-example.json
```

已有项目时，把 `MCM_PROJECT` 设为包含 `context.json` 和 `contracts/problem.json` 的根目录，运行下列命令。初始问题合同需先按实际题面拆出任务。没有年份的自拟练习可在初始化时省略 `--year`。程序不会生成虚构的题面或替用户冻结模型。

```sh
python3 skills/mcm-modeling-library/scripts/match_tasks.py --root "$MCM_PROJECT" --brief
python3 skills/mcm-modeling-library/scripts/match_tasks.py --facts
python3 skills/mcm-modeling-library/scripts/match_tasks.py --outputs
python3 skills/mcm-result-verifier/scripts/event_alerts.py skills/mcm-result-verifier/assets/alerts-demo.json
```

匹配工具有 218 类任务提示、199 种可选输出类型和 202 项可选前提。保留英文原题，在 `structure` 用一句话说明要估计、安排或检验的量，需要时给出 `output_types`。工具按输出交替列出可比较候选。逐问核对原文、假设、许可与验证边界。纯摘要与信件不套模型。已明确依赖的敏感性分析能复用上游路线，仍须确认上游实际模型。没有可靠的专用机理时应报告缺口。

| 阶段 | 技能 |
|---|---|
| 入口、任务与规则 | `mcm-suite`、`mcm-problem-analyst` |
| 方法、数据与模型合同 | `mcm-method-retriever`、`mcm-data-researcher`、`mcm-model-designer` |
| 实现与独立复核 | `mcm-python-coder`、`mcm-matlab-coder`、`mcm-result-verifier` |
| 中英两版论文与交付 | `mcm-paper-writer`、`mcm-layout-verifier`、`mcm-final-auditor` |
| 模型与行文支持 | `mcm-modeling-library`、13 个 `mcm-modeling-*` 方法家族、`mcm-modeling-paper-writing` |

具体模型定义保存在各家族的 `references/cards.json` 和补充卡中；完整检索目录位于 `skills/mcm-modeling-library/assets/catalog.json`。所有引用使用仓库内相对路径或公开科学来源 URL。

正式比赛默认使用[用户指定的行文结构](skills/mcm-paper-writer/references/user-preferred-structure.md)及[配套英文大纲](skills/mcm-paper-writer/assets/paper-outline.md)：背景与工作概述、问题描述/分析、假设、术语/符号、逐问模型、误差/敏感性、评价/推广、结论、参考文献与附录。每个模型任务按“准备 → 建立 → 结果 → 结果分析”展开；实际题数和专项输出按题面安排，格式仍依当年规则。使用这套结构无需原始 Word 模板。

默认同时交付[完整中文版大纲对应的论文](skills/mcm-paper-writer/assets/paper-outline-zh.md)与英文版，各保留可编辑源和 PDF。两版共享模型、数字、公式与图表数据，并做[双语对应复核](skills/mcm-paper-writer/references/bilingual-delivery.md)；英文用于官方上传，中文供阅读复核，不将两版拼成一个提交 PDF。英文终审通过与中英两版全部交付完成分别记录。

项目初始化建立 `paper/zh/`、`paper/en/` 和未完成的双语复核模板。两版分别登记每一物理页的证据。旧项目用与当前 PDF 哈希一致的审阅记录补齐英文 `page_evidence` 和页码核对项，缺失页面重新查看。多情景 CSV 可[按业务键和单位追踪论文数字](skills/mcm-result-verifier/SKILL.md)。成稿后可检查源稿、PDF、共享结果及审阅记录是否一致。

```sh
python3 skills/mcm-suite/scripts/audit_bilingual_delivery.py --root /path/to/project --review verification/bilingual_review.json --output verification/bilingual_preflight.json
```

该工具只做静态预检；空模板、缺失文件、旧哈希及缺少逐页证据不会通过。语言等价、数学正确性和实际视觉质量仍须真实审阅。

## 验证

当前技能包为 **1.8.0**。26 个模块、252 张模型卡及全部必需资源均随包安装。初筛包含 1,332 条数学关系和独立的所求量检查。离线系数支持全部 252 类，训练设置、用法与不可推断的结论见[首选说明](skills/mcm-modeling-library/references/first-choice.md)。自动首项只表示优先验算的方向，证据与误差边界仍需逐题确认。

资源配置题先用[半单位试解](skills/mcm-modeling-library/references/resource-domain.md)区分可分量、整批和启用开关，再核对每项消耗的符号、单位和约束方向。长邮件中的核算要求可能附属于新决策。对于固定启用费与平方成本，可以用[小规模并联分配模型及 Python 和 MATLAB 示例](skills/mcm-modeling-optimization/references/activation-quadratic.md)独立核算。脚本保留判断所依据的原文片段和待核条件。

长期预测的证据不足时先核[基准与最坏额外损失](skills/mcm-modeling-time-series/references/reference-center.md)。逐年中心仅是条件情景。末值、近期均值、领域约束与实际采用的路径分别计分。

日常从仓库根目录运行以下检查。临时安装验证在独立目录内运行，核离线排序、约束量词、标定、长期路径、蓄量与跨度、分组评分、龄期重复读数、逐领域强对照、条件与所求量转换、分组覆盖、闭环与组内等待、到期名册和空交付拒绝。

```sh
python3 -m pip install -r requirements-dev.txt
python3 scripts/validate.py
python3 scripts/run_tests.py
python3 scripts/check_fresh_install.py
```

当前版本的测试范围见[验证记录](verification/release_checks.json)。全新安装检查覆盖文件回读、相同版本重装、模型检索、带发布日期的滚动基准、四问筛选、双语初始化和空交付拒绝。CI 配置覆盖 Python 3.11 和 3.13，实际状态见 [GitHub Actions](https://github.com/wityu666/MCM-Skills/actions)。MATLAB 源码通过静态分析，另有 [GNU Octave 兼容性试验](skills/mcm-modeling-library/tests/octave_compatibility.json)。本次未在 MATLAB 本身运行。

来源记录是资料名称、内容哈希和静态发现的摘要，不是必需外部文件。历史测试摘要明确保留其历史范围；当前发布验证使用本仓库的实际命令和相对资源。仓库不附第三方教材、原始优秀论文、商业源码包或个人机器目录。

当届规则、题面数据许可、AI 披露和提交要求仍由当前 MCM 任务核验。模型卡与合成例子提供方法知识，实际论文结论使用本题数据及有效复核结果。

## 许可

本仓库原创代码和技能说明采用 MIT License。引用的论文、官方文档和其他外部来源保留各自权利，来源摘要不授予其全文或第三方程序的再分发权。
