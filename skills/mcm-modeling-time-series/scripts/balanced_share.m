function out = balanced_share(y,h,bounds,pointLimit)
%BALANCED_SHARE Horizon-consistent conditional path on a released annual prefix.
% Limits concern extra absolute loss vs last, not uncertainty intervals.
    narginchk(2,4);
    if nargin<3, bounds=[0 100]; end
    if nargin<4, pointLimit=[]; end
    if ~isempty(pointLimit)
        validateattributes(pointLimit,{'double'},{'real','finite','scalar','nonnegative'});
    end
    a=anchored_share(y,h,bounds,[]);
    y=y(:); last=y(end); n=numel(y);
    width=bounds(2)-bounds(1); cap=.12*width;
    if ~isempty(pointLimit), cap=min(cap,pointLimit); end
    rho=0; rough=0;
    if n>2 && any(diff(y))
        d=diff(y)/max(abs(diff(y)));
        rho=sum(d(1:end-1).*d(2:end))/sum(d.^2);
        rough=mean(abs(diff(d)))/mean(abs(d));
    end
    anti=min(1,max(0,(-rho-.1)/.4));
    noise=min(1,max(0,(rough-1.15)/.4));
    first=.25*(anti+noise); second=.5*anti*noise;
    swing=min(1,max(0,(a.short_consistency-a.long_consistency-.5)/.3));
    conf=swing*min(1,max(0,(rho+.15)/.15));
    strength=min(1,max(0,(n-8)/12));
    raw=annual_path(y,h,bounds,[]);
    to5=mean(y(max(1,n-4):n)-last);
    to10=mean(y(max(1,n-9):n)-last);
    damp=min(.02*width,max(-.02*width,a.scale_weight*(raw.path-last)));
    center=.65*damp+.35*(a.path-last);
    trend=(1-first)*center-first*to5*expm1(-(1:h)'/5);
    blended=(1-conf)*trend+conf*(a.path-last);
    level=(1-second)*blended+second*to10;
    delta=(1-strength)*(a.path-last)+strength*level;
    pred=min(bounds(2),max(bounds(1),last+min(cap,max(-cap,delta))));
    assert(all(isfinite(pred)));
    dist=abs(pred-last);
    out=struct('status',a.status,'n',n,'horizon',h,'origin',n-1,'bounds',bounds(:)', ...
        'reference',last,'point_limit',pointLimit,'path',pred, ...
        'difference_lag_ratio',rho,'roughness',rough,'five_weight',first, ...
        'ten_weight',second,'anchor_weight',conf,'blend_weight',strength, ...
        'uniform_limit',cap,'point_bound',max(dist),'mae_penalty_bound',mean(dist), ...
        'endpoint_penalty_bound',dist(end));
end
