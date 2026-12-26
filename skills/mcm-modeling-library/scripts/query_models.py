#!/usr/bin/env python3
"""Search supplied model knowledge; never open original private materials."""
import argparse
from functools import lru_cache
import json
import math
import re
from pathlib import Path

HINTS={'optimization':['优化','规划','约束','容量','资源','目标函数','整数',
                       'optimization','constraint','capacity','resource','allocation','integer','binary'],
       'discrete':['图论','有向图','无向图','最短路','路径','网络流','背包','动态规划','组合',
                   'graph','path','network flow','knapsack','dynamic programming','combinatorial'],
       'evaluation':['评价','排名','排序','权重','指标','evaluation','ranking','weight','criterion'],
       'statistics':['回归','检验','置信','关联','分布','统计','效应',
                     'regression','hypothesis test','confidence','association','distribution','statistics'],
       'time-series':['时间序列','时序','季节','预测未来','波动',
                      'time series','forecast','forecasting','seasonal','volatility'],
       'machine-learning':['分类','聚类','学习','神经网络','特征','识别',
                           'classification','clustering','machine learning','neural network','feature'],
       'mechanisms':['微分','守恒','机理','热方程','生态','动力',
                     'differential','conservation','mechanism','heat equation','ecology','dynamics'],
       'simulation':['仿真','模拟','排队','随机过程','蒙特卡洛','马尔可夫',
                     'simulation','queue','stochastic process','monte carlo','markov'],
       'inverse':['反演','隐变量','校准','逆问题','病态','可识别',
                  'inverse','calibration','ill posed','identifiability'],
       'numerical':['插值','求根','积分','数值','线性代数',
                    'interpolation','root finding','integration','numerical','linear algebra'],
       'signals-images':['信号','图像','频谱','滤波','几何','小波',
                         'signal','image','spectrum','filter','geometry','wavelet'],
       'games':['博弈','联盟','策略','合作','竞争','game','coalition','strategy','cooperation','competition'],
       'control':['控制','反馈','卡尔曼','稳定','状态估计','control','feedback','kalman','stability','state estimation']}

# The catalog prose is mostly Chinese. These are lexical translations, not
# suitability rules: retain the same candidate-only boundary as other matches.
QUERY_TRANSLATIONS={
    'forecast':('预测',), 'forecasting':('预测',),
    'time series':('时序','时间序列'), 'seasonal':('季节',),
    'integer':('整数',), 'binary':('二元','0-1'),
    'resource':('资源',), 'allocation':('分配',),
    'capacity':('容量',), 'constraint':('约束',),
    'optimization':('优化',), 'regression':('回归',),
    'classification':('分类',), 'clustering':('聚类',),
    'svm':('支持向量',), 'support vector machine':('支持向量',), '支持向量机':('支持向量',),
    'calibration':('校准',), 'identifiability':('可识别',),
    'conservation':('守恒',), 'simulation':('仿真','模拟'),
    'ranking':('排名','排序'), 'interpolation':('插值',),
    'wavelet':('小波',), 'feedback':('反馈',)}


def normalize(text):return re.sub(r'[^a-z0-9\u4e00-\u9fff]+','',text.lower())


def contains_phrase(text,phrase):
    """Use ASCII token boundaries; preserve Chinese substring lookup."""
    if re.fullmatch(r'[a-zA-Z0-9\s_-]+',phrase):
        words=re.findall(r'[a-z0-9]+',phrase.lower())
        if not words:return False
        pattern=r'(?<![a-z0-9])'+r'[\s_,\-–—]+'.join(map(re.escape,words))+r'(?![a-z0-9])'
        return re.search(pattern,text.lower()) is not None
    normalized=normalize(phrase)
    return bool(normalized) and normalized in normalize(text)


@lru_cache(maxsize=1)
def route_index():
    path = Path(__file__).resolve().parents[1] / 'assets/task-routes.json'
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def knowledge_gaps(query):
    return [rule['note'] for rule in route_index().get('gaps', [])
            if any(contains_phrase(query, t) for t in rule['signals'])
            and any(contains_phrase(query, t) for t in rule['context_any'])]


def narrow_context(hits):
    """Filter ambiguous phrases, retaining explicit multi-output requests."""
    topics = {r['id'] for r, _ in hits}
    weak_tradeoffs = {'costs and benefits', 'benefits and costs', 'cost and benefit',
                      'risks and benefits', 'benefit and risk', '风险和收益'}
    result = []
    for rule, found in hits:
        topic = rule['id']
        if topic == 'multicriteria' and topics.intersection({'population-response','ecological-coupling'}):
            if found and set(found) <= weak_tradeoffs:
                continue
        if topic == 'share-association' and topics.intersection({'population-response','ecological-coupling'}):
            # A growth rate can have units of inverse time. A share needs a denominator.
            if found and 'rate' in found and not any(
                    t in rule['signals'] and t != 'rate' for t in found):
                continue
        result.append((rule, found))
    return result


def match_routes(query):
    """Find topics, not facts. A negation or mention is not a verified condition."""
    hits = []
    for rule in route_index()['routes']:
        if any(contains_phrase(query, term) for term in rule.get('unless', [])):
            continue
        found = [term for term in rule['signals'] if contains_phrase(query, term)]
        if rule['id']=='rank-exit' and found and all(t in ('last two','last place')for t in found):
            if not any(contains_phrase(query,t) for t in ('eliminated','elimination','judges save','contestant',
                    'contestants','fan votes','bottom two','rank sum','combined rank')):
                continue
        if rule['id']=='reservation-limit' and found and all(term in ('no shows','no show','多订') for term in found):
            if not any(contains_phrase(query, t) for t in ('capacity','reservation','reservations',
                    'show up','bookings','airline','seats','ticket','compensation','容量','限额','预约','座位','票')):
                continue
        if rule['id']=='traffic' and found and all(t in ('traffic','flow') for t in found):
            if any(contains_phrase(query,t) for t in ('online','website','telecom','routers','packets')):
                continue
        # Ambiguous signals need an independent contextual cue. Trigger words
        # are evidence of a topic, never of a card's mathematical assumptions.
        if found and 'context_any' in rule:
            context = [term for term in rule['context_any'] if contains_phrase(query, term)]
            # A short standalone lookup should find the ledger. Generic
            # mentions in a narrative still need a separate context.
            direct = (rule['id']=='calendar-action' and query.strip().lower() in {
                '手续费','历史回放','交易佣金','交易成本','交易日历','休市日',
                'transaction fee','transaction fees','transaction costs','trading schedule'})
            if not context and not direct:
                continue
            found += context
        if found:
            hits.append((rule, found))
    hits = narrow_context(hits)
    topics = {rule['id'] for rule, _ in hits}
    if 'conditional-choice' in topics and not any(contains_phrase(query,t) for t in
            ('time series','seasonal forecast','demand forecast','sales forecast','时间序列','销售预测','季节预测')):
        hits = [(r,h)for r,h in hits if r['id']!='forecast']
    if 'shortest-negative' in topics:
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'shortest']
    if 'integer' in topics:
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'allocation']
    if 'event-warning' in topics and not any(contains_phrase(query, t) for t in
            ('time series', 'seasonal', '时序', '时间序列', '季节性', '需求预测', 'daily demand')):
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'forecast']
    # For a group contrast, a prospective target outranks it only when the
    # prompt actually asks for a forecast. Association is secondary to class.
    if 'group-effects' in topics and not any(contains_phrase(query, t) for t in
            ('预测', '预警', 'predict', 'forecast', 'early warning')):
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'event-warning']
    if 'classification' in topics:
        hits.sort(key=lambda x: x[0]['id'] == 'association')
    if 'occupancy' in topics and 'seasonal' in topics and not any(
            contains_phrase(query, t) for t in ('季节性','seasonality','seasonal forecast','seasonal naive')):
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'seasonal']
    if 'event-location' in topics and 'space-time-spread' in topics:
        hits.sort(key=lambda x: x[0]['id'] == 'space-time-spread')
    if 'search-update' in topics and 'siting' in topics and any(contains_phrase(query, t) for t in
            ('update', 'posterior', 'failed searches', 'missed detections', 'repeat search',
             '更新', '后验', '未发现', '复搜', '漏检')):
        # A location chosen before observing a failed search must be
        # distinguished from an updated search order after the observation.
        hits.sort(key=lambda x: x[0]['id'] != 'search-update')
    if 'first-passage' in topics:
        hits.sort(key=lambda x: x[0]['id'] in {'preference-choice','population'})
    if 'event-frequency' in topics:
        hits.sort(key=lambda x: x[0]['id'] == 'discrete-capacity')
    if 'budget-portfolio' in topics:
        hits.sort(key=lambda x: x[0]['id'] in {'ranking', 'preference-choice'})
    if topics.intersection({'classification', 'misclassification', 'composition', 'share-association',
                            'event-frequency', 'space-time-spread', 'panel-change', 'traffic'}):
        hits.sort(key=lambda x: x[0]['id'] in {'forecast', 'validation-transfer'})
    if 'misclassification' in topics and 'classification' in topics:
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'classification']
    if 'traffic' in topics and 'share-association' in topics:
        # Varying the share as a controlled input is a different task from
        # treating the share itself as the response.
        if not any(contains_phrase(query,t) for t in ('affect the share','explain the share',
                'explain the proportion','influence the percentage','占比的影响','影响占比')):
            hits = [(rule, found) for rule, found in hits if rule['id']!='share-association']
    return hits


def route_priority(query):
    score = {'ts-naive': 172, 'ml-preprocessing-validation': 171,
             'stat-intervals': 170} if query.strip() == '预测' else {}
    for rule, hits in match_routes(query):
        # Full method names outrank topic discovery. Rank within each route by
        # specificity and role, not alphabetic order of every card in a family.
        specificity = min(8, max(len(normalize(term)) for term in hits))
        if rule['id'] in {'integer', 'shortest-negative', 'seasonal', 'battery', 'votes',
                          'event-warning', 'composition', 'traffic', 'balance', 'misclassification',
                          'space-time-spread', 'geometric-packing', 'event-frequency', 'share-association',
                          'observed-onset', 'observed-crossing', 'local-stability', 'population-response',
                          'calendar-action', 'frontier-switch', 'fixed-regret',
                          'ordered-departures','episode-audit','reservation-limit','local-action',
                          'conditional-choice','rank-exit','participant-factors','same-ballots'}:
            specificity += 15
        if rule['id'] in {g['route'] for g in route_index()['gaps']}:
            specificity += 22
        for position, method in enumerate(rule['methods']):
            if method.get('role') in ('contrast','relaxation'):
                continue
            points = 170 + specificity + min(3, len(hits)) - 12 * position
            name = method['card']
            score[name] = max(score.get(name, 0), points)
    return score


def version_conflict(query, card_id):
    # A name shared by two generations does not make packages interchangeable.
    for card, base, supported in [('ts-chronos3', 'chronos', '3'), ('ml-tabpfn4', 'tabpfn', '4')]:
        if card_id == card:
            versions = re.findall(r'(?<![a-z0-9])' + base + r'[-_ ]*v?(\d+(?:\.\d+)?)', query.lower())
            return bool(versions) and not any(v in {supported, supported + '.0'} for v in versions)
    return False


COMMON_TERMS = frozenset("""
    a an and are as at be by can do does for from has have how if in into is it its
    may of on or our so that the their then this to use using what when whether which
    while will with without would you your model models modeling problem results
    compare find build develop determine give explain estimate analysis data
    set sets other additional observations better interesting part parts time some
    create any during these both different through across over
    take related indicate given source first second before effects need order
    show all should include such much place below modelled
""".split())


def explicit_name(text, term):
    # Ambiguous package APIs and names are commonly verbs or surnames.
    if term.lower() == 'map':
        return (bool(re.search(r'(?<![A-Za-z0-9])MAP(?![A-Za-z0-9])', text)) and
                (text.strip() == 'MAP' or any(contains_phrase(text, word) for word in
                 ('estimate', 'estimator', 'estimation', 'inference', 'posterior', 'prior',
                  'bayesian', 'likelihood', '估计', '后验', '先验', '贝叶斯', '似然'))))
    if term.lower() in {'opening', 'closing', 'solve', 'assignment', 'boost', 'ford', 'adam',
                        'weak', 'chan', 'terry', 'bradley', 'engle', 'granger', 'carlo', 'monte'}:
        if term.lower()=='adam' and re.search(r'\badam\s+(?:optimizer|optimisation|optimization)\b',text,re.I):
            return True
        if term.lower()=='assignment' and contains_phrase(text,'assignment problem'):
            return True
        if term.lower()=='solve' and re.search(r'\b(?:linalg\.)?solve\s*\(',text,re.I):
            return True
        if term.lower() != text.strip().lower():
            return False
    return contains_phrase(text, term)


def named_cards(cards, text):
    """Preserve explicitly mentioned methods, even outside the route shortlist.

    A mention may be an exclusion or a comparator. No adoption is inferred.
    Short acronyms use ASCII boundaries, including when surrounded by Chinese.
    """
    found = {}
    aliases = {'ts-sarima':['SARIMA'], 'ts-gm11':['GM(1,1)'], 'ts-gm1n':['GM(1,N)'],
               'ts-gm21':['GM(2,1)'], 'ml-random-forest':['random forest','RF'],
               'opt-milp':['mixed integer linear programming'], 'opt-lp':['linear programming'],
               'stat-logit':['logistic regression'], 'ml-kmeans':['k-means'],
               'ml-gradient-boosting':['gradient boosting'], 'stat-ols':['OLS'],
               'stat-negative-binomial':['negative binomial'], 'ml-gaussian-process':['Gaussian process']}
    tokens = {}
    for card in cards:
        for term in re.findall(r'[A-Za-z][A-Za-z0-9]{2,}', card['name']):
            if term.isupper() or (term[0].isupper() and term.upper() != 'WEAK'):
                tokens.setdefault(term.lower(), set()).add(card['id'])
    for card in cards:
        cid = card['id']
        if version_conflict(text, cid):
            continue
        name = card['name']
        terms = [cid, name, *card.get('aliases', []), *aliases.get(cid, [])]
        terms += [token for token, ids in tokens.items() if ids == {cid}]
        for term in terms:
            if len(normalize(term)) < 3 and not (term.isupper() and len(term) == 2):
                continue
            if explicit_name(text, term):
                found[cid] = term
                break
    if 'opt-milp' in found and found.get('opt-lp') == 'linear programming':
        found.pop('opt-lp')
    return found


def validate_cards(cards):
    if not isinstance(cards,list):raise ValueError('Catalog cards must be an array')
    seen=set()
    for card in cards:
        if not isinstance(card,dict):raise ValueError('Each catalog card must be an object')
        if nonfinite(card):raise ValueError('Card contains nonfinite numbers')
        for key in ['id','name','purpose','family','kind','knowledge_level']:
            if not isinstance(card.get(key),str) or not card[key].strip():raise ValueError('Card needs a nonempty '+key)
        if card['id'] in seen:raise ValueError('Duplicate model id: '+card['id'])
        seen.add(card['id'])
        if card['family'] not in HINTS:raise ValueError('Unknown card family: '+card['family'])
        if card['kind'] not in ['model','method','solver','auxiliary']:raise ValueError('Unknown card kind')
        if card['knowledge_level'] not in ['INDEXED_ONLY','THEORY_GUIDE_REVIEWED','REFERENCE_IMPL_TESTED','REAL_CASE_REPRODUCED']:raise ValueError('Unknown knowledge level')
        for key in ['aliases','assumptions']:
            values=card.get(key,[])
            if not isinstance(values,list) or not all(isinstance(x,str) and x.strip() for x in values):raise ValueError(key+' must be an array of nonempty strings')


def nonfinite(value):
    if isinstance(value,float):return not math.isfinite(value)
    if isinstance(value,dict):return any(nonfinite(x) for x in value.values())
    if isinstance(value,(list,tuple)):return any(nonfinite(x) for x in value)
    return False


def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate JSON key: '+key)
        result[key]=value
    return result


def reject_constant(value):raise ValueError('Nonfinite JSON number: '+value)


def search(cards,query='',family=None,identifier=None,limit=10):
    validate_cards(cards)
    if not isinstance(query,str):raise ValueError('Query must be a string')
    if family is not None and family not in HINTS:raise ValueError('Unknown selected family')
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError('limit must be 1..1000')
    if identifier is not None:
        if not isinstance(identifier,str) or not identifier.strip():raise ValueError('Model id must be a nonempty string')
        result=[c for c in cards if c['id']==identifier]
        if not result:raise ValueError('Unknown model id: '+identifier)
        if family and result[0]['family']!=family:raise ValueError('Model id conflicts with selected family')
        return result
    query=query.strip(); nq=normalize(query)
    terms={term for term in re.findall(r'[a-z][a-z0-9_-]*',query.lower())
           if len(term)>1 and term not in COMMON_TERMS}
    if query and query.lower() in COMMON_TERMS:
        return [c for c in cards if (not family or c['family']==family) and
                any(query.lower()==t.lower() for t in (c['id'],c['name'],*c.get('aliases',[])))][:limit]
    translated={word for phrase,words in QUERY_TRANSLATIONS.items()
                if contains_phrase(query,phrase) for word in words}
    ranked = route_priority(query) if query else {}
    if not ranked and knowledge_gaps(query) and not named_cards(cards, query):
        return []
    narrative = len(terms) >= 5 or len(normalize(query)) > 42
    scored=[]
    for card in cards:
        if family and card['family']!=family:continue
        if version_conflict(query, card['id']):continue
        names=[card['name'],card['id']]+card.get('aliases',[])
        score=0
        if not query:score=1
        else:
            for name in names:
                nn=normalize(name)
                if nq and nq==nn:score=max(score,500)
                elif nq and nn and contains_phrase(name,query):score=max(score,70)
                elif len(nn)>=2 and explicit_name(query,name):score=max(score,220)
            body=' '.join(names+[card['purpose'],' '.join(card.get('assumptions',[]))])
            if nq and query.lower() not in COMMON_TERMS and contains_phrase(body,query):score=max(score,35)
            score+=sum(8 for term in terms if explicit_name(query,term) and contains_phrase(body,term))
            # Broad families only suggest a fallback for a query with no
            # identified route. Avoid filling a precise hit with alphabetic noise.
            if not ranked and not narrative:
                score+=sum(4 for hint in HINTS.get(card['family'],[]) if contains_phrase(query,hint))
            bonus=0
            for word in translated:
                # An explicit translated title outranks an incidental mention
                # in a different model's prose (e.g. RBF is not RBF-SVM).
                if any(contains_phrase(name,word) for name in names):bonus+=60
                elif contains_phrase(body,word):bonus+=8
            if narrative and not ranked and not bonus and score < 16:
                score=0
            score+=min(80,bonus)
            score=max(score,ranked.get(card['id'],0))
        if score:scored.append((score,card))
    return [c for score,c in sorted(scored,key=lambda pair:(-pair[0],pair[1]['id']))[:limit]]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',type=Path,default=Path(__file__).resolve().parents[1]/'assets/catalog.json')
    p.add_argument('--query',default='');p.add_argument('--family',choices=list(HINTS));p.add_argument('--id');p.add_argument('--limit',type=int,default=10);p.add_argument('--full',action='store_true');a=p.parse_args()
    if not 1<=a.limit<=1000:p.error('limit must be 1..1000')
    try:
        payload=json.loads(a.catalog.read_text(),object_pairs_hook=unique_object,parse_constant=reject_constant)
        if not isinstance(payload,dict) or 'cards' not in payload:raise ValueError('Catalog must be an object with cards')
        cards=payload['cards'];result=search(cards,a.query,a.family,a.id,a.limit)
        if not a.full:result=[{k:c[k] for k in ['id','name','family','kind','knowledge_level','purpose']} for c in result]
        print(json.dumps({'status':'MATCHES' if result else 'NO_MATCH','results':result,
                          'gaps':knowledge_gaps(a.query) if a.query and not a.id else [],
                          'note':'Matches are candidate knowledge, not a suitability or correctness verdict.'},ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as exc:
        print(json.dumps({'status':'ERROR','error':str(exc)},ensure_ascii=False));return 2


if __name__=='__main__':raise SystemExit(main())
