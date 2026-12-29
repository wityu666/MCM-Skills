function r=risk_set(t,events,at)
%RISK_SET Right censoring. Columns: time, risk set, failures, censored, survival.
    assert(isa(t,'double') && isreal(t) && (isvector(t) || isempty(t)));
    assert(all(isfinite(t(:))) && all(t(:)>=0) && islogical(events) && ...
        (isvector(events) || isempty(events)) && numel(t)==numel(events));
    validateattributes(at,{'double'},{'real','finite','nonnegative','scalar'});
    t=t(:);events=events(:);u=unique(t(t<=at));s=1;n=numel(t);history=zeros(numel(u),5);
    for j=1:numel(u)
        d=sum(events(t==u(j)));c=sum(t==u(j))-d;
        s=s*(n-d)/n;history(j,:)=[u(j) n d c s];n=n-d-c;
    end
    status='ESTIMATED';
    if isempty(t) || (at>max(t) && s>0),s=NaN;status='UNSUPPORTED';end
    r=struct('n',numel(t),'at',at,'initially_at_risk',sum(t>=at),'through_time',n,...
        'survival',s,'history',history,'status',status);
end
