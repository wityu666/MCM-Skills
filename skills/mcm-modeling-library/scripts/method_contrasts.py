"""Produce concrete tests after, and separate from, the two readings.

This module never sees a reference answer. It maps candidate IDs to checks
of assumptions and changes of the requested quantity, not to an accepted
method. Keep the full original order, including vetoes and absent choices.
"""

# Methods in the same family can answer very different questions. A pair
# carries no direction of preference. Check the requested output and one
# miniature example before selecting a route.
PAIRS = (
    (
        "num-finite-difference",
        "num-quadrature",
        "求变化率还是累计量？把采样间隔加倍，前者除以间隔，后者乘以间隔。再用常数序列核单位。",
    ),
    (
        "num-spline",
        "num-piecewise-linear",
        "节点两侧导数是否必须相接？三点折线可以逐段过点，但在转角两边斜率不同。再查端点条件。",
    ),
    (
        "sig-dft-fft",
        "sig-hilbert-analytic",
        "整段有哪些频率与逐时相位怎样变化是两个输出。用单个窄带扫频测试瞬时频率，在幅度接近零时保留不可判区。",
    ),
    (
        "mech-steady-bar",
        "mech-heat-diffusion-cn",
        "是否已稳态？两端同温、初态有峰时，瞬态会衰减。稳定热源下须核内点极值、界面热流与端点收支。",
    ),
    (
        "mech-linear-compartments",
        "mech-logistic-growth",
        "总量变化来自外部输入和转移，还是单位存量的增长受剩余容量限制？关闭输入并把初态翻倍，看增长率是否仍能成比例。",
    ),
    (
        "mech-ode-ivp",
        "mech-weak-sindy",
        "方程与系数已经给定，还是要从噪声轨迹识别方程？后者先核候选函数独立性与窗口边界，再用未见轨迹验证。",
    ),
    (
        "mech-ode-ivp",
        "ctrl-kalman-linear",
        "是否每次收到带误差的新观测就要修正隐状态？把测量方差调大，检查更新是否向先验靠近。",
    ),
    (
        "sim-brownian",
        "ctrl-kalman-linear",
        "要算给定扩散规律下的越界机会，还是观测后的条件状态与协方差？检验无新观测时的递推。",
    ),
    (
        "sim-fluid-wait",
        "sim-merge-queue",
        "一条连续净流与多股流共用接纳量的可行域不同。令两股流同时饱和，比较各自服务之和会不会超过出口。",
    ),
    (
        "sim-mm1",
        "sim-finite-source",
        "排队中的来源能再次发出请求吗？把全部设备都送修后，有限来源系统的新故障到达率应为零。",
    ),
    (
        "disc-knapsack",
        "disc-matching",
        "一个总预算和双方不能重复使用各约束什么？让两个高分项目争用同一人，检查是否还允许同时选择。",
    ),
    (
        "opt-milp",
        "disc-matching",
        "若只需两侧逐个不重用，先建二部指派。再加启用费、共享预算或跨期联动，看指派约束是否足够。",
    ),
    (
        "disc-flow",
        "disc-time-expanded-flow",
        "同一条边的总容量能否跨时间积攒？在最后班次后才到达的货物，不能换乘已经出发的班次。",
    ),
    (
        "disc-flow",
        "disc-mincost-flow",
        "求最大送达量还是满足指定流量后的最低费用？用容量相同、单价不同的两条路检查最优性。",
    ),
    (
        "disc-dijkstra",
        "disc-bellman-ford",
        "存在负净费用时先查负环是否从起点可达且能到终点。再比较首次取出终点与后续松弛的费用。",
    ),
    (
        "disc-floyd",
        "disc-bellman-ford",
        "要全部点对还是指定起终点？一条负边不等于无界。对负环另核可达方向和可重复性。",
    ),
    (
        "disc-ordered-schedule",
        "ctrl-local-menu",
        "当前动作是否改变下个位置的可行集？把后续动作固定，检查前一档是否会改变最早开工时间或后续收益。",
    ),
    (
        "game-shapley",
        "game-nash-bargaining",
        "按每种进入顺序的新增贡献分配，还是相对谈判破裂点选择可行效用？只改变破裂点，观察哪个答案应改变。",
    ),
    (
        "game-nash",
        "game-stackelberg",
        "另一方行动前是否已看到不可撤销的承诺？列出逐项最优反应，再检查平局规则与单方偏离。",
    ),
    (
        "inverse-rank-support",
        "inverse-vote-replay",
        "名次可行的排列数与给定票数下重算淘汰结果是两个问题。前者列出可行解，后者冻结同一名单、票数和规则。",
    ),
    (
        "ml-probability-calibration",
        "stat-capacity-cutoff",
        "概率是否可靠与哪些对象应复查需要分别验收。保持预测分数不变，只调整名额与漏报代价，看决策门槛如何变化。",
    ),
    (
        "stat-logit",
        "stat-capacity-cutoff",
        "若分数和标签已给，先逐一核对可用阈值、容量、同分与两类误判代价。重新训练概率模型需要另有预测目标。",
    ),
    (
        "stat-choice-logit",
        "stat-bradley-terry",
        "是两两对阵估计相对实力，还是在一组可选对象中选择一项？加入第三个合格对象，核对所求概率的分母。",
    ),
    (
        "stat-poisson",
        "stat-negative-binomial",
        "先按不同暴露量统一均值。若同条件下方差还多出均值平方项，比较过离散参数趋零时两种分布是否相合。",
    ),
    (
        "stat-risk-set",
        "stat-competing-incidence",
        "退出是否永久阻止目标发生？把一个退出者分别按失访与竞争事件处理，检验生存、各事件累计发生概率之和。",
    ),
    (
        "stat-stratified-share",
        "stat-bootstrap",
        "先确定各层被抽中的概率和总体权重。整层普查时层内抽样误差应为零，之后再考虑是否重抽及其单位。",
    ),
    (
        "stat-panel-fixed-effects",
        "ts-calendar-paths",
        "同一单位去除固定差异后的效应与未来时点数值需要不同证据。删去日期标签，检查哪项仍可识别。",
    ),
    (
        "eval-pca",
        "eval-factor-analysis",
        "保留总方差与提取共同变异是不同目标。向一列添加独立测量噪声，比较两个解释该列独有方差的方式。",
    ),
    (
        "ts-vecm",
        "ts-cointegration",
        "先检验水平序列与长期组合，再看是否需要联合给出短期调整速度和路径。平稳组合本身不提供逐步预报。",
    ),
    (
        "ts-arima",
        "ts-garch",
        "估计条件均值还是条件方差？把上期冲击变号，居中的平方冲击不变，线性均值项未必不变。",
    ),
    (
        "ts-moving-average",
        "ts-seasonal-naive",
        "是上一周期同一相位，还是最近若干步的均值？用尖峰只落在固定钟点的序列检查。",
    ),
    (
        "stat-pls",
        "eval-pca",
        "把响应列乱序并保持特征矩阵不变。只追求解释特征方差的方向不应改变，为预测响应而构造的方向通常会变。",
    ),
    (
        "stat-ridge",
        "stat-lasso",
        "让一个自变量与剩余误差的内积很小，分别看斜率被连续压小还是恰好变为零。先核标准化和截距项。",
    ),
    (
        "stat-wls",
        "stat-ols",
        "重复一处高噪声测量，并把它的已知标准差加倍。逆方差权重变为四分之一，每行等权的直线不会据此减权。",
    ),
    (
        "stat-mixed-effects",
        "stat-panel-fixed-effects",
        "把某组观测缩到一行，追问是否要为从未出现过的组估计偏移。先区分固定组常数、总体分布与组外预测。",
    ),
    (
        "stat-logit",
        "ml-probability-calibration",
        "若原打分器完全锁定，检查是否只允许学习分数到概率的变换。另用未参与换算的一批记录验证可靠性。",
    ),
    (
        "ml-hierarchical-clustering",
        "ml-kmeans",
        "给定三点，要求改变群数后仍保留前一步的嵌套关系。重新分配到最近中心不能保证嵌套，合并树则须注明链接准则。",
    ),
    (
        "ml-gaussian-mixture",
        "ml-kmeans",
        "同一位置附近的两群方差相差十倍。比较按距离给出的唯一标签和按混合占比、协方差计算的后验概率。",
    ),
    (
        "ml-dbscan",
        "ml-kmeans",
        "在紧密点群外增加一个孤立点。题意允许将它留作噪声吗？再看半径和最少邻居数的定义是否包括自身。",
    ),
    (
        "sig-otsu",
        "ml-decision-tree",
        "固定灰度直方图，交换像素的人工类别标注。按灰度类内方差切分不依赖标注，监督分类的切分可能改变。",
    ),
    (
        "opt-qp",
        "opt-milp",
        "允许一个动作取半份，再把偏差翻倍。二次损失变为四倍，开关费用仍由是否启用决定。若两种条件都在，核混合整数二次模型。",
    ),
    (
        "disc-mst",
        "disc-dijkstra",
        "把起终点外的一个顶点用昂贵边接上。全图铺设成本必须计入这条边，原起终点的最短路可能完全不变。",
    ),
    (
        "disc-knapsack",
        "disc-dp",
        "先写可行域。固定容量下的独立整件选择可以用动态规划求解。若当期行动改变下一期容量或收益，须再定义跨期状态。",
    ),
    (
        "opt-minimax-regret",
        "opt-scenario-cvar",
        "给每个情景所有行动加同一笔损失，各情景增量可以不同。相对该情景最优行动的后悔值不变，绝对损失的尾部一般会变。",
    ),
    (
        "sim-events",
        "sim-station-chain",
        "保持平均到达率相同，把半数需求移到最初几分钟。稳态公式无法描述该次峰值积压，事件回放还需追到最后一位离开。",
    ),
    (
        "sim-finite-source",
        "sim-finite-capacity",
        "检查故障源全部排队时还能否发出新请求。有限源会减少到达强度，有限空间则要记录被拒绝的外来请求。",
    ),
    (
        "num-bisection",
        "num-newton-root",
        "在区间中点令导数接近零。检查两端连续异号条件和每次迭代是否仍在允许区间内。",
    ),
    (
        "num-spline",
        "num-finite-difference",
        "只改变远端斜率条件，比较中心点的运动估计。局部差分不依赖远端，但整条分段三次曲线可能随之改变。",
    ),
    (
        "mech-ode-ivp",
        "mech-heat-diffusion-cn",
        "保持中心初值不变而提高相邻网格的温度。若传热速率随空间曲率改变，应保留空间离散和边界条件，不能只用单点状态。",
    ),
    (
        "ts-var",
        "ts-vecm",
        "分别扰动共同趋势和长期组合的偏差。若只需在后者偏离时修正增长，须验证协整秩、调整项和联合预测的还原。",
    ),
    (
        "ts-path-forecast",
        "ts-calendar-paths",
        "将同一天的工作日和周末标识互换。验证按小时和按星期对齐的预测如何变化，再分别检查全窗误差和最高负荷。",
    ),
    (
        "ts-arma",
        "ts-garch",
        "询问的是下一步水平还是下一步离散程度？固定条件方差，只把上次新息反号。均值中的线性项会变，平方项不变。",
    ),
    (
        "ts-sarima",
        "ts-seasonal-naive",
        "同相位末值相同时，替换最近一项差分或季节新息。若预报随它变化，先预测差分，再用起点可见的季节锚恢复水平。",
    ),
    (
        "ts-ets",
        "ts-seasonal-naive",
        "改变某一期观测后，核对水平、趋势和当期季节量是否共同更新。只重放上一周期不会同时更新这些状态。",
    ),
    (
        "ts-vecm",
        "ts-arima",
        "保持各序列近期差分不变，只移动长期组合的偏差。若这个量还要改变下一期增量，分别预测单列就会遗漏调整。",
    ),
)
TESTS = {frozenset((a, b)): s for a, b, s in PAIRS}


def shortlist_checks(order):
    """Compare the top candidate with other active candidates. Never re-rank."""
    reviewed = [
        (i, x["card_id"])
        for i, x in enumerate(order[:5], 1)
        if x.get("role") in {"candidate", "baseline", "integer_dispatch"}
        and x.get("disposition") in {"CONDITIONAL", "REVIEW"}
        and not x.get("failed")
    ]
    if not reviewed or reviewed[0][0] != 1:
        return []
    key = reviewed[0][1]
    checks = []
    for position, other in reviewed[1:]:
        prompt = TESTS.get(frozenset((key, other)))
        if prompt:
            checks.append(dict(first=key, alternative=other, position=position, check=prompt))
    return checks


def next_checks(row):
    """Read only the structured reconciliation result. Do not merge lists."""
    status = row["status"]
    auto = row["screen_order"]
    independent = [r["card_id"] for r in row["reader_order"]]
    if status == "ROLE_CONFLICT":
        return [
            "回到最后的动作和交付对象。若只核算旧值，冻结方案与分母。若只成文，沿用核准结论。另求新值时另列计算任务。"
        ]
    if status == "NO_NEW_WORK":
        return ["逐项核对上游数值、时段、单位和读者限制，禁止擅改原方案。"]
    if status in {"RECHECK_SCOPE", "RECHECK_CONDITIONS"}:
        return ["先处理否决、未核的机理或未拆的交付项。不以下一候选替代被拒绝的提名。"]
    if not independent:
        return ["缺独立判断，先补充目标、关系与反例。"]
    if not auto:
        return ["先验证独立关系能否用现有输入计算，再与简单基准比较。保留初筛漏项。"]
    if independent[0] == auto[0]:
        return ["两个首选相同。先改变一项关键前提，核查答案变动是否符合数学关系。"]
    # Prefer a concrete discriminator between first choices. A primary list
    # may contain another legitimate baseline and still miss the requested output.
    pair = frozenset((auto[0], independent[0]))
    if pair in TESTS:
        return [TESTS[pair]]
    return ["把两个方法放在同一小例上。逐项核对输出对象、单位、前提和反例，说明哪个能直接完成请求。"]


def contrast(records):
    """Compare two explicitly identified outputs. No task names inferred from text."""
    if not isinstance(records, (list, tuple)) or len(records) != 2:
        raise ValueError("Provide exactly two reconciled items for a change of conditions")
    a, b = records
    if a["task_id"] == b["task_id"]:
        raise ValueError("Compare distinct tasks")

    def first(x, k):
        p = x[k]
        return (p[0] if k == "screen_order" else p[0]["card_id"]) if p else None

    u, v = (first(t, "reader_order") for t in records)
    x, y = (first(t, "screen_order") for t in records)
    status = "COMPARE"
    if any(
        t["status"] in {"ROLE_CONFLICT", "RECHECK_SCOPE", "RECHECK_CONDITIONS", "NO_NEW_WORK"}
        for t in records
    ):
        status = "RECHECK_SCOPE"
    elif not u or not v:
        status = "INSUFFICIENT"
    elif not x or not y:
        status = "SCREEN_INCOMPLETE"
    elif (u == v) != (x == y):
        status = "DISAGREE_ON_CHANGE"

    def toggle(c, d):
        return None if not c or not d else c != d

    # A tie, disagreement or missing reading is not a grade.
    return dict(
        ids=[a["task_id"], b["task_id"]],
        status=status,
        screen_changed=toggle(x, y),
        reader_changed=toggle(u, v),
        same_screen_first=None if not x or not y else x == y,
        bridge=TESTS.get(frozenset((u, v))) if status not in {"RECHECK_SCOPE", "INSUFFICIENT"} else None,
        prompts=[next_checks(t) for t in records],
    )
