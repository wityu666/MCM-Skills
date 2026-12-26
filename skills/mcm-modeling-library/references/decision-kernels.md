# 从输出反推求解方法

下列函数都是可独立测试的小部件。用题面定义的单位、允许行动和信息截止时点重新填入参数。Python 在对应技能的 scripts 目录导入，MATLAB 用 addpath 加入对应脚本目录。两个入口各有同名测试。源码不读取外部语料。

## 排程是否真的能缩小状态

[Python](../../mcm-modeling-discrete/scripts/ordered_schedule.py) 与 [MATLAB](../../mcm-modeling-discrete/scripts/ordered_schedule.m) 都用 `ordered_schedule(lags, durations, horizon, ...)`。先把完整行程压成有限模板。第 i 类后跟第 j 类的最小启动间隔保存在矩阵第 i 行第 j 列。正无穷表示不能相邻。刻度和还原的类型编号从 1 起。历时指结束刻度减开始刻度。可选布尔矩阵按顺位周期限定允许的类型，可另给固定前缀。

对同一顺位和末类型，若早启动的前缀能选择与晚前缀相同的后续操作，只保留最早启动即可。全程足够的相邻约束、间隔不随日期改变、可等候是这一步的理由。每次更新后排除无法按期结束的行程。包含零间隔的环会使计数无界，脚本要求明确同一时点的先后次序。只保证所给有限模板内的最优性。

```python
from ordered_schedule import ordered_schedule
r = ordered_schedule([[1,0],[1,1]], [0,0], 3, prefix=[(2,2)])
assert r["schedule"] == [(2,2),(3,1),(3,2)]
```

反例是三个行程中首尾都占用同一座临时仓库，中间的行程不用仓库。每对相邻检查均通过，三者一起仍然冲突。遇到这种情况保留在途状态，或用逐对冲突边和整数约束。

## 面积界能不能搬到现场

[Python](../../mcm-modeling-optimization/scripts/packing_witness.py) 和 [MATLAB](../../mcm-modeling-optimization/scripts/packing_witness.m) 的 `packing_witness` 输入容器长宽、物件矩阵、物件间隙、壁距和有依据的绝对容差。每行是中心 x、中心 y、按实际朝向给出的水平宽和竖直高、圆角半径。圆盘设两边为直径。小于所需间隙会产生负余量。物件编号从 1 起。单件布局的成对余量没有定义。

```python
from packing_witness import packing_witness
z = packing_witness([4,2], [[1,1,2,2,0],[3,1,2,2,0]], gap=.01)
assert not z["feasible"] and z["limiting_pair"] == (1,2)
```

面积上界、一个可行摆法和最大件数证明是三份证据。若上界未闭合，试水平或竖直分带，证明带中核心矩形的投影必须分离，并由投影长度限制每带件数。带宽论证不成立就保留界差。任意角度、非矩形外壳和把手另建轮廓。

## 日历上的行动能不能执行

[Python](../../mcm-modeling-simulation/scripts/calendar_replay.py) 与 [MATLAB](../../mcm-modeling-simulation/scripts/calendar_replay.m) 调用 `calendar_replay(prices, requested, available, fees, initial)`。每行一个时间点，仅真报价可成交，缺报价填 NaN。目标 0 为现金，其他编号为从 1 开始的资产列。available 是当期目标使用的最晚信息时标，第一行只能用时标 0 的预定动作。最后变现必须显式要求且两腿可成交。换仓失败不会自动把委托滚到次日。返回账户的八列为状态、所持数量、交易前市值、交易后估值、费用、阻塞标志、操作腿数、回撤。

```python
from calendar_replay import calendar_replay
r = calendar_replay([[2],[float('nan')],[3]], [1,0,0], [0,1,2], [.01], 100.)
assert r["blocked"] == 1
assert abs(r["final_cash"] - 100*3*.99/(2*1.01)) < 1e-9
```

声明时间不能验证生成信号的代码。应另截断或污染未来行，复算过去所有信号，核交易前市值等于交易后估值加费用。指定费率变化后，分开重算固定指令和随费率变化的信号。保持原比较目标和被动持有基准。若要持有多资产、允许排队成交或分批买入，必须另写账户。

## 预警覆盖了多少真实事件

[Python](../../mcm-modeling-statistics/scripts/episode_recall.py) 与 [MATLAB](../../mcm-modeling-statistics/scripts/episode_recall.m) 的 `episode_recall` 接收完整一场的可发报时点、概率、全部事件时点、终点、前视长度、阈值、冷却期和预算。先发报，再匹配每个窗口内的第一个事件。不得向后跳过已匹配事件，重复提示计入未命中。条件召回仅以可提前预见的不同首事件为分母，完整召回还包括热身期和没有合格窗口的事件。零分母返回 None 或 NaN。

```python
from episode_recall import episode_recall
z = episode_recall([1,2,3,7], [.5,.9,.5,.7], [1,4,5,9], end=9,
                   horizon=3, cutoff=.5, cooldown=1, budget=5)
assert z["hits"] == 2 and z["conditional_recall"] == 1 and z["recall"] == .5
```

不完整过程用[随访与删失检查](../../mcm-result-verifier/references/event-alerts.md)。只有窗口标签时全事件召回无法计算。将误报代价记 1，单次命中收益记 b，比较相同对象上的 b×命中数减误报数及静默方案。若权重变动会使建议翻转，给出切换条件。

## 预约上限和事后补救

[Python](../../mcm-modeling-optimization/scripts/reservation_menu.py) 与 [MATLAB](../../mcm-modeling-optimization/scripts/reservation_menu.m) 的 `reservation_menu(capacity, states, costs)` 返回额外名额、加权结果和分状态结果。states 的列为状态权重、需求人数、到场率、自愿概率、自有分流数上限、外部分流上限。costs 是每笔销售净收入、每人服务费、固定支出、自愿分流单价、外部分流单价、兜底单价。兜底费用包含应退票款。输出列为售出、实际接待、超出人数、超出概率、自愿分流、外部分流、兜底人数、净额。

```python
from reservation_menu import reservation_menu
r = reservation_menu(1, [[.5,2,0,0,0,0],[.5,2,1,0,0,0]], [40,10,50,20,45,80])
assert r["mean"][1,3] == .5
```

该例两人同到或同缺席。若先把到场率合为二分之一再独立计算，超量概率会错算为四分之一。先在每种状态内算期望再汇总，统一选一个事前上限。分别给净额最大、任一超额概率受限、所有状态同时受限的结果。只有费用口径相同才比较。程序使用稠密概率表，整数容量和各人数上限为 2,000，仅用于小例。缺少状态概率时做逐情景分析并明确不可估计平均收益。
