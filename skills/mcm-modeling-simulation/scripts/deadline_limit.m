function r=deadline_limit(a,c,d)
%DEADLINE_LIMIT Capacity per person, by suffix. Critical index starts at 0.
    narginchk(3,3);
    validateattributes(a,{'double'},{'finite','nonnegative','real','vector','nonempty'});
    validateattributes(c,{'double'},{'finite','nonnegative','real','vector','numel',numel(a)});
    validateattributes(d,{'double'},{'scalar','integer','>=',1,'<=',numel(a)});
    r=struct('status','NO_DEMAND','limit',NaN,'critical_start',NaN,'demand',NaN,'capacity',NaN);
    if ~any(a), return; end
    if any(a(d+1:end)>0)
        r.status='LATE_ARRIVAL';r.limit=0;r.critical_start=d;return;
    end
    a=a(:);c=c(:);
    need=flipud(cumsum(flipud(a(1:d))));
    capacity=flipud(cumsum(flipud(c(1:d))));
    assert(all(isfinite(need)) && all(isfinite(capacity)),'Rescale loads.');
    ratio=inf(d,1);mask=need>0;
    ratio(mask)=capacity(mask)./need(mask);
    [limit,index]=min(ratio);
    assert(isfinite(limit));
    r.status='LIMIT';r.limit=limit;r.critical_start=index-1;
    r.demand=need(index);r.capacity=capacity(index);
end
