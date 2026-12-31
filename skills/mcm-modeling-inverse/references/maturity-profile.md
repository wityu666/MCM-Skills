# 早期拟合很好，后期仍可能错得很远

先记录真正能观测的响应、试样、批次、测量时间与固定参照时点。若同一个试样允许反复测量，独立单位是试样或批次。若试验会破坏试件，同配方和同龄期的记录属于平行观察，不能假装一直跟踪同一块试样。没有实验室或环境编号时，报告无法排除的相关性。

## 先决定曲线在远处应该怎样

横轴 t 是正时间，t₀ 是分析前规定的参照时间，q 是常数。对有限的长期响应，可检验

\[
 y(t)=b\exp\{k[1-(t_0/t)^q]\},\quad b\geq 0,\quad k,q>0.
\]

它在 t₀ 处取 b，起点极限为零，远处趋向 b exp(k)。若反应有明显诱导期、出现下降、起点有背景量或零时观测，需换式，不能把 t=0 替换成小正数。q=1/2 的材料龄期形状可查 [Sustainable Bridges 报告式 6.7](https://www.diva-portal.org/smash/get/diva2%3A1328606/FULLTEXT01.pdf#page=125)。不同环境下要重新估计，报告中的曲线和历史样本不能直接用于现实设计。其他 q 只作额外假设。

[Python](../scripts/maturity_profile.py) 和 [MATLAB](../scripts/maturity_profile.m) 每次只接受一组资料。对原始时间完全相同的记录取均值，再令每个龄期等权。它与每条读数等权的估计目标不同。用 x=exp[1−(t₀/t)^q] 把问题转成 [有界剖面](profile-calibration.md) 的 y=b x^k，保持原响应尺度。返回参数顺序为 b、k。时间变换丢失精度时停止，不能合并原本不同的龄期。两个龄期可以拟合两个参数，仍无残差自由度。

~~~python
import numpy as np
from maturity_profile import maturity_profile
t = np.array([2., 6., 6., 12., 24.])
y = 35*np.exp(.32*(1-np.sqrt(24/t)))
y[1:3] += [.4, -.4]
r = maturity_profile(t, y, [12., 24., 60.], reference=24., exponent=.5,
                     shape_bounds=(.01, 1.2), amplitude_bounds=(0., 100.), budget=.5)
np.testing.assert_allclose(r["parameters"], [35., .32], atol=1e-6)
assert r["dof"] == 2 and r["replicates"].tolist() == [1, 2, 1, 1]
assert r["outside"].tolist() == [False, False, True] and r["status"] == "LIMITED"
~~~

~~~matlab
t=[2 6 6 12 24]';
y=35*exp(.32*(1-sqrt(24./t)));
y(2:3)=y(2:3)+[.4;-.4];
r=maturity_profile(t,y,[12 24 60],24,.5,[.01 1.2],[0 100],.5);
assert(max(abs(r.parameters-[35;.32]))<1e-6);
assert(r.dof==2 && isequal(r.replicates,[1;2;1;1]));
assert(isequal(r.outside,[false;false;true]) && strcmp(r.status,'LIMITED'));
~~~

## 如何判断是否可迁移

1. 先分组再切时间。把近似配方或同批次试样放在同侧，重复测量不得跨侧。标定时只见早期值。已用于估计共享参数的组若后来才揭开后期值，列为“新时间标签”，不能再称完全独立的新配方。
2. 给每个可拟合组发出完整的后期路径。对照末次观测、普通幂律和指数饱和。用相同输入和可见截止日。后期是否有观察只影响计分。分别报告已发组、可评分组、不重复龄期数和实际读数。
3. 直接按 t 求联合非线性最小二乘或独立扫描 k，核对损失。换成周时也须换算 t₀。报告雅可比秩、条件数、贴边、删去一个龄期、改变 q 和剖面所允许的响应变化。预算只限制拟合损失增量，不产生名义覆盖率。
4. 同一组先平均绝对误差，再按组等权。另查最晚期、误差方向、90% 分位、逐组胜负和删掉任一组。平均损失较小但多数个体较差时，写清面向整体还是面向单个对象。若远期几乎无标签，给补测计划与仍不支持的结论。
5. 复习可使用 [Yeh 的实测配方表](https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength)。表中强度以 MPa 计。不要把较好的训练残差或漂亮的参数小数位当作后期预测证据。
