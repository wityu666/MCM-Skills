# 先定库存还是可以补救

确认货物是否能结转、满售是否隐藏未登记的需求、后续是否能调货，以及情景出现前知道哪些条件。只有一项预先决定的数量时，才可直接用单期经验分位。多地之间能调拨时要先定共同配置，看到信息后再补救。

## 单期损失

每少一件的边际损失为 u，多一件为 c，二者均须为正。完整需求的累计概率首次达到 u/(u+c) 即可给出一个最优量。题设有档位时，直接枚举原档位的加权损失。经验分位数的线性插值可能离开最优集合。

例如四次等权需求 1、3、9、10，u=3、c=1，取 9 得平均损失 (8+6+0+3)/4=4.25，10 也最优。例程取首个最优支撑点。若要列全部最优值，需按目标域再求并列部分。两个接口的 options 可限制可行菜单，weights 仅在有概率时传入。

~~~python
from single_period import single_period
a = single_period([1,3,9,10],3,1)
b = single_period([1,3,9,10],3,1,options=[2,5,8])
~~~

~~~matlab
a = single_period([1 3 9 10],3,1);
b = single_period([1 3 9 10],3,1,[2 5 8]);
~~~

见 [Python](../scripts/single_period.py) 和 [MATLAB](../scripts/single_period.m)。超出样本的制度、供给和价格变化需要单独检验。

## 有限两阶段补救

以下输入的外层行对应预先选择，列为可完全辨认的情景，单元格列出该情景下各允许补救的总收益。每个值含前期成本一次。不可行用空列表，某个动作禁止用 Python 的 None 或 MATLAB 的 NaN。未知效用不能这样处理。概率未知时不提供概率。

~~~python
from recourse_menu import recourse_menu
a = recourse_menu([[[0,2],[5,5]],[[9],[0,1]]],probabilities=[.25,.75])
~~~

~~~matlab
a = recourse_menu({[0 2],[5 5];9,[0 1]},[.25 .75]);
~~~

第一方案对应收益 2、5，第二方案 9、1。按概率事前期望分别为 4.25 和 3，完全知情的期望为 6，信息价值上限 1.75。两者最大后悔是 7 和 4，若改成后悔准则就选第二项。存在硬性必须满足的状态时，哪怕概率为零也检查可行性。

[Python](../scripts/recourse_menu.py) 对普通整数和有限小数按报告值做有理数计算，编号从零开始。[MATLAB](../scripts/recourse_menu.m) 返回双精度和从一开始的索引，临界并列须按精确值再核。未观察到完整情景时，相同可见历史须共享动作，不可逐格取最大。大实例转为分阶段规划，再用小实例手算核查。见[信息价值的知情上界](https://btdenton.engin.umich.edu/wp-content/uploads/sites/138/2021/05/SteimleA-2021-1.pdf#page=8)。
