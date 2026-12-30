# 模型是否稳定优于基准

先按[可见时钟](../../mcm-modeling-time-series/references/stable-paths.md)区分完整日序列、带空格序列与多年占比。删去一组后方向改变、季节缺失或主指标没有优于强基准时，将结果降为条件情景。报告每时点偏离界时应有显式 point_limit 或逐点计算，不能从整段平均界推出。

先问要在哪个时点做出什么决定。固定主损失、分母、硬约束、可见时间和可接受代价。工具只计算同量纲点预测的配对 MAE。若题目按总量、绝对美元损失、分类召回或阈值触发评判，应在对应尺度另算，不能把这个例子的选择规则当作通用最优标准。

## 选择和评估分离

下列接口处理每个时点的损失。需要一次选择完整路径，并同时控制最后五期和末点时，使用[路径比较与逐级保留](long-validation.md)。

在本技能目录运行 [Python 核验](../scripts/forecast_stability.py)。CSV 首行及一份教学例子如下。日期先按同一时间间隔编码成整数。每行是一项原定评估对象，数据缺失在独立例外表登记。没有真实目标的外推期不参加评分。

```csv
unit,origin,available,target,released,role,actual,baseline,candidate
east,0,0,1,1,validation,5,1,6
east,1,1,2,2,validation,4,1,4
east,2,2,3,3,validation,6,2,7
east,3,3,4,4,test,5,4,9
```

```sh
python3 scripts/forecast_stability.py panel.csv --locked-at 3 --weights 0 0.5 1 --minimum 3
```

- unit 是稳定系列或实体编号。origin 为预测时点，available 为所有特征、估计、预处理和选参使用的信息最晚可知时点。target 为预测对应的时刻，released 为该真值实际可用于评分的时刻。四者按这个顺序排列，起点须早于目标。验证集标签最迟在锁定时刻成熟，测试起点不早于锁定时刻。若同一天先预测后发布，将二者编成不同时标。
- 预测对象与真值都来自相同口径。重复的实体、起点与目标组合，或同一目标的评估版本冲突都会报错。将事先声明的三元组集合传入 Python 的 `expected_keys` 才能发现整行遗漏。工具不能自行发现未列出的缺失对象，也不能从时间戳证明预处理没有偷看未来。用截断重训和未来污染试验另验。
- 对每个跨度 h，按每个起点分别算基准与备选的平均绝对误差差，正数有利于备选。再列起点等权、所有行等权、实体等权、最差组及去掉每个起点后的差。题设指定权重时服从题设。不要把同一个时间组里的多条记录计为多个独立年份。
- 候选值为 (1−w) × 基准 + w × 备选。默认在 0、0.25、0.5、0.75、1 中比较。最低证据要求默认是三个间距至少 h 的验证起点，仅是保守例子。验证期平均收益、删一期最小收益和两个替代权重收益都必须超过指定容差。另可传入 `worst_allowed` 控制单期损失增加上限。保留合格者中删一期收益最低值最高的权重，同值取较小权重。没有支持时回到零权重，用完整测试同时展示原候选。测试期若失败仍保留失败和选定权重，不在同一批修正。
- 间隔足够不等于独立。共享历史、成组冲击和重叠预测仍能相关。请报告非重叠支持数、误差量级、最差目标期、删期翻转和不可验证远期。重新使用评估集时指定 `--reused`，结果仅作回顾。无测试行时给 NO_TEST_ROWS，空统计为 null 或 NaN。
- [MATLAB 核心](../scripts/forecast_stability.m) 使用九列 double，第一列为正整数 ID，第六列为 0 验证、1 测试，其他列同上。绝对时间跨度和延迟按行核。传入 `forecast_stability(data,3,[0 .5 1],3,0,[],false)`。第八个可选参数 expectedKeys 是按编号、起点、目标时点排列的三列预定清单。Python 命令行的 --expected 接收同义 CSV，表头为 unit,origin,target。两个实现均只支持同口径单目标的已配对表。

按站或地区等权、删月和错位起点评估时，另用[完整日历上的路径检查](path-audit.md)。把未发、无真值和已评分都列出来。不能把缺席的单位算成真值为零。

## 不同预测任务的底线

1. 不同跨度分别与最后值、合格的同季节基准或滚动水平比较。长跨度的非重叠验证不足时，不把短期得分外推成长期准确度。可给基准路径与假设变化范围，标注最有价值的新观测。累计误差与末点误差都可能影响决策。
2. 面板和加总量同时查分项与合计。若为了满足非负、合计、上限或单调关系而调整输出，需对基准和候选应用相同的交付规则，另列修正前后的约束违背、误差和行动变化。不能把单独分位数相加当成合计的同分位数。
3. 区间按同跨度已发布残差校准，保留覆盖、宽度和区间分数。样本过少或存在明显漂移时只给经验或压力范围。跨期留一和移动块只能作为稳定性诊断，不能给出未来保证。
4. 分类同时报告混淆矩阵、少数类分母和召回。预警需报告完整事件、可预警子集、总提示、命中与误报。若存在遗漏代价和误报代价，画出策略交叉点并保留静默方案。在声明收益时标明是相对哪条基准。
5. 做滚动选择时，每个起点单独锁定当时已到的验证资料，不能按完整测试段一次反向挑选权重。若测试已看过，改用新地区、时期或独立情景验证。没有新数据时只报诊断。

## 结论与选择分开

validation_support、selected_test_support 和 full_candidate_test_support 分别记录未混合候选在验证期、入选方案在测试期和候选在测试期的支持情况。NO_SCORE 无可判别样本，LIMITED_SUPPORT 表示足够间隔的时间组不足。它们都不能用来断言候选比原方案差。NO_MEAN_GAIN、WEIGHTING_SENSITIVE、OMISSION_UNSTABLE 分别表示平均优势不足、权重改变结论、删一期无法保留优势。SOME_UNITS_WORSE 指总体改善但至少一个实体的平均误差扩大。DESCRIPTIVE_GAIN 仅就这组数据描述改善。

逐个跨度列出 by_unit、最差实体及 worst_target。selected_minus_candidate_mae 为已选方案减未混合候选，正值表示保守选择付出了额外误差。数值来自同一次测试，不能据此反过来宣布本次选中了更好的方法。若改用有预算的结构路径，请先读[完整路径与双周期](../../mcm-modeling-time-series/references/path-forecast.md)并另留数据。预警概率与是否行动用两个独立的度量，参阅[事件代价](event-alerts.md)。

## 多地区预测的逐个删除检查

各地区全面板平均受益，有时只因为一地大幅改善。程序会给出在地区等权口径下，拿掉任一地区后最小的改善、影响该值的地区与是否仍超过容差。先对每个地区求配对改善的平均值 g，再对地区等权。删除一个对象后最小的平均值，等于剔除 g 最大者后对剩余对象重算均值。用剩余项直接求和，避免大数相减。并列删除任一最大者都得到同一数值。这里删的是已发预测对应的评价对象。模型参数或区域共用基准有变化时还要删掉该对象，重新拟合并发报。

输出 min_without_unit 是最小地区等权改善，critical_unit 是对应去掉的地区。unit_omission_sensitive 表示删后最低值不超过容差。在原来已经落后时也可能为真。只有未删除时优于容差、删除后不再优于容差才算翻转。仅一地时这三项都留空，不能当作零。

当结论要求跨地区推广时，预先选择 require_unit_robustness=True 或命令行 --require-unit-robustness。任何一个验证地区删除后如果优势消失，本项权重不会被采用。没有两个以上地区时同样不采用。已有流程默认仍按年份、实体、行权重与删起点检查，单站时间序列不受影响。启用此选项不减少所需的成熟且不重叠的预测起点。解释最终结论时必须另看实际采用的权重、验证原因和测试损失。原有 validation_support 标签只描述原有的时间与总体证据，并不表示通过该附加条件。

在本技能 scripts 目录运行下列反例。每个验证时点甲改善 9，乙丙分别损失 2 和 4，人均改善 1。删去甲后剩余均值为 −3，故退回末值。若验证仍只有一个时点，增加到几十个地区不能补出第二个时间窗。

~~~python
from forecast_stability import evaluate

rows = [dict(unit=k, origin=t, available=t, target=t+1, released=t+1,
             role="validation", actual=0, baseline=b, candidate=c)
        for t in range(3) for k,b,c in [("A",9,0),("B",0,2),("C",0,4)]]
rows.append(dict(unit="A", origin=3, available=3, target=4, released=4,
                 role="test", actual=0, baseline=11, candidate=0))
plan = [(r["unit"],r["origin"],r["target"]) for r in rows]
z = evaluate(rows, locked_at=3, weights=[0,1], expected_keys=plan,
             require_unit_robustness=True)["by_horizon"][0]
print(z["weight"], z["validation"][-1]["diagnostic"]["min_without_unit"])
print(z["selected_minus_candidate_mae"])
~~~

~~~matlab
a=[1 0 0 1 1 0 0 9 0;2 0 0 1 1 0 0 0 2;3 0 0 1 1 0 0 0 4];
d=[0 1 1 1 1 0 0 0 0];
v=[a;a+d;a+2*d;1 3 3 4 4 1 0 11 0];
q=forecast_stability(v,3,[0 1],3,0,[],false,v(:,[1 2 4]),true);
s=q.by_horizon{1};
disp([s.weight s.validation{2}.min_without_unit s.selected_minus_candidate_mae])
~~~

两条路线应给出 0、−3、11。最后一项表示在这次测试中退回基准多付的 MAE，只作诊断。禁止用测试值决定是否关闭该保护。多年占比的终点误差、后段误差及全程误差分开核对。若拿同期其他地区的水平作参照，只能用当时可见且定义一致的对象组成固定群组，另列删除自身与删除单地区后重算的结果。分项独立收缩可能破坏加总关系，发布组合前须复核联合约束。

## 删除相互重叠的窗口

只删一个起点时，它附近的窗口仍可能包含同一段明显变化。可在 Python 传入 require_window_robustness=True 或命令行 --require-window-robustness。MATLAB 使用第十个逻辑参数，前面依次提供 expectedKeys 和是否要求删对象稳健。默认只展示诊断，开启该条件后才影响权重选择。

跨度 h 的发报起点为 t，窗口包含 (t, t+h]。对每个 t，同步删去所有起点 s 满足 |s−t|<h 的记录，使用剩余起点等权计算原有预测的平均改善。两端恰好相隔 h 不重叠。原时钟有空格不能按行号挪近。min_without_window 给出最小剩余改善，critical_window 为相应起点，同值时取最早时点。max_origins_removed 是全体检验中最多删掉的起点数。只要某次删空，最小值与对应起点记为未定义，开启条件时回退基准。启用后所有有效删除的改善还需严格超过容差。

例子采用 h=3。起点 0、1、2、5、9 的平均绝对误差改善依次为 3、3、3、−1、−1。任删一个起点后最小改善为 1。前三个窗口互相重叠，一起删除后剩余平均为 −1。此时可保留原预测作对照，不能靠三个相邻的好结果推广到下一段。模板调用如下。

~~~sh
python3 scripts/forecast_stability.py panel.csv --locked-at 3 --require-window-robustness
~~~

这项检验用已发出的配对值，对每个跨度单独检查相同权重。它不会重训模型，也不能消除共同训练历史、同一政策冲击或其他相关性。若要删除整月及前后缓冲期，须另设日期块。真实面板存在未发和不可评行时，再核[按完整时钟保留缺失的检验](path-audit.md)。删窗口与删地区可以同时启用，两项分别判断，不能据此声称同时删除任意地区和时间仍有效。
