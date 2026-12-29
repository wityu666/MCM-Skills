function r=phase_reversion(y,h,period,cycles,tau,coverage)
%PHASE_REVERSION A fixed forecast, separate from the weekly selector.
% Use one value per slot, NaN for missing. Last slot must be observed.
    narginchk(1,6);
    if nargin<2,h=48;end
    if nargin<3,period=24;end
    if nargin<4,cycles=28;end
    if nargin<5,tau=12;end
    if nargin<6,coverage=.95;end
    validateattributes(y,{'double'},{'real','vector','nonempty'});
    assert(~any(isinf(y)));
    for v={h,period,cycles}
        validateattributes(v{1},{'double'},{'real','scalar','integer','positive','finite'});
    end
    validateattributes(tau,{'double'},{'real','scalar','finite','positive'});
    validateattributes(coverage,{'double'},{'real','scalar','finite','positive','<=',1});
    n=period*cycles;
    assert(numel(y)>=n && ~isnan(y(end)));
    start=numel(y)-n;
    y=y(start+1:end);
    assert(sum(isnan(y))<=n*(1-coverage)+1e-12);
    m=min(period,h);
    centers=zeros(m,1);support=centers;
    for i=1:m
        x=y(i:period:end);
        x=x(~isnan(x));
        assert(~isempty(x));
        centers(i)=median(x);
        support(i)=numel(x);
    end
    weights=exp(-(1:h)'/tau);
    pred=weights*y(end)+(1-weights).*centers(1+mod((0:h-1)',period));
    assert(all(isfinite(pred)) && all(isfinite(centers)));
    r=struct('path',pred,'centers',centers,'support',support,'weights',weights,...
        'last',y(end),'missing',sum(isnan(y)),'history_start',start);
end
