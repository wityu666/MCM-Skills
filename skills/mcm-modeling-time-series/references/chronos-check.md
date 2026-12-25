# Chronos-3 与滚动预测

按相同起点比较朴素、季节朴素与可选的 Chronos-3 Tiny。默认只跑两个标准库基准。权重目录由使用者指定，预测程序只读取经 SHA-256 核对的本地权重。核心安装、模型检索和基准运行都不下载模型或提交数据。

## 输入与输出

在本技能目录先运行内置的[季度练习数据](../assets/quarterly-example.json)。

```sh
python3 scripts/forecast_check.py assets/quarterly-example.json
```

每一行代表同一频率的连续时间步，索引从 0 开始。`values` 包含事后可核的全部真实结果，`known_at[i]` 是第 i 期数值最早可知的时间步。`origins` 为预测起点，`period` 是季节长度，`horizon` 是每个起点的预测步数。取实际业务频率，避免把按行序号当成真实日历。

在起点 k，模型只见到已发布的历史前缀，最后一个已知步为 ℓ。先从 ℓ 预测 k−ℓ+H 步，去掉中间的发布空档，再按同一个目标时点比较三条路线。示例第一起点为 8，最后已知为 7，第一目标为 9。季节长度 4 时应取第 5 期同季值 24。脚本按跨度输出样本数、两条基准的 MAE，启用权重后另给中位数 MAE、三个分位损失、80% 区间经验覆盖及平均宽度。

本接口限定单序列、规则网格、可用观测形成连续前缀且无数据修订。实际数据有内部空洞、异步多实体、迟报修订、外部特征时，先建立每个历史起点的数据版本。重叠起点会重复评价某些日历时刻，不能视为独立样本或直接套用可交换共形结论。

## 可选本地推理

先核题面数据范围、权重来源、许可、部署和计算预算。这里的命令仅在确需比较且已获准使用外部预训练权重时运行。在独立 Python 环境中安装[可选依赖](../assets/requirements-chronos.txt)。把 `MCM_TINY` 设为技能目录外的新目录，已有经核对的权重时跳过下载。示例从官方仓库固定修订取配置和约 50 MB 的 safetensors 文件。

```sh
python3 -m pip install -r assets/requirements-chronos.txt
python3 scripts/fetch_chronos_tiny.py "$MCM_TINY"
python3 tests/verify_chronos_tiny.py --tiny-dir "$MCM_TINY"
python3 scripts/forecast_check.py assets/quarterly-example.json --tiny-dir "$MCM_TINY"
```

[下载程序](../scripts/fetch_chronos_tiny.py)只取两个固定公开文件并拒绝覆盖已存在的目录。模型版本、哈希、依赖以及本次合成序列实测范围见[离线运行记录](../tests/chronos_tiny_run.json)。[可重复的检查](../tests/verify_chronos_tiny.py)用 8 个起点、每次 7 步的严格周周期序列，额外改变尚未发布的目标检验同一起点的预测是否不变。若训练基准已经达到相同精度，结合速度与解释成本选择简单路线。

本包禁用跨序列学习，不启用文本、云端翻译或协变量。扩展前查 [Amazon 模型卡](https://huggingface.co/amazon/chronos-3-tiny)及[官方库](https://github.com/amazon-science/chronos-forecasting)。同批次可交互的系列必须共享可用信息边界。未来协变量只能用当时已知值或有来源的情景。逐步分位数通常不可直接相加为总量分位数，模型区间需在实际留出数据上检验。若题面限定仅使用题给数据，先保留允许范围内的基准并核对外部先验适用性。

[MATLAB 基准](../scripts/forecast_baselines.m)输入 `values,knownAt,origins,horizon,period`，结果列依次为起点、最后可知期、跨度、目标期、真实值、朴素预测、季节朴素预测。为便于与 Python 逐行核对，输入和结果里的时间步均从 0 起。该函数不含 Chronos 权重推理。
