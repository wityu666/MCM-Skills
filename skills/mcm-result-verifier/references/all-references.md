# 和所有指定参考逐一比较

一次赢过较弱的基准不能支持替换一套已经可用的流程。在看到分数前锁定共同单位、对象和起点、参考集合、第一个回退方案、最小有用差异、预测长度、冻结时刻，以及哪些缺失会令目标不可评分。为未发、真值未成熟、未来缺测分别建表，不允许按方法单独删掉难例。

[Python](../scripts/path_challenge.py) 和 [MATLAB](../scripts/path_challenge.m) 比较最后一个挑战者与**每一个**固定参考。[原有阶梯检查](long-validation.md)则依次对照先前已经被接受的模型。两个问题可能给出不同结论。若题目要求同时胜过所有指定基准，用前者。

## 最小反例

两组在四个不重叠的时点各发出五步。真实值为 0，老基准总报 4，第二个基准总报 1。新方案前四步全对，末步错 2。新方案全程 MAE 为 0.4，仍输掉与第二个基准的末点比较。

~~~python
from path_challenge import challenge_paths
rows = [dict(unit=u,region=u,origin=t,available=t,released=t+5,actual=[0]*5,
             forecasts=dict(old=[4]*5,recent=[1]*5,trial=[0,0,0,0,2]))
        for t in (0,5,10,15) for u in ('a','b')]
roster = [(r['unit'],r['origin']) for r in rows]
q = challenge_paths(rows,candidate='trial',references=['old','recent'],
                    expected_keys=roster,horizon=5,locked_at=20)
assert q['status']=='RETAIN' and q['choice']=='old' and q['failed_against']==['recent']
assert 'endpoint.gain' in q['comparisons']['recent']['reasons']
~~~

~~~matlab
u=repmat([1;2],4,1);
t=kron((0:5:15)',[1;1]);
c=[u u t t t+5];
y=zeros(8,5);
z=y; z(:,5)=2;
q=path_challenge(c,y,{4+y,1+y,z},{'old','recent','trial'},[u t],5,20);
assert(strcmp(q.status,'RETAIN') && strcmp(q.choice,'old'));
assert(isequal(q.failed_against,{'recent'}));
~~~

## 核对结论

- 先查特征和拟合最晚时间不迟于发出时刻，标签在目标终点或之后公布，且已在评估截止前公布。验证名册要独立保存。示例从行生成名册只为方便演示，真实档案不得从收到的预测倒建名册。
- 时点等权、行等权、单位等权、删任一时点、单位和地区后重算。面板中每个时点都要能承受所需删除。任何一项缺少支持都无法证明优势。全程、最后五期或更短的全部时期、末点均需严格超过容差。每个参考至少三个互不重叠的起点。
- 缺少已登记记录或某个方法整条路径缺失，状态为 UNSCORED，保留第一参考。Python 缺路径用缺键。MATLAB 缺整套方法用 []，单独行缺路径要按名册报告为不可评分，不能填零。重复键、未声明方法、非有限元素、未来信息和跨组换身份应先修正。
- PASS 仅代表当前验证窗口满足条件。下一次发出时必须只用当时已成熟的标签决策，并另行评分新时段。RETAIN 保留第一参考，仍需如实列出候选更好的指标。
