# 连续到达与有限处理能力

当流量可分割、从空队列开始、无弃队和回堵、到达率分段线性、服务能力分段常数时，使用反射队列。换成单个柜员服务、批次放行、优先级、封闭下游或有限库容时，先核事件规则和下游接收，再选择其他模型。

记 X(t) 为到达率减服务率的累计积分。队长为 X(t)−min[0,min₀≤ᵤ≤ₜ X(u)]。空闲能力不能储存在系统里。每段先在净率为零处断开，在每个单调子段查排空、达到阈值和端点。阈值为严格大于，刚好回落到阈值的时刻会分开两段。面积除以到达量只在队列全部清空且确有到达时给出，口径为排队等待时间。

[Python](../scripts/fluid_wait.py) 与 [MATLAB](../scripts/fluid_wait.m) 每行依次输入时长、初始到达率、末端到达率、服务能力。例子中的时间为小时，流量为吨/小时。

~~~python
from fluid_wait import fluid_wait
q=fluid_wait([[3,0,0,10],[2,6,6,2],[4,0,0,4]],4)
print(q['peak'],q['last_clear'],q['above'],q['area'],q['mean_wait'])
~~~

~~~matlab
q=fluid_wait([3 0 0 10; 2 6 6 2; 4 0 0 4],4);
disp([q.peak q.last_clear q.above q.area q.mean_wait])
~~~

第 5 小时积压 8 吨，第 7 小时最后一次清空。严格超过 4 吨的区间为 (4,6)。积压面积为 16 吨·小时，12 吨到达货物的平均等待为 4/3 小时。若只算到第 5 小时，仍余 8 吨，不能报完整等待均值。“The backlog exceeds 4 tonnes for two hours and clears by hour 7.”
