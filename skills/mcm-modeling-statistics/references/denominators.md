# 先确定分母和观察机制

样本本身、目标总体以及还在跟踪的对象通常是三批不同的人。现有样本能算什么、需要哪条设计假设才能推到总体、哪些量只能给范围，应在选模前分开。

| 观察条件 | 可回答的量 | 不该做的替换 |
|---|---|---|
| 时钟未知，仅有一组实测 | 可按约定算样本分位数。逐项标准化时先逐行除以对应分母再排序 | 不推明年趋势。不把平均组率当合并率 |
| 分层等概率不放回抽样 | 各层比例乘总体权重，方差按各层权重平方与抽样比修正合成 | 缺抽样框或抽最可疑者时不照搬抽样外推 |
| 已知组别和缺失的二元结果数量 | 换算到统一构成，逐层作最有利和最不利补全 | 极端补全的上下界只表示与现有记录相容，不能解释成统计置信区间 |
| 事件只有一种，仍在观察时退出 | 按退出前的风险集估计生存曲线 | 不把失访者当永久存活。不从最后一次有支持的时刻无条件外推 |
| 首次终止有多种原因，其中一种会永久阻断其他结果 | 按原因计算首次事件的实际累计发生率，同步给尚未终止比例 | 不能把永久终止当作普通失访再用 1 减生存率 |

## 算例

从两个车间全年产品中分别独立随机抽 20 件，发现问题 2 件和 4 件。全年产量为 100 和 900 件，按产品计的估计为 19%，与等权车间比例 15% 不同。若非全查层只有一件，样本方差无从估计。每个层全查时对应的抽样误差为零。

另有两个干预组。按同一构成比较时，对每组按层提供“已知成功数、已观察件数、结果缺失数”。若一项失败会影响其他项能否成功，应按共同约束缩小可行范围。存在自选进入的情况不能从标准化差直接推干预因果效应。

~~~python
from empirical_summary import empirical_summary
from group_estimates import stratified_fraction, competing_incidence
from standard_bounds import standard_bounds
from risk_set import risk_set
a = empirical_summary([20,60], denominators=[100,200])
b = stratified_fraction([(100,20,2),(900,20,4)])
c = standard_bounds({'x':[3,5,1],'y':[4,6,0]}, {'x':[4,5,0],'y':[1,2,1]}, {'x':.4,'y':.6})
d = risk_set([1,1,2,3],[True,False,True,False],2)
e = competing_incidence([1,1,2,3],[1,2,1,0],2,causes=2)
~~~

~~~matlab
a = empirical_summary([20 60],[.25 .5 .75],[100 200]);
b = group_estimates('share',[100 20 2;900 20 4]);
c = standard_bounds([3 5 1;4 6 0],[4 5 0;1 2 1],[.4 .6]);
d = risk_set([1 1 2 3],logical([1 0 1 0]),2);
e = group_estimates('incidence',[1 1;1 2;2 1;3 0],2,2);
~~~

固定构成的例子给出第二组减第一组范围 −0.1467 至 +0.1200（按比例，四舍五入）。二元未知结果可独立补全时两端能达到。MATLAB 对接近零的结果保留临界提示。上面的生存例在时刻 2 的未发生率为 3/8。竞争事件例在同一时刻两类累计发生率为 1/2 与 1/4，未终止 1/4。同刻失访在计算事件后才扣除，条件生存需先确认条件事件有正概率。

源码依次为样本分位数 [Python](../scripts/empirical_summary.py) 和 [MATLAB](../scripts/empirical_summary.m)，分层与竞争事件 [Python](../scripts/group_estimates.py) 和 [MATLAB](../scripts/group_estimates.m)，缺失界 [Python](../scripts/standard_bounds.py) 和 [MATLAB](../scripts/standard_bounds.m)，风险集 [Python](../scripts/risk_set.py) 和 [MATLAB](../scripts/risk_set.m)。复杂抽样、区间删失、多次转移或延迟入组要按相应设计扩展。
