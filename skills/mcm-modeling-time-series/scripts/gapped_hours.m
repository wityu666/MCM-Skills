function r=gapped_hours(y,lower,budget)
%GAPPED_HOURS Hourly 28-day prefix on a regular clock with NaN gaps.
% Return a separate 48-step candidate and phase-reversion comparator.
    narginchk(1,3);
    if nargin<2, lower=[]; end
    if nargin<3, budget=.5; end
    validateattributes(y,{'double'},{'real','vector','nonempty'});
    validateattributes(budget,{'double'},{'real','finite','scalar','nonnegative'});
    assert(~any(isinf(y)) && numel(y)>=672 && isfinite(y(end)));
    if ~isempty(lower)
        validateattributes(lower,{'double'},{'real','finite','scalar'});
        assert(all(y(~isnan(y))>=lower));
    end
    x=y(end-671:end); x=x(:); missing=sum(isnan(x));
    assert(missing<=33);
    center=zeros(24,1); mix=center; support=center; total=0;
    for j=1:24
        a=x(j:24:end);
        a=a(~isnan(a));
        assert(~isempty(a));
        center(j)=median(a); support(j)=numel(a);
        mix(j)=.75*center(j)+.25*mean(a);
        total=total+sum(abs(a-center(j)));
    end
    scale=total/(672-missing);
    h=(1:48)'; ix=1+mod(h-1,24);
    base=center(ix)+exp(-h/12).*(x(end)-center(ix));
    raw=mix(ix)+exp(-h/18).*(x(end)-(mix(ix)+mix(end))/2);
    if ~isempty(lower), raw=max(raw,lower); end
    radius=budget*scale; delta=mean(abs(raw-base)); factor=1;
    if delta>0, factor=min(1,radius/delta); end
    forecast=base+factor*(raw-base);
    if ~isempty(lower), forecast=max(forecast,lower); end
    bound=mean(abs(forecast-base));
    assert(all(isfinite([base;raw;forecast;radius;bound;scale])));
    r=struct('status','CANDIDATE','origin',numel(y)-1,'history_start',numel(y)-672, ...
        'missing',missing,'support',support,'centers',center,'mixed_centers',mix, ...
        'reference',base,'path',forecast,'raw',raw,'scale',scale,'shrink',factor, ...
        'mae_penalty_bound',bound,'mae_penalty_limit',radius);
end
