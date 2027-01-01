# 允许改变多少，能证明到哪一步

给定事前保留的路径 a、试验路径 b、若干参考 rⱼ 和同一时钟下的约束。只允许 p(λ)=a+λ(b−a)，其中 λ 在 0 与 1 之间。对任意未来真值 y，都有

    abs(p−y) − abs(rⱼ−y) ≤ abs(p−rⱼ)。

取全程平均、末段平均、末点或逐点最大仍然成立。把右侧限制在预设损失预算内，可以给任一可用参考增加多少误差设上限。若允许真值取参考轨迹，取 y=rⱼ 就能达到对应上界。输入中的真实物理约束更强时仍可保守使用该不等式。它无法推出总体误差小、某方案必胜、某置信水平的命中概率，也不能代替[整期验证](../../mcm-result-verifier/references/matured-release.md)。

每一项右侧都是 λ 上的凸分段线性函数，其可行集是区间。求所有区间与 [0,1] 的交集，取能通过浮点回读的最大可行系数。两端都满足的凸约束可沿线段保留。整数、互斥、比率阈值、不同对象共用的总量约束须单独检查。例如按行各自插值时，总量守恒可能丢失。若相互冲突，INCOMPATIBLE 仅说明这条线段上没有可行解。NUMERIC_BOUNDARY 要回到原单位重新验算。不能用任意一条参考顶替硬约束。

Python 以名称指定 path、last_block、endpoint 或 maximum，可省略单个指标。MATLAB 的上限列依次为全程、末段、末点、最大，NaN 表示这一项没有约束。这里用上限的原单位，它与按历史变化倍数填写的 trend_check 接口不同。所有参考必须在发出时可计算，其中包含原方案。在本技能 scripts 目录试以下例子。原方案全为 10、提议全为 18，另有参考全为 14。要求距离原方案至多 2、距离第二参考至多 3，可行系数为 [1/8,1/4]，取 1/4。

~~~python
from trajectory_budget import trajectory_budget
a,b = [10.]*8,[18.]*8
ref = {"current":a, "peer":[14.]*8}
caps = {"current":{"endpoint":2.}, "peer":{"path":3.}}
r = trajectory_budget(a,b,ref,caps,bounds=(0,30))
assert r["status"]=="SCENARIO" and abs(r["fraction"]-.25)<1e-12
assert all(abs(v-12)<1e-12 for v in r["path"])
caps["peer"]["path"] = 1.
assert trajectory_budget(a,b,ref,caps,bounds=(0,30))["status"]=="INCOMPATIBLE"
~~~

~~~matlab
a=10*ones(1,8); b=18*ones(1,8); refs=[a;14*ones(1,8)];
caps=[NaN NaN 2 NaN;3 NaN NaN NaN];
r=trajectory_budget(a,b,refs,caps,[0 30]);
assert(strcmp(r.status,'SCENARIO') && abs(r.fraction-.25)<1e-12);
assert(max(abs(r.path-12))<1e-12);
caps(2,1)=1;
r=trajectory_budget(a,b,refs,caps,[0 30]);
assert(strcmp(r.status,'INCOMPATIBLE'));
~~~

[Python 计算](../scripts/trajectory_budget.py) · [MATLAB 计算](../scripts/trajectory_budget.m)。冻结预算时记录责任人和可以改动的单位，按完整时点回放没有裁剪的提议、预算情景和原方案。把三者分别计分。
