"""Nine named annual controls, all on a single release clock.

Input is a complete 25-year prefix. For the underlying raw release check,
first use annual_issue or a validated equivalent. Do not interpolate a
gap or pick a shorter prefix because a later target survived. Forecasts
compare on the same allowed range. None is a hindsight selector.
"""
import numpy as np
if __package__:
    from .stable_paths import annual_path
    from .share_guard import share_guard
    from .annual_blend import annual_blend
    from .panel_trend import _plain
    from .panel_reversion import _tick
else:
    from stable_paths import annual_path
    from share_guard import share_guard
    from annual_blend import annual_blend
    from panel_trend import _plain
    from panel_reversion import _tick

NAMES=("guard","last","mean5","mean25","blend","drift","damped","line","five_ends")


def annual_references(history,horizon,*,bounds,delay=0):
    """Produce nine n-by-h arrays. No values outside released history.

    drift uses the two extreme dates. line uses a least-squares slope
    through all 25 levels. five_ends compares the means of the earliest and
    latest five years. Each starts from the final realized level. The other
    controls are level, short mean, long mean, guard, blend and damped paths.
    """
    x=_plain(history,2);box=_plain(bounds,1)
    n,m=x.shape
    h,d=_tick(horizon),_tick(delay)
    if m!=25 or len(box)!=2 or not box[0]<box[1] or x.min()<box[0]or x.max()>box[1]:
        raise ValueError("Use 25 consecutive in-range values per series")
    if h<=0 or d<0 or h+d>=2**52:
        raise ValueError("Check the horizon and the release lag")
    with np.errstate(over="raise",invalid="raise",divide="raise"):
        try:
            if not np.isfinite(box[1]-box[0]):
                raise ValueError("Rescale the original units")
            t=d+np.arange(1,h+1)
            centered=np.arange(-12.,13.)
            last=x[:,[-1]]
            def project(k):
                return np.clip(last+k[:,None]*t,*box)
            def call(fn):
                return np.asarray([fn(row,h+d,bounds=box.tolist())["path"][d:] for row in x])
            # Subtract a local level before forming the slope to avoid
            # cancellation from a large measurement origin.
            z=(x-last)
            mean=np.clip(last+z.mean(1,keepdims=True),*box)
            recent=np.clip(x[:,[-1]]+z[:,-5:].mean(1,keepdims=True),*box)
            controls={
                "guard":call(share_guard),
                "last":np.repeat(last,h,axis=1),
                "mean5":np.repeat(recent,h,axis=1),
                "mean25":np.repeat(mean,h,axis=1),
                "blend":call(annual_blend),
                "drift":project((x[:,-1]-x[:,0])/24.),
                "damped":call(annual_path),
                "line":project(z@centered/(centered@centered)),
                "five_ends":project((z[:,-5:].mean(1)-z[:,:5].mean(1))/20.),
            }
            if any(v.shape!=(n,h) or not np.isfinite(v).all() or v.min()<box[0] or v.max()>box[1] for v in controls.values()):
                raise ValueError("Invalid path in the common measurement domain")
        except (FloatingPointError,OverflowError) as exc:
            raise ValueError("Rescale history and bounds") from exc
    return dict(status="COMPARATORS",names=list(NAMES),steps=t,delay=d,history=25,forecasts=controls)
