function out=annual_issue(years,values,released,t,h,n,comparableSince,bounds,period,pointLimit)
%ANNUAL_ISSUE One-year ticks. Use only original releases, with NaN for gaps.
% A known delay at the end is bridged. An internal gap prevents issuance.
% Values after the decision clock never enter an estimate.
    narginchk(7,10);
    if nargin<8, bounds=[0 100]; end
    if nargin<9, period=[]; end
    if nargin<10, pointLimit=[]; end
    validateattributes(years,{'double'},{'real','finite','integer','vector','nonempty'});
    for a={values,released}
        validateattributes(a{1},{'double'},{'real','vector','numel',numel(years)});
    end
    for a={t,h,n,comparableSince}
        validateattributes(a{1},{'double'},{'integer','finite','scalar','real'});
    end
    validateattributes(bounds,{'double'},{'real','finite','numel',2,'vector'});
    assert(bounds(1)<bounds(2) && n>=2 && h>=1 && comparableSince<=t);
    assert(all(abs([t,h,n,comparableSince,t+h])<flintmax));
    if ~isempty(period)
        validateattributes(period,{'double'},{'real','finite','integer','scalar','>=',2,'<=',n});
    end
    if ~isempty(pointLimit)
        validateattributes(pointLimit,{'double'},{'scalar','nonnegative','real','finite'});
    end
    years=years(:); values=values(:); released=released(:);
    assert(all(abs(years)<flintmax) && all(diff(years)==1) && years(1)<=t && years(end)>=t);
    j=find(years==t,1); d=released(1:j); v=values(1:j); y=years(1:j); ok=~isnan(d);
    assert(all(isnan(v(~ok))) && all(abs(d(ok))<flintmax) && all(d(ok)==fix(d(ok))) && all(d(ok)>=y(ok)));
    while j>=1 && released(j)>t
        j=j-1;
    end
    first=j-n+1;
    out=struct('status','UNAVAILABLE','reason','','origin',t,'horizon',h,'length',n, ...
        'comparable_since',comparableSince,'first_target',t+1,'last_target',t+h, ...
        'available_through',NaN,'history_start',NaN,'delay',NaN,'latest_release',NaN, ...
        'forecasts',struct(),'penalties',struct());
    if first<1, out.reason='SHORT_HISTORY'; return; end
    if years(first)<comparableSince, out.reason='SCOPE_BREAK'; return; end
    d=released(first:j);
    if any(isnan(d) | d>t), out.reason='PUBLICATION_GAP'; return; end
    x=values(first:j);
    if any(isnan(x)), out.reason='MISSING_VALUE'; return; end
    delay=t-years(j); span=h+delay; assert(span<flintmax);
    a=anchored_share(x,span,bounds,pointLimit);
    p=prefix_guard(x,span,bounds,6,.02,pointLimit);
    b=balanced_share(x,span,bounds,pointLimit);
    m=annual_blend(x,span,bounds,period,pointLimit);
    fore=struct('last',repmat(x(end),h,1));
    for k=[5 10 30]
        fore.(sprintf('mean%d',k))=repmat(mean(x(max(1,n-k+1):end)),h,1);
    end
    if ~isempty(period)
        fore.cycle=x(n-period+1+mod((delay:span-1)',period));
    end
    ix=delay+1:span;
    fore.anchor=a.path(ix); fore.prefix=p.path(ix);
    fore.balanced=b.path(ix); fore.blend=m.path(ix);
    names=fieldnames(fore);
    for j1=1:numel(names)
        k=names{j1}; e=abs(fore.(k)-x(end)); assert(all(isfinite(e)));
        out.penalties.(k)=struct('maximum',max(e),'path',mean(e),'terminal',e(end));
    end
    out.status='ISSUED'; out.available_through=years(j); out.history_start=years(first);
    out.delay=delay; out.latest_release=max(d); out.reference=x(end); out.forecasts=fore;
    out.controlled={'anchor','prefix','balanced','blend'};
end
