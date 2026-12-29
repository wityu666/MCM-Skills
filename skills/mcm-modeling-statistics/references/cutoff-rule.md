# 分数阈值与复核名额

一批对象各有一个决策前可见的固定分数和经独立核定的二元结局。目标是以同一阈值控制每批送审数量，在验证批最小化误报成本乘误报数加漏报成本乘漏报数。先声明阈值集合、名额、同分规则和两种代价。不要把实际测试时超额的部分悄悄删去。存在跨时点冷却、重复告警或同一事件多个机会时，另用[事件匹配](../../mcm-result-verifier/references/event-alerts.md)。

[Python](../scripts/cutoff_rule.py) 与 [MATLAB](../scripts/cutoff_rule.m) 默认演示按大于等于处理。损失并列优先人数较少者，仍并列取阈值较高者。没有可行规则就保留 NO_FEASIBLE_RULE，不能拿测试标签再选。

~~~python
from cutoff_rule import select_cutoff, check_cutoff
v = select_cutoff([(8,1),(4,1),(4,0),(1,1)],[8,4,1],cap=3,fp_cost=1,fn_cost=3)
if v['policy'] is not None:
    print(check_cutoff([(9,1),(9,0),(4,1),(5,0),(2,1)],**v['policy']))
~~~

~~~matlab
v=cutoff_rule('select',[8 1;4 1;4 0;1 1],[8 4 1],3,1,3,true);
if strcmp(v.status,'LOCKED')
    r=cutoff_rule('check',[9 1;9 0;4 1;5 0;2 1],v.cutoff,3,1,3,true);
    disp(r.values)
end
~~~

验证批选择 4。新批送审 4 人，超额 1 人。命中 2、误报 2、漏报 1，总损失 5。没有送审人时精确率留缺，没有真实正类时召回率留缺。只有在事前约定硬上限和同分处置时，才另测截断策略。“The locked rule selected four people for three places. One extra review would be needed.”
