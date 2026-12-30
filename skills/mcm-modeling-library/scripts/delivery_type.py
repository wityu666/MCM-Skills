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
    r"(?:无需|不必|不要|不得|别再|别替|不用|不重|不再|不需|只读|未作)[^。！？，；]{0,34}",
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
    r"\b(?:letter|memo|handout|announcement|poster|report|summary|briefing|caption)\b|"
    r"(?:写一|起草|撰写|附上|拟一).{0,16}(?:信|摘要|备忘|报告|通知|图注)",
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
    for m in _LATER_WRITING.finditer(words):
        # "Prepare for execution" is an action. An actual report,
        # memo or briefing must retain its own deliverable.
        if re.search(r"\bprepare$",m[0],re.I) and not re.search(
                r"\b(?:advice|statement|plan document|presentation|playbook|report|letter|notice|memo|"
                r"summary|handout|brief(?:ing)?|caption|instructions?|email|message|guidance|article|newsletter|"
                r"slides?|poster|speech|recommendations?|document|outline|text|explanation|appeal)\b",
                re.split(r"[.!?\n]",words[m.end():m.end()+80],maxsplit=1)[0],re.I):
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
        r"\b(?:solve|compute|find|estimate|derive|simulate|redesign|reallocate)\b|"
        r"提出.{0,5}(?:新|方案)|另给|再算|拟合|求(?:出|解)|新方案|重新安排|怎么分|如何改",
        action,
        re.I,
    ):
        return None
    verify = (
        (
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
        find(r"\b(?:edit|reorder|rearrange|reset|realign|align|reformat|typeset|reflow|polish)\b")
        and find(
            r"\b(?:paragraphs?|section|prose|layout|equations?|definitions?|lines?|captions?|subtitles?)\b"
        )
        and find(
            r"\b(?:unchanged|preserv\w*|retai\w*|as .{0,16}stands?|same voice|impersonal|existing|already)\b"
        )
    ) or (
        find(r"脚注|图注|图说|通知|通告|论文|正文|批注|说明文字|图例")
        and find(
            r"(?:翻?译|翻|改写)成.{0,10}(?:中文|英文|双语)|合成.{0,3}句|(?:配|补|添|加|拟).{0,9}图注|写顺|"
            r"(?:在|用).{0,12}(?:公告|通知|正文)(?:中|里).{0,9}(?:列出|写明|说明|交代)"
        )
        and find(r"确定|脚注|图中|图里|图例|横轴|纵轴|写了|敲定|定了|顺序|已有|原稿|原文|原句|上述")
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
    action = bool(_NEW.search(words))
    check = bool(_RECHECK.search(words))
    writing = bool(_COPY.search(words))
    info = score(message)
    label = info["suggested"]
    if info["signals"] < 5:
        return None
    old = "write" if intent["work"] == "writing" else "review" if intent["work"] == "reuse" else "solve"
    quoted = _quoted_job(message, old, info)
    if quoted:
        return None if quoted["role"] == intent["work"] else quoted
    scope = _operation(words, intent)
    if scope:
        role, witness = scope
        if role == old:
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
