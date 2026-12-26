# 从成稿回到计算源

两版可能从同一草稿复制了同一个错误。先从冻结结果或独立汇总表取值，分别验中文和英文，再核二者是否一致。以下[只读工具](../scripts/verify_reported_values.py)适合核摘要、正文中的简单算式、样本分母和关键比例。原有数值登记与主张表仍负责来源链及结论边界。

```sh
python3 skills/mcm-result-verifier/scripts/verify_reported_values.py --root "$MCM_PROJECT" --manifest verification/phrases.json
```

给出相对项目根的路径与实测 SHA-256。下面的合成例假定 results/counts.csv 每行有非负整数 hits 和 cases。若存在缺项、重复人次或筛选条件，应先生成经审核的逐单位表。

```json
{
  "tables": {"counts": {"path":"results/counts.csv","sha256":"replace-with-source-hash"}},
  "documents": {
    "en": {"path":"paper/en/analysis.docx","sha256":"replace-with-en-hash"},
    "zh": {"path":"paper/zh/analysis.docx","sha256":"replace-with-zh-hash"}
  },
  "checks": [{
    "id":"smoothed-share",
    "values":{
      "k":{"table":"counts","op":"sum","column":"hits"},
      "n":{"table":"counts","op":"sum","column":"cases"}
    },
    "phrases":{"en":"({k} + 1)/({n} + 2)","zh":"({k} + 1)/({n} + 2)"}
  }]
}
```

- 每个表达式必须引用该项所有变量。变量名只用小写字母、数字和下划线，以字母开头。不执行公式。用足够的相邻文字、等号、括号或单位锁定语境，避免短数字碰巧在别处出现。若有多处出现，逐处核实含义。没有声明的数字不会自动检查。
- op 可用 rows、single、sum 或 count_ge。后者要求字符串 threshold。where 可用字符串键值筛行，数字列不能兼作筛选项。single 要求唯一命中。places 表示小数位数，percent 为 true 时先乘一百再加百分号，thousands 为 true 时使用千位分隔。舍入用十进制四舍五入，须与论文口径相同。
- Markdown 或纯文本按行查，DOCX 按正文段落查，PDF 按文字层的物理页查。空白忽略，负号统一。脚注、页眉、扫描图、复杂公式或文本框需要人工复核。Word 与 PDF 可一并登记。脚本返回命中的行、段或页索引，从 1 开始。
- MATCH 只说明指定表达式存在。两版均渲染后一页页看，检查极小字体、乱码方框、坐标越界、公式上下标和表格跨页。换稿后旧哈希失效，应重新取证。
