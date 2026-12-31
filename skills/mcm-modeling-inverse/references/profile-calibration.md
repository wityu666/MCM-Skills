# 实测参数怎样标定

给定 y = a + b f(x,k)，先回答参数是否能分开，再问能否外推。声明 x 与 y 的单位、观测时间、转换、可用量程和每个参数的可行界。把测量标准差、实验重复性、人工权重分列。没有已知误差时可先等权，再改变权重重算。量程、峰位、边界和误差预算不得按留出结果调整。

## 先锁四份记录

| 记录 | 最少要写什么 |
|---|---|
| 来源 | 原文件与原列、版本和单位，身份、横轴、时点、检出限、缺失原因、重复测量 |
| 前向模型 | 输入到响应的方程、量纲、已知常数来源、校准量、无量纲化和逆变换。另给一个更简单的对照 |
| 切分 | 在看误差前按实体、时段或连续横轴区间分开。内层选参数，外层只评价。相同横轴或同一次采集的重复记录不能跨组 |
| 验收 | 原单位误差、偏差、最差组、分母、未能给值的查询点、超量程警告、参数敏感性和会改变决定的阈值 |

同一输入重复一百次可以估计噪声，仍只能看见 a+b f(x₀,k)。两站相同水位读数也可能有不同基面。先换到同一高程再配对。未知测量误差不能伪装成已知绝对方差。

## 可分离模型

[Python](../scripts/profile_calibration.py) 和 [MATLAB](../scripts/profile_calibration.m) 对固定 k 求有界加权最小二乘。比较无约束解、四条边上的极值和端点。外层搜索正 k，重算残差剖面。对每个 k 保留可行的 a、b 组合在查询处的响应范围。预算单位为标准化残差平方和的增量。这个范围反映给定假设下的数值敏感性，不能自动加上 95% 的覆盖声明。

| law | f(x,k) | 先核 |
|---|---|---|
| power | xᵏ | x 必须为正。换单位可能同时改变 b |
| rise | 1−exp(−kx) | x≥0，仅有早期数据时 b 与 k 的乘积更容易确定 |
| decay | exp(−kx) | x≥0，未观察到足够长的尾部时检查 a |
| gaussian | exp(−x²/(2k²)) | x 已减去独立已知的峰心，k 是宽度。未知峰心须外层联合搜索并评估额外自由度 |
| sine | sin(kx) | 弧度制，多个不同频率可对应同一批采样 |

例中 y=2+3x²。留出 x=6，观测范围只有 1 至 5。虽然外推在这个无噪声例子里恰好正确，仍必须标出越界。

~~~python
from profile_calibration import profile_calibration
import numpy as np
x = np.arange(1., 6.)
a = profile_calibration(x, 2 + 3*x*x, 'power', (.4, 4), (0, 5), (0, 8),
                        sigma=np.ones(5), budget=.1, x_new=[3., 6.])
assert a['rank'] == 3 and a['outside'].tolist() == [False, True]
np.testing.assert_allclose(a['parameters'], [2, 3, 2], atol=1e-6)
assert abs(a['predictions'][1] - 110) < 1e-5
~~~

~~~matlab
x = (1:5)';
a = profile_calibration(x, 2+3*x.^2, 'power', [.4 4], [0 5], [0 8], ones(5,1), .1, [3 6]);
assert(a.rank == 3 && isequal(a.outside,[false;true]));
assert(max(abs(a.parameters-[2;3;2])) < 1e-6);
assert(abs(a.predictions(2)-110) < 1e-5);
~~~

## 如何读失败

- 截距或幅度已知时上下界写成同一个数。零自由度不报残差尺度。缩放雅可比缺秩、贴边、剖面平坦或有多段解时列出所有可行段，给参数组合或预测范围。
- 对数和原值拟合的误差目标不同。报告原始响应误差，用交换计量单位、重复起点、加密网格和独立前向式检查。高曲率区域整段留出，检查[局部缺口和极点](rational-calibration.md)。
- 外推时另算边界截断、基准常值和直线。用同一批留出行比较。若测量峰心来自全量数据，必须重做切分。补测后在相同剩余观测上比较，已开封结果只作设计参考。
- 数值复核可用 NIST [DanWood](https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/DanWood.dat)、[Misra1a](https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Misra1a.dat) 与 [Eckerle4](https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Eckerle4.dat) 的认证参数和残差。认证值只在预测之后打开。原始实测和检查结果属于练习证据，随包小例可以离线运行。
