# 核对原题与双语近例

按[关系证据](relation-evidence.md)看首轮候选的原文依据、适用前提和反例。实际解题先推导，再用[独立选择复核](compare-choices.md)。批量初筛缺项时，阅读列表能提示需要查的卡和反例。例句的 verify_against_target 列出目标、最低输入、核心数学关系、风险和一个测试，仍只作查找。工具对口语化转述和跨域关系容易漏检，不能把“无推荐”解释为“无解”。

读完原文，先在纸上写下每一个目标、信息可见时点、决策时点和一个能推翻首选方法的事实。已有项目用 [match_tasks.py](../scripts/match_tasks.py) 的 --root 入口。只有题干时从本技能目录开始。

~~~sh
python3 scripts/intake.py --file assets/intake-example.json --brief --related
python3 scripts/intake.py --text "给定三段不同发热率和热导，两端恒温，求杆内最高温和两端输出热量。" --related
~~~

题目可以来自纯文本、JSON 或 JSONL，详见[字段说明](forecast-evidence.md)。长题的背景和附件需要另行核对。先用原文做一次筛选，再添加带证据的数学重述、输出类型、明示禁用项和条件，比较哪些路线改变了。提取线索和检查遗漏可以自动化，生成最终方法建议仍须独立推导。

- 根据原文判断是在复核、写作还是求新量。工作范围见 work_review。每条关系再看 forecast_mode 和 mode_basis，分别是暂定的目标范围及理由。none 表示无明确外推，retrospective 指既有样本回放，mechanism 指给定初态与规律的推演，conditional 指给定状态、分布、策略分支或稳态问题，time_series 指从时间顺序学习后外推，new_case 指未见对象，unsupported 指所要求的外推缺证据。混合目标分别判。forecast_review 另核证据能否支持实际估计。两者冲突就回读原文。
- comparison_order 只排能作为主关系或可比基准的候选。先核其角色及未满足条件，再代入一个小例子。没有候选时写出缺的关系，保留人工判断。对照、诊断和松弛不能充当主方案。
- --related 在本地查找每张卡各一条中英文原创例句。用词与字串的区分度排序。related_questions 的角色固定为 lookup_only。reading_order 先列前两项结构候选，再交替查例句和其余候选。两者都只指示值得翻阅的资料，不能解禁已否决的方法，不能补齐缺失的前提。复核与专项成文不派新方法。
- 例如“找到分段热源下的最高温”至少要在每段检查热流为零的内点并核边界。仅给恒定导热热阻的卡不能直接完成。若问题要求接触热阻，理想接触的示例需扩展或更换，不能凭相似词直接调用。

## 可选的本地跨语言检索

默认只需标准库，附带的[中英例题](../assets/question-examples.json)随套件分发。可选用 [multilingual-e5-small 固定版本](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3) 比较题意。仅在数据政策、软件许可和联网规则允许时预先准备。另备一个空闲的新目录，示意中的环境变量指向该目录。安装在套件目录之外。

~~~sh
python3 scripts/fetch_retriever.py "$E5_DIR"
python3 scripts/intake.py --file assets/intake-example.json --local-model "$E5_DIR" --brief
~~~

第一条命令显式联网，仅下载固定版本的五个文件，约 488 MB，校验大小与 SHA-256，不读取题目。第二条使用本机已安装的 PyTorch、Transformers 和 safetensors，仅读指定目录，在 CPU 上运行。测试环境为 torch 2.12.1 与 transformers 5.12.1。输入连同特殊标记超过 512 个词元时拒绝截断。可拆出子问并保留原文，或省略可选模型。校验失败会明确报错，不能静默改用其他模型。

中英两条例句分别编码，取与所问题目平均池化向量的最大余弦相似度。词面与向量各取前 20 名，以 1/(5+名次) 和 0.95/(5+名次) 累加排名。分数只是检索次序，不是可信度、正确率或获奖概率。原文未支持的方法就算排第一也不得直接采用。
