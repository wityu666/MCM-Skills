import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from local_stability import local_stability

STABLE="LOCALLY_ASYMPTOTICALLY_STABLE"


def run(matrix, clock="continuous", **kw):
    return local_stability(matrix,**dict({"time":clock,"residual":1e-14,"residual_tol":1e-11},**kw))


@pytest.mark.parametrize("matrix,clock,status,margin",[
    ([[-2]],"continuous",STABLE,2),([[-2]],"discrete","UNSTABLE",-1),
    ([[0.6]],"continuous","UNSTABLE",-0.6),([[0.6]],"discrete",STABLE,0.4),
    ([[0,-0.7],[0.7,0]],"continuous","INCONCLUSIVE_BOUNDARY",0),
    ([[0,-0.7],[0.7,0]],"discrete",STABLE,0.3),
    ([[-1,0],[0,-0.1]],"discrete","INCONCLUSIVE_BOUNDARY",0),
    ([[-1e-10]],"continuous","INCONCLUSIVE_BOUNDARY",1e-10),
    ([[0.0]],"continuous","INCONCLUSIVE_BOUNDARY",0),
    ([[-0.01,-8],[8,-0.01]],"continuous",STABLE,0.01),
    ([[-0.01,-8],[8,-0.01]],"discrete","UNSTABLE",1-np.hypot(8,0.01))])
def test_clock_changes_the_boundary(matrix,clock,status,margin):
    out=run(matrix,clock)
    assert out['margin']==pytest.approx(margin,abs=1e-13)
    assert out['status']==status


def test_euler_step_can_be_unstable_for_stable_system():
    jac=np.diag([-1.,-5.])
    assert run(jac)['status']==STABLE
    assert run(np.eye(2)+0.39*jac,'discrete')['status']==STABLE
    assert run(np.eye(2)+0.40*jac,'discrete')['status']=='INCONCLUSIVE_BOUNDARY'
    assert run(np.eye(2)+0.41*jac,'discrete')['status']=='UNSTABLE'


def test_independent_diagonalizable_reference():
    rng=np.random.default_rng(717)
    for n in range(1,9):
        basis=np.linalg.qr(rng.normal(size=(n,n)))[0]
        for _ in range(7):
            d=rng.uniform(-1.6,0.3,n)
            a=(basis*d)@basis.T
            assert run(a)['margin']==pytest.approx(-max(d))
            assert run(a,'discrete')['margin']==pytest.approx(1-max(abs(d)))


def test_unconfirmed_equilibrium_and_fragile_spectrum():
    assert run([[-1]],residual=0.1)['status']=='RESIDUAL_TOO_LARGE'
    assert run([[-1]],residual=1e-11)['status']==STABLE
    assert run([[-1,1],[0,-1]])['status']=='INCONCLUSIVE_NUMERICS'
    assert run([[1e-15]],margin_tol=0)['status']=='INCONCLUSIVE_BOUNDARY'
    assert run([[-1e-5]],margin_tol=1e-4)['status']=='INCONCLUSIVE_BOUNDARY'


@pytest.mark.parametrize('bad',[[],[1,2],[[1,2]],[[np.inf]],[[np.nan,1],[0,0]],[[1j]],[[True]],[['2']]])
def test_invalid_matrix(bad):
    with pytest.raises(ValueError):
        run(bad)


@pytest.mark.parametrize('kw',[dict(time='unknown'),dict(residual=-1),dict(margin_tol=False),
                               dict(residual_tol=float('nan')),dict(residual=[0])])
def test_invalid_clock_or_residual(kw):
    with pytest.raises(ValueError):
        run([[-1.]],**kw)
