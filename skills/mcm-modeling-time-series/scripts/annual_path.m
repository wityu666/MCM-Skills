function out = annual_path(y,h,bounds,budget)
%ANNUAL_PATH Robust slopes with a bounded long-horizon displacement.
% y ends at the last published year. Bounds are supplied in data units.
% Pass [] for absent bounds or an absent mean absolute deviation budget.
    narginchk(2,4);
    if nargin<3, bounds=[]; end
    if nargin<4, budget=[]; end
    validateattributes(y,{'double'},{'real','finite','vector','nonempty'});
    validateattributes(h,{'double'},{'integer','scalar','positive','finite','real'});
    y=y(:); n=numel(y);
    if ~isempty(bounds)
        validateattributes(bounds,{'double'},{'real','finite','vector','numel',2});
        assert(bounds(1)<bounds(2) && min(y)>=bounds(1) && max(y)<=bounds(2));
    end
    scale=[];
    if n>1
        scale=mean(abs(diff(y)));
        assert(isfinite(scale));
    end
    cap=[];
    if ~isempty(budget)
        validateattributes(budget,{'double'},{'real','finite','nonnegative','scalar'});
        assert(n>1);
        cap=budget*scale;
        assert(isfinite(cap));
    end
    out=struct('n',n,'origin',n-1,'reference',y(n),'horizon',h,'scale',scale, ...
        'mae_penalty_limit',cap,'bounds',bounds,'recent',[],'stable',[],'trend',[]);
    if n<8
        out.status='SHORT_HISTORY'; out.path=repmat(y(n),h,1);
        out.raw=out.path; out.shrink=0; out.mae_penalty_bound=0;
        return
    end
    x=y(max(1,n-15):n);
    s=pair_slope(x(end-4:end));
    m=pair_slope(x(max(1,end-8):end));
    v=pair_slope(x);
    mid=median([s,m,v]);
    dx=diff(x); g=median(dx(end-6:end));
    d=(x(end)-x(1))/(numel(x)-1);
    r=min(1,max(0,(direction_consistency(x(end-4:end))-.4)/.5));
    t=min(1,max(0,(direction_consistency(x)-.3)/.6))*double(sign(s)==sign(v) && s~=0);
    loc=.5*(s+mid)*(.15+.85*r);
    far=t*(.5*mid+.25*s+.25*d);
    med=(.4*g+.3*mid+.3*d)*(.4+.6*t);
    j=(1:h)';
    bend=@(w) -w*expm1(-j/w);
    w=.65;
    if ~isempty(bounds), w=.4; end
    raw=y(n)+(1-w)*(loc*bend(5)+far*(bend(32)-bend(5)))+w*(med*bend(8)+.1*d*bend(20));
    assert(all(isfinite(raw)));
    if ~isempty(bounds), raw=min(bounds(2),max(bounds(1),raw)); end
    delta=mean(abs(raw-y(n)));
    assert(isfinite(delta));
    fac=1;
    if ~isempty(cap) && delta>0, fac=min(1,cap/delta); end
    pred=y(n)+fac*(raw-y(n));
    if ~isempty(bounds), pred=min(bounds(2),max(bounds(1),pred)); end
    out.status='CANDIDATE'; out.recent=r; out.stable=t; out.shrink=fac;
    out.trend=struct('short',s,'medium',m,'long',v,'local',loc,'far',far,'medium_run',med);
    out.raw=raw; out.path=pred; out.mae_penalty_bound=mean(abs(pred-y(n)));
end

function slope=pair_slope(x)
    [i,j]=find(triu(true(numel(x),numel(x)),1));
    slope=median((x(j)-x(i))./(j-i));
end

function t=direction_consistency(x)
    den=sum(abs(diff(x)));
    assert(isfinite(den));
    t=0;
    if den>0, t=min(1,abs(x(end)-x(1))/den); end
end
