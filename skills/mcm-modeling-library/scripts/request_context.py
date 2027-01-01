"""Identify one short setup followed by its task across a soft line break.

A blank paragraph, list item, quoted question, explicit prohibition,
second independent instruction or a heading remains a boundary. Returned
offsets refer to the original, including CRLF. No file names are read.
"""

from hashlib import sha256
from pathlib import Path
import re

DIGEST = sha256(Path(__file__).read_bytes()).hexdigest()
_FENCE = re.compile(
    r"[\f\v\x1c-\x1e\u0085\u2028\u2029]|\r(?!\n)|\n[ \t]*\r?\n|"
    r"(?:^|\n)\s*(?:[•●#*-]\s+|\(?\d{1,2}[).、:](?!\d)|[A-Z][).]|"
    r"(?:section|part|question|problem|task|case|requirement|exercise|definition|"
    r"example|remark|appendix|glossary|another independent|separate question)\b|"
    r"第[一二三四五六七八九十百\d]{1,5}(?:个|小)?[章节题问]|定义|注释|附录|题目|问题[一二三四五六七八九十\d]|例题|另一个问题|下一问)|"
    r"(?:^|\n)[^.!?。！？\n]{1,40}[:：](?:\s*$|\s*\n)|"
    r"^\s*(?:write|draft|translate|only (?:check|review|rewrite)|只作|只写|只需翻译|仅检查)",
    re.I,
)
_JOB = re.compile(
    r"[?？]|(?:^|[.;:!]\s+)(?:we (?:need|want)(?: to)?|please(?:\s+only)?|"
    r"compute|find|determine|estimate|derive|minimi[sz]e|maximi[sz]e|predict|optimi[sz]e|"
    r"design|give|return|calculate|build|construct|choose|solve|project|identify|explain|"
    r"recommend|write|review|verify|draft|check|compare|audit|report|list|recover)\b|"
    r"(?:^|[。；！])\s*(?:求(?:出|解)|试求|请|计算|算出|估计|选择|写出|证明|预测|拟合|重建|核对|验算|建立|设计|安排|推导|给出)",
    re.I,
)
_CLUE = re.compile(
    r"\b(?:have|given|is|are|be|can|each|only|reported|counts?|observed|contains?|consists?)\b|"
    r"\d|已知|现有|提供|记录|有|为|是|每|取值|给定|得到|单位|假设|当|其中",
    re.I,
)
_VETO = re.compile(
    r"\b(?:do not use|not allowed|no data|must not|without using|unavailable data|"
    r"another (?:job|question|task)|independent task|without (?:fitting|forecasting))\b|"
    r"不允许|不使用|不得(?!反悔|撤回)|禁用|不能用|数据不足|未提供|只需校对|不要计算|重新出题",
    re.I,
)


def joinable(text):
    if (
        not isinstance(text, str)
        or not 26 <= len(text) <= 1300
        or _FENCE.search(text)
        or _VETO.search(text)
    ):
        return False
    lines = text.strip().splitlines()
    if len(lines) == 1:
        return True
    if len(lines) > 5 or any(not v.strip() for v in lines):
        return False
    # Require a declarative prefix, one affirmative request in the last
    # line, no entanglement with quoted text spanning the break.
    clean = []
    for raw in lines:
        masked = re.sub(
            r'"[^"]{1,260}"|“[^”]{1,260}”|‘[^’]{1,260}’|「[^」]{1,260}」|『[^』]{1,260}』',
            lambda m: " " * len(m[0]),
            raw,
        )
        if re.search(r'["“”‘「」『』]|(?<![A-Za-z])’', masked):
            return False
        clean.append(masked)
    first = " ".join(s.strip() for s in clean[:-1])
    last = clean[-1].strip()
    explicit = _JOB.search(last) or re.search(
        r"(?:^|[,;]\s+)(?:please\s+)?(?:write the (?:joint|one.lag|vector) |find|estimate|give|calculate|count|report|show|replay|"
        r"decide|predict|fit|list|fill|compute|optimi[sz]e|recover|evaluate|determine|change|move|classify|"
        r"compare|project|select|state|identify|draw|choose|derive|test|what|which|how|formulate|"
        r"normali[sz]e|center|centre|divide|combine|merge|average|enumerate|partition|express|work out)\b|"
        r"(?:^|[，。；！？])\s*(?:求|计算|估计|拟合|预测|预报|算出|列出|给出|找出|分析|证明|估算|请|要区分|算前|给第.{0,15}报)|"
        r"给第.{0,20}报|报一个.{0,8}预测|是多少|多少|怎么|怎样|如何|估出|算出|值为几|至少做几|给我前|给出结果|统计新增|圈出|列出|逐段列出|"
        r"\b(?:and|then|to) (?:find|estimate|predict|determine|calculate|recover|derive|use|formulate|obtain|divide|interpret)\b|合计几个|按.{0,14}计算|\b(?:count the (?:sets|subsets)|and find|condition on|express each|sum the|report each)\b",
        last,
        re.I,
    )
    # A declaration of the response type can finish the setup. It
    # supplies no separate imperative to fit, test or choose anything.
    setup = re.sub(
        r"(?i)\bwe (?:need|want) (?:a |the )?(?:model specification for (?:a )?)?"
        r"(?:continuous|binary|real.valued|categorical) response\b|"
        r"\bwe (?:need|want) (?:a (?:grouping|ranking|partition|classification) that|"
        r"exactly (?:\d+|two|three|four) (?:hidden|latent) (?:coordinates|classes|dimensions|components))\b|"
        r"\bwe (?:need|want) (?:a |an )?(?:straight |linear )?(?:calibration |regression )?line with an intercept\b|"
        r"设计(?=矩阵|变量的取值范围)|拟合(?=了|后留下|完成|得到|结果|系数)|计算(?=得到|结果|量为)|预测(?=结果|表格|值为|误差为)",
        " ",
        first,
    )
    # A setup may locate a single interpolation query. The final clause
    # must still request the same measurement on those marks.
    if re.search(r"bracketing|interpolat|线性插值|相邻节点",last,re.I):
        setup = re.sub(r"(?i)\bwe need a value at\b", " ", setup)
    if len(first) < 12 or len(last) < 7 or _JOB.search(setup) or not _CLUE.search(first) or not explicit:
        return False
    return True
