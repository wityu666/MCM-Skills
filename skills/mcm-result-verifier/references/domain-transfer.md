# 预测跨领域时，先找最容易失败的那一列

每个候选公式、先验范围、系数、预测长度、发布时间和基准集合都要在看留出结果前确定。按不同批次调过规则时，分开报告每批首次分。要评价单一版本，把它直接应用于另外预留的指标。多个指标来自同一资料库时，说明共享来源和定义，不能把它们算成独立赛事。

## 两层核查

1. 在每个领域内部，用同一份可见名册做[多参考路径检验](all-references.md)。保留计划数、实际发出数、到期且完整的真值数、漏掉的时窗及删区后的分母。全程、末五步、最后一步按同一公式打分。未成熟标签不能批准当年的替换。
2. 在同样的预测长度下，把每个指标的三列 MAE 各放一行。用 [Python](../scripts/domain_transfer.py) 或 [MATLAB](../scripts/domain_transfer.m) 比较该行内的误差比。primary 是对预设第一基准，strongest 的每个单元格都是该行该列所有基准的事后最小值。它只能显示当前方案离强对照有多远，不代表有一种方法能在当年同时选出这些最小值。

例如两个领域的候选全程误差都低于旧方案，第二个领域的尾段却败给另一个基准。最后一行因为缺少连续记录无法评价。这样仍可报告哪些领域改善，不能写成全领域都稳定。

~~~python
from domain_transfer import domain_transfer
from math import nan
p = [[.9, 1., 1.], [7., 9., 8.], [nan]*3]
a = [[1., 1.1, 1.2], [9., 10., 10.], [nan]*3]
b = [[1., 1., 1.1], [8., 8., 9.], [nan]*3]
r = domain_transfer(["climate", "counts", "short"], p, [a, b])
assert (r["scored"], r["planned"]) == (2, 3)
assert r["primary"]["status"] == "INCOMPLETE"
assert r["strongest"]["exceeds"][1, 1] and r["strongest"]["worst_observed"] == 1.125
~~~

~~~matlab
p=[.9 1 1;7 9 8;NaN NaN NaN];
a=[1 1.1 1.2;9 10 10;NaN NaN NaN];
b=[1 1 1.1;8 8 9;NaN NaN NaN];
r=domain_transfer({'climate','counts','short'},p,{a,b});
assert(r.scored==2 && r.planned==3);
assert(strcmp(r.primary.status,'INCOMPLETE'));
assert(r.strongest.exceeds(2,2) && r.strongest.worst_observed==1.125);
~~~

## 输出的含义

- 原单位随领域变化。行内参照的年份、分母、实体、误差定义必须完全一致。传入前核对键和顺序，单凭数值矩阵无法判断行是否对齐。三列依次是全程、尾段、末点。没有共同样本时，所有方法都填一整行 NaN，工具拒绝零散缺格和不一致的名册。
- 参照误差为零时，零比零记录为 zero_tie。候选为正记录为 zero_loss，直接标出退化。均不可用任意极小值代替分母。observed_mean 与 worst_observed 只统计三列均能求比值的行，报告 ratio_domains。零分母、无数据和无法验证的行均不能给出整体通过。
- tolerance 是在正参照误差上的允许相对超额，例如 0.02 代表 2%。within_limit 只表示所有行可核且没有超限。并列、在容忍范围内的退化、严格优胜分别报告。该工具不批准换模，仍要按原决策时点检验成熟标签。
- 对跳变或长平台保留末值，强回归波动保留长短两种均值，持续同向变化保留受限情景。若改了参照再计算限幅，另列新参照本身，避免把参照的收益错记到趋势上。每个新增参数的收益都要在未调过的目标或时窗验证。
