# inverse 模型和方法指南


以下内容按模型卡生成；知识等级与实际运行范围分别记录。完整来源和结构化字段见cards.json及编译catalog。


## 局部/实际可识别性与参数剖面


模型ID `inverse-identifiability`　类别 `method`　知识等级 `THEORY_GUIDE_REVIEWED`


区分能拟合、数值稳定和参数可识别


### 输入和适用条件

- 前向F、参数域、观测/噪声、参数尺度
- Jacobian满列秩只支持适当光滑条件下局部可识别，不保证全球唯一
- 置信阈值依统计假设，不能套固定百分比


### 数学核心

- J_ij=partial F_i/partial theta_j；W噪声权；L(theta)损失

- 局部信息候选I=J' W J；小奇异值/零空间表示弱或未识别方向
- 参数剖面L_i(p)=min_(theta_-i) L(theta_i=p,theta_-i)
- F(theta1,theta2)=theta1+theta2只识别和；F(theta)=theta²在theta≠0可局部满秩但全域有±二解

- 无新拟合目标；检查既有目标与参数域/尺度


### 求解和实现

- 校验前向/参数单位
- 独立差分/解析Jacobian并尺度化
- 检查谱/等价解与多初值
- 求相关剖面，记录未识别方向

Python - apis - numpy.linalg.svd
- scipy.optimize.least_squares
- 原创profile循环
- dependencies - NumPy
- SciPy
- implementation_notes - 实现方向；本卡未有独立运行复现证据。

MATLAB - apis - svd
- lsqnonlin
- 原创profile
- dependencies - MATLAB
- Optimization Toolbox(可选)
- implementation_notes - 实现方向；本卡未有独立运行复现证据。


### 验证和回退

Baseline 两个参数只以和进入观察，零空间(1,-1)可手核

- - check 结构反例
- method 代入多个同和参数
- expected 观测完全相同
- - check 局部/全球区别
- method theta²的±二解
- expected 不把局部rank冒充全球唯一
- - check 实际识别
- method 噪声/采样/参数尺度变化及剖面
- expected 报告可信区间或集合

- 直接求逆信息阵忽略病态
- 参数尺度让rank阈值误导
- 剖面只取一次局部解

- 合并/固定不可识别参数
- 设计新增观测，保留多解


### 来源边界

- - title Per Christian Hansen Regularization Tools 4.1 原作者报告
- url https://www.imm.dtu.dk/~pcha/Regutools/RTv4manual.pdf
- checked_at 2026-10-04
- evidence verified_primary
- checked_scope 已打开作者128页报告并读病态、正则化定义与相关目录；卡中公式/手核独立验算，不称整报告所有变体已读
- - title SciPy least_squares 官方本机文档
- url https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html
- checked_at 2026-10-04
- evidence verified_primary
- checked_scope 已读本机SciPy 1.15.3文档；网页未读取，路径/hash留local_primary_source_checks.json


## 带界非线性校准与Gaussian MAP组件


模型ID `inverse-nonlinear-calibration`　类别 `method`　知识等级 `REFERENCE_IMPL_TESTED`


从观测反推有定义域的前向模型参数。随包测试范围为[可分离有界回归](profile-calibration.md)和[三次有理响应](rational-calibration.md)。MAP 和任意方程的通用实现需另行验证。


### 输入和适用条件

- F(theta)、观测/噪声、参数界、初值/先验及留出
- 噪声/观测结构有依据；F输出与数据同单位
- 局部优化不证明参数唯一或全局最优
- MAP仅在明确似然/先验时称MAP


### 数学核心

- r_i=(F_i(theta)-y_i)/sigma_i；theta参数；Sigma噪声协方差

- 基础min_(lb<=theta<=ub) .5 sum_i rho(r_i²)
- Gaussian prior theta~N(mu0,C0)时加.5||C0^(-1/2)(theta-mu0)||²；相关噪声用Sigma白化
- 线性Gaussian时与适当Tikhonov同类，统计Bayesian泛类由statistics引用

- 参数界、正值/对数域和loss必须声明


### 求解和实现

- 确认观察/误差和参数单位
- 冻结界、loss/先验及切分
- 用审阅最小二乘方法/多初值校准
- 独立前向、梯度、剖面和留出核验

随包 Python 文件为 profile_calibration.py、rational_calibration.py。单形状模型用 NumPy，有理式另用 SciPy。两者均需独立留出后再判断泛化。

MATLAB 对应文件为 profile_calibration.m、rational_calibration.m、support_gaps.m。工具箱中的 lsqnonlin 和 lsqcurvefit 可作可选对照。实际执行记录与兼容运行记录分列。


### 验证和回退

Baseline 一参数F(theta)=2theta、sigma=1的有界LS可手解

- - check 解析特例
- method 手解线性/一参数模型
- expected 符合界与驻点
- - check 前向/雅可比
- method 独立重算F与有限差分导数
- expected 无错单位/索引
- - check 泛化/先验
- method 留出/多初值/先验扰动
- expected 报告多解与先验依赖

- 目标项断行遗漏
- 分母/对数域错
- 残差小但不可识别
- 鲁棒loss未解释

- 固定有依据参数
- 减少自由度/报告可行集合


### 来源边界

- - title SciPy least_squares 官方本机文档
- url https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html
- checked_at 2026-10-04
- evidence verified_primary
- checked_scope 已读本机SciPy 1.15.3文档；网页未读取，路径/hash留local_primary_source_checks.json
- - title Per Christian Hansen Regularization Tools 4.1 原作者报告
- url https://www.imm.dtu.dk/~pcha/Regutools/RTv4manual.pdf
- checked_at 2026-10-04
- evidence verified_primary
- checked_scope 已打开作者128页报告并读病态、正则化定义与相关目录；卡中公式/手核独立验算，不称整报告所有变体已读


## Tikhonov二次正则化逆问题


模型ID `inverse-tikhonov`　类别 `method`　知识等级 `THEORY_GUIDE_REVIEWED`


为病态/欠定线性反演加入明确的平滑或先验约束


### 输入和适用条件

- 观测b、算子A、噪声尺度、L、参考x0与lambda选择政策
- 先验/正则约束确有依据，不能以低残差证明真值
- 归一尺度或lambda单位配平数据与惩罚


### 数学核心

- x未知状态；A前向算子；L正则；lambda>=0

- min_x ||Ax-b||2²+lambda²||L(x-x0)||2²
- 增广LS：[A;lambda L]x≈[b;lambda Lx0]，用QR/SVD
- L=I,x0=0时x=sum_i sigma_i/(sigma_i²+lambda²)*(u_i'b)*v_i
- lambda>0且null(A)∩null(L)={0}时目标严格凸、解唯一

- 目标如上；附加物理界须显式加入，不能求解后剪裁冒充原问题


### 求解和实现

- 定义算子/噪声与单位
- 冻结L/x0和lambda选择依据
- 解增广LS并保存残差/惩罚
- 合成恢复、独立前向/扰动核验

Python - apis - scipy.linalg.lstsq
- numpy.linalg.svd
- 原创增广系统
- dependencies - SciPy
- NumPy
- implementation_notes - 实现方向；本卡未有独立运行复现证据。

MATLAB - apis - [A;lambda*L]\[b;lambda*L*x0]
- svd
- dependencies - MATLAB
- implementation_notes - 实现方向；本卡未有独立运行复现证据。


### 验证和回退

Baseline 标量A=a,L=1,x0=0时x=a*b/(a²+lambda²)

- - check 标量解析
- method 与手解驻点对照
- expected 满足正则目标
- - check 驻点/前向
- method 独立算A'(Ax-b)+lambda²L'L(x-x0)与Ax
- expected 与容差/数据误差一致
- - check 噪声和选择
- method 扰动b、留出/已知噪声准则
- expected 说明偏差-稳定权衡而非挑最好结果

- 惩罚错量纲
- 先验不合理
- lambda事后选
- 只报告拟合

- 低维/可识别子空间
- 报告解区间/先验依赖


### 来源边界

- - title Per Christian Hansen Regularization Tools 4.1 原作者报告
- url https://www.imm.dtu.dk/~pcha/Regutools/RTv4manual.pdf
- checked_at 2026-10-04
- evidence verified_primary
- checked_scope 已打开作者128页报告并读病态、正则化定义与相关目录；卡中公式/手核独立验算，不称整报告所有变体已读
- - title SciPy lstsq 官方本机文档
- url https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.lstsq.html
- checked_at 2026-10-04
- evidence verified_primary
- checked_scope 已读本机SciPy 1.15.3文档；网页未读取，路径/hash留local_primary_source_checks.json


## 截断奇异值分解反演


模型ID `inverse-tsvd`　类别 `method`　知识等级 `THEORY_GUIDE_REVIEWED`


在明确子空间内抑制小奇异值导致的噪声放大


### 输入和适用条件

- A/b、奇异值、噪声或截断选择依据
- 小奇异方向可牺牲的信息需有理由
- 截断与PCA方差保留不是同一目标


### 数学核心

- A=U diag(sigma) V'；sigma1>=...；k<=有效秩

- x_k=sum_(i=1)^k (u_i'b/sigma_i)*v_i
- 等价于在span(v1..vk)内最小化||Ax-b||2
- 滤波因子i<=k为1，i>k为0

- 子空间LS目标；截断维数预声明，不除零奇异值


### 求解和实现

- 核对算子/数据单位
- SVD与谱/Picard诊断
- 按噪声/留出政策选k
- 独立前向/扰动与被删方向核验

Python - apis - numpy.linalg.svd
- scipy.linalg.svd
- dependencies - NumPy
- SciPy
- implementation_notes - 实现方向；本卡未有独立运行复现证据。

MATLAB - apis - svd
- 原创截断组合
- dependencies - MATLAB
- implementation_notes - 实现方向；本卡未有独立运行复现证据。


### 验证和回退

Baseline A=diag(1,1e-6),b=(1,1e-3)：全解(1,1000)，k1解(1,0)

- - check 解析对角
- method 逐方向手算
- expected 展示噪声放大和信息损失
- - check 子空间残差
- method 独立投影/前向重算
- expected 符合所选子空间
- - check 截断选择
- method 噪声/真值小例与多k
- expected 不能因解小就判更真实

- 真实信号位于被删方向
- 有效秩阈值随结果改
- 病态和结构缺失混用

- 较低维可信解
- Tikhonov/新增观测


### 来源边界

- - title Per Christian Hansen Regularization Tools 4.1 原作者报告
- url https://www.imm.dtu.dk/~pcha/Regutools/RTv4manual.pdf
- checked_at 2026-10-04
- evidence verified_primary
- checked_scope 已打开作者128页报告并读病态、正则化定义与相关目录；卡中公式/手核独立验算，不称整报告所有变体已读

<!-- 2026-12 MCM methods -->

## 未知份额的部分识别与可行界

模型ID `inverse-share-bounds`　类别 `method`　知识等级 `REFERENCE_IMPL_TESTED`

由可见分数与单人淘汰记录反推未知份额的可行区间，展示能产生同一观测结果的不同分配。

### 输入和适用条件

- 同一时点的活跃名单、与未知份额可相加的公开分 s、唯一被淘汰者 e、平分规则与已知合并方式。
- 合并分 sᵢ+vᵢ 越低越差。v≥0 且总和 1，容许并列时 δ=0。
- 不含名次相加、评委救援、退赛或多人淘汰。若有不同线性权重，先将公开项按已知正票权换算到份额尺度。

### 数学核心

- vᵢ 是未知投票份额，t=vₑ，δ 为额外的最小差距，n 是当期有效参与者数量。
- 对每个 j≠e 有 vⱼ ≥ max(0,t+sₑ−sⱼ+δ)。给定 t 可行当且仅当 t+Σⱼ≠ₑ max(0,t+sₑ−sⱼ+δ)≤1。
- 左端随 t 单调增加。若 t=0 已超限则不可行，否则二分求 t 的上界。其余坐标在 t=0 时取下限并分配余量，只有一个幸存者时 vⱼ=1−t。
- 逐坐标最小化和最大化 vᵢ。每个端点保留一整组可行见证。向量各自的极值通常不能同时实现。

### 求解和实现

- 按时间和活跃状态核对零分、缺评委和未举行期。
- 由题面规则建不等式，核对量纲与方向。
- 分别计算上下限与见证，在不改票份额的前提下重跑备选规则以比较结果。

Python 可用 scripts/share_bounds.py → share_bounds、scipy.optimize.linprog 仅独立测试。依赖为NumPy。被淘汰者下标从 0 起。返回每个端点各自的全向量见证。

MATLAB 可用 scripts/share_bounds.m → share_bounds。依赖为MATLAB 基础运算。下标从 1 起。无解时返回 INFEASIBLE，不填造票数。

[Python 接口](../scripts/share_bounds.py)、[MATLAB 源码](../scripts/share_bounds.m)和[Python 测试范围](../tests/share_bounds_evidence.json)。MATLAB 未运行。GNU Octave 兼容性检查单列，不能替代 MATLAB 运行证据。

### 验证和回退

先核等份假设能否产生观察结果，再求完整份额可行域。

- 两人特例。公开分 .6、.4，淘汰第一人，δ=.1。 第一人份额至多 .35，第二人至少 .65。
- 独立界。逐坐标用通用 LP 求极值并代回规则。 上下界一致，见证满足和为 1 与全部排序不等式。

- 把候选可行界写成概率区间。
- 总票数未知时报告绝对票数。
- 用参与拟合的淘汰条件自证预测性能。
- 忽略规则切换或并列约定。
- 名次合成改用排序或整数约束，救援规则需单独建模。观察不足时只报告可识别的量与反事实敏感性。

### 来源与范围

- [COMAP, 2026 MCM Problem C](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_C.pdf)。百分比计分、例示票数及规则差异。通用份额边界由本包独立推导。
- [SciPy linprog](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html)。独立核对线性极值与不可行状态。
