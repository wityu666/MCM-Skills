from pathlib import Path
import sys
import numpy as np
import pytest
from scipy.optimize import brentq

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from heat2d import heat2d


def grid(n):
    p=np.stack(np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,n+1)),axis=-1).reshape(-1,2)
    a=np.arange((n+1)**2).reshape(n+1,n+1)[:-1,:-1].ravel()
    return p,np.vstack([np.column_stack([a,a+1,a+n+2]),np.column_stack([a,a+n+1,a+n+2])])


def run(n=2,init=0.,**kw):
    return heat2d(*grid(n),init,**dict({
        'conductivity':1.,'capacity':1.,'exchange':2.,'ambient':1.,'dt':.005,'steps':40},**kw))


def test_integrate_and_conserve():
    a=run(6,keep_every=13)
    assert a['temperature'].shape==(5,49)
    assert np.allclose(a['time'],[0,.065,.130,.195,.2])
    assert abs(a['areas'].sum()-1)<1e-13 and abs(a['rim_weights'].sum()-4)<1e-13
    assert a['rim_edges'].shape==(24,2)
    assert abs(a['energy'][:,2]).max()<1e-12
    assert np.max(abs(a['temperature'][-1]@a['areas']-a['energy'][:,1].sum()))<1e-12
    assert a['temperature'][-1].min()>0 and a['temperature'][-1].max()<1


def test_insulated_nonuniform_initial_data():
    init=np.random.default_rng(18).uniform(size=49)
    out=run(6,init,exchange=0,keep_every=1)
    assert np.ptp(out['temperature']@out['areas'])<1e-12
    assert np.ptp(out['temperature'][-1])<np.ptp(init)
    assert np.allclose(run(2,3,ambient=3)['temperature'],3)
    a=run(4,0,capacity=2,source=3,exchange=0,steps=5,dt=.2)
    assert np.allclose(a['temperature'][-1],1.5)
    b=run(3,1,capacity=2,ambient=0,exchange=0,face_exchange=2,steps=5,dt=.2)
    assert np.allclose(b['temperature'][-1],1/1.2**5)


def test_linear_fields_and_independent_robin_solution():
    # u(x,t)=cos(mu*(x-.5))cos(mu*(y-.5))exp(-2*mu^2*t)
    # solves k=h=1 except here h=2, so mu*tan(mu/2)=2.
    mu=brentq(lambda m:m*np.tan(m/2)-2,.01,3.)
    errors=[]
    for n in (6,12,24):
        x,_=grid(n)
        init=np.prod(np.cos(mu*(x-.5)),axis=1)
        r=run(n,init,ambient=0,dt=.08/(n*n),steps=n*n)
        exact=init*np.exp(-2*mu**2*.08)
        errors.append(np.sqrt(r['areas']@(r['temperature'][-1]-exact)**2))
    assert errors[-1]<.001 and max(np.array(errors[1:])/errors[:-1])<.36


def test_orientation_invariant():
    x,f=grid(3)
    kw=dict(ambient=20,conductivity=.4,capacity=2,exchange=1.3,dt=.07,steps=5)
    a=heat2d(x,f,x[:,0],**kw)
    r=heat2d(x@np.array([[0,1],[-1,0]])+2,f[:,::-1],x[:,0],**kw)
    assert np.allclose(a['temperature'],r['temperature'])
    assert np.allclose(a['energy'],r['energy'])


def test_variable_robin_flux_and_sparse_crossing():
    x,_=grid(4)
    same=run(4,exchange=np.full(len(x),2.),keep_every=1)
    assert np.array_equal(same['temperature'][-1],run(4)['temperature'][-1])
    h=.1+5*x[:,0]
    dense=run(4,exchange=h,keep_every=1)
    state=dense['temperature']
    assert np.max(abs(dense['energy'][:,2]))<1e-12
    assert np.allclose((1-state[1:])@(h*dense['rim_weights'])*.005,dense['energy'][:,1])
    assert state[-1,14]>state[-1,10]
    v=.4*state[7]+.6*state[8]
    result=run(4,exchange=h,probe=(12,v[12]))
    assert len(result['time'])==2
    event=result['crossing']
    assert event['bracket']==(7,8) and abs(event['time']-.005*7.6)<1e-12
    assert np.allclose(event['temperature'],v,atol=1e-12)
    assert run(2,probe=(4,1.5))['crossing'] is None
    assert run(2,probe=(4,0))['crossing']['time']==0
    assert run(2,init=1,ambient=0,probe=(4,.9))['crossing'] is not None


@pytest.mark.parametrize('kw',[{'exchange':[1,2]},{'exchange':[1]*8+[-.1]},
                               {'probe':(9,0)},{'probe':(1.2,.3)},{'probe':(0,float('nan'))},
                               {'probe':(True,0)},{'probe':(1,)}])
def test_invalid_coefficient_and_probe(kw):
    with pytest.raises(ValueError):run(2,**kw)


@pytest.mark.parametrize('pa',[dict(capacity=0),dict(exchange=-1),dict(steps=True),dict(steps=0),
       dict(source=[0.,1.]),dict(ambient=np.inf),dict(keep_every=0),dict(dt=True),dict(conductivity=np.nan)])
def test_invalid_inputs(pa):
    with pytest.raises(ValueError):run(**pa)


@pytest.mark.parametrize('kind',['duplicate','unused','flat','nonmanifold','unsorted','wrong_index','duplicate_xy'])
def test_bad_mesh(kind):
    x,f=grid(1)
    if kind=='duplicate':f=np.vstack([f,f[0]])
    if kind=='unused':x=np.vstack([x,[5,6]])
    if kind=='flat':x[3]=[.2,0.]
    if kind=='nonmanifold':x=np.vstack([x,[5,6]]);f=np.vstack([f,[0,3,4]])
    if kind=='unsorted':f=f.astype(float);f[0,0]=.5
    if kind=='wrong_index':f[0,0]=10
    if kind=='duplicate_xy':x[3]=x[0]
    with pytest.raises(ValueError):
        heat2d(x,f,0,conductivity=1,capacity=2,exchange=1,ambient=1,dt=1,steps=1)
