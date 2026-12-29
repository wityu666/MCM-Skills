# 从每条题面要求追到中英文最终稿

完整论文或训练复盘已有 problem.json 中的 requirements 时，可以选用[只读复核](../scripts/verify_answer_map.py)。选题咨询无需准备成稿。先由复核者对原题和附图确认是否漏列了要求，再核定每项的实际答案及其限制。工具只验证声明、字节和指定文字在对应位置，不评奖或判定数学正确性。

在本技能目录运行下列命令。PDF 文字层读取需要 pypdf。用 UTF-8 保存清单，路径相对项目根目录，哈希为文件原始字节的 SHA-256。

~~~sh
python3 scripts/verify_answer_map.py --root "$MCM_PROJECT" --manifest verification/answer-map.json
~~~

下面假设已冻结的计划含 id 为 R1 的要求，expected 字段说明需要比较的量。另可用独立计划中的 criteria 和 expectation 字段。一套计划只用一个清单，避免更换分母。

~~~json
{
  "plan":{"path":"contracts/problem.json","sha256":"<plan>"},
  "documents":{
    "writeup_en":{"path":"paper/en/main.pdf","language":"en","sha256":"<en>"},
    "writeup_zh":{"path":"paper/zh/main.pdf","language":"zh","sha256":"<zh>"}
  },
  "sources":{"paired":{"path":"results/paired.csv","sha256":"<paired>"}},
  "answers":[{
    "id":"R1","state":"conditional","answer":"同一时点可见的 4 个验证日起点均有改善",
    "boundary":"只有一月资料，外部月份没有评分依据","evidence":["paired"],
    "locations":{
      "en":{"document":"writeup_en","at":6,"text":"all four validation days"},
      "zh":{"document":"writeup_zh","at":7,"text":"四个验证日起点"}
    }
  }]
}
~~~

- state 可为 answered 或 conditional，均需给出结论、范围、证据和两版位置。一个要求可以列多个证据。确有缺口用仅含 id、state 为 gap、boundary 的对象写清原因。未填项单独列入 missing。题目本身要证明不可识别时，充分反例就是所需的答案，不因没有点值标漏答。
- at 的索引从 1 开始。PDF 用物理页，Word 用正文 XML 段序，Markdown 和文本用行号。text 写能定位关键信息的短语，核对时忽略通常的空格和负号字形。标题或单个数字即使匹配也不能证明已经回答。页眉、公式、图片、跨页或扫描页须另做原页复核。
- LINKS_VERIFIED 仅说明全部登记要求有链接且指定文字可定位。INCOMPLETE 表示有缺口，ERROR 表示输入、位置或哈希有误，退出码分别为 0、1、2。每次改稿重新绑定，不能只重写指纹继承旧检查。另用[数字回读](reported-values.md)核表值，按[主张复核](../../mcm-modeling-paper-writing/scripts/check_claims.py)核证据力度。
