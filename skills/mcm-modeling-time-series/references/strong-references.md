# 长期预测先固定对手，再签发同一批对象

## 先判断可验证的跨度

第一列历史是哪个时点？最后一列何时发布？行动是哪一个时点？对经过发布检查的 25 个连续年度，若决策年为 t、发布滞后 d，观测只到 t−d。要给 t+1 至 t+h，就从最后实测值向前走 d+1 到 d+h 步。保留当时在册、历史完整、发出、已到核验日、真值完整五本名册及每一层损失。不要事先选择活到最后的对象。完整检验至少需要 25+d+h 个可用时点，严检另需足够多已到核验日的独立窗口。档案回填与历史修订属于额外不确定性。

从[按发布年份取数](annual-issue.md)开始，明确物理上下界、是否有同口径可比对象、改变配方的成本和可承诺幅度。参考方案、试验候选、实际采用方案分列。季节、几何增长、状态占比、累计值、潜在人口和年度流入量不可共用一个趋势假设。

## 九条可直接竞争的年度路径

[Python](../scripts/annual_references.py) 和 [MATLAB](../scripts/annual_references.m) 均为 n 行、25 列历史，返回九组 n 行、h 列预测。先比较是否满足业务和题面约束。若参考不适用，在看结果之前记录理由和替代基准。

| 名称 | 如何计算 | 为什么要保留 |
|---|---|---|
| last、mean5、mean25 | 最近值、最后五期均值、全部 25 期均值 | 分清持续、局部回落和长期回归 |
| guard、blend、damped | 受观测范围约束的变化、只用已知历史的组合和多时标阻尼趋势 | 对波动或逐渐反转的过程，检验直线外推是否真的有增量 |
| drift | (末值−初值)/24，从末值延伸 | 方向持续时能击败许多保守模型 |
| line | 用全部 25 点的等权最小二乘估斜率，接在末值 | 避免只看两个端点。和使用拟合末点作截距的预测不同 |
| five_ends | (最后五期均值−最早五期均值)/20，接在末值 | 端点噪声大时给出另一种方向判断 |

另保留已规定或已采用的模型。若原方案为 [bounded_panel](panel-scenarios.md)，请把它明确列入第十项并放在首位。不能在看过未来以后把九种方法里当期最好的一项指定成实际基准。

## 两个有适用范围的候选

- [panel_trend.py](../scripts/panel_trend.py) / [panel_trend.m](../scripts/panel_trend.m) 区分跨对象方向、相邻区段是否同向、对象间差异、长期均值与活动率。对规则的 12–256 期面板可试。高剂量线性趋势有失准风险，尤其当同向变化后来整体转向时。
- [trend_check.py](../scripts/trend_check.py) / [trend_check.m](../scripts/trend_check.m) 限定 25 个已发布时间点和至少两个同单位对象。用 8、9、8 年三段中位数看持续性，再核各年增量与总方向是否一致、最近转向、有效变化量和样本规模。趋势部分对线性和阻尼路径等权，再乘最多 0.35 的强度。长期均值分量最多 0.25。按步长除 18 渐入。常数行留在原方案。参数来自历史练习，不能当作题目的物理量或部署阈值。

两种候选只接收已知历史。一个对象整条路径用同一调整系数。上限控制的是相对原方案的**额外绝对误差**，不保证真值落在预测区间内。trend_check 的 caps 依次约束单点最大、全程平均、最后 min(5,h) 年平均、末年变化，单位为该对象历史绝对年变动的均值。下例紧预算只是演示，应用时由可以承受的代价确定。即时执行时请从本技能 scripts 目录运行。

~~~python
import numpy as np
from annual_references import annual_references
from bounded_panel import bounded_panel
from panel_trend import panel_trend
from trend_check import trend_check
x = 2*np.arange(25.)[None,:] + 10*np.arange(20.)[:,None]
box = (0.,500.)
a = annual_references(x,41,bounds=box,delay=1)
assert len(a["names"])==9 and a["steps"][0]==2 and a["steps"][-1]==42
ref = bounded_panel(x,a["forecasts"]["guard"],bounds=box,delay=1)["path"]
loose = panel_trend(x,ref,bounds=box,delay=1)
test = trend_check(x,ref,bounds=box,delay=1,caps=(7,.75,.50,.40))
assert np.max(abs(test["path"][:,-1]-ref[:,-1]))<=.8
assert np.all(test["bound"]<=test["allowance"])
assert loose["status"]==test["status"]=="SCENARIO"
~~~

~~~matlab
x=bsxfun(@plus,2*(0:24),10*(0:19)'); box=[0 500];
a=annual_references(x,41,box,1);
assert(numel(a.names)==9 && a.steps(1)==2 && a.steps(end)==42);
r=bounded_panel(x,a.forecasts.guard,box,1);
p=panel_trend(x,r.path,box,1);
q=trend_check(x,r.path,box,1,[7 .75 .50 .40]);
assert(max(abs(q.path(:,end)-r.path(:,end)))<=.8);
assert(all(q.bound(:)<=q.allowance(:)));
assert(strcmp(p.status,'SCENARIO') && strcmp(q.status,'SCENARIO'));
~~~

取数单位必须固定。一个对象从末值改变多少，不能折算成另一个对象同样可承受的改变量。若还有多条参考的硬上限，再用[整条路径上的多个预算](trajectory-budget.md)。是否能改变主方案，用[已成熟名册核验](../../mcm-result-verifier/references/matured-release.md)单独决定。面板之外再用一条独立的强基准复验，群体均值、区域均值和异常年份都须有分层结果。
