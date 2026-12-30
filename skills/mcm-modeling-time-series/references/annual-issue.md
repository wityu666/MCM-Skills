# 多年预测先确定可见年份，再讨论稳定性

同一题常同时问长期占比、末年目标和何时调整策略。先把年度预测、已知政策下的条件推演与决策分开。逐年表按**对象、统计定义、观测年、公布年、版本、单位**保留原始值和缺失状态。分母修订或定义改变时，划出同口径年份。后期回填的修订版只能用作历史截断试验。

## 一次发出完整路径

在本技能 scripts 目录用 [Python](../scripts/annual_issue.py) 或 [MATLAB](../scripts/annual_issue.m)。相对年份也可用连续整数。例中 2022 年末只看到 2020 年，需跨过两年才能得到 2023–2038 的 16 个数。

~~~python
from annual_issue import annual_issue
from path_limits import path_limits

years = list(range(1980, 2023))
seen = list(range(41)) + [None, None]
r = annual_issue(years, seen, [y + 2 for y in years],
                 origin=2022, horizon=16, length=20, comparable_since=1990,
                 period=7, bounds=(0, 100), point_limit=1.5)
assert r["delay"] == 2 and r["history_start"] == 2001
assert r["forecasts"]["cycle"][:3] == [36., 37., 38.]
f = r["forecasts"]
cap = path_limits(f["blend"], [f["last"], f["mean30"]], [2., 2.])
assert cap["status"] == "INCOMPATIBLE"
assert cap["minimum_common_increase"] == 2.75
~~~

~~~matlab
y = 1980:2022;
a = annual_issue(y,[0:40 NaN NaN],y+2,2022,16,20,1990,[0 100],7,1.5);
assert(a.delay==2 && a.history_start==2001);
assert(isequal(a.forecasts.cycle(1:3),[36 37 38]'));
p = a.forecasts;
c = path_limits(p.blend,[p.last p.mean30]',[2 2]);
assert(strcmp(c.status,'INCOMPATIBLE') && c.minimum_common_increase==2.75);
~~~

周期 7 仅用来演示相位。正式估计要给数据源之外的周期依据或训练内验证，并保留不含周期的模型。无根据时省略 period。压力测试只改变一个已声明假设，保留旧结果、可用样本数和判据。年度跨度不能当作模型周期。

- years 逐年连续到发出年，released 为每行首次公布年。令最后可见年为 a，发出年为 t，迟报 d=t−a。只消费截至 a 的连续 length 年。末尾有计划公布时间且晚于 t 的观测可跨过。未给发布日期且数值为空属于缺报。中间未发布不能自行接到较新观测上。若一年内先预测后公布，以更精细的时标单独整理，避免把同期真值提前。
- comparable_since 是允许使用的最早可比年。跨界返回 SCOPE_BREAK。历史过短返回 SHORT_HISTORY。选定历史缺测或有发布日期空档分别返回 MISSING_VALUE、PUBLICATION_GAP。保留未发报记录，再按[完整日历](../../mcm-result-verifier/references/path-audit.md)报告覆盖。口径未来可能改变时，另立迁移情景，不能用未来信息提前选模型。
- 每个候选都向前生成 d+h 步，只交付第 d+1 到 d+h 步。mean5、mean10、mean30 使用至多相应的可见年数。历史 20 年时，mean30 实际只用了 20 年。周期基准重复最后一整周期，并同步跨过空档。点数不足或范围不匹配时不做无约束延伸。
- 先用可见前缀发一次，再把未发布值改成极端数重发，核预测和权重完全一致。用同一前缀、限额与选项分别请求 5 和 41 年，比较前 5 年。若另选模型、更新了发布版本或加入不同情景，则要单列这些原因。

## 固定四个候选及可证伪条件

| 候选 | 产生什么 | 容易失效的地方 |
|---|---|---|
| [prefix_guard](../scripts/prefix_guard.py) · [MATLAB](../scripts/prefix_guard.m) | 将阻尼趋势的平均偏移额度逐年加入余额，每步可用额度为本期额度加上期余量。未用完可结转，已经发出的数值保持不变。 | 长时间未用完的余额可能集中到末年。另设逐年上限，延迟切片后只用实际交付段重新算出的偏移。 |
| [anchored_share](../scripts/anchored_share.py) · [MATLAB](../scripts/anchored_share.m) | 用近 4 和 12 段净变化占总变差的比例衡量持续性。短期转向时向最近五年均值缓慢靠拢。持续性强时允许较长阻尼，偏移约束随持续性从全量程 3% 变到 12%。 | 单向变化可能来自计量修订。删除贡献最大的一地和一段年代，再判趋势。少于五年只给末值，五到八年只作水平回复。 |
| [balanced_share](../scripts/balanced_share.py) · [MATLAB](../scripts/balanced_share.m) | 用一阶差分的相邻内积和粗糙度，混合近五年、十年水平、受限趋势与原锚定路径。 | 反复转向可能有真实周期。若有机制依据，须和按周期重复的朴素预测比。 |
| [annual_blend](../scripts/annual_blend.py) · [MATLAB](../scripts/annual_blend.m) | 以内部历史误差组合末值、anchor、prefix、三个均值和选填周期项。仅在同样前缀和固定参数下讨论跨度延长的一致性。 | 内部窗相互重叠，最多只检验 16 步。无法用它们证明 41 年精度。NO_INTERNAL_VALIDATION 表示没有内部比较，退回 anchor。 |

在组合内，第一个训练长度取 8 与已知周期的较大者，以后每两年取一次。模拟日期之后已知的 m 个年值用来计算平均绝对误差，m 至多 16。该窗的权数为 √m exp(−a/15)，a 是模拟日期离最后可见年的年数。对方法 j 累加这些加权误差，再除以方法间平均值得到 Lⱼ，全零时取 0。归一化前的权重为 πⱼ exp(−10(Lⱼ−min L))。末值和两条阻尼路径的 π 各为 1.25，周期项为 1。均值项各为 0.15 加上截至 [0,1] 的 (−ρ−0.15)/0.20，其中 ρ 是相邻差分乘积和除以全部差分平方和，平坦时取 0。这些常数来自已开卷的练习筛选。确立新的时钟或目标后重新验证，不用最终留出调权。

## 同时约束多条参照

[Python](../scripts/path_limits.py) 和 [MATLAB](../scripts/path_limits.m) 输入是一条候选与按行列出的可比参照。令 p 为某年预测，r 为给定参照，b 为可容忍的额外绝对误差。要对所有可能真值 y 保证

    |p−y| − |r−y| ≤ b

只要且必须有 |p−r|≤b。充分性由三角不等式得出，必要性取 y=r。每个参照点须在已知范围内。给不同参照不同额度后，取所有区间 [r−b,r+b] 的交集并与物理范围相交。若非空，把原候选投影到交集。每步独立，故保留共同前段。逐年保证也传递到任何固定非负归一权重的平均绝对误差，未对平方损失、相对误差、覆盖率、首次达标日或业务损失给出同样保证。

若下界高于上界，返回全部冲突的提前期（从 1 开始），整条路径留空。上下界差的一半是该步最小共同增额。在所有步骤取最大值，即为按同一数额同时放宽每项额度时所需的最小增额。上例中 40 与 30.5 相距 9.5，而两条额度之和仅 4。每项至少还要加 2.75 才能相交。程序只报告，沿用原约束时仍然无解。

point_limit 作用于四个研究候选相对末值的逐步偏移，保留原始对照。它和多参照限制都不能证明离真实值近。固定限额后须把可行与不可行的窗口一起列在总表，切勿删除冲突年份后重算系统平均。不同分项必须加总时，再求带总量限制的联合可行解并重新验证偏移与总量，不能逐列投影后直接归一化。

若连默认基准都不能从现有观测中辨明，先比较领域规律与短期估计。可用[逐年最坏额外误差的中点](reference-center.md)给出条件情景与参照之间的差距。仍保留各基准的独立表现。

## 从候选到交付

**先定合理基准，再用[已成熟的完整窗口](../../mcm-result-verifier/references/long-validation.md)检验。** 高频波动的比例常需与近期水平或长均值比，存量可先比较末值，有周期的过程需保留整周期基准。在预测时点还不够比较时，报告该基准及与不同假设对应的情景，保留全部反例。不要让后续修改重写最早一轮的分数。
