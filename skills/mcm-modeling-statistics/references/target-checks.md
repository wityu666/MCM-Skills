# 同一份表，先决定哪一列是答案

在手头有多组数据、题目只换最后一句时，用下表把目标直接写成可以检验的数。先判定需要的输出，再查数学关系。不要从方法名称倒推题意。脚本只核一个可以算清楚的步骤，不承担训练、识别、数据授权或政策选择。

| 共享材料 | 这次要算什么 | 第一条关系与否决例 |
|---|---|---|
| 两种不可逆退出和失访 | 截止时仍在使用的概率 | 合并所有退出，按各时刻退出前的风险集做连乘。若问某一原因首先发生的概率，则将该时刻**此前**仍在用的概率乘该原因退出比例后累加。其他原因的退出改变后面的风险集，不能当作从未发生 |
| 分数、真值、名额及误报成本 | 随机阳性排在随机阴性之前的概率 | 穷举正负配对，平分计半。单一类别无可比较配对。若问执行动作，另用[冻结阈值](cutoff-rule.md)计算容量与损失，即使排序不变，阈值改变也会改变名单 |
| 每地区每期一个观测，另附邻接表 | 估计共同斜率 | 平衡面板中，对 x、y 分别减行均值、减列均值、加总均值。若处理后 x 为零，斜率不可辨识。非平衡面板须用实际观察行的虚拟变量或迭代投影。空间冲击则给定直接变化 d，解 (I−ρW)u=d，检查残差 |
| 误差平方和与各系数的惩罚 | 一个系数在其余坐标固定时的极小值 | 把二次残差与二次系数惩罚拆开。前者不构成岭惩罚。均值形式下以 v=mean(x·部分残差)、q=mean(x²) 记，解为 sign(v)·max(0,abs(v)−λ₁)/(q+λ₂)。检查零点左右导数。截距是否惩罚、分母是 n 还是 2n 会改变数值 |
| 残差、自相关和条件方差参数 | 检验前 m 阶残差的联合自相关 | Q=n(n+2)∑rₖ²/(n−k)。给定合适的参考分布时才按 m 减拟合动态参数数目对照临界值。若问下一步条件方差，应递推创新平方与方差。原残差和平方残差也不能互换 |
| 同桌出现的选项、价格与最终选择 | 估计相对实力或估计价格斜率 | 两两胜负先约束一个对数强度并检查连通性和分离。可选菜单变化时对每位选择者的实际菜单归一。系数为零时，负对数似然导数是每组平均特征减获选特征的总和。组内共同常数消掉 |

## 手算一个会翻转的例子

按同日先事件后失访。四个物件在第 1 日出现一次第一类退出，第 2 日出现一次第二类退出和一次失访，另一件在第 4 日结束跟踪。到第 2 日仍在使用的概率是 1/2，第一类的累积发生率是 1/4。若问题改成“在已退出者中第一类占几成”，分母又变为已知已退出的两个物件。这个朴素样本构成不解决删失问题。

下面的数值例可以从本技能的 scripts 目录运行。两种语言按相同定义。Python 使用 None，MATLAB 使用 NaN 表示未定义。单坐标演示仅核对凸目标的一步。空间例限定行归一非负权重、对角为零和严格收缩，输入为全体单位同一时刻的直接变化。病态或缺失输入应先另查。

~~~python
from target_checks import coordinate, rank_probability, within_slope, spatial_response, lag_check
from risk_set import risk_set
from group_estimates import competing_incidence
from math import isclose

events = [1, 2, 0, 0]
a = risk_set([1,2,2,4], [bool(e) for e in events], 2)
b = competing_incidence([1,2,2,4], events, 2)
assert a["survival"] == .5 and b["cumulative"] == [.25,.25]
r = rank_probability([.6,.3,.3,.1], [1,1,0,0])
assert r["pairs"] == 4 and r["probability"] == .875
assert isclose(coordinate(.9, 1., l1=.15, l2=.5)["coefficient"], .5)
assert within_slope([[1,2],[2,4]], [[4,6],[6,10]])["slope"] == 2.
s = spatial_response([[0,1],[1,0]], [3.,0.], .5)
assert max(abs(s["response"]-[4.,2.])) < 1e-12
assert lag_check(50, [.1,.04,-.02], 1)["df"] == 2
~~~

~~~matlab
e=[1;2;0;0]; t=[1;2;2;4];
a=risk_set(t,e>0,2);
b=group_estimates('incidence',[t e],2,2);
assert(a.survival==.5 && isequal(b.cumulative,[.25 .25]));
r=target_checks('rank',[.6 .3 .3 .1],[1 1 0 0]);
assert(r.pairs==4 && r.probability==.875);
p=target_checks('coordinate',.9,1,.15,.5);
assert(abs(p.coefficient-.5)<1e-12);
p=target_checks('within',[1 2;2 4],[4 6;6 10]);
assert(p.slope==2);
p=target_checks('spatial',[0 1;1 0],[3 0],.5);
assert(max(abs(p.response-[4;2]))<1e-12);
p=target_checks('lags',50,[.1 .04 -.02],1);
assert(p.df==2);
~~~

工具见 [Python](../scripts/target_checks.py) 与 [MATLAB](../scripts/target_checks.m)。独立核查用显式虚拟变量、逐对排序、逐步反馈和密网格搜索。软件原始首选、这些手算检查和最终采用的模型分别保留。若符号、单位或输出条件仍有冲突，先缩小结论范围。
