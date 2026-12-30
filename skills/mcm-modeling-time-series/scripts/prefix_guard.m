function out=prefix_guard(y,h,bounds,budget,turnover,pointLimit)
%PREFIX_GUARD Annual path with a carried allowance on every prefix.
    narginchk(2,6);
    if nargin<3, bounds=[0 100]; end
    if nargin<4, budget=6; end
    if nargin<5, turnover=.02; end
    if nargin<6, pointLimit=[]; end
    b=share_guard(y,h,bounds,budget,turnover,pointLimit);
    ref=b.reference; carry=0; path=zeros(h,1);
    for i=1:h
        carry=carry+b.mae_penalty_limit;
        assert(isfinite(carry));
        cap=carry;
        if ~isempty(pointLimit), cap=min(cap,pointLimit); end
        step=min(cap,max(-cap,b.weight*(b.raw(i)-ref)));
        path(i)=min(bounds(2),max(bounds(1),ref+step));
        carry=max(0,carry-abs(path(i)-ref));
    end
    used=abs(path-ref);
    out=struct('status',b.status,'n',b.n,'horizon',h,'origin',b.origin, ...
        'reference',ref,'bounds',b.bounds,'path',path,'point_limit',pointLimit, ...
        'point_bound',max(used),'scale',b.scale,'weight',b.weight, ...
        'prefix_limit',b.mae_penalty_limit,'mae_penalty_bound',mean(used), ...
        'endpoint_penalty_bound',used(end));
end
