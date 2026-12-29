# 分段稳态导热

用于一维稳态、两端定温、侧面绝热、接触连续且每段热导率和截面均匀的杆件。给每段长度 L（m）、热导率与截面积乘积 K（W·m/K）及可正可负的线热源 s（W/m）。Q 是向右的热流率（W）。横向换热、瞬态、接触热阻或集中热源需另写关系。

从段首向前 x，Q(x)=Q₀+sx，T(x)=T₀−x(Q₀+sx/2)/K。令各段左侧已经产生的热功率为 Hᵢ。整杆左端向右的未知热流为

> Q左 = [T左−T右−Σ(Hᵢ+sᵢLᵢ/2)Lᵢ/Kᵢ] / Σ(Lᵢ/Kᵢ)。

对外流出量是左端取负、右端取正。两者相加应等于 ΣsᵢLᵢ。除了端点和全部接头，还要查 0 < −Q₀/s < L 的段内驻点。若整段等温极值不唯一，返回其中一处。

在本技能的 scripts 目录分别运行 [Python](../scripts/steady_bar.py) 或 [MATLAB](../scripts/steady_bar.m)。

~~~python
from steady_bar import steady_bar
a = steady_bar([[1,2,0],[2,2,8],[1,2,0]],0,0)
print(a['left_out'], a['right_out'], a['maximum'])
~~~

~~~matlab
a = steady_bar([1 2 0; 2 2 8; 1 2 0],0,0);
disp([a.left_out a.right_out a.maximum])
~~~

两端各流出 8 W，中心 x=2 m 达 6 °C，接头只有 4 °C。交换左右条件并反转各段可以检查坐标、符号与能量。英文结果句可写 “The hottest point is 2 m from the left end. A check confined to the interfaces misses the peak by 2 °C.”
