# 谁和谁相同，谁又会被报告为相同

把概率空间写到比较次数之前。人、采集记录、编码、随机一对、群体、单次报告与多次检索各有分母。先定分辨率和“相等”判据。相似度过阈值一般不满足传递性，不能未经说明就当成等价分类。给定重复对象、亲缘或批次依赖时先改联合分布。

## 全体是否出现重复

对 n 个独立同分布、取值概率为 pᵢ 的类别样本，令 X 为相同类别的无序对数，Sᵣ=Σpᵢʳ。每对的概率为 S₂。取两个不同的配对时，若共用一个对象，两次都相同的概率为 S₃，若没有共同对象则为 S₂²。因此

- E[X]=C(n,2)S₂=λ。
- E[X²]=λ+6C(n,3)S₃+6C(n,4)S₂²。第一组交叉项在三个对象中选两条不同的边并计顺序，第二组按四个对象的三种拆法再计顺序。
- 对 X 与事件指示量应用柯西不等式，λ>0 时 λ²/E[X²]≤P(X>0)≤min(λ,1)。没有整数对或 λ=0 时单列。仅有所有人对的边际上界时，仍可将上界相加取并集界。

取 (1/2,1/2) 或 (2/3,1/6,1/6)，成对概率都是 1/2。三次抽取全异概率分别为 0 和 1/9。可运行 [Python](../scripts/distinct_bounds.py) 或 [MATLAB](../scripts/distinct_bounds.m)。有限小支持使用递推选项，大支持只算矩。极小事件直接读 collision 端点，别从浮点数 1 倒减。均匀 M 类时另算从 j=0 到 n−1 的 log1p(−j/M) 之和，超过 M 人时必有重复。

~~~python
from distinct_bounds import distinct_bounds
s = distinct_bounds(3, [2/3, 1/6, 1/6], exact=True)
print(s["distinct"], s["distinct_recursion"])
~~~

## 误报、条件错误与检索

[Python](../scripts/report_odds.py) 的 `report_odds(q,a,b,s,p,comparisons=k,independent=False)` 支持上述位置参数与两个可选关键字。[MATLAB](../scripts/report_odds.m) 顺序相同。q 表示异源时观察特征一致，a 和 b 是在异源下分别给定一致和不一致的阳性概率，s 是真来源检出率，p 是单个事前确定对象为真来源的概率。异源的阳性概率 f=qa+(1−q)b，异源误报赔率为 f/(1−f)，阳性后错误赔率为 (1−p)f/(ps)。赔率分母为零时区分无穷与未定义。不得从单一异源比对频率倒推个体结论。

k 个异源比较的误报率都为 f 时，至少一次误报的概率介于 f 和 min(kf,1) 之间。只有独立假设得到支持，才另算 −expm1(k·log1p(−f))。若每次机会不同，改用逐项并集界。搜索之后按最高分入选，须写出选择和报告过程并单独核验。不要把检索的概率填入预指定对象的后验式。

**可证伪的检验。** 若模型通过改变搜索次数拟合了“至少 k 项一致”的频率，保持这个次数不动，预测“恰好 k 项”的频率。相邻两个阈值的尾概率之差才是恰好一致的概率。另一设备或另一人群也要固定参数再测。两者差异超出计量误差时收窄结论，指出需要分层估计的测量过程。

基础计数可查 [MIT 14.30 第三讲](https://ocw.mit.edu/courses/14-30-introduction-to-statistical-methods-in-economics-spring-2009/9c89201451ee315f78f75d1dcdfef47e_MIT14_30s09_lec03.pdf#page=4)。条件概率的解释见 [FSR 指南第 3.2 节](https://assets.publishing.service.gov.uk/media/69c10967ed813d0d8b690c8a/FSR-GUI-0004_Guidance_-_Publication_document_-_Issue_2.pdf#page=15)。本例只作概率建模训练。
