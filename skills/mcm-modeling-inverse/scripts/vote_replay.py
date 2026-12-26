"""Compare four vote rules on each *same* complete latent share draw."""
from numbers import Integral,Real
import numpy as np


def vote_replay(scores,shares,*,judge_weight=.5,tie='fans',bottom=1):
    """Fan orders are strict. Judge ties receive midranks.

    scores are nonnegative totals in one round. shares is (draws, entries),
    row sums one. Return one-based best-to-worst permutations and bottom
    sets under either aggregation, plus a proxy exit if the lower-scoring
    of the last two is removed by judges (combined order breaks score ties).
    For bottom>1 rescue is unspecified and not simulated. Do not interpret
    any result as a new season history or a probability of an actual save.
    """
    x=np.asarray(scores);v=np.asarray(shares)
    if (x.ndim!=1 or len(x)<2 or x.dtype.kind not in 'iuf'
            or not np.isfinite(x).all() or np.any(x<0) or not np.max(x)>0):
        raise ValueError('one round of nonnegative public totals with positive sum')
    if (v.ndim!=2 or v.shape[1]!=len(x) or len(v)<1 or v.dtype.kind not in 'iuf'
            or not np.isfinite(v).all() or np.any(v<0) or np.any(v>1)):
        raise ValueError('one full share vector per row')
    if (isinstance(bottom,(bool,np.bool_)) or not isinstance(bottom,Integral)
            or not 1<=bottom<len(x) or tie not in ('fans','judges')
            or isinstance(judge_weight,(bool,np.bool_)) or not isinstance(judge_weight,Real)
            or not 0<=judge_weight<=1):
        raise ValueError('invalid exit count, tie rule or weight')
    x=x.astype(float);v=v.astype(float)
    if (not np.isfinite(x).all() or np.any(np.abs(v.sum(1)-1)>1e-10)
            or (np.diff(np.sort(v,axis=1),axis=1)==0).any()):
        raise ValueError('require finite totals and normalized shares with strict fan ranks')
    total=float(x.sum())
    if not np.isfinite(total):raise ValueError('rescale public totals')
    j=x/total
    order=np.argsort(-x)
    _,start,k=np.unique(-x[order],return_index=True,return_counts=True)
    jr=np.empty(len(x))
    jr[order]=np.repeat(start+(k+1)/2,k)
    fr=np.argsort(np.argsort(-v,axis=1),axis=1)+1
    secondary=-v if tie=='fans'else np.broadcast_to(-x,v.shape)
    def outcome(loss):
        ranking=np.lexsort((-v,secondary,loss),axis=1)
        low=ranking[:,-1];second=ranking[:,-2]
        alt=np.where(x[second]<x[low],second,low)+1 if bottom==1 else None
        return dict(order=ranking+1,exits=np.sort(ranking[:,-bottom:]+1,axis=1),save_exit=alt)
    a=outcome(-(judge_weight*j+(1-judge_weight)*v))
    b=outcome(jr+fr)
    return dict(share=a,rank=b,disagree=np.any(a['exits']!=b['exits'],axis=1),
                judge_ranks=jr,fan_ranks=fr)
