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
)
TESTS = {frozenset((a, b)): s for a, b, s in PAIRS}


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
