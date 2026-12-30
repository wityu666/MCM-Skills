function out=annual_blend(y,h,bounds,period,pointLimit)
%ANNUAL_BLEND Blend annual forecasts using only mature prefix observations.
% Validate on separate disjoint dates. The period must have an ex ante basis.
    narginchk(2,5);
    if nargin<3,bounds=[0 100];end
    if nargin<4,period=[];end
    if nargin<5,pointLimit=[];end
    a=anchored_share(y,h,bounds,pointLimit);
    x=y(:); n=numel(x);
    names={'last','anchor','prefix','mean5','mean10','mean30'};
    k=8;
    if ~isempty(period)
        validateattributes(period,{'double'},{'scalar','integer','real','finite','>=',2,'<=',n});
        names{7}='cycle'; k=max(k,period);
    end
    cols=numel(names); times=k:2:n-1;
    audit=zeros(numel(times),4); total=zeros(1,cols);
    for j=1:numel(times)
        t=times(j); m=min(n-t,16);
        z=curves(x(1:t),m,bounds,period);
        loss=mean(abs(bsxfun(@minus,z,x(t+1:t+m))),1);
        g=sqrt(m)*exp(-(n-t)/15);
        audit(j,:)=[t-1,m,t+m-1,g];
        total=total+g*loss;
    end
    if isempty(times)
        path=a.path; weights=zeros(1,cols);weights(2)=1;
        status='NO_INTERNAL_VALIDATION';relative=[];
    else
        assert(all(isfinite(total)));
        relative=total;
        if mean(total)>0,relative=total/mean(total);end
        dx=diff(x);rho=0;
        if any(dx)
            dx=dx/max(abs(dx));
            rho=sum(dx(1:end-1).*dx(2:end))/sum(dx.^2);
        end
        mp=.15+min(1,max(0,(-rho-.15)/.20));
        prior=[1.25 1.25 1.25 mp mp mp];
        if ~isempty(period),prior(7)=1;end
        z=prior.*exp(-10*(relative-min(relative)));
        weights=z/sum(z);
        paths=curves(x,h,bounds,period);
        delta=(paths-x(end))*weights';
        if ~isempty(pointLimit), delta=max(-pointLimit,min(pointLimit,delta));end
        path=min(bounds(2),max(bounds(1),x(end)+delta));status='CANDIDATE';
    end
    assert(all(isfinite(path)));
    dist=abs(path-x(end));
    out=struct('status',status,'path',path,'horizon',h,'n',n,'origin',n-1, ...
        'period',period,'reference',x(end),'methods',{names},'weights',weights, ...
        'validation',audit,'relative_loss',relative,'point_bound',max(dist), ...
        'mae_penalty_bound',mean(dist),'endpoint_penalty_bound',dist(end), ...
        'point_limit',pointLimit,'bounds',bounds(:)');
end

function vals=curves(x,h,bounds,period)
    a=anchored_share(x,h,bounds); b=prefix_guard(x,h,bounds);
    v=ones(h,1);
    vals=[v*x(end),a.path,b.path,v*mean(x(max(1,end-4):end)), ...
        v*mean(x(max(1,end-9):end)),v*mean(x(max(1,end-29):end))];
    if ~isempty(period)
        last=x(end-period+1:end);
        vals(:,7)=last(1+mod(0:h-1,period));
    end
end
