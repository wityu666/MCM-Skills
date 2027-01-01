# 计数区间要查谁落在区间外

按时间分开选点预测、校准宽度和最终评价。每一步只能使用当时已发布的记录。只有一个可用于调参的年度时，不能同时宣称完成了独立校准。把未来无记录、当期无报告和真正零报告分开，保留原发出名册。

给出点预测 f、上次已见计数 b 和已成熟真值 y。尺度 s 可预设为 1、√(1+b) 或 1+b。校准残差为 abs(y−f)/s。对 m 个可用校准点取第 k=ceil((m+1)(1−α)) 小的量 q，区间取 [max(0,f−qs), f+qs]。若 k>m，给未校准状态，不能偷偷取已有最大值。可按发行前的 b 分组独立估计。将连续端点转成整数时应声明具体取整规则，不能事后扩大区间再报同一覆盖率。

领域或年份有漂移时这只是经验检验。不能把顺序量本身写成确定覆盖承诺。逐组报告发出、实得、真值低于下界、真值高于上界、宽度与区间评分。对真实值落在下界外的距离和上界外的距离分别加 2/α 倍惩罚。区间越宽越容易覆盖，需与等宽基准同表比较。若高计数组总是落在下界外，先查系统性高估，再决定是否要加宽。还要在相同可评分对象上核总量偏差，不能用全部预测合计减部分实得合计。

从本技能 scripts 目录运行。用 9 个校准对象时 α=0.1，取第 9 个。第一个新对象上年为 8，尺度从 2 变为 3，半宽为 1.5。第二个对象未来缺失，仍在名册。

~~~python
from count_bands import count_bands, score_bands
r = count_bands([2,3,4]*3, [3]*9, [3]*9, [4,7], [8,3])
a,b = r["rows"]
assert (a["rank"],a["lower"],a["upper"]) == (9,2.5,5.5)
s = score_bands([2,None], [(u["lower"],u["upper"]) for u in (a,b)], ["high","low"])
assert s["overall"]["n"] == 2 and s["overall"]["below"] == 1
assert s["overall"]["scored"] == 1 and s["groups"]["low"]["coverage"] is None
~~~

~~~matlab
r=count_bands(repmat([2;3;4],3,1),3*ones(9,1),3*ones(9,1),[4;7],[8;3]);
assert(r.rank(1)==9 && r.lower(1)==2.5 && r.upper(1)==5.5);
s=score_bands([2;NaN],[r.lower r.upper],[1;0],.1);
assert(s.overall.n==2 && s.overall.below==1 && s.overall.scored==1);
~~~

[Python 校准与评估](../scripts/count_bands.py) · [MATLAB 校准](../scripts/count_bands.m) · [MATLAB 评估](../scripts/score_bands.m)。两版计算都需要调用方固定每个分组、标签的可知时间和行的配对。
