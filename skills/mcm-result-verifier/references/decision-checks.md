# 调查名额与配对变化

在本模块的 `scripts` 目录调用 [Python](../scripts/decision_checks.py) 或 [MATLAB](../scripts/decision_checks.m)。示例为合成输入。先核实分数生成时点、窗口和对象标识，另存无法对齐的明细。指标核算不会替你拟合模型。

## 同分时怎样分配有限名额

每个对象只能入选一次，分数越大越优先。若每次核查花费相同，目标为最大化预计确认数，且分数按同一条件下的真实概率单调排列，取最高的 K 项就是基准。交换任何已选低概率项与未选高概率项都不会降低期望。相关性不会改变边际期望之和，若核查能改变其余对象的价值，则需另建顺序决策模型。

```python
from decision_checks import review_bounds
r = review_bounds([3, 2, 2, 2, 1], [None, 1, None, 0, 1], 2)
print(r['extreme_yield_bounds'], r['expected_yield_bounds'])
```

```matlab
r = decision_checks('review',[3 NaN; 2 1; 2 NaN; 2 0; 1 1],2);
disp(r.extreme_yield_bounds)
disp(r.expected_yield_bounds)
```

最高分记录没有结案。余下一个名额在三条并列记录中均匀抽取。若把所有未知状态视为可取任一真值，可能确认的实际条数最少 0、最多 2。固定均匀打破并列后，对随机选择取期望，确认数下界为 1/3，上界为 5/3。两组界限都不是置信区间。

- 输入评分和实际状态一一对应，状态为 1、0 或未知。按原精度精确同分，若需分档，在看结案结果前声明。参考值 random_known_hits 为从全部 N 项等概率抽 K 项时，已知阳性条数的期望。未核实和未处理都须保留未知。
- 没有名额时先报按 K 变化的范围。K 为零时精确率未定义。只有已核样本的命中率容易受选择性核验影响，避免把它写成全体预测表现。
- 条目成本不等时，优先检查背包约束。多资源、组别联动或覆盖重叠时用整数规划并逐条核可行性。只有排序要求时不虚构实际预算。

## 总体趋势与相同对象的变化

将两个等长且不重叠的时间窗编码为 0、1。每行依次提供稳定对象标识、时间窗、分数和、有效样本数。每个对象每窗最多一条记录。缺记录时该行缺席，不能写零分。MATLAB 对象编码用无歧义整数，并保留与文本标识的映射。

```python
from decision_checks import paired_change
r = paired_change([('a',0,1,1), ('a',1,200,100),
                   ('b',0,400,100), ('b',1,5,1)], minimum=1)
print(r['raw_change'], r['unit_change'], r['fixed_change'])
```

```matlab
r = decision_checks('paired',[1 0 1 1;1 1 200 100;2 0 400 100;2 1 5 1],1);
disp([r.raw_change r.unit_change r.fixed_change])
```

两个对象各自都提高了 1 分，但总体均分下降约 1.94 分。原因是后期记录主要来自低分对象。raw_change 使用两窗各自的全部记录。unit_change 只在两窗都满足最低记录数的共同对象中等权平均，fixed_change 改按这些对象的前期记录数加权。没有合格对象时后两项为 None 或 NaN。不要把三者的差直接解释为纯粹的构成效应，筛选范围和权重都可能改变。

若还要判断趋势是否持续，单列每期有效样本与缺期，比较不同窗口和纳入门槛。预测只用向后的信息窗。极少重叠的群体、参与意愿和评价口径改变都可能限制结论。
