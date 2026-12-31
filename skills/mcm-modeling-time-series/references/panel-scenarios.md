# 多年跨对象预测先核哪几件事

预测对象可以有不同水平，借用共同趋势前必须有相同单位、统一日历、可比较总体和明确的发布口径。名义与实际金额、比率和百分点、各自为零的水尺不能直接放在同一个面板。若只能比较变化，先用每个发出时点的历史计算偏移量并记录，评价前恢复原单位。定义断点后历史不足时返回缺口。

## 从历史到候选

| 工具 | 用它解决的具体问题 |
|---|---|
| [issue_panel](../scripts/panel_reversion.py) · [MATLAB](../scripts/issue_panel.m) | 历年值、发表年份、实体 ID 和最早可比年。先剔除尚未发表的末段，再查区间内断档。至少两个可比较对象和十个连续观测。另列未发对象和原因 |
| [panel_reversion](../scripts/panel_reversion.py) · [MATLAB](../scripts/panel_reversion.m) | 逐年的面板中位数与各单位相对差分别回归。用前后三分之一偏差的一致性决定保留程度。短期超调可能只是一次测量误差 |
| [coherent_trend](../scripts/coherent_trend.py) · [MATLAB](../scripts/coherent_trend.m) | 检查前后半段的方向与同行一致性。中位斜率依赖采样间距，默认规则只限等间隔年度 |
| [issue_scenarios](../scripts/panel_scenarios.py) · [MATLAB](../scripts/issue_scenarios.m) | 先按同一时钟确定可用的前缀，再计算趋势情景。未来时点不会被用来确定入选名册 |
| [panel_scenarios](../scripts/panel_scenarios.py) · [MATLAB](../scripts/panel_scenarios.m) | 输入每行 10 至 256 个完整年份。给末值、最近五年均值、全窗均值、面板回归和衰减趋势。用早中晚段方向、斜率与残差、平台期和同行一致性解释权重 |
| [bounded_panel](../scripts/bounded_panel.py) · [MATLAB](../scripts/bounded_panel.m) | 针对事先指定的同单位基准抑制偏移。与另一个领域模型的对照要原样保留 |

发出年 t 已看到 t−d，交付从 t+1 开始。因此历史截止后的第 d+1 步才是第一项。衰减时长为 τ(1−exp(−j/τ))，j 从 d+1 开始。记忆期 15 和 50 是敏感性参数。不能把有效时长当预测误差或真实趋势持续期。

## 把基准和额外代价一起给出

按同一起点、实体顺序和目标年份提供已发出的基准 r。令 s 为该实体前缀相邻年绝对变化的均值，z 为未限幅情景，取 b=min(cs,绝对额度)，无绝对额度时只用 cs。最终情景 p=r+clip(w(z−r),−b,b)。默认 w=0.6、c=2 是开发选择，真实误差成本或题面给出的上限优先。对任一真实值 y 都有

\[
 |p-y|-|r-y|\leq |p-r|\leq b.
\]

全程和尾段的最坏额外 MAE 分别受相应区间平均位移约束。该式不约束 |p−y| 本身。零变化历史会退回传入的参考曲线。只有 s 和最后水平一样仍不足以证明可比。若多个基准各有硬限额，再用 [path_limits](annual-issue.md)。

~~~python
from panel_scenarios import issue_scenarios
from bounded_panel import bounded_panel
import numpy as np
yrs = list(range(2000, 2013))
x = [list(range(k,k+12))+[None] for k in (1,4,7)]
u = issue_scenarios(yrs,x,[y+1 for y in yrs],['a','b','c'],
                    origin=2012,horizon=5,length=12,bounds=(0,100),comparable_since=2000)
assert u['available_through']==2011 and u['scenario']['steps'].tolist()==[2,3,4,5,6]
r = u['scenario']['baselines']['last']
v = bounded_panel([a[:12] for a in x],r,bounds=(0,100),delay=1,absolute_limit=.5)
assert np.all(v['point_bound']<=.5000001)
~~~

~~~matlab
yrs=2000:2012;
x=[1:12 NaN;4:15 NaN;7:18 NaN];
u=issue_scenarios(yrs,x,yrs+1,{'a','b','c'},2012,5,12,2000,[0 100]);
assert(u.available_through==2011 && isequal(u.scenario.steps(:)',2:6));
r=u.scenario.baselines.last;
v=bounded_panel(x(:,1:12),r,[0 100],1,50,.6,2,.5);
assert(all(v.point_bound<=.5000001));
~~~

## 不同领域怎样回退

- 强烈波动且缺少持续方向时先与多年气候均值、滚动均值和面板回归比。将预测拉向最后一年可能丢掉均值回归的好处。
- 长期增长时同时给原单位和相对历史尺度误差。历史尺度为零的单位单列。按单位、地区及发出时点评估，一个高水平实体可能改变未标准化的排序。
- 阶跃、制度断点及连续多年不变时，末值必须保留。把外部变化作为有来源的另行情景。用一次突变推断长期斜率会同时误判变化速度和方向。
- 采用前做[对所有指定参考的完整路径检查](../../mcm-result-verifier/references/all-references.md)。已发布记录、旧题开发、后验比较和按当时可用证据选择的方法分开列。
