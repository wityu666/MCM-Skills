"""Exact rank feasibility for a single observed exit and a bottom-two save."""
import math
from numbers import Real,Integral


def _matching(allowed):
    count=1
    for used,size in enumerate(allowed):
        if size<=used:return 0
        count*=size-used
    return count


def rank_support(judge_ranks, focal, *, tie='fans'):
    """Count strict fan orders matching last or bottom-two membership.

    Smaller ranks are better. Judge ranks, including ties, are supplied by
    the caller. Sum judge and fan ranks, resolve equal sums by better fan
    or judge rank. Python focal is zero-based. Returned vectors are ordered
    by fan rank 1 to n for the focal competitor. The counts do not imply
    probabilities unless the distribution on orders is explicitly uniform.
    """
    ranks=list(judge_ranks);n=len(ranks)
    if not 2<=n<=18 or any(isinstance(x,bool) or not isinstance(x,Real)
            or not math.isfinite(x) or not 1<=x<=n or (2*x)%1 for x in ranks):
        raise ValueError('supply 2..18 positive integer or half-integer judge ranks within range')
    if isinstance(focal,bool) or not isinstance(focal,Integral) or not 0<=focal<n:
        raise ValueError('expected a zero-based focal index')
    if tie not in ('fans','judges'):raise ValueError('specify fans or judges')
    ranks=[float(x)for x in ranks]
    def key(i,j):return ranks[i]+j, j if tie=='fans' else ranks[i]
    last=[];pair=[]
    for t in range(1,n+1):
        limit=key(focal,t)
        # Each rival can beat focal using a prefix of the remaining ranks.
        size=sorted(sum(key(i,j)<limit for j in range(1,n+1) if j!=t)
                    for i in range(n) if i!=focal)
        exact=_matching(size)
        # Omit one rival's restriction. A permutation in which all beat
        # the focal was counted n-1 times, one with one worse rival once.
        once=sum(_matching(size[:i]+size[i+1:])for i in range(n-1))
        last.append(exact)
        pair.append(once-(n-2)*exact)
    if not all(0<=a<=b<=math.factorial(n-1) for a,b in zip(last,pair)):
        raise ArithmeticError('order counting invariant violated')
    return dict(total=math.factorial(n),last=sum(last),bottom_two=sum(pair),
                last_by_rank=last,bottom_two_by_rank=pair)
