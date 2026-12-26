# 历年练习怎样计页

同一份题面可以有不同的限制对象。先保留英文原件和对应年度规则，再分列物理页数、计入总量的页数、单独限额的正文和专项材料。中英文各列一份页面表。若某项规则未知，保留未决。练习工具不能替代正式的规则、双语、披露或送审检查。

在仓库根目录运行以下命令。已安装时直接定位到套件内的脚本。依赖 pypdf。

```sh
python3 skills/mcm-suite/scripts/audit_practice_pages.py --root "$MCM_PROJECT" --review verification/practice-pages-en.json
```

[计页脚本](../scripts/audit_practice_pages.py)只读，拒绝 live 模式和无年份练习。下面是按 [2017 B 题面](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2017/problems/2017_MCM_Problem_B.pdf) 填写的结构示例。用实际相对路径、SHA-256 和逐页核对结果替换占位值。不同题面不能照抄数字。

```json
{
  "year": 2017,
  "problem": "B",
  "language": "en",
  "statement": {"path": "inputs/problem.pdf", "sha256": "replace-with-real-hash"},
  "pdf": {"path": "paper/en/practice.pdf", "sha256": "replace-with-real-hash"},
  "pages": ["summary","letter","contents","solution","solution","references","appendix"],
  "policy": {
    "anchor": "2017 MCM B, page 1, last paragraph",
    "total_limit": 23,
    "solution_limit": 20,
    "excluded": {
      "references": "2017 B, page 1, final sentence",
      "appendix": "2017 B, page 1, final sentence"
    },
    "required": {"summary":[1,1],"letter":[1,2],"solution":[1,null]}
  }
}
```

数组从第一物理页开始，每页一个类型。可用 summary、contents、solution、letter、guide、memo、advertising、brief、poster、article、references、appendix、ai。专项材料按题面独立验收。例如一至两页的广告在 required 中登记为 `"advertising": [1, 2]`，须连续，仍计入总页数。正文限额合计目录与正文，混有正文的页须标成 solution。独立、明确豁免的末尾材料才列入 excluded。若题规不符合此表示，另附人工计算，不把不相符的限制套进表。只有题面明确时才填 total_limit 和 solution_limit，未说明单独限制填 null。

- 字段 required 使用 [最少页数, 最多页数]。最多未知用 null。摘要页必须唯一且在首页。沟通材料逐项登记实际要求，尤其区别一页和一至两页。
- 返回 COUNTS_WITHIN_DECLARED_LIMITS 仅表示未超所填限制。PARTIAL_RULES 表示总页数规则未给。OUT_OF_BOUNDS 表示已知违例。脚本不识别伪造的页类型或引用，请读历史原文并检查渲染图。
- 含 AI 内容的练习应按实说明。首次发表时间晚于比赛的数据须写明为补充回测。缺少逐字提示与输出时，按当年要求明确披露缺口，不能声称正式合规。
