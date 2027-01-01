# 预测是否有足够证据替换当前方案

实施时先把真实预测写下，待真值全部到期再比较。对同一测量、单位、业务边界和 h 步，给原方案、候选和预先声明的全部参考同一批对象，不能看到哪些对象有未来真值才加入。可用[九个年度参考](../../mcm-modeling-time-series/references/strong-references.md)和一个旧方案。若已有预算限制，验证的是已执行限制的完整方法。

**把要发布的预测和历史结果分开。** 用 [guarded_issue.py](../scripts/guarded_issue.py) 或 [guarded_issue.m](../scripts/guarded_issue.m) 传入如下四部分。

1. 按顺序填写参考，首位是未获准更改时的回退方案。固定一个挑战者。不允许用事后误差最小的参考作回退方案。
2. 之前实际发出的完整名册 plan。每条为单位、组、起点、预定最后一个验证标签的可知时刻。尚未成熟的列为 pending。已到期而观测不全时保留键，暂不传完整记录，不准缩短跨度或补零。
3. 可用的成熟记录。包含单位、组、起点、特征最后可用时刻、真实最后标签发布时间、h 个真值和同键各路径。要求实际最晚标签不早于计划时刻，至迟在本轮起点前可见。校验重复、跨组、时间、覆盖和重叠标签。对跨组变化须先对齐口径，无法一致时保留回退并标出原因。
4. 当前行只许有单位、组、特征可用时间和要发出的各路径。无回退路径或已有当前真值时拒绝输入。某对手缺失使整批保留回退方案，不能让选择性缺失看起来有利。MATLAB 以整张矩阵传一个方法，部分单位缺测时请标该方法本轮无法完整发出，不能填零。名称不证明模型程序没变，调用者要留存配置和发出记录。

内部按[全部强参考](all-references.md)各核一次。PASS 要求同一候选在全程、末段、末点同时满足改进条件及删除起点、对象和地区后的检验，至少三个互不重叠起点。UNSCORED 和 RETAIN 都保留第一参考。前者缺证，后者有可评路径但未达到全部要求。它们都不能解释成两个方案精度相同。给每个过去起点重演当时的决定，再用完全靠后的时段评估整套选择策略。

## 六步例子

每隔 6 期存一次，有一个还没到期。挑战者误差 1.5 小于旧方案 4，却大于强参考 1，应继续发出旧方案。删掉一个成熟记录但保留计划会显示 UNSCORED。在本技能 scripts 目录运行。

~~~python
from guarded_issue import guarded_issue
plan = [(u,u,t,t+6) for t in (0,6,12,18,24) for u in "ABC"]
paths = {"old":[4.]*6, "strong":[1.]*6, "new":[1.5]*6}
past = [dict(unit=u,region=g,origin=t,available=t,released=r,actual=[0.]*6,forecasts=paths)
        for u,g,t,r in plan if r<=25]
now = [dict(unit=u,region=u,available=25,forecasts=paths) for u in "ABC"]
args = dict(plan=plan,current=now,candidate="new",references=["old","strong"],origin=25,horizon=6)
x = guarded_issue(past,**args)
assert x["choice"]=="old" and x["status"]=="RETAIN" and x["pending"]==3
assert x["audit"]["failed_against"]==["strong"]
assert guarded_issue(past[:-1],**args)["status"]=="UNSCORED"
~~~

~~~matlab
units=repmat((1:3)',4,1); t=kron((0:6:18)',ones(3,1));
clock=[units units t t t+6]; y=zeros(12,6);
plan=[clock(:,[1 2 3 5]);1 1 24 30;2 2 24 30;3 3 24 30];
paths={y+4,y+1,y+1.5}; names={'old','strong','new'};
now=[(1:3)' (1:3)' 25*ones(3,1)]; p={4*ones(3,6),ones(3,6),1.5*ones(3,6)};
a=guarded_issue(clock,y,paths,names,plan,now,p,6,25);
assert(strcmp(a.choice,'old') && strcmp(a.status,'RETAIN') && a.pending==3);
assert(isequal(a.audit.failed_against,{'strong'}));
b=guarded_issue(clock,y,paths,names,[plan;4 4 19 25],now,p,6,25);
assert(strcmp(b.status,'UNSCORED'));
~~~

观察新领域能否复用时，先独立保留各领域损失。相同档案中另一列或另一次切分应明确说明。分别给出等领域、等指标、等起点结果和最差值，零误差分母记 N/A。只要删除一个重要来源便翻转结论，就不能给出无条件替换建议。
