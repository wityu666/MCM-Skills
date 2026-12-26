# 局部稳定性如何检验

先写清正在比较的对象。连续状态变化与离散一步更新对应不同矩阵。使用前需确认自治系统、局部连续可微、候选平衡点和时间单位。只有总量轨迹时，可先看同一初态和外部条件下的最大偏离、恢复时间、恢复后偏差，给出观察期与不恢复判据。

| 对象 | 平衡残差 | 待检矩阵 | 严格稳定条件 |
|---|---|---|---|
| 连续系统 dx/dt = f(x) | f(x*) | 向量场在 x* 处的雅可比 J | 最大特征值实部小于零 |
| 离散映射 x[k+1] = F(x[k]) | F(x*) − x* | 一步映射在 x* 处的导数 D | 最大特征值模小于一 |

严格越出边界的特征值意味着不稳定。仅有临界特征值时，不从一阶线性化确定非线性系统是否稳定。核对连续情形可见 [Harvard 课程的线性化定理](https://hankyang.seas.harvard.edu/OptimalControlEstimation/stability.html)，离散情形可见 [University of Minnesota 的线性化与特征值讲义](https://personal.morris.umn.edu/~mcquarrb/teachingarchive/M4452/Lecture11.pdf)。

## 使用方法

在本技能的 `scripts` 目录调用 [Python 函数](../scripts/local_stability.py) 或 [MATLAB 函数](../scripts/local_stability.m)。参数 residual 由调用者在原方程中独立计算，采用按约定单位缩放后的无穷范数。不要给未核平衡点填零。残差容差和谱边界容差分开设，保留单位。前者控制平衡方程误差，后者控制距稳定边界多近要标为未定。

```python
import numpy as np
from local_stability import local_stability
x = np.zeros(2)
J = np.diag([-1., -5.])
for h in (0.39, 0.40, 0.41):
    D = np.eye(2) + h*J
    r = local_stability(D, time='discrete', residual=np.linalg.norm(D@x-x, np.inf),
                        residual_tol=1e-12, margin_tol=1e-8)
    print(h, r['status'], r['margin'])
```

```matlab
x = [0;0];
J = diag([-1 -5]);
for h = [0.39 0.40 0.41]
    D = eye(2) + h*J;
    r = local_stability(D,'discrete',norm(D*x-x,inf),1e-12,1e-8);
    disp(r.status)
end
```

上例的连续系统在原点局部渐近稳定。前向欧拉一步的第二个特征值为 1 − 5h，在上述三个步长下依次为 −0.95、−1、−1.05。离散检查依次给出稳定、边界未定、不稳定。由数值步长造成的变化要与原系统变化分开。

## 判定界限

- 连续余量用 −max Re λ，离散余量用 1 − max |λ|。正余量在谱边界内。结果仅覆盖给定矩阵，不验证平衡点、导数的来源和结构假设。
- 残差超过给定容差时返回 RESIDUAL_TOO_LARGE。数值异常或特征向量基高度病态时给 INCONCLUSIVE_NUMERICS。余量绝对值不超过用户容差与内部数值警戒线中的较大者时给 INCONCLUSIVE_BOUNDARY。内部警戒线是 32 n ε max(1, ‖A‖∞) κ₂(V)，超过或等于 1/√ε 的特征向量基条件数另行标记。这两项是保守提示，无法提供严格误差界。[LAPACK 非对称特征值问题说明](https://www.netlib.org/lapack/lug/node31.html)
- 核查平衡点是否在可行域，是否有守恒关系带来的冗余方向。比较有限扰动、不同步长和多初态。非正规矩阵可以先增长后衰减。周期轨道、切换或非自治问题不能只看单个时点矩阵。局部线性结论不外推为全局稳定或因果作用。
