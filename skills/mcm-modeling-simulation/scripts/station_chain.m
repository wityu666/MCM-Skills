function out=station_chain(rate,c,mu,pooled)
%STATION_CHAIN Open sequence of parallel queues without blocking.
% pooled=false means equal random routing to separate queues at that stage.
    narginchk(3,4);
    if nargin<4, pooled=true(size(c)); end
    validateattributes(rate,{'double'},{'real','finite','scalar','nonnegative'});
    validateattributes(c,{'double'},{'real','finite','vector','integer','nonempty','positive'});
    validateattributes(mu,{'double'},{'real','finite','vector','positive','numel',numel(c)});
    validateattributes(pooled,{'logical'},{'vector','numel',numel(c)});
    c=c(:); mu=mu(:); caps=c.*mu; u=rate./caps;
    assert(all(isfinite([u;caps])));
    out=struct('status','UNSTABLE','capacity',min(caps),'utilization',u, ...
        'wait_probability',[],'wait',[],'sojourn',[],'total',[]);
    if max(u)>=1, return; end
    w=zeros(size(c)); p=w;
    for j=1:numel(c)
        if pooled(j)
            a=rate/mu(j); b=1;
            for i=1:c(j)
                b=a*b/(i+a*b);
            end
            p(j)=b/(1-u(j)+u(j)*b);
            w(j)=p(j)/(caps(j)-rate);
        else
            p(j)=u(j);
            w(j)=p(j)*c(j)/(caps(j)-rate);
        end
    end
    sojourn=w+1./mu;
    assert(all(isfinite([w;p;sojourn;sum(sojourn)])));
    out.wait_probability=p; out.wait=w; out.sojourn=sojourn;
    out.total=sum(sojourn); out.status='STABLE';
end
