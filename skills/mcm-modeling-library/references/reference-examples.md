# 可运行的参考接口

以下均为合成教学样例。不同方法有不同的数学假设。在当前家族的 `scripts` 目录中执行相应 Python 片段，或只将所需的同名目录加入 MATLAB 路径。仓库根目录可用 `python3 scripts/run_tests.py` 运行 Python 回归。安装后同样可以从包内读取单个函数，无需原资料盘。

## 机理与反演

| 数学问题 | Python | MATLAB | 必查条件 |
|---|---|---|---|
| [局部稳定性](../../mcm-modeling-numerical/references/stability.md) | [local_stability.py](../../mcm-modeling-numerical/scripts/local_stability.py) | [local_stability.m](../../mcm-modeling-numerical/scripts/local_stability.m) | 平衡残差单独给出。区分连续雅可比和离散一步导数。 |
| [行程模板与相邻间隔](decision-kernels.md) | [ordered_schedule.py](../../mcm-modeling-discrete/scripts/ordered_schedule.py) | [ordered_schedule.m](../../mcm-modeling-discrete/scripts/ordered_schedule.m) | 需证明保序与日期平移。 |
| [物件间隙与外轮廓](decision-kernels.md) | [packing_witness.py](../../mcm-modeling-optimization/scripts/packing_witness.py) | [packing_witness.m](../../mcm-modeling-optimization/scripts/packing_witness.m) | 只检查固定坐标。 |
| [统一预约上限](decision-kernels.md) | [reservation_menu.py](../../mcm-modeling-optimization/scripts/reservation_menu.py) | [reservation_menu.m](../../mcm-modeling-optimization/scripts/reservation_menu.m) | 给定状态概率，按实际接待和兜底人数核成本。 |
| [逐期账户](decision-kernels.md) | [calendar_replay.py](../../mcm-modeling-simulation/scripts/calendar_replay.py) | [calendar_replay.m](../../mcm-modeling-simulation/scripts/calendar_replay.m) | 全仓切换，不能用上一报价成交。 |
| [整段预警](decision-kernels.md) | [episode_recall.py](../../mcm-modeling-statistics/scripts/episode_recall.py) | [episode_recall.m](../../mcm-modeling-statistics/scripts/episode_recall.m) | 需要完整的真实事件清单。 |
| [多地区计数与首报](../../mcm-data-researcher/references/panel.md) | [panel_counts.py](../../mcm-data-researcher/scripts/panel_counts.py) | [panel_counts.m](../../mcm-data-researcher/scripts/panel_counts.m) | 对齐范围、重复分母与完整时期。缺报保留未定。 |
| 低维弱形式辨识 | [weak_sindy.py](../../mcm-modeling-mechanisms/scripts/weak_sindy.py) | [weak_sindy.m](../../mcm-modeling-mechanisms/scripts/weak_sindy.m) | 每行一个时间点，每列一个状态或候选项。实际时间严格递增，窗口不跨试验。 |
| 首次截止事件 | [battery_cutoff.py](../../mcm-modeling-mechanisms/scripts/battery_cutoff.py) | [battery_cutoff.m](../../mcm-modeling-mechanisms/scripts/battery_cutoff.m) | 时长秒、电流 A、容量 Ah、SOC 比例。区分负载跳变和右删失。 |
| 单人淘汰的份额可行界 | [share_bounds.py](../../mcm-modeling-inverse/scripts/share_bounds.py) | [share_bounds.m](../../mcm-modeling-inverse/scripts/share_bounds.m) | Python 从 0 编号，MATLAB 从 1 编号。结果是边界与见证，不含总票数。 |

例如两人公开分为 0.6、0.4，第一人被淘汰且合并分至少低 0.1，令未知份额为 v 和 1−v。由 0.6+v+0.1≤0.4+1−v 得 v≤0.35。两条路线应给相同的界。

```python
from share_bounds import share_bounds
print(share_bounds([0.6, 0.4], 0, margin=0.1)["upper"])
```

```matlab
result = share_bounds([0.6, 0.4], 1, 0.1);
disp(result.upper)
```

## 预测与决策

[事件级预警](../../mcm-result-verifier/references/event-alerts.md)和[区间、组成及分类评分](../../mcm-result-verifier/references/forecast-evaluation.md)提供 Python 与 MATLAB 两套入口。预警的阈值选择和同预算随机对照只在 Python 版中提供。固定方案余量和联合整数预测见[决策检查](../../mcm-modeling-optimization/references/decision-checks.md)。

| 数学问题 | Python | MATLAB | 必查条件 |
|---|---|---|---|
| 按发布时间回测 | [forecast_check.py](../../mcm-modeling-time-series/scripts/forecast_check.py) | [forecast_baselines.m](../../mcm-modeling-time-series/scripts/forecast_baselines.m) | 时间步都从 0 开始。MATLAB 对照两个朴素基准。可选推理见 [Chronos-3 指引](../../mcm-modeling-time-series/references/chronos-check.md)。 |
| 联合区间 | [conformal_box.py](../../mcm-modeling-statistics/scripts/conformal_box.py) | [conformal_box.m](../../mcm-modeling-statistics/scripts/conformal_box.m) | 每行一个可交换单元，d 个目标占 d 列。输入正尺度来自训练数据。 |
| 最坏成本 | [robust_box.py](../../mcm-modeling-optimization/scripts/robust_box.py) | [robust_box.m](../../mcm-modeling-optimization/scripts/robust_box.m) | 每行一套已经核可行的方案。最优仅限候选集合。 |
| 离散尾部损失 | [scenario_cvar.py](../../mcm-modeling-optimization/scripts/scenario_cvar.py) | [scenario_cvar.m](../../mcm-modeling-optimization/scripts/scenario_cvar.m) | 列为同一批联合情景，须有概率依据。CVaR 的 α 为置信水平，共形区间的 α 为失覆盖率。 |
| 运输与库存 | [timed_flow.py](../../mcm-modeling-discrete/scripts/timed_flow.py) | [timed_flow.m](../../mcm-modeling-discrete/scripts/timed_flow.m) | 每条弧依次给起点、终点、时滞、出发容量、单位费用。节点与弧编号分别从 0 和 1 开始，时刻均从 0 开始。 |

合成示例给两条可替代路线 A、B。名义成本 5 和 6，联合不确定范围为 [2,8] 和 [5.7,6.3]。若目标是最小化最坏成本，方案 B 的 6.3 低于 A 的 8。若没有联合覆盖依据，结论只在声明的盒内成立。

```python
from robust_box import robust_box
r = robust_box([[1, 0], [0, 1]], [2, 5.7], [8, 6.3])
print(r["worst"], r["minimax_rows"])
```

```matlab
r = robust_box(eye(2), [2, 5.7], [8, 6.3]);
disp(r.worst)
disp(r.minimax_rows)
```

## 整车发运

每条弧可指定单车载荷、按次费用、整数车次上限或逐期上限，最后一项声明是否每车必须满载。允许少装时 7 单位需求可用两车交付。若每车必须装满 4 单位且要求准确交付 7 单位，问题不可行。连续弧的车次用空值表示。若中转仓禁止收货，把此前会在关闭期到货的对应出发容量也设为 0。共享车队还需车辆周转约束。

```python
from timed_flow import timed_flow
plan = timed_flow(2, [(0, 1, 1, 10, 1)], 0, 1, 7, 1, dispatch=[(4, 5, 2, False)])
print(plan["departures"], plan["cost"])
```

```matlab
plan = timed_flow(2, {1,2,1,10,1}, 1, 2, 7, 1, 'intlinprog', 100, {{4,5,2,false}});
disp(plan.departures)
disp(plan.cost)
```

费用为 7 单位货物的运费加 2 次派车费，合计 17。MATLAB 发运表依次为弧编号、出发期、到达期、货量、车次。

## 如何复查

同一题两种语言对照时，先统一行列顺序、缺失规则、单位、符号、索引与容差。多解时比较目标和可行性，允许等价路径不同。没有指定双实现时按当前路线开发。本次 [GNU Octave 兼容性记录](../tests/octave_compatibility.json) 逐文件绑定校验值，MATLAB 和 Optimization Toolbox 的实际运行状态单独记录。

在仓库根目录或安装后 `skills` 的父目录运行下列 MATLAB 命令。函数测试覆盖合成特例，`test_timed_flow` 的 MATLAB 路线需 Optimization Toolbox。使用 GNU Octave 的兼容性测试显式选择 `glpk`，单列记录，不写成 MATLAB 已运行。

```matlab
folders = {'mechanisms','inverse','discrete','statistics','optimization','time-series'};
for j = 1:numel(folders)
    base = fullfile('skills', ['mcm-modeling-', folders{j}]);
    addpath(fullfile(base,'scripts'), fullfile(base,'tests'));
end
test_heat_cn
test_weak_sindy
test_battery_cutoff
test_share_bounds
test_conformal_box
test_robust_box
test_scenario_cvar
test_forecast_baselines
addpath(fullfile('skills','mcm-result-verifier','scripts'),fullfile('skills','mcm-result-verifier','tests'))
test_event_alerts
test_forecast_scores
addpath(fullfile('skills','mcm-modeling-simulation','scripts'),fullfile('skills','mcm-modeling-simulation','tests'))
test_stress_menu
test_check_operations
test_timed_flow('linprog')
```
