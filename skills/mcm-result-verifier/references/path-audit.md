# 成组路径的稳定性复核

在选型、发出和封存之后执行。输入一组固定目标、相同跨度、同一单位的非负损失。先用[时点和绑定检查](forecast-stability.md)排除数据泄漏，再核未发报与未取得真值的键，最后比较候选是否改善。不能用这里的结果回头给同一批测试挑选权重。

建立完整的预计日历。每个观测单元和发出时刻各一行，另列自然月、赛季或其他预先确定的时间段。状态区分未发出、已发但无可用配对真值、已评分。只有最后一种有两个损失。真实零损失保留，未出数或无真值时两个损失都留缺。不能因为候选较差就排除某个键。

在本技能的 scripts 目录运行 [Python](../scripts/path_audit.py) 或 [MATLAB](../scripts/path_audit.m)。

~~~python
from path_audit import audit_paths
plan=[(s,t,'early' if t<4 else 'late') for s in ['X','Y'] for t in range(8)]
scores=[(s,t,'scored',5. if t<4 else 1.,2.) for s,t,_ in plan]
z=audit_paths(plan,scores,horizon=2,stride=1)
print(z['status'],z['summary'],z['checks']['omit_block']['minimum'])
~~~

~~~matlab
[u,t]=ndgrid(1:2,0:7);
p=[u(:) t(:) 1+(t(:)>=4)];
r=[p(:,1:2) 2*ones(16,1) 5-4*(t(:)>=4) 2*ones(16,1)];
z=path_audit(p,r,2,1);
disp(z.status)
disp(z.minimum)
~~~

示例中，基准减候选的总平均改善为 1，去掉早期只剩 −1。因此结论为 SENSITIVE。用每个对象自身的平均值再求对象等权均值，另算所有行等权。逐个删对象、逐段删时间，按原始日历上的发出序号模 ceil(跨度/步距) 分组。每组内部的目标时间窗不重叠，不同组仍可能重叠。缺失一行不会把后续起点挪向另一个分组。

- Python 的 plan 为 (对象,起点,时间段) 元组列表，records 为 (对象,起点,状态,基准损失,候选损失)。对象、时间段用非空字符串。状态为 unissued、unscored 或 scored。未评分损失用 None。时间为同一时钟的整数刻度，例如每天发出一次，跨度 48 小时，则 horizon=48、stride=24。
- MATLAB 用正整数表示对象和时间段，状态按上述次序用 0、1、2，缺失为 NaN。coverage 每行依次为对象、计划、已发、已评分、未发、无真值、平均差。删组与错位分组表每行是标识、行数、对象数、对象等权差、行等权差。minimum 依次给删对象、删时间段和分组的最小对象等权差。
- 没有评分为 NO_SCORE。缺失整个组、单个维度不足以删除、一个子集没有覆盖所有应在场的对象时为 INCOMPLETE_SUPPORT，相关最小值留缺。换权重后没有共同正收益为 NO_SHARED_MEAN_GAIN。删组或错位后无法保留优势为 SENSITIVE。总量有优势仍有受损对象为 SOME_UNITS_WORSE。其余为 DESCRIPTIVE_GAIN，也只表示在可比较样本内改善。小组分母、缺失原因、依赖结构和最差对象仍需另行说明。
