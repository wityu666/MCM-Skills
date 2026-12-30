function out = anchored_share(y,h,bounds,pointLimit)
%ANCHORED_SHARE Conditional bounded yearly path. Use a released prefix.
% Limits are absolute-error penalties against last, not forecast intervals.
    narginchk(2,4);
    if nargin<3, bounds=[0 100]; end
    if nargin<4, pointLimit=[]; end
    if ~isempty(pointLimit)
        validateattributes(pointLimit,{'double'},{'real','finite','scalar','nonnegative'});
    end
    validateattributes(bounds,{'double'},{'real','finite','vector','numel',2});
    a=annual_path(y,h,bounds,[]);
    width=bounds(2)-bounds(1); len=width*0.02;
    assert(isfinite(width) && len>0);
    y=y(:); last=y(end); n=numel(y);
    short=consistency(y(max(1,n-4):n));
    medium=consistency(y(max(1,n-12):n));
    histStrength=max(0,min(1,(n-8)/8));
    weight=histStrength*max(0,min(1,(short-.65)/.25));
    persist=histStrength*max(0,min(1,(min(short,medium)-.8)/.2));
    revert=0;
    if n>=5, revert=.5*mean(y(n-4:n)-last); end
    if isempty(a.scale) || a.scale==0
        shrink=1;
    elseif a.scale>len
        r=(len/a.scale)^2; shrink=r/(1+r);
    else
        shrink=1/(1+(a.scale/len)^2);
    end
    cap1=.03*width; cap2=.12*width;
    cap=(1-persist)*cap1+persist*cap2;
    if ~isempty(pointLimit), cap=min(cap,pointLimit); end
    trend=shrink*(a.path-last);
    bounded=(1-persist)*min(cap1,max(-cap1,trend))+persist*min(cap2,max(-cap2,trend));
    level=-revert*expm1(-(1:h)'/5);
    delta=min(cap,max(-cap,(1-weight)*level+weight*bounded));
    path=min(bounds(2),max(bounds(1),last+delta));
    if n<5
        state='LAST_ONLY';
    elseif n<=8
        state='LEVEL_ONLY';
    else
        state='CANDIDATE';
    end
    distances=abs(path-last);
    out=struct('status',state,'n',n,'horizon',h,'origin',n-1,'bounds',bounds(:)', ...
        'reference',last,'short_consistency',short,'long_consistency',medium, ...
        'history_strength',histStrength,'local_weight',weight,'persistence_weight',persist, ...
        'reversion',revert,'scale',a.scale,'scale_weight',shrink,'point_limit',pointLimit, ...
        'path',path,'point_bound',max(distances),'uniform_limit',cap, ...
        'mae_penalty_bound',mean(distances),'endpoint_penalty_bound',distances(end));
end

function s=consistency(x)
    d=sum(abs(diff(x)));
    assert(isfinite(d)); s=0;
    if d>0, s=min(1,abs(x(end)-x(1))/d); end
end
