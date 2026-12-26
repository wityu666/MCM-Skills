# MCM Skills

这套技能只处理 **MCM A、B、C**。用中文协作，支持 Python 与 MATLAB 两条实现路线，正式成稿交付完整中文版和英文版，英文版用于正式提交。模型卡、选型规则、论文模板、原创参考代码和测试都在仓库内，克隆后无需原始资料盘。

26 个技能覆盖 13 个数学方法家族。223 张卡中有 189 张理论指南，另有 34 张附带在特定范围内测试过的 Python 参考实现。每张卡列出适用条件、最低数据、数学定义、求解思路、可行基准和验证方法。实际题目的参数和结论仍由本题证据决定。

| 需要解决的问题 | 从这里开始 |
|---|---|
| 每次观测后选择档位，需要动态规划吗 | [逐期可分条件、两步反例、独立枚举与停机分母](skills/mcm-modeling-control/references/local-actions.md) |
| 反推得票、比较计分方式、预报变长名单中的单一选择 | [名次可行性、固定名单回放与条件 Logit](skills/mcm-modeling-inverse/references/rules-and-choices.md) |
| 预约、排班、摆放、交易和预警的实现 | [带小例的五种方法](skills/mcm-modeling-library/references/decision-kernels.md)和[五道完整练习留下的检查](skills/mcm-method-retriever/references/solution-trials.md) |
| 想查同类优秀论文怎样论证 | [逐篇阅读记录](skills/mcm-modeling-paper-writing/references/award-reading-ledger.json)包含 83 篇稿件的定位与建议，不含原文。先保留独立解，再作同题比较 |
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

```text
使用 $mcm-suite 分析这道 MCM C 题，先拆解任务、数据许可和输入输出，
给出 baseline 与候选模型，再落实代码、验证和完整中英两版论文。

使用 $mcm-modeling-library 比较季节朴素预测、ARIMA 和灰色预测，
根据我的数据长度与预测目标排除不适用的方法。

使用 $mcm-modeling-paper-writing 改写英文摘要；
只使用我已经提供并复核的模型、数字和结论。
```

在仓库根目录可直接试用检索和内置的季度预测例子。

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

匹配工具有 83 类任务提示、59 种可选输出类型和 68 项可选前提。保留英文原题，在 `structure` 用一句话说明要估计、安排或检验的量，需要时给出 `output_types`。工具按输出交替列出可比较候选。逐问核对原文、假设、许可与验证边界。纯摘要与信件不套模型。已明确依赖的敏感性分析能复用上游路线，仍须确认上游实际模型。没有可靠的专用机理时应报告缺口。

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
