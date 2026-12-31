"""Sparse bilingual check for the *type of work*, never the model family.

One immutable coefficient table. Only words, short character sequences,
quote structure and counts of delimiters are considered. No task identifier,
file path, catalog entry, example index, language or model outcome enters.
The normalized scores measure separation, not calibrated probabilities.
"""

from functools import lru_cache
import hashlib
import json
from math import exp, fsum, isfinite
from pathlib import Path
import re

WEIGHTS = Path(__file__).resolve().parents[1] / "assets" / "delivery-type.json"
ENABLED = True
LABELS = ("review", "solve", "write")
ROUTE = dict(write="writing", solve="review", review="reuse")
_QUOTES = re.compile(r'"[^"\n]{1,1000}"|[‘“「『][^’”』」\n]{1,700}[’”』」]')
_NUMBERS = re.compile(r"[+−-]?(?:\d+\.\d+|\d+)(?:%|％)?")
_TOKEN = re.compile(r"[a-z]+(?:[’'][a-z]+)?|[\u3400-\u9fff]|[#,.!?;()=→:，。；、：？！“”‘’]")
_ALLOWED = re.compile(r"^(?:[a-z]+(?: [a-z]+)?|[\u3400-\u9fff](?: [\u3400-\u9fff]){0,2}|@[QCESD]\d+)$")
_IGNORE = frozenset(
    "the of a for in at on this that an is its and we so it to as from our are than".split()
)


def _tokens(text):
    for word in _TOKEN.findall(text.lower()):
        if word.isascii() and word.isalpha():
            if len(word) > 6 and word.endswith("ing"):
                word = word[:-3]
            elif len(word) > 6 and word.endswith("ed"):
                word = word[:-2]
            elif len(word) > 5 and word.endswith("s"):
                word = word[:-1]
        yield word


def _features(message):
    base = _NUMBERS.sub("#", message.casefold())
    words = list(_tokens(_QUOTES.sub(" @@ ", base)))
    scores = {}
    for length, value in ((1, 1.0), (2, 0.95), (3, 0.65)):
        for i in range(len(words) - length + 1):
            term = " ".join(words[i : i + length])
            if _ALLOWED.fullmatch(term):
                scores[term] = value
    for tag, n in (
        ("Q", len(_QUOTES.findall(base))),
        ("D", base.count("#")),
        ("E", base.count("=") + base.count("×")),
        ("S", len(re.findall("[。.!?？]", base))),
        ("C", len(re.findall("[,，；;、]", base))),
    ):
        for cut in (1, 2, 4, 6, 10):
            if n >= cut:
                scores["@" + tag + str(cut)] = 0.7
    for token in _tokens(base[:46] + " " + base[-68:]):
        if len(token) > 1 and token not in _IGNORE and token.isalpha():
            scores["edge " + token] = 0.75
    return scores


def _vector(x):
    if not (
        isinstance(x, list)
        and len(x) == len(LABELS)
        and all(type(v) in (int, float) and abs(v) <= 100 and isfinite(v) for v in x)
    ):
        raise ValueError("Invalid routing coefficients")
    return tuple(map(float, x))


def _unique(items):
    out = dict(items)
    if len(items) != len(out):
        raise ValueError("Duplicate routing term")
    return out


def read_parameters(raw):
    blob = json.loads(raw, object_pairs_hook=_unique)
    if (
        not isinstance(blob, dict)
        or set(blob) != {"schema", "classes", "offset", "weights"}
        or type(blob["schema"]) is not int
        or blob["schema"] != 1
        or blob["classes"] != list(LABELS)
        or not isinstance(blob["weights"], dict)
        or not blob["weights"]
    ):
        raise ValueError("Use the bundled delivery-type schema")
    params = {}
    for key, vector in blob["weights"].items():
        if not key or (
            not _ALLOWED.fullmatch(key) and not (key.startswith("edge ") and key[5:].isalpha())
        ):
            raise ValueError("Invalid delivery vocabulary")
        params[key] = _vector(vector)
    return _vector(blob["offset"]), params, hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def parameters():
    return read_parameters(WEIGHTS.read_bytes())


def score(message):
    if not isinstance(message, str) or not message.strip() or len(message) > 2200:
        raise ValueError("Supply one nonempty, bounded-length request")
    base, table, digest = parameters()
    inputs = [(x, v) for x, v in sorted(_features(message).items()) if x in table]
    logits = [base[idx] + fsum(table[k][idx] * v for k, v in inputs) for idx in range(len(LABELS))]
    order = sorted(range(3), key=lambda k: -logits[k])
    i, j = order[:2]
    exps = [exp(v - logits[i]) for v in logits]
    total = fsum(exps)
    return dict(
        suggested=LABELS[i],
        strength=round(exps[i] / total, 7),
        gap=round((exps[i] - exps[j]) / total, 7),
        signals=len(inputs),
        digest=digest,
    )


# Hard constraints and new targets are read before consulting the model.
# These patterns are safety checks for the task boundary, not scoring terms.
_NEW = re.compile(
    r"\b(?:maximi[zs]e|minimi[zs]e|optimise|optimize|derive|simulate|calibrate)\b|"
    r"\b(?:can|could|should|would|how (?:do|can|should))\s+(?:we|you|I)\s+"
    r"(?:solve|forecast|fit|select|estimate|choose|learn|optimi[zs]e|assign|design|allocate|compute|predict)\b|"
    r"\b(?:forecast|predict|calculate|estimate|compute|derive|learn|simulate|optimise|optimize|find|select|choose|"
    r"allocate|develop|design|train|fit|minimi[zs]e|maximi[zs]e)\s+(?:a |an |one |the |next |which |how |our |all |"
    r"this |both |what |their |its )|"
    r"\b(?:highest|least|greatest|cheapest|optimal|lowest|minimum|maximum|best)\s+(?:profit|allocation|"
    r"net|possible|strategy|value|choice|outcome|level|policy|rule|sequence|plan|route|order|sum|score|cost)\b|"
    r"(?:求出|求解|求最|拟合|计算|预测未来|建模|设计|分配|建一个|估计|估算|请推导|优化|选出|学一条|确定.{0,9}最优|最大化|最小化|反演|重建|"
    r"如何选|怎么选|选.{0,12}最小|超过多少|该.{0,9}怎么|用什么模型|求.{0,5}概率|多久能|何时达到|数值解|"
    r"求.{0,9}(?:最高|最低|最大|最小|最多|最少)|尽量(?:多|高|快|低|大|小|少))",
    re.I,
)
_COPY = re.compile(
    r"\b(?:write|wording|edit|prose|caption|paraphrase|summari[zs]e|translate|announcement|heading|note for|"
    r"summary|sentences?|label for|message for|letter|poster|introductory|condense|title|plain language|rewrite|alt text|guidebook|"
    r"headings?|smoother|in words|write (?:this|that) transition|newsletter|slide|reword|method section|description|accessible|"
    r"put the following|notes?|plain english|sound natural|conventions)\b|"
    r"改写|拟一|说明文字|写成|改成|起草|口语|口播|表头|提示|改一下|文字|图注|摘要|交接说明|提示语|撰写|转述|旁白|说明段|润色|翻译|译成|"
    r"清洗记录|次序写|变成|解说|段落|公告|写法|说明段|原句|短文|简介|论文.{0,15}补|写.{0,8}(?:段|句|通知|字|说明|公告|标题)|限.{0,4}(?:字|行|句)",
    re.I,
)
_RECHECK = re.compile(
    r"\b(?:audit|check|verify|reported|existing|claimed|says|justified|receipt|wrong|discrepanc\w*|submission|"
    r"assumption|breach|inconsistency|conflict|printed|published|stated|admissible|"
    r"entry|did they|log|sheet|their totals|recheck|as printed|referee|worksheet|mislabel\w*|claimed|ledger|submitted|inconsistent|error in|alleged)\b|"
    r"核对|复查|校对|检查|算对|错了|有没有错|声称|报告说|说法|符合|达标吗|是否成立|是否一致|能否成立|查一下|"
    r"核一下|审一遍|审这|核验|圈出|只查|有无|原图|按图|对吗|对不对|复核|批注|审查|审核|审稿|只想确认|推论|逻辑缺口|核算|漏掉|原表|稿子",
    re.I,
)
_STOP = re.compile(
    r"\b(?:do not|never|without|no need to|don't|avoid|must not|no new|not required to)\b[^.!?;]{0,96}|"
    r"(?:无需|不必|(?<!要)不要|不得|别再|别替|别重新|不用|不重|不再|不需|只读|未作)[^。！？，；]{0,34}",
    re.I,
)
_NEXT = re.compile(
    r"\b(?:and|then|also|next|separately)\s+(?:please )?(?:develop|predict|derive|fit|calculate|redesign|"
    r"forecast|allocate|select|build|solve|choose|estimate|compute|simulate|optimise|optimize)\b|"
    r"(?:请再|另请|随后|然后|同时|据此|并|另|再|之后|此外|还要)(?:重新)?(?:预测|推导|建立|设计|求解|分配|估算|拟合|计算|优化|选择)",
    re.I,
)


# A request for an audit can mention a caption, and a request for a
# caption can mention a fitted equation. Require a verb and an existing
# artifact. A *separate* calculation always defeats this override.
_MIXED = re.compile(
    r"\b(?:then|and|also|please|now|first|next|finally|after that|separately|you)\s+(?:please |also |now |first |actually |independently |re-)?"
    r"(?:compute|estimate|compare (?:the )?(?:costs?|policies|plans)|calculate|simulate|predict|derive|"
    r"forecast|fit|solve|optimise|optimize|choose|allocate|train|rebuild|determine|calibrate|"
    r"find (?:the )?(?:best|least|highest|fastest|optimal|maximum|minimum)|"
    r"give (?:the |a )?(?:new |optimal |missing )?(?:solution|forecast|allocation|route|amount))\b|"
    r"\b(?:how many|how much|when will|which (?:one |option )?should|what is the (?:best|cheapest|maximum|minimum))\b|"
    r"(?:请|再|并|也|先|然后|还|另外|随后|需要|接着|同时|重新|顺带|顺便|帮我|给我|最后|让你|接下来)"
    r"(?:据此|重新|也|再|给我|独立|具体|帮忙|请|按.{0,8})?(?:计算(?!书|单|说明)|拟合|测算|估计|求|给出最|预测(?!误差|一词)|算出|算一|算下|建模|选出|选择|推导|决定|优化|比较方案|找出最|分配)|"
    r"(?:如何|怎样|怎么)(?:才能|确定|选择|算|分配|求|预测|估计|排)|还要算|算多少|是多少|该选谁|哪种最|求出|算出|求最大|求最小",
    re.I,
)
_EXISTING = re.compile(
    r"\b(?:tables?|photos?|figures?|slides?|export|notes?|sheet|text|chart|paragraph|draft|proof|paper|"
    r"labels?|sample|argument|legend|results?|reported|issue|appendix|already|given|records?|interpretation|"
    r"reading|captions?|conclusion|comparison|their|we|our|evidence|quoted|stated|claim|only|this|those)\b|"
    r"表|原|记录|图|已有|现有|所给|定稿|结论|稿|已经|已知|这(?:段|个|句|处|两|三|几|些)|说明|报告|结果|材料|附件|附页|指出|推断|批注|证据|报告|同学|题注|论文|数据字典|批次",
    re.I,
)
_JUDGMENT = re.compile(
    r"\b(?:review (?:only |just )?(?:the|this|those|each|our)|referee(?:'s)? (?:report|comments?)|"
    r"reviewer(?:'s)? (?:comments?|view)|comments? (?:on whether|by|about)|mark .{0,26}(?:sound|correct|valid)|"
    r"(?:check|verify|compare|read|test|audit|weigh).{0,55}(?:against|consistent|supported|accuracy|for (?:a |any )?(?:possible|date|sign|data) )|"
    r"does .{0,40}(?:follow|hold|support|justify|overstate)|what (?:risk|issue|concern|error|mistake|problem|caveat).{0,24}(?:flag|raise|mention)|"
    r"can .{0,20}(?:claim|defend|infer|conclude)|how (?:strong|far) .{0,20}(?:claim|conclu|infer)|"
    r"(?:identify|flag|list|locate|quote) (?:where|any place|the rows|the lines|any use)|evidence alone)\b|"
    r"(?:是否|能否|可否|够不够|可以|够).{0,10}(?:支撑|保留|成立|自洽|支持|推出|说明此|证明此|得出此)|"
    r"只评|逐句过|缺.{0,6}(?:证据|原始定义)|错配|错标|误用|有无依据|哪些表述|标明哪句|图注.{0,8}(?:一致|错)|"
    r"(?:已有|现有|这.{0,4})(?:数据|记录|证据).{0,16}(?:哪|能否|只|够|支持|证明)|"
    r"(?:查|核|复核|核对|判断|审稿|验收).{0,24}(?:不一致|已给|对应的|证据|这些|哪|原始|原图|原表|措辞|标签|批注|口径|说法)",
    re.I,
)
_REPHRASE = re.compile(
    r"\b(?:rewrite|rephrase|polish|tighten|condense|summari[sz]e|draft|write|word|state|format|render|translate|"
    r"turn .{0,30}into|make .{0,30}sound).{0,66}(?:heading|footnote|legend|announcement|explanation|"
    r"reader|readable|words?|sentences?|plain language|script|slide|leaflet|caption|lines?|shorter|clearer|paragraph|note)\b|"
    r"写成问答|发言稿|讲稿|顺一下|说得顺|指代歧义|照抄|给.{0,8}补.{0,9}图例|照.{0,8}(?:写|排)|"
    r"(?:整理|换|压|排|改|说|写|译|分)(?:成|为|得).{0,22}(?:说明|易懂|文字|中文|英文|短句|图例|答辩|发言|讲话|讲解|句子|通顺|简介|文案)|"
    r"原数字|原样排|原意不变|措辞.{0,6}(?:自然|简短|明白|通顺)|(?:一页|一行|一段).{0,14}(?:文字|图例|讲稿|解说)",
    re.I,
)


def _explicit_work(words, prior, label, info):
    """Do not use references to a result as evidence to calculate a new one."""
    if _NEXT.search(words) or _MIXED.search(words) or not _EXISTING.search(words):
        return None
    # A nominal "calculation sheet" is an artifact, not a request to calculate.
    verb = _NEW.search(re.sub(r"计算(?:表|书|单|笔记|过程|结果|方法|记录)", "记录", words))
    if verb:
        return None
    review = _JUDGMENT.search(words)
    copy = _REPHRASE.search(words)
    if bool(review) == bool(copy):
        return None
    want = "review" if review else "write"
    if prior == want:
        return None
    if want != label or info["strength"] < 0.68 or info["gap"] < 0.30:
        return None
    return dict(info, original=prior, role=ROUTE[want], cue=(review or copy)[0])


# Treat a verdict about *supplied* work as review. Do not interpret an
# embedded quoted calculation as an extra task or use feedback to confirm it.
_VERDICT = re.compile(
    r"\b(?:defensible|supported by|justifiable|justified|internally consistent|actually (?:correct|true)|"
    r"any flaw|can (?:we|they) (?:say|defend|stand behind|rule out|make this claim)|"
    r"does (?:the|this|our|their|that) .{0,30}(?:still hold|pass|follow|support|meet|suffice)|"
    r"is (?:the|this|our|that|it) .{0,40}(?:a problem|right|valid|a violation|sound|correct|enough|deserved|defensible)|"
    r"(?:is|are) .{0,33}(?:under (?:the|that) (?:wording|rule)|consistent with|justified)|"
    r"(?:should (?:we|I)|can (?:we|I)) (?:accept|reject|trust|defend|agree with)|"
    r"what .{0,45}(?:actually checks|fails here)|what is wrong|sign.off)\b|"
    r"是否正确|对得上吗|够不够|经得起|支撑.{0,6}吗|有没有.{0,10}(?:算错|漏掉|忽略|漏洞|冲突|撞|用错)|"
    r"只看.{0,18}(?:能不能|是否|成立|保留)|只凭|就凭|站得住|成立吗|有没有问题|说得通吗|"
    r"能不能(?:代表|过|保留|填|这么说)|有漏洞吗|用错规则|裁定|守不守恒|是否守恒|能下这个结论|结论.{0,6}还成立|"
    r"是否自洽|有没有把|证明够吗|能把话说|独立对一遍|只判断|只标出|只检查|能否保留",
    re.I,
)
_EDIT = re.compile(
    r"\b(?:speaker notes|oral presentation|accessible description|ordinary language|compact replacement|"
    r"fit in .{0,14}words|headings?|speaker script|survive the edit|(?:draft|compose) the line|"
    r"handout|as a caption|for the newsletter|in my slide|brief description)\b|"
    r"改写|用.{0,8}话交代|译成|翻成|标签.{0,8}字|两句|三句|图下面|附在|并成.{0,10}假设|写进.{0,12}回复|"
    r"语气|口吻|中文句子|讲解词|写成.{0,18}须知|给.{0,10}图注|写明|简报|要写|收个尾|别拔高|图例|书面表达|短语|"
    r"给我一句|保留原|原数字|写进.{0,10}(?:稿|论文)|写得.{0,10}些|压到.{0,5}字",
    re.I,
)
_ARTIFACT = re.compile(
    r"\b(?:signed|comment|proof|report|claim|agreed|rule|solution|quotation|certificate|sheet|schedule|"
    r"question|exhibit|form|summary|earlier|published|footnote|used|written|paper|fixed|already|completed|"
    r"said|says|headline|wording|draft|mark|reviewer|letter|suggested|label|our|this|that|compared|notes|comparison|statement)\b|"
    r"已有|原|论文|口径|规定|结论|表|稿|记录|算过|这(?:两|条|段|句|个|里|张|一|笔|些|项|几)|"
    r"已经|写成|队友|确认|漏掉|定义|公示|材料|报告|文字|数字|通知|统计|老师|评委|程序|验收|图",
    re.I,
)
_IMPLIED_NEW = re.compile(
    r"\b(?:derive|solve|simulate|fit|estimate|predict|compute|calculate|assign|optimise|optimize|"
    r"allocate|select|design|forecast|find|how many|how much|what is the cost)\b|"
    r"计算|求出|测算|选出|重新拟合|提出.{0,9}新|给出.{0,9}最|请算|怎么求|多少个|给个最|求最|算一下|最优.{0,6}方案|"
    r"给我.{0,12}安排|估计一下|预测未来|该用哪|模拟.{0,6}过程|是否存在.{0,7}解",
    re.I,
)


def _supplement(message, intent, words, old, info):
    from transfer_rank import assess

    if (
        not ENABLED
        or not 21 <= len(message) <= 750
        or "\n" in message
        or _MIXED.search(words)
        or _NEXT.search(words)
        or intent["separate_static_output"]
    ):
        return None
    # An available result may be in the quote. The requested operation
    # must be outside it. Parse the affirmative request independently.
    review = _VERDICT.search(words)
    write = _EDIT.search(words)
    recent = assess(message)
    if not recent or recent["terms"] < 6:
        return None
    label, strength, gap = recent["suggested"], recent["strength"], recent["role_gap"]
    if label == "solve" and strength >= 0.7 and not (review or write):
        return None
    artifact = _ARTIFACT.search(message)
    quote = bool(_QUOTES.search(message))
    # A result attributed to a signed document is different from asking
    # the assistant to calculate. Keep mixed calculations out even here.
    words = re.sub(
        r"\b(?:our|the|their|its|that|an earlier) fit\b|fit in (?:about|under|at most|fewer)|"
        r"分配(?:方案|办法|表|结果|方式)|测算报告|拟合(?:过程|结果|准备)|用来拟合|计算(?:给|书|表|结果|值)",
        " ",
        words,
        flags=re.I,
    )
    verb = _IMPLIED_NEW.search(words)
    opinion = "review" if review else "write" if write else None
    if (
        verb
        or _NEW.search(words)
        or re.search(
            r"(?:^|[.!?。！？，])\s*(?:use|build|choose|rebuild|forecast|"
            r"compute|identify the best|what would|how can|how do|求|计算|估计|分配|拟合|设计|优化|怎么|怎样|如何)",
            words,
            re.I,
        )
    ):
        return None
    if (
        old == "review"
        and (
            _RECHECK.search(words)
            or re.search(r"核实|核查|只审|审核|复查|审查|验算|一致性|核算", words)
        )
        and not re.search(
            r"\b(?:draft|reword|edit|rewrite|speaker notes|polish|compose|caption only)\b|"
            r"润色|改写|(?:请|帮我|整理|压缩|用|直接).{0,18}写成|只写|写进|组织成|翻成|誊写|整理成",
            words,
            re.I,
        )
    ):
        return None
    if re.search(
        r"\b(?:why|how).{0,32}(?:simulate|estimate|build|make a model|find|infer)|"
        r"给出.{0,16}(?:数值|最优|分配|估计|预测|公式)|求.{0,8}最|逐步求解|"
        r"(?:再|同时|另|然后|接下来|还需|还要).{0,14}(?:求出|算出|画出|建模|估计|计算|重新设计)",
        words,
        re.I,
    ):
        return None
    literal_check = re.search(
        r"\b(?:is (?:the|that|this|our).{0,40}(?:right|sound|defensible|a problem|internally consistent)|can we defend|"
        r"sufficient evidence|stand behind|are .{0,24}under that wording|is the evidence strong enough)\b|"
        r"有漏洞吗|对得上吗|有没有.{0,10}漏掉|只凭.{0,20}能|说这么满|是不是同一|是否自洽|判断.{0,10}还成立|"
        r"有没有用错|用错规则|够吗|复核.{0,12}口径",
        words,
        re.I,
    )
    literal_write = re.search(
        r"\b(?:speaker notes|survive the edit|compact replacement|fit in .{0,20}words|draft the line)\b|"
        r"写进.{0,18}回复|给.{1,18}图注|语气.{0,10}(?:些|别|要)|写成.{0,15}须知|收个尾|讲解词|合成一句",
        words,
        re.I,
    )
    if bool(literal_check) != bool(literal_write) and (artifact or quote):
        rule = "review" if literal_check else "write"
        if rule != old:
            return dict(
                info,
                original=old,
                role=ROUTE[rule],
                basis="explicit_artifact_request",
                transfer_digest=recent["digest"],
                cue=(literal_check or literal_write)[0],
            )
    if opinion and (artifact or quote) and not (review and write):
        if opinion == old:
            return None
        if (
            label != opinion
            and info["suggested"] != opinion
            and not (intent["work"] != "insufficient" and gap < 0.25 and quote)
        ):
            return None
        return dict(
            info,
            original=old,
            role=ROUTE[opinion],
            basis="review_or_edit",
            transfer_digest=recent["digest"],
            cue=(review or write)[0],
        )
    if (
        intent["additional_work"]
        or old != "solve"
        or label == "solve"
        or info["suggested"] != label
        or not (artifact or quote or _COPY.search(words) or _EXISTING.search(words))
    ):
        return None
    if (
        strength >= 0.50
        and gap >= 0.13
        and info["strength"] >= 0.67
        and info["gap"] >= 0.28
        and not (review and label != "review")
        and not (write and label != "write")
    ):
        return dict(
            info,
            original=old,
            role=ROUTE[label],
            basis="two_readings",
            transfer_digest=recent["digest"],
            transfer_strength=strength,
        )
    return None


_LATER_WRITING = re.compile(
    r"\b(?:also|then|finally|and|separately|next)\s+(?:please |also )?(?:write|compose|draft|rewrite|prepare|polish|"
    r"summari[sz]e|translate)\b|(?:然后|之后|随后|再|最后|另外|同时|并)(?:请|另)?(?:改写|撰写|翻译|写一|起草|重写)",
    re.I,
)
_SEPARATE_GOAL = re.compile(
    r"\b(?:check|review|audit|verify|compute|derive|design|fit|forecast|predict|model|calculate|find)\b|"
    r"\b(?:choose|plan|allocate|decide|select)\b[^.!?\n]{0,100}\b(?:minimi[sz]e|maximi[sz]e)\b|"
    r"\b(?:choose|select|determine|find) (?:the |a |an )?(?:[a-z-]+ ){0,2}(?:routes?|allocations?|schedule|assignment|mix|amounts?|quantities|flows?)\b|"
    r"\b(?:choose|select|decide) which (?:lines?|machines?|sites?|facilities|routes?|links?) to (?:activate|open|build|use)\b|"
    r"(?:制定|选择|分配|安排)[^。！？]{0,45}(?:最低|最大化|最小化|最高)|"
    r"\b(?:is|are|does|can)\s+[^.!?]{1,95}\?|核对|核查|比较|推导|查证|求解|计算|估计|拟合|预测|建模|复核|审查",
    re.I,
)
_ANALYSIS_DUE = re.compile(
    r"(?:^|[.?!]\s*)(?:please )?use .{1,48}\bfor (?:an? )?(?:\w+ )?model of\b|"
    r"(?:^|[.?!;]\s*)(?:please )?(?:determine|build|develop|fit|evaluate|estimate|derive|calculate|compute|forecast|optimi[zs]e|predict|simulate)\b(?! (?:error|table|figure|value|results?)\b)|"
    r"(?:^|[。！？；])\s*(?:请|先)?(?:计算(?!图|书|表|线|值|结果|过程|条件)|推导|拟合|求解|求出|模拟|选出|建立模型|预测未来)|"
    r"(?:^|[。！？])(?:请)?(?:建立|构建|给出|推导|估计|拟合|计算|求出).{0,18}(?:数学模型|方程|最优|系数|概率)",
    re.I,
)
_DOC_DUE = re.compile(
    r"\b(?:attach|add|draft|write|enclose|prepare|compose|produce|supply)\b[^.!?]{0,36}"
    r"\b(?:letter|memo|handout|announcement|poster|report|summary|briefing|caption|article|newsletter)\b|"
    r"(?:写一|起草|撰写|附上|拟一).{0,16}(?:信|摘要|备忘|报告|通知|图注)",
    re.I,
)


# Numbered headings can appear in a single paragraph after PDF extraction.
# Require distinct obligations. A list of chapter headings is not a new task.
_PARTS = re.compile(
    r"\b(?:requirement|task|part|problem|question|objective)\s+(?:[a-z]|\d{1,2}|[ivx]{1,4})\s*[:.)\-]\s*|"
    r"(?:^|\n|[。；])\s*(?:第[一二三四五六七八九十\d]+问|问题[一二三四五六七八九十\d]+)\s*[：:、.]?",
    re.I,
)
_PART_GOAL = re.compile(
    r"(?:^|[.!?]\s*)(?:please\s+)?(?:repeat (?:the |your )?(?:analysis|process|task|part|requirement)s?|"
    r"analy[zs]e|compare|compute|solve|consider (?:other|alternative|generali[sz]ations)|prove|"
    r"how (?:many|far|long|much)|what (?:is|are|would|can|should))\b|"
    r"(?:^|[。！？])\s*(?:请)?(?:比较|设计方案|分析|建立|判断|计算|估计|求解|重新求解|验证|证明)",
    re.I,
)


def mixed_scope(text):
    """Keep explicit separate work outside quotes even if the final sentence asks for copy."""
    if not isinstance(text, str) or len(text) > 10000:
        return False
    words = _QUOTES.sub(" ", text)
    words = re.sub(
        r"(?:不必|不用|请勿|无需|不要求|不要|不再|不能|禁止)[^。；，！？]{1,24}|"
        r"\b(?:no need to|do not|never|don't|without)\s+[^,;.!?]{1,84}",
        " ",
        words,
        flags=re.I,
    )
    sections = _PARTS.split(words)[1:]
    if len(sections) > 1:
        readers = {i for i, s in enumerate(sections) if _DOC_DUE.search(s)}
        if readers and any(
            i not in readers and (_ANALYSIS_DUE.search(s) or _PART_GOAL.search(s))
            for i, s in enumerate(sections)
        ):
            return True
    for m in _LATER_WRITING.finditer(words):
        # "Prepare for execution" is an action. An actual report,
        # memo or briefing must retain its own deliverable.
        if re.search(r"\bprepare$", m[0], re.I) and not re.search(
            r"\b(?:advice|statement|plan document|presentation|playbook|report|letter|notice|memo|"
            r"summary|handout|brief(?:ing)?|caption|instructions?|email|message|guidance|article|newsletter|"
            r"slides?|poster|speech|recommendations?|document|outline|text|explanation|appeal)\b",
            re.split(r"[.!?\n]", words[m.end() : m.end() + 80], maxsplit=1)[0],
            re.I,
        ):
            continue
        if (
            re.search(r"\bwrite$", m[0], re.I)
            and re.match(
                r"\s+(?:next to|beside|in (?:the |each )?(?:cell|column|row|array|field)|"
                r"down (?:the )?(?:id|index|order))\b",
                words[m.end() :],
                re.I,
            )
            and not _DOC_DUE.search(words[m.start() : m.end() + 80])
        ):
            continue
        if _SEPARATE_GOAL.search(words[: m.start()]):
            return True
    return bool(_ANALYSIS_DUE.search(words) and _DOC_DUE.search(words))


def _operation(words, intent):
    """Disambiguate action on an existing object from a new quantity.

    Accept joint signals outside quoted examples only. Return at most one
    reading and decline whenever a second task is explicit.
    """

    def find(pattern):
        return re.search(pattern, words, re.I)

    if (
        _NEXT.search(words)
        or intent["explicit_gap"]
        or intent["separate_static_output"]
        or find(
            r"\b(?:only|just) (?:audit|verify|review|check|proofread|translate|rewrite)\b|"
            r"只(?:核查|复核|审核|翻译|验算)|仅(?:审核|核对|改写)"
        )
    ):
        return None
    # Someone else's writing or checking can be the measured event.
    # Require an explicit comparison or conditional question outside quotations.
    behavior = find(
        r"\b(?:are|would|do|will|does|is)\s+[^.?!;]{0,50}\b(?:users?|clients?|judges?|customers?|"
        r"students?|drivers?|visitors?|members?|participants?|authors?|readers?|people|respondents?)\b"
        r"[^.?!;]{0,55}\b(?:more often|more likely|less often|less likely|tend)\b"
        r"[^.?!;]{0,78}\b(?:if|given|following|after|before|when|once|than)\b|"
        r"(?:用户|客户|顾客|参与者|成员|受访者|学生).{0,35}(?:后|时|以后|若|如果).{0,12}(?:更容易|更倾向|更可能|更常|更频繁)"
    )
    if behavior and not find(
        r"\b(?:your (?:task|job)|review our|rewrite|proofread|caption|draft|translate|audit|verify|already established)\b|"
        r"翻译|只写|改写|标题|润色|核对|复核|现有结论"
    ):
        return "solve", behavior
    # Inputs to a reconstruction are records, not the output being checked.
    numeric = (
        find(
            r"\b(?:find|compute|calculate|derive)\s+(?:the )?P\s*\([^)]{1,55}(?:given|\||｜)|"
            r"(?:求|算|给出)(?:出)?\s*P\s*[（(][^）)]{1,40}[|｜]"
        )
        or (
            find(r"\b(?:replay|reconstruct|simulate)\b|重建|回放|仿真")
            and find(r"timestamps?|service times?|arrivals?|时间戳|服务时长|到达时刻")
            and find(r"\b(?:when|how many|how long|which orders?|what time)\b|何时|多少|多久")
        )
        or (
            find(r"\b(?:every hour|hourly|fixed clock)\b|逐时|每小时|固定时钟")
            and find(r"predictions?|forecasts?|预报|预测")
            and find(r"\b(?:design|build|run|devise|construct)\b|设计|构建|制定")
            and find(r"score|contest|backtest|historical comparison|回测|历史比较|评分")
        )
    )
    if numeric and not find(
        r"\b(?:draft|rewrite|poster|proofread|verify|was this|is this|proposed result|reported result|previous answer)\b|"
        r"起草|润色|复核|核查|验算|原答案|对不对|前问结果"
    ):
        return ("solve", numeric)
    if _MIXED.search(words):
        return None
    # Exclude project nouns and figure keys from the independent-verb test.
    action = re.sub(
        r"设计(?:人员|师|团队|单位|部门|者)|计算(?:轨迹|线|曲线|实线|虚线|值|结果|数据|点|所得|得到)|"
        r"(?:实测|测量)(?:还是|或|与|和)计算|预测(?:误差|线|值|结果)",
        "",
        words,
    )
    if _NEW.search(action) or re.search(
        r"\b(?:solve|compute|find|estimate|derive|simulate|redesign|reallocate|reconstruct|recover|develop|optimi[zs]e|infer)\b|"
        r"提出.{0,5}(?:新|方案)|另给|再算|拟合|求(?:出|解)|新方案|重新安排|怎么分|如何改",
        action,
        re.I,
    ):
        return None
    # A verdict about an existing table or claim has a different output
    # from improving the table, and from polishing the words used for it.
    verify = (
        (
            find(
                r"\b(?:our|this|printed|provided|existing|appendix|report|script|paper|sheet|table|claim|calculation|spreadsheet|worksheet|proposed)\b"
                r"|已列|文中|原表|现有|给定|现成|导出|底稿|图注|图例|提出的|结果表"
            )
            and find(
                r"\b(?:check (?:its|their|whether|if)|(?:method|caption|script) follows|"
                r"(?:flag|mark|spot|pinpoint).{0,35}(?:issues?|mistakes?|conflicts?|discrepanc\w*|errors?)|"
                r"(?:discrepanc\w*|concerns?|issues?|problems?).{0,25}(?:mention|flag|raise)|"
                r"which .{0,25}(?:defend|justify)|mark .{0,45}(?:sound|supported|justified)|"
                r"(?:possible|potential) (?:data |date |timing )?leak(?:age)?|reviewer.?s? comments?)\b|"
                r"(?:列出|标明|指出|查明|核实|查.{0,3}遍).{0,22}(?:错误|误差来源|漏填|冲突|错配|疑点|错位|对不上)|"
                r"(?:哪些|哪项|哪几).{0,18}(?:能保留|证据支持|经得起|有依据|与原文矛盾)"
            )
        )
        or (
            find(r"公式|方程|量纲|等式|单位栏|equation|formula|dimension")
            and find(
                r"(?:能不能|能否|是否)(?:同时|一同)?(?:成立|相容|正确|一致)|单位对吗|consistent with (?:the )?units"
            )
        )
        or (
            find(r"训练|验证|留出|测试集|holdout|training|validation")
            and find(r"重复|两边|跨组|重叠|appears? in both|overlap|leakage")
            and find(r"哪(?:一|些)|列.{0,10}(?:行|编号|号)|所在行|有没有|是不是|identify|flag|list")
        )
        or (
            find(r"\b(?:proposed|existing|given|printed|posted|finished)\b|给定|排好|已有|现有")
            and find(r"roster|schedule|timetable|assignment|排班|时间表|安排表")
            and find(
                r"(?:mark|flag|locate|list|quote|identify).{0,22}(?:conflict|overlap|clash)|"
                r"(?:标出|找出|列出|圈出).{0,12}(?:冲突|重叠)"
            )
        )
    )
    copy = (
        (
            find(
                r"\b(?:tighten|reword|shorten|retitle|retell|condense|abridge|translate|paraphrase|summari[zs]e|"
                r"rearrange|recast|rephrase|simplify|rewrite|render|edit|reorder|typeset|align)\b"
            )
            and find(
                r"\b(?:our|this|the given|existing|these|completed|that|printed|draft|signed|approved|provided|"
                r"current|attached|old|same|supplied|reported|preserve|retain|unchanged)\b"
            )
            and find(
                r"\b(?:titles?|headings?|captions?|section|footnotes?|paragraphs?|slides?|notices?|labels?|"
                r"abstract|notes?|paragraph|report|text|summary|statement|sentences?|wording|legend|prose)\b"
            )
        )
        or (
            find(r"\b(?:as|into|an?|write) (?:the |our )?(?:alt text|accessible description)\b")
            and find(r"\b(?:diagram|chart|photo|picture|figure|drawing|graphic|sketch|image|map)\b")
        )
        or (
            find(r"记号|符号|标号|字母|指代|表头|术语|用词|标题|语序|发言稿|讲稿|致辞|旁白|讲解词")
            and find(
                r"统一|替换|换成|重排|消掉|消除|理顺|串起来|写顺|引用|组织成|连成|衔接|串好|调整措辞|前后对齐"
            )
            and find(
                r"原意|现有|附录|原文|沿用|照旧|原样|照抄|保留|不变|不动|正文|已确认|定稿|盖章|原表"
            )
        )
        or (
            find(r"\b(?:edit|reorder|rearrange|reset|realign|align|reformat|typeset|reflow|polish)\b")
            and find(
                r"\b(?:paragraphs?|section|prose|layout|equations?|definitions?|lines?|captions?|subtitles?)\b"
            )
            and find(
                r"\b(?:unchanged|preserv\w*|retai\w*|as .{0,16}stands?|same voice|impersonal|existing|already)\b"
            )
        )
        or (
            find(r"脚注|图注|图说|通知|通告|论文|正文|批注|说明文字|图例")
            and find(
                r"(?:翻?译|翻|改写)成.{0,10}(?:中文|英文|双语)|合成.{0,3}句|(?:配|补|添|加|拟).{0,9}图注|写顺|"
                r"(?:在|用).{0,12}(?:公告|通知|正文)(?:中|里).{0,9}(?:列出|写明|说明|交代)"
            )
            and find(r"确定|脚注|图中|图里|图例|横轴|纵轴|写了|敲定|定了|顺序|已有|原稿|原文|原句|上述")
        )
    )
    if bool(copy) == bool(verify):
        return None
    if copy and find(
        r"是否|能否|核对|检查|复核|审批|判定|核实|审阅|check whether|verify|audit|correctness"
    ):
        return None
    return ("review", verify) if verify else ("write", copy)


def _quoted_job(message, old, info):
    """A calculation quoted as text for translation or review is not a new demand."""
    if not _QUOTES.search(message):
        return None
    visible = _STOP.sub(" ", _QUOTES.sub(" ", message))
    if (
        _NEXT.search(visible)
        or _MIXED.search(visible)
        or _ANALYSIS_DUE.search(visible)
        or _NEW.search(visible)
    ):
        return None
    edit = re.search(
        r"\b(?:translate|proofread|copyedit|rephrase|reword)\b|翻译|译成|润色|改写", visible, re.I
    )
    audit = re.search(
        r"\b(?:audit|verify|check|review|assess)\b.{0,64}"
        r"(?:consisten|correct|valid|mislead|justifi|quote|passage|logic|units|claim)|"
        r"(?:检查|核对|验证|审核|审查|复核).{0,18}(?:逻辑|说法|引文|原句|一致|正确|成立|量纲)",
        visible,
        re.I,
    )
    if bool(edit) == bool(audit):
        return None
    role = "write" if edit else "review"
    return dict(
        info,
        original=old,
        role=ROUTE[role],
        basis="operation_on_quoted_material",
        cue=(edit or audit)[0],
    )


def _deliverable(words, old, info):
    """A fixed input may lead to an entirely new quantity; require a target verb."""

    def search(pattern):
        return re.search(pattern, words, re.I)

    if search(
        r"\b(?:just|only) (?:audit|review|check|proofread|verify|translate|copy|rewrite)\b|只(?:复核|验算|核对|审核|改写|翻译|润色)"
    ):
        return None
    proposed = search(
        r"\b(?:check|audit|review|verify|examine|assess|evaluate|cross.check) .{0,20}(?:existing|prior|earlier|reported|their|our|submitted)|"
        r"是否.{0,9}(?:属实|成立|妥当|正确|准确)|核查|复核|审核|是否有误|只做校对"
    )
    numeric = search(
        r"\b(?:learn|estimate|derive|select|pick|choose|determine|fit|optimise|optimize|find)\b"
        r"[^.;?!]{0,40}\b(?:cut[- ]?off|threshold|policy|assignment|conversion|mapping|predictor|probability|"
        r"linear interpolant|slope|limits?|parameters?|coefficient|distribution|boundary|strategy|order quantity)\b|"
        r"\b(?:fill in|recover|estimate|predict|interpolate)\b[^.;?!]{0,56}\b(?:unobserved|inside|between)"
        r"[^.?!]{0,45}\b(?:grid|points?|rectangle|measurements?|observations?|knots?)\b|"
        r"(?:请|需要|希望|想要)(?:先|再|用|根据)?.{0,26}(?:检验.{0,8}(?:分布|样本)|报告显著性|"
        r"估计.{0,8}(?:系数|均值|关系|概率|参数)|选出.{0,7}(?:阈值|方案)|求出.{0,10}(?:极值|函数|参数|坐标))"
    )
    if (
        numeric
        and not proposed
        and info["suggested"] == "solve"
        and info["strength"] >= 0.60
        and not search(
            r"\b(?:only|unchanged) (?:copy|write|summari[sz]e|translate|transcribe)|"
            r"\b(?:rewrite|translate|proofread|wording|as printed|verbatim)\b|改写|翻译|照抄|原文|逐字"
        )
    ):
        return dict(info, role=ROUTE["solve"], original=old, basis="new_quantity", cue=numeric[0])
    # Preserve comparisons of two rules that still require computing their
    # common test rows. "Copy" describes a baseline, not the requested work.
    comparison = search(
        r"\bcompare .{0,35}(?:absolute errors?|rmse|mae|forecast errors?).{0,52}(?:both|same|shared|common)|"
        r"同一.{0,8}(?:算|计算|比较).{0,15}(?:误差|MAE|RMSE)|"
        r"(?:写出|给出|推导).{0,16}(?:恢复式|递推式|显式解|计算式|解析式|估计式|分解式)"
    )
    if comparison and not proposed and not search(r"翻译|重排|润色|reword|only the caption|translate"):
        return dict(info, role=ROUTE["solve"], original=old, basis="computed_output", cue=comparison[0])
    fit_copy = search(
        r"\bfit (?:this|the|these|our|that|it)\b[^.!?]{0,24}into [^.!?]{0,30}"
        r"\b(?:words?|lines?|characters?|slides?|sentences?|headings?|label|title|caption)\b"
    )
    if (
        fit_copy
        and info["suggested"] == "write"
        and not proposed
        and not numeric
        and not search(r"\b(?:calculate|verify|derive|predict|audit|also fit|compute|recheck|solve)\b")
    ):
        return dict(info, role=ROUTE["write"], original=old, basis="fixed_wording", cue=fit_copy[0])
    if _MIXED.search(words) or search(
        r"(?:^|[.;?!]\s*)(?:please )?(?:solve|calculate|estimate|simulate|compute|predict|forecast|"
        r"derive|design|find|reconstruct|optimise|optimize|fit|build|select|propose|determine)\b|"
        r"需要.{0,8}(?:重新估计|预测)|(?:另外|再|同时|还要|需要|还需|另请|请)(?:帮我)?(?:求出|估计|计算|算出|选出|建模|求解|优化|预测)"
    ):
        return None
    verify = search(
        r"\b(?:is|was|does|are|can)\b.{0,52}\b(?:reasoning|claim|conclusion|justification|statement|"
        r"explanation|evidence|argument|inference|derivation|assertion|logic|implication)\b.{0,44}"
        r"\b(?:sufficient|valid|supported|sound|defensible|correct|hold|follow|justified|stand|warranted|enough|plausible|allow)\b|"
        r"\b(?:does|do|would|can).{0,42}(?:support|warrant|justify).{0,25}(?:wording|sentence|claim|description)|"
        r"\b(?:what|which).{0,40}(?:gets? wrong|is unjustified|is overstated|is not supported|goes too far)\b|"
        r"(?:审|评|复核|核对|批|帮我看|检查).{0,13}(?:这条|这段|这句|这个|这两句|这行).{0,9}(?:图注|说法|推断|推导|结论|口径|是否)|"
        r"(?:请|只|仅)(?:评|审|批|点评|批注)(?:一下)?这.{0,3}(?:句|行|条|段)|"
        r"(?:换算|结论|推导|表述|断言|等式|计算|评语|论证).{0,7}(?:行不行|自洽吗|矛盾吗|超出假设|有没有问题)|"
        r"(?:标出|查出|指出|圈出|找出).{0,18}(?:超出前提|超出证据|推理漏洞|推断错误|结论错误)|"
        r"(?:推理|说法|解释|结论|证据|理由|推断|论证|观点|依据|逻辑|声称|断言).{0,10}"
        r"(?:站得住|能成立|成立吗|是否成立|能不能|能否|有无|有没有|充分吗|妥当吗|够不够|可靠吗|靠谱吗|是否正确)|"
        r"(?:查|看看|审核|审一审|读一读).{0,14}(?:图例|图注|标注|注释|论证|证据).{0,8}(?:对吗|能否|是否|有没有)"
    )
    wording = search(
        r"\b(?:soften|tone down|make .{0,14}polite|edit for clarity|change the tone|make .{0,20}diplomatic|"
        r"recast|reword|word more gently|improve the flow)\b|"
        r"\b(?:turn|lay out|make|write|arrange|format|compile|present|render|prepare)\b.{0,50}"
        r"\b(?:glossary|list of symbols|table of symbols|notation table|symbol table|two.column table)\b|"
        r"\b(?:put|cast|express|write|present|phrase|sum up|fit|lay out|typeset|turn|arrange|present)\b"
        r"[^.?!;]{0,60}\b(?:language|words?|table|headings?|slides?|title|columns?|plain english|"
        r"abstract|footnote|paragraph|bullet points?|caption)\b|"
        r"(?:(?<!拟)合成|压成|压缩成|改成|浓缩成|归为|排成|分成|拆成|精简到|缩到|改为|拆为)"
        r".{0,9}(?:两|一|三|四|\d+)(?:个?汉字|字|条|句|段|点|行|句话)|"
        r"(?:排成|排版|整理成|整理为|做成|列成|做一|排一|转成|放进).{0,10}(?:表格|符号表|术语表|对照表|三线表|名词表|两列|三列)|"
        r"(?:把|让|将).{0,12}(?:这句|这段|原句|下文|段落|这一句|这段话).{0,12}(?:顺口|通顺|简洁|委婉|流畅|客气|易懂|平实)"
    )
    given = search(
        r"\b(?:supplied|given|symbols?|definitions?|agreed|provided|draft|referee|reply|response|"
        r"current|keep|preserve|as is|fixed|this|these|following)\b|"
        r"下面|下列|如下|已有|所给|给出|定义|假设栏|每条|每句|每段|这几条|原有|保留|留着|保持|不变|不动|原话|这一句|这段|原句|原稿|用词|约定|符号|列头"
    )
    if verify and search(
        r"算一遍|计算一下|重新计算|列出全部解|构造|排出|另选|分别.{0,9}(?:算|选|估|给)|"
        r"\b(?:compute|derive|reconstruct|estimate|simulate|infer|fit|solve)\b"
    ):
        return None
    if (
        verify
        and not wording
        and not search(
            r"\b(?:draft (?:a|an|the)|translate|rewrite|summari[sz]e)\b|拟写|重写|改写|复述|转述|翻译"
        )
    ):
        return dict(info, role=ROUTE["review"], original=old, basis="claim_check", cue=verify[0])
    if (
        wording
        and given
        and not verify
        and not proposed
        and not numeric
        and not (info["suggested"] == "solve" and info["strength"] >= 0.61)
        and not search(
            r"\b(?:fit|estimate|derive|predict|find|calculate|compute)\b.{0,35}(?:parameter|model|function|coefficients?|curves?|data)|"
            r"算出|算一遍|推导公式|拟合曲线|构造模型"
        )
        and (info["suggested"] == "write" or not search(r"\bfit\b|单价|成本|预算"))
    ):
        return dict(info, role=ROUTE["write"], original=old, basis="fixed_wording", cue=wording[0])
    return None


def _joint_work(message, words, info, old):
    """Reconcile two estimates against the action. Keep conflicts and quotes explicit."""
    from transfer_rank import assess

    if len(message) > 920 or "\n" in message or not 22 <= len(message):
        return None
    vote = assess(message)
    if not vote or vote["terms"] < 7:
        return None

    def hit(pattern):
        return re.search(pattern, words, re.I)

    def decision(role, clue):
        return dict(
            info,
            original=old,
            role=ROUTE[role],
            basis="action_and_context",
            cue=clue[0],
            transfer_digest=vote["digest"],
            transfer_strength=vote["strength"],
        )

    if hit(
        r"\b(?:new calculation|rebuild|recalculate|reanaly[sz]e|new model|summary and|then check|"
        r"(?:before|after) (?:drafting|writing|auditing))\b|"
        r"重新(?:计算|拟合|选择|规划|估计|比较)|再(?:算出|建模|安排|审核)|同时(?:给出|设计|计算)|一边.{0,12}一边"
    ):
        return None
    listed = hit(
        r"\b(?:existing|previous|reported|we|our|their|given|those|these|the (?:table|sheet|code|formula|report|log|draft)|"
        r"printed|notes?|treatment|finding|claims?|said|says|reference|file|results?|values?|statement|decision|estimate|caption|"
        r"idea|sign|sample|evidence|appendix|tests?|claim|phrasing|paper|argument|assumption|analysis|last |work)\b|"
        r"表|稿|手册|图|记录|一栏|定义|前提|证据|已有|既有|原|这(?:行|份|条|次|段|个|句|组|些|张|里)|结果|结论|同学|队友|我们|报告|附件|说明|批注|写成|日志|写明|问题里|程序|答案|规则"
    )
    check = hit(
        r"\b(?:check(?:ing)?|verif\w*|review|question|audit|proofread|flag|confirm|inspect|does|accept|"
        r"valid|warranted|credible|justified|interchangeable|equivalent|consistent|contradict\w*|hold up|supported|correct|"
        r"what.{0,20}(?:wrong|error|issue|mislead)|can .{0,20}claim)\b|"
        r"(?:审|核|评|查)(?:核|批|实|对|查|看|阅|证|验|稿|这|哪|对|一下|问题)|"
        r"自洽|准确吗|能过审|够支持|有依据|有无|有误|说得通|能保留|对得上|对不对|行不行|能成立|"
        r"哪些不符|冲突|错在哪|同意吗|是否正确|定位.{0,14}(?:错|不符|冲突)|验这|看看|矛盾|有问题"
    )
    output = hit(
        r"\b(?:wording|glossary|table of|symbol list|list of symbols|symbols|headings?|footnotes?|"
        r"make .{0,22}(?:terse|shorter|readable)|reorganize|spell out|write|copy|draft|rephrase|"
        r"note to|letters?|captions?|prose|slides?|format|shorten|translation|plain language|"
        r"two.column|layout|lay out|markdown table|condense|summari[sz]e|intro|paragraph|word limit|abstract|script)\b|"
        r"符号表|记号表|简表|对照表|三线表|字数|段落|列名|图例|图注|稿子|小标题|说明文字|排成|"
        r"译成|翻译|写成|口语化|精简|照录|语序|排一下|转述|排版|写一|润色|改写|脚注|合并.{0,5}句"
    )
    new = hit(
        r"\b(?:compute|infer|derive|formulate|tune|fit|forecast|predict|solve|calculate|calibrate|"
        r"allocate|optimi[sz]e|estimat\w*|learn|simulate|select|reconstruct|determine|find)\b"
        r"[^.?!]{0,35}\b(?:a|the|which|what|how|new|best|all|this|each|its|both|any|one|our)\b|"
        r"\b(?:how much|how many|which.{0,25}(?:choose|select)|what.{0,14}(?:best|minimum|cheapest|most))\b|"
        r"(?:请|现需|帮忙|试|先|想要|希望|需要|再|并|想|怎么|试着|帮我|现在|另请|重新)(?:帮我|给我|用.{0,12})?"
        r"(?:计算|推导|求解|求|配置|拟合|估计|设计|选|安排|决定|模拟|建模|验证模型|优化)|"
        r"最优.{0,8}方案|求出|算出|给出.{0,8}(?:数值解|参数|最优|预测值|最大值|最小值)|怎么选|何时达到"
    )
    # A terse question may have neither a personal pronoun nor a calculator verb.
    reviewer = hit(
        r"\b(?:second opinion|is (?:that|this) (?:inference|conclusion|result|difference|comparison) (?:justified|defensible|valid)|"
        r"justified by|justified .{0,12}steps|supported by|does .{0,23}support the claim)\b|"
        r"(?:刻度|换算|数字|单位|标注|说明|写法|引用|区分|理由).{0,10}(?:对吗|有误|合适吗|正确吗|对不对)|"
        r"推理.{0,6}(?:问题|意见|矛盾|成立|可疑)|这样.{0,13}(?:合适吗|成立吗|有问题吗|是否妥当)|"
        r"仅凭.{0,12}(?:能否|能够|可以)|请.{0,9}看推理"
    )
    if (
        reviewer
        and not _NEXT.search(words)
        and not hit(
            r"\b(?:recompute|redesign|derive|propose|fit (?:a|an) (?:model|line)|new (?:fit|forecast)|simulate|"
            r"send|draft a|rewrite|summarize|translate)\b|请.{0,10}(?:算出|给出|重新算|写成)|重新求解|重新计算|另写|润色|翻译|改写"
        )
        and info["suggested"] == "review"
    ):
        return decision("review", reviewer)
    if not new and not _NEXT.search(words):
        check_given = hit(
            r"\b(?:corrected value|margin note on|which .{0,25}existing .{0,15}(?:labels?|lines?|entries).{0,13}keep|"
            r"which label.{0,16}keep|as already reported)\b|"
            r"(?:这些|上述|已有|已报|原表).{0,8}(?:数值|结果|记录|数字).{0,12}(?:同时成立|自洽|互相矛盾)"
        )
        prepare = hit(
            r"\b(?:spoken transition|two.line caption|spoken explanation|voice.over|"
            r"transition (?:between|from)|speaker notes|two lines of copy)\b|"
            r"按.{0,5}(?:通过|已定|批准|核准|通过的).{0,9}(?:规则|结果|方案).{0,4}写|"
            r"(?:请|帮我)把.{0,14}(?:定案|核准|已有|确定).{0,12}(?:压成|改为|写进|整理|写成)"
        )
        if check_given and not prepare and info["suggested"] == "review":
            return decision("review", check_given)
        if prepare and not check_given and info["suggested"] == "write":
            return decision("write", prepare)
    # Rewriting an equation in discrete form and deriving an expression
    # are mathematical work. Formatting a frozen formula is different.
    derive = hit(
        r"\b(?:trace (?:the )?motion|locate (?:the )?first|pick (?:the )?.{0,13}(?:settings|gains)|"
        r"end.of.stage readings|terminal voltage|how to keep .{0,16}running away|simulate .{0,30}steps)\b|"
        r"\b(?:fitting (?:and|or) selection|assign .{0,22}probabilit\w*|probabilities .{0,28}assign|"
        r"derive (?:a|the) .{0,26}equation|specify (?:a|the) .{0,28}(?:model|estimator)|"
        r"need a difference equation|estimate .{0,36}unknowns?|what is the .{0,12}(?:posterior|likelihood))\b|"
        r"(?:改写成|化为|写成|转成|推导).{0,22}(?:递推式|递推公式|状态空间|离散更新|差分方程)|"
        r"(?:怎么|怎样|请|能否).{0,16}(?:修正|重估|校准|恢复|反求).{0,17}(?:分数|概率|阈值|权重|参数|关系)"
    )
    if (
        derive
        and info["suggested"] == "solve"
        and vote["suggested"] == "solve"
        and not hit(
            r"\b(?:do not|only transcribe|review only|without changing|verbatim)\b|照抄|不许改|不要重新|照录|只写|只改|只复核"
        )
    ):
        return decision("solve", derive)
    if new and new[0] == "算出" and re.search(r"算出(?:的|来(?:的)?|过的)", words):
        if not re.search(r"请.{0,12}算出|给出|再算|重新计算|需要求解|求出|另请", words):
            new = None
    # A judgement about an existing bound is an audit even when "fit"
    # means fit for publication. A check on a model we still have to
    # construct is a separate stage of the new numerical request.
    judgment = hit(
        r"\b(?:is|are|was|were)\b[^.!?]{0,55}\b(?:counted correctly|fit to (?:publish|print|keep)|"
        r"justified by|supported by|being counted twice|internally valid|defensible as (?:printed|written))\b|"
        r"请只(?:判定|判断|核实|查|看).{0,22}(?:是否符合|是否满足|合规|是否正确)|"
        r"\b(?:feasibility verdict|judge (?:the |our |an )?(?:existing|proposed)|how persuasive|"
        r"how convincing|soundness of|on the (?:given|supplied|available) evidence|"
        r"(?:support|justify) .{0,16}(?:claim|conclusion|statement|interpretation))\b|"
        r"只给评语|互评|能否声称|有无.{0,8}泄漏|有没有.{0,8}当时.{0,9}(?:未知|不知|没法知道)|"
        r"(?:批注|审阅|证据|推断|说法).{0,18}(?:质疑|够不够|能否支持|有问题)|"
        r"只(?:评|审|批|查|验算|核查)这(?:一句|句话|个结论|项|个数|种说法)"
    )
    if (
        judgment
        and not new
        and (
            listed
            or hit(
                r"\b(?:included|checked|charged|printed|concluded|payoff|bookkeeping)\b|已交|据此写|批注"
            )
        )
    ):
        return decision("review", judgment)
    fixed = hit(
        r"\b(?:board copy|noticeboard text|two.line notice|credit line|typeset .{0,15}in latex)\b|"
        r"\b(?:typeset|reformat|align|copy)\b[^.!?]{0,70}\b(?:display|equation|array|latex|formula|symbols?|legend)\b|"
        r"\b(?:draft|write|produce|prepare)\b.{0,42}\b(?:credit|acknowledge?ments?|source line|byline|caption)\b|"
        r"\b(?:suggest|give|write|draft|choose|supply).{0,25}(?:subheadings?|headings?|section titles?|captions?)\b|"
        r"(?:需要|给我|请写|麻烦).{0,14}(?:放进|写进|放入|用于).{0,10}(?:小节|简报|摘要|信里|信中|结论|局限性)|"
        r"(?:给|为).{0,22}(?:段落|小节|报告|摘要|方案|表|图|附录).{0,12}(?:起|取|拟|加).{0,6}标题"
    )
    if (
        fixed
        and info["suggested"] == "write"
        and not hit(
            r"\b(?:calculate|forecast .{0,15} next|estimate|prove|derive|optimize|solve)\b|推导|测算|计算|优化|估计|审核|复核"
        )
    ):
        return decision("write", fixed)
    if check and not new and not _NEXT.search(words):
        explicit = hit(
            r"\b(?:valid as|interchangeable|consistent story|treatment of|is that (?:right|correct)|"
            r"claim stands|justify (?:that|the)|checking the wording|holds up)\b|"
            r"(?:请|只)(?:查|核对|评|核实)这(?:句话|一句话|两句|个结论|条说法)|定位.{0,16}(?:不符|问题|冲突|错误)|看看.{0,10}(?:量级|符号|方向|量纲|对不对)|"
            r"(?:帮忙|只|单独|只需)(?:验这|核这|核对这|校验这)|(?:是否|能否|够|能不能)(?:通过|保留|支持|推出)|过审吗|自洽吗"
        )
        if (
            explicit
            and info["suggested"] != "solve"
            and (listed or _QUOTES.search(message))
            and not hit(
                r"translate|rewrite|reword|draft (?:a|an|the)|照录|改成|请写|润色|请.{0,5}写成|翻译|只做排版"
            )
        ):
            return decision("review", explicit)
    if output and not new and not check and not _MIXED.search(words):
        act = hit(
            r"\b(?:lay out|reorgani[zs]e|typeset|reformat|copy verbatim|format|print as|"
            r"turn .{0,20}into|keep .{0,20}unchanged)\b|照录|照抄|排一下|排成|简表|照原样|重排|列表头|按.{0,20}写一"
        )
        facts = hit(
            r"\b(?:given|as supplied|these|previous|our|those|provided|following|agreed|exactly|"
            r"symbols?|no total|already|same|listed)\b|原文|以下|数据|按|沿用|用这|单位|保留|不加|已给|就是|依次|照录"
        )
        if (
            act
            and facts
            and info["suggested"] != "solve"
            and not hit(r"sample size|fit a model|估计|最大化|拟合|重新安排|尽量少|最短路")
        ):
            return decision("write", act)
    if info["suggested"] != vote["suggested"]:
        return None
    agreement = info["suggested"]
    if agreement == "solve":
        action = hit(
            r"\b(?:suggest|design|select|learn|derive|tune|choose|fit|estimate|specify|recover|determine|formulate|"
            r"predict|infer|assign|identify|optimise|optimize|break .{0,23}into|"
            r"turn .{0,35}(?:scores?|estimates?) into)\b|"
            r"能否.{0,16}(?:改成|算出|转成|估计|求|标定)|请给|请算|想求|推导|求最|决定|算出|求出|估计|拟合"
        )
        if (
            action
            and info["strength"] >= 0.84
            and vote["strength"] >= 0.71
            and vote.get("proposal")
            and vote.get("score", 0) >= 0.13
            and len(vote["fragments"]) >= 3
            and not hit(
                r"only (?:check|verify|review|translate|audit)|(?:no|without) new (?:calculations?|model)|"
                r"do not|don't|quote|rewrite|only (?:an? )?(?:caption|memo)|不要建模|只(?:校对|用原结果|核查|审|复核|验算|写|翻译|改写)|"
                r"已定稿|不需计算|只看现有|不要重新计算"
            )
        ):
            return decision("solve", action)
        return None
    if new or _MIXED.search(words) or _NEXT.search(words):
        return None
    if info["strength"] < 0.53 or vote["strength"] < 0.39:
        return None
    if (
        agreement == "review"
        and check
        and (listed or _QUOTES.search(message))
        and not hit(
            r"\b(?:write|draft|prepare|make|produce) (?:a|an|the) (?:memo|letter|review|report|note|caption)\b|"
            r"改写|翻译|润色|写成|撰写|起草"
        )
    ):
        return decision("review", check)
    if (
        agreement == "write"
        and output
        and not check
        and (listed or _QUOTES.search(message))
        and not hit(
            r"\b(?:accuracy|audit|verify|underlying formula|correctness)\b|求解|核实|检查|推断|说法是否"
        )
    ):
        return decision("write", output)
    return None


def _fixed_material(words, old, info):
    """Give explicit work on an existing artifact precedence over its content."""
    query = re.search(
        r"\b(?:is|was|are|were|would) .{0,30}(?:entry|answer|record|statement|value|row|average|label|calculation).{0,23}"
        r"(?:defensible|justified|legitimate|correct|valid|admissible|consistent|sound|hold up)\b|"
        r"\b(?:where|why|how)\b.{0,34}\b(?:proof|reasoning|argument|derivation|conclusion).{0,14}(?:fails?|goes wrong|breaks down)\b|"
        r"(?:找出|查找|圈出|指出|辨认).{0,7}(?:错抄|抄错|误抄|写错|算错|记错|抄反)|"
        r"(?:这笔|这处|这个点|这一格|这项|这步|这条|该项).{0,9}(?:该不该|能不能|是否应该).{0,4}(?:保留|接受|通过|撤销)",
        words,
        re.I,
    )
    draft = re.search(
        r"\b(?:need|prepare|typeset|return|format|provide|produce|make|generate|write|want)\b.{0,36}"
        r"\b(?:notation table|(?:symbol|glossary) table|table of (?:symbols|notation)|csv(?: block| table)?|tsv(?: block| table)?)\b|"
        r"(?:整理|压缩|概括|转述|改写|合并|汇总)(?:成|为).{0,5}(?:段|句|文字|短文|表格|列表)",
        words,
        re.I,
    )
    if not (draft or query) or (draft and query):
        return None
    if _MIXED.search(words) or re.search(
        r"\b(?:calculate|simulate|solve|model|derive|fit|estimate|compute|predict|forecast|optimise|optimize|"
        r"compare|find the best|find all|select the|what is the (?:best|optimal|correct))\b|"
        r"(?:请|先|再|重新|并|另外|求|还要|须|需)(?:.{0,3})(?:拟合|预测|推导|估计|计算|求解|建模|优化|比较)|"
        r"算出|选出|推算|构造|求出",
        words,
        re.I,
    ):
        return None
    if query and not re.search(
        r"\b(?:translate|reword|draft a|write a|rewrite|edit|copyedit)\b|润色|翻译|改写|转述",
        words,
        re.I,
    ):
        return dict(info, role=ROUTE["review"], original=old, basis="claim_check", cue=query[0])
    if (
        draft
        and info["suggested"] == "write"
        and info["strength"] >= 0.70
        and not _RECHECK.search(words)
        and re.search(
            r"columns?|headings?|preserve|order|given|supplied|include|symbols?|latex|"
            r"报告|原文|说明|原稿|给出|给定|这几|下列|下面|已有|表格|按.{0,8}顺序",
            words,
            re.I,
        )
    ):
        return dict(info, role=ROUTE["write"], original=old, basis="fixed_wording", cue=draft[0])
    return None


def route(message, intent):
    """Offer a bounded second opinion. Keep explicit refusals and mixed work."""
    if (
        not ENABLED
        or not isinstance(message, str)
        or not 16 <= len(message) <= 1350
        or intent["explicit_gap"]
        or intent["work"] == "insufficient"
        or re.search(r"\f|\n\s*\n|(?:^|\n)\s*(?:\d+[.)]|[A-Z][.)]|第.{1,3}问)", message)
    ):
        return None
    if mixed_scope(message):
        return None
    words = _STOP.sub(" ", _QUOTES.sub(" ", message))
    if _NEXT.search(words):
        return None
    if re.search(
        r"(?:^|[.?!]\s*)(?:please )?(?:audit|check|verify|review|inspect)\b[^.!?]{0,70}"
        r"\b(?:before|then|and|after)\s+(?:edit|reword|rewrit|polish|draft|translat)|"
        r"(?:核对|复核|审查|核查).{0,30}(?:再|并|后)(?:润色|改写|重写|起草)",
        words,
        re.I,
    ):
        return None
    if re.search(
        r"^\s*(?:please )?(?:prove|derive|establish a proof|construct a proof|show mathematically)\b|"
        r"^\s*(?:请)?(?:(?:证明|推导)(?!中|里|稿|过程|书|页|如下|显示|的|见|[:：])|给出证明|给出一个反例|构造反例)",
        words,
        re.I,
    ):
        return None
    action = bool(_NEW.search(words))
    check = bool(_RECHECK.search(words))
    writing = bool(_COPY.search(words))
    info = score(message)
    label = info["suggested"]
    if info["signals"] < 5:
        return None
    old = "write" if intent["work"] == "writing" else "review" if intent["work"] == "reuse" else "solve"
    # A quoted brief may carry the analytical verbs. Only the outer
    # utterance tells us whether to speak, check, or determine a new value.
    oral = re.search(
        r"\b(?:spoken aloud|read aloud|natural to say|one breath|read it out|as a spoken|"
        r"for a narrator|voice.over)\b|口头表达|口播|念出来|说出来|朗读",
        words,
        re.I,
    )
    if (
        oral
        and _QUOTES.search(message)
        and re.search(
            r"keep .{0,16}(?:facts?|meaning|details?)|rephrase|reword|make .{0,18}sound|"
            r"保留.{0,10}(?:原意|数字|事实)|更自然|顺口",
            words,
            re.I,
        )
        and not (
            action
            or _RECHECK.search(re.sub(r"\bsays?\b", " ", words, flags=re.I))
            or _MIXED.search(words)
        )
    ):
        return dict(info, original=old, role=ROUTE["write"], basis="spoken_copy", cue=oral[0])
    # A verification step can accompany a requested calculation. Require
    # a fresh target and measured inputs, with no existing answer to vet.
    if (
        old == "review"
        and not (writing or _QUOTES.search(message) or _MIXED.search(words))
        and not re.search(
            r"\b(?:only (?:audit|check|review|verify|assess|examine|flag)|"
            r"no (?:new |further )?(?:model|calculation|estimate|changes?)|"
            r"do not|without (?:fitting|computing|changing|estimating|calculating|deriving)|"
            r"proposed (?:answer|solution|rule)|claim\w*|the proof|this argument|"
            r"audit\w*|signed.off|leave .{0,30}intact|check (?:our|the existing|this|their)|"
            r"identify .{0,22}(?:mistakes?|typos?|errors?|conflicts?)|"
            r"their answer|someone said|submitted|existing solution|worksheet|already (?:computed|reported))\b|"
            r"只核|复查|只评|核对|已有方案|是否成立|对不对|结论能否|已给结果|有人说|此前报告|不要|不再|只需|不要重算|无需",
            words,
            re.I,
        )
    ):
        ask = re.search(
            r"\b(?:what is|find|calculate|estimate|give|determine)\b.{0,56}"
            r"(?:largest (?:absolute )?(?:gap|difference)|minimum (?:total )?cost|maximum (?:volume|throughput)|"
            r"smallest (?:total )?(?:cost|bill)|first (?:action|command|decision))\b|"
            r"\b(?:can|could|would) .{0,70}(?:distinguish|identify|uniquely recover|separate)\b|"
            r"(?:截止|之前|结束前).{0,15}(?:至多|最多).{0,13}(?:几|多少)|"
            r"至少需要多少|求.{0,10}(?:最大绝对差|最优反馈|最大流量)",
            words,
            re.I,
        )
        context = re.search(
            r"\b(?:variance|observations?|uniformly|distributed|per tick|squared|"
            r"readings?|control input|gains?|measurements?|independent|error law|command|capacity)\b|"
            r"运力|转运|发车|误差|状态方程|测量|记录时刻|容量",
            words,
            re.I,
        )
        if (
            ask
            and context
            and (
                len(re.findall(r"\d+", words)) >= 2
                or (
                    re.search(r"forever|infinite horizon|无限时域", words, re.I)
                    and re.search(r"quadratic|squared|二次型|平方", words, re.I)
                    and re.search(r"minimi[sz]\w*|optimal|最低|最小", words, re.I)
                )
            )
        ):
            return dict(info, original=old, role=ROUTE["solve"], basis="requested_value", cue=ask[0])
    # A fresh trajectory can be followed by a check of its own balance.
    # The latter does not turn the whole request into a review of old work.
    computed = re.search(
        r"^\s*(?:please\s+)?(?:route|propagate|simulate)\s+(?:the |these |a |interval |given |observed )*"
        r"(?:inflows?|flows?|water|hydrographs?|discharges?)\b|"
        r"^(?:请)?(?:计算|模拟|演算|推求).{0,16}(?:出流|入流过程|河段水位)",
        words,
        re.I,
    )
    if (
        computed
        and re.search(r"reservoir|storage|reach|inflow|rating curve|河段|蓄量|库容", words, re.I)
        and not (_COPY.search(words) or re.search(r"only check|audit only|仅核对|只复查", words, re.I))
    ):
        return (
            None
            if old == "solve"
            else dict(info, original=old, role=ROUTE["solve"], basis="new_quantity", cue=computed[0])
        )
    fixed = _fixed_material(words, old, info)
    if fixed:
        return None if fixed["role"] == intent["work"] else fixed
    joint = _joint_work(message, words, info, old)
    if joint:
        return None if joint["role"] == intent["work"] else joint
    binding = _deliverable(words, old, info)
    if binding:
        return None if binding["role"] == intent["work"] else binding
    quoted = _quoted_job(message, old, info)
    if quoted:
        return None if quoted["role"] == intent["work"] else quoted
    scope = _operation(words, intent)
    if scope:
        role, witness = scope
        if role == old and role != "solve":
            return None
        return dict(info, original=old, role=ROUTE[role], basis="requested_operation", cue=witness[0])
    extra = _supplement(message, intent, words, old, info)
    if extra:
        return extra
    if label == "solve":
        return None
    explicit = _explicit_work(words, old, label, info)
    if explicit:
        return {**explicit, "basis": "artifact_and_operation"}
    if intent["additional_work"] or _MIXED.search(words):
        return None
    if old == label:
        return None
    # Existing explicit restrictions are not relaxed by a statistical vote.
    if old != "solve" or action or intent["work"] == "insufficient":
        return None
    if not (check or writing):
        return None
    if label == "write" and check and not writing:
        return None
    if label == "review" and writing and not check:
        return None
    if label == "review" and not re.search(
        r"\b(?:reported|old|original|assumption|observed|as stated|review|existing|proposed|signed|claims?|says|figure|sheet|entry|"
        r"answer|proof|claim|published|label|pass|breach|draft|already|results?|rate|article|our|sample|fail|log|units?|justified)\b|"
        r"报告|声称|原|稿|旧|已有|给了|写成|核一|结果|表|记录|这.{0,6}(?:数|句|条)|查验|推导|同学|给出过|审阅|审查|审一遍|推论|有没有|程序|规定|日志|计算单|队友|附件|这份|数据集",
        message,
        re.I,
    ):
        return None
    if info["strength"] < 0.56 or info["gap"] < 0.20:
        return None
    return dict(info, original=old, role=ROUTE[label], basis="separated_role")
