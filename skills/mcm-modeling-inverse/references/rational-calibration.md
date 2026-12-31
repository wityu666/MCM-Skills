# 有理式、极点与量程内部缺口

[Python](../scripts/rational_calibration.py) 同时提供拟合与间距检查。[MATLAB 拟合](../scripts/rational_calibration.m) 和[支持范围](../scripts/support_gaps.m) 使用相同输入含义。拟合的前向式为

\[
  y(x)=\frac{a_0+a_1x+a_2x^2+a_3x^3}{1+b_1x+b_2x^2+b_3x^3}.
\]

每行起点按 a₀ 至 a₃、b₁ 至 b₃ 排列，至少给七个不同横轴值，优先提供两组独立起点。先按训练横轴的最大绝对值缩放，再对原始响应加权。交叉相乘会把噪声也乘上分母，不能把该线性化的残差当成原始响应损失。逐起点保留状态与损失。Python 用 SciPy，MATLAB 版在包内计算阻尼步骤。数值路线不同，先核前向值、残差和极点，再核参数本身。

例中观测含一个不等距空档。45 两侧为 42 和 51，间距 9。全局中位间距为 8，相邻间距中位数为 1。阈值为四倍时仅局部检查能发现。78 在整个量程外，应另列。后半段在可控数据上检验七参数拟合。

~~~python
import numpy as np
from rational_calibration import support_gaps, rational_calibration
x = [0,8,16,24,32,40,41,42,51,52,53,61,69,77]
q = support_gaps(x, [45, 78])
assert q['wide'].tolist() == [True, False] and not q['global_gap'].any()
assert q['outside'].tolist() == [False, True]
t = np.linspace(-.9, 1, 31)
b = np.array([1., .7, -.6, .3, -.4, .3, .15])
y = np.polyval(b[:4][::-1], t) / np.polyval(np.r_[1., b[4:]][::-1], t)
z = rational_calibration(t, y, [.8*b, 1.3*b], sigma=np.ones(31), x_new=[.4])
assert z['rank'] == 7 and z['dof'] == 24 and z['rss'] < 1e-12
~~~

~~~matlab
x = [0 8 16 24 32 40 41 42 51 52 53 61 69 77];
q = support_gaps(x,[45 78]);
assert(isequal(q.wide,[true;false]) && ~any(q.global_gap));
assert(isequal(q.outside,[false;true]));
t = linspace(-.9,1,31)';
b = [1 .7 -.6 .3 -.4 .3 .15];
y = polyval(fliplr(b(1:4)),t)./polyval(fliplr([1 b(5:7)]),t);
z = rational_calibration(t,y,[.8*b;1.3*b],ones(31,1),.4);
assert(z.rank == 7 && z.dof == 24 && z.rss < 1e-12);
~~~

## 决定还需要什么数据

- 在训练和查询的联合区间检查分母的端点和内部极值。遇到极点风险，应保留已得的拟合记录并停止给出该组预测。没有可用解时退回更低阶模型，不能用调大容差来掩盖穿越。
- 重复横轴先去重再计算相邻间距。内部查询点比较本区间与全局中位数、两侧最多各两个邻近区间。邻近区间不足两个时该局部尺度缺失，仍看全局。宽空档与外推都要单列。间距小并不能排除局部尖峰。
- 比较重复点方差、横轴单位变化、不同起点拟合差和整段留出。若已知存在峰值，计划在中心和双侧加测。若参数对微小噪声极敏感，改报可识别的曲线特征。独立且相对权重正确、局部满秩和有正自由度时，才解释 Gauss–Newton 标准误。
- 可以额外对照 NIST 的 [Hahn1](https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Hahn1.dat) 和 [Thurber](https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Thurber.dat)。多项式系数与横轴单位相关，先转换回原单位。
