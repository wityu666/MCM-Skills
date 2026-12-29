# 缺少专用机理时，先区分可算的子问题

用 [heat2d.py](../scripts/heat2d.py)、[heat2d.m](../scripts/heat2d.m)、[physical_limits.py](../scripts/physical_limits.py) 和 [physical_limits.m](../scripts/physical_limits.m) 做小例。每个函数只包含下表明示的部分。模型卡中的条件是计算假设的依据。没有标定时保留范围、阈值或示例，不从程序成功反推材料性质。

| 作用 | 已能检查 | 必须另证的环节 |
|---|---|---|
| 复杂轮廓传热 | 二维区域内扩散、对流边界、面换热、内部热源 | 有效物性、外界温度、厚度适用性、含水率与熟化判据 |
| 接触传能 | 自由刚体法向短碰撞、平动与转动 | 冲击前运动、恢复系数、振动形变、接触历时 |
| 界面反射 | 无损界面 TE/TM 功率比与高斯粗糙度相干项 | 真实海水电导率、海况谱、传播路径和接收机噪声 |
| 静态淹没 | 统一高程基准上能连通海洋的低地 | 冰量到当地相对水位、地面沉降、堤防和流动时间 |
| 侵蚀失效 | 已知荷载超过临界剪应力时表面后退 | 含水率与强度的试验关系、边坡坍塌、波浪荷载与几何反馈 |

## 二维热量收支

边界系数可为统一非负实数或逐节点的非负向量，内部节点不参与边界积分。要在相同完成度下比较，用 Python 的 `probe=(node, level)` 或 MATLAB 最后一项 `[node level]`。Python 节点从零开始编号，MATLAB 从一开始编号。返回 `crossing` 含第一次被相邻步夹住的时刻、插值全场与两步编号。哪怕只保留首尾快照也逐步检查。没有穿越时返回 None 或空数组。不单调时还须缩步排查两采样点间的先升后降。

按单位厚度用 c∂T/∂t = k∇²T + b(T∞−T) + q，外法向条件为 k∂T/∂n = h(T∞−T)。c 是体积热容 J/(m³ K)，k 用 W/(m K)，h 用 W/(m² K)，b 用 W/(m³ K)，q 用 W/m³。也可先归一化到特征长度和扩散时间，避免把未经校准的无量纲结果标成实测温度。参考 [MathWorks 热传导方程](https://www.mathworks.com/help/pdf_doc/pde/pde.pdf#page=400)。

输入为共形三角网格。调用者检查无重叠、悬挂点和相交边，核网格面积与周长接近几何值。洞的边界也按外露边换热。节点体积权为相邻三角形面积之和的三分之一，边界权为入射外露边长的一半之和。线性元、集总热容和后向欧拉推进。能量表逐步给出热量变化、外来净热量、两者差。NumPy 连接表从 0 开始，MATLAB 从 1 开始。取边缘均值和均方差时使用弧长权重。用一组解析解检验空间和时间加密，按同一中心完成度和同一时长各比一次。对尖角、不同网格密度和换热不均做敏感性检查。

```python
from heat2d import heat2d
p = [[0,0], [1,0], [0,1], [1,1]]
t = [[0,1,3], [0,3,2]]
r = heat2d(p, t, 0, conductivity=1, capacity=1, exchange=2, ambient=1, dt=.005, steps=40)
print(r["temperature"][-1], abs(r["energy"][:,2]).max())
```

```matlab
r = heat2d([0 0;1 0;0 1;1 1],[1 2 4;1 4 3],0,1,1,2,1,.005,40);
disp(r.temperature(end,:))
disp(max(abs(r.energy(:,3))))
```

## 四个物理基准的接口

**先指定接触约束。** 一颗球法向速度 v，冲量 J。若靶体初始静止且只能绕理想固定轴转动，对支点取矩得 Iₚω=Jr。接触点法向速度为 rω，恢复关系为 v−J/m−rω=−ev。因此 J=(1+e)v/(1/m+r²/Iₚ)。调用 Python 的 pivot_impact(m,Iₚ,r,v,e)，或 MATLAB 的 physical_limits('pivot',m,Iₚ,r,v,e)。支承能传递冲量，不能把球与靶体当作平动动量守恒的封闭系统。r=0 时靶体不转。若 m=1、Iₚ=4、r=2、v=6、e=1，球停下，角速度 3，转动动能 18。下方 impact 用于自由靶体。

**等高连通过水。** 默认严格低于。题面允许等于时，Python 的 coast 传入 include_equal=True，MATLAB 用 physical_limits('coast',z,seeds,h,area,valid,4,true)。例中高程为 [0,2,1,1]，第一格为水源，水位 2、单格面积 5。严格时新增连通面积为 0，含等号时为 15、体积为 10。等高的格子深度为零且能连向后方。若只统计正深度范围，另用连通、非种子及深度大于零的交集。

Python 导入同名函数，MATLAB 调用 `physical_limits('模式',参数...)`。保持同一套量纲。例子中的数值只用于检查公式。

- `impact(m,M,I,r,v,e)` 设靶体质心及初始角速度为零，正法向来球速度为 v。冲量 J = (1+e)v/(1/m+1/M+r²/I)。靶体转动和平动动能之和为 J²(1/M+r²/I)/2。比较守恒、耗散和相对速度。若靶体本来在动，需在统一惯性系加入初始平动、角速度及相应交叉项。只有给出接触时长才能报告平均功率。Python 用关键字 duration，MATLAB 用末项。见 [Cross 的球棒冲击研究](https://baseball.physics.illinois.edu/CrossSweetSpotBat.pdf)和 [Nathan 的柔性模型讨论](https://baseball.physics.illinois.edu/TorpedoArticle.pdf)。
- `reflection(n1,n2,theta,lambda_in,sigma,'TE')` 或 TM。theta 是相对法线的弧度，lambda_in 是入射介质中的波长。正入射和平滑界面功率比应为 ((n1−n2)/(n1+n2))²。高斯高度引入相位标准差 g = 4πσ cos(theta)/lambda_in，取复振幅期望再平方得相干功率乘子 exp(−g²)。该子模型未计算漫反射接收或真实导电海面。见 [Cochran 与 Heinrich 的斜入射推导](https://phys.libretexts.org/Bookshelves/Electricity_and_Magnetism/Book:_Applications_of_Maxwells_Equations_(Cochran_and_Heinrich)/10:_Plane_Waves_II/10.05:_Oblique_Incidence) 和 [ITU-R 数字无线电中继手册](https://www.itu.int/dms_pub/itu-r/opb/hdb/R-HDB-24-1996-PDF-E.pdf#page=119)。
- `coast(z,sea_seeds,water_level,cell_area)` 要求等面积投影。已有海水标成逻辑种子，默认淹没判据为 z 严格低于水面且能连通种子。默认四邻域。用 valid 逻辑掩膜隔离缺测，另按八邻域复算敏感性。若只给少量种子，结果会包含未标识的既有海面。比较多期时用统一地形参照和完整的基期海域掩膜。见 [NOAA 连通淹没制图说明](https://coast.noaa.gov/data/digitalcoast/pdf/slr-inundation-methods.pdf)。
- `erosion(shear,duration,critical,erodibility,thickness)` 逐段计算表面后退速率 Kd max(τ−τc,0)，区间内按剩余厚度算首次失效时点。未达到则仅有观察终点和已损失长度，failed 为假。Kd 单位为 m/(Pa·s)。与按临界应力归一化的参数不可直接互换，参考 [USACE 对 Kd 与 M 的比较](https://www.hec.usace.army.mil/confluence/rasdocs/rassed1d/1d-sediment-transport-technical-reference-manual/cohesive-transport/krone-and-partheniades-methods/kd-vs-m)。这个经验律用于明确校准过的物质和荷载。[湿沙柱稳定性试验](https://pubmed.ncbi.nlm.nih.gov/22870378/)研究静态承载，不能把其最适含水率当作海浪下的最佳配比。
