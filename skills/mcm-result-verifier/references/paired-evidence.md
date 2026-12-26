# 预测比较如何保护留出期

**由使用者定义独立单位和评分口径。** 在第一次看到终评真值前，写明基准、特征和数据截止时点、预测跨度、损失、选择规则、留出对象和明确的失败动作。已经看过的终评期保留原分数。重做后的结果可以解释失误，下一批没有参与选择的数据才支持新的迁移结论。

## 表格与时间

使用 [Python](../scripts/paired_evidence.py) 的 compare，或 [MATLAB](../scripts/paired_evidence.m) 的 paired_evidence。可按以下顺序制作明细 CSV。两种模型在每行面对同一个样本、信息边界、损失和单位。样本 ID 应来自原始联合键，不能分别排序后再按行号硬配。先外连接查漏，再登记可评分和排除数。

| 列 | 语义 |
|---|---|
| key, unit | 唯一观察键和不可跨验证/测试的组，Python 用非空字符串，MATLAB 用一一对应整数 |
| origin, available, target | 作出预测的时点、实际用到的输入最晚可知时点、目标真值可知时点。均用同一整数时钟，要求 available ≤ origin < target |
| role | validation 或 test。MATLAB 依次为 0 或 1。选择用的验证真值必须不晚于锁定日，测试起点不得早于锁定日 |
| baseline, candidate | 同量纲非负损失。损失差取基准减新方法，正值为改善 |

available 包含训练标签、清洗、缩放、缺失补全、特征选择及阈值拟合所用资料。程序只检查声明的时间和分组。还要独立摸查原数据索引，改动未来行后重放前缀，测试历史预测是否保持不变。按真实跨度做[滚动起点评估](https://otexts.com/fpptr/tscv.html)。

```python
from paired_evidence import compare, read_pairs
report = compare(read_pairs("pairs.csv"), locked_at=120, test_reused=False)
print(report["test"])
```

```matlab
d = [1 11 115 115 120 0 5 4; 2 12 120 119 125 1 3 4];
r = paired_evidence(d,120,false);
disp(r.test.unit_gain)
```

## 读结果

- 原始逐行平均反映大组权重，整组等权反映一个典型组。两者方向相反时，优先给任务指定的权重，说明受益者和最差组。没有测试样本时写 N/A。
- Python 可加 draws、seed 对完整单位重新抽样。若每个单位对应一个等间隔的不同起点，可指定 block_length 进行移动块诊断，并至少比较一个其他长度。根据依赖跨度而非结果显著性选长度。见[时间块重采样说明](https://otexts.com/fpptr/bootstrap.html)。块数不足时不报区间。剧烈漂移、重复人员和相关场次会削弱解释，不能据区间自动宣称显著。
- test_reused 为真时只给描述性对照。MATLAB 版核同一批配对、时间及分组损失，不提供自助区间。评分结果只对声明的损失成立，成本、预算和覆盖率是另外的决策检验。
