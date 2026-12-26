from pathlib import Path
import math,sys,itertools
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from rank_support import rank_support


@pytest.mark.parametrize('ranks',[[1,2],[1.5,1.5],[1,2,3],[1,2.5,2.5,4],[2,2,2,4.5,4.5],
                                   [3,1,5,2,6,4],[4,6,2,7,3,5,1]])
@pytest.mark.parametrize('tie',['fans','judges'])
def test_against_full_enumeration(ranks,tie):
    n=len(ranks);counts=np.zeros((2,n,n),int)
    for p in itertools.permutations(range(1,n+1)):
        seq=sorted(range(n),key=lambda i:(ranks[i]+p[i],p[i] if tie=='fans' else ranks[i]))
        counts[0,seq[-1],p[seq[-1]]-1]+=1
        for i in seq[-2:]:counts[1,i,p[i]-1]+=1
    for i in range(n):
        r=rank_support(ranks,i,tie=tie)
        assert r['total']==math.factorial(n)
        assert r['last_by_rank']==counts[0,i].tolist()
        assert r['bottom_two_by_rank']==counts[1,i].tolist()
        assert r['last']==sum(r['last_by_rank']) and r['bottom_two']==sum(r['bottom_two_by_rank'])


def test_large_tie_and_partition():
    out=[rank_support(range(1,19),i)for i in range(18)]
    assert sum(x['last']for x in out)==math.factorial(18)
    assert sum(x['bottom_two']for x in out)==2*math.factorial(18)
    r=rank_support([9.5]*18,0)
    assert r['last_by_rank']==[0]*17+[math.factorial(17)]
    assert r['bottom_two_by_rank']==[0]*16+[math.factorial(17)]*2


@pytest.mark.parametrize('r,f,t',[([0,2],1,'fans'),([1],0,'fans'),([1,2],True,'fans'),
    ([1,2],2,'fans'),([1,2],0,'random'),([1,2.2,3],0,'fans'),([1,np.nan],0,'fans'),
    ([1,False],0,'fans'),([1]*19,0,'fans')])
def test_bad(r,f,t):
    with pytest.raises(ValueError):rank_support(r,f,tie=t)
