function out=activation_quadratic(rows,demand)
% Exact subset enumeration for a small separable convex fixed-charge model.
% Columns are capacity, fixed cost, linear cost and quadratic coefficient.
% Flows are continuous. Inputs use bounded integer units. Bit 1 marks row 1.
if ~isnumeric(rows) || ~isreal(rows) || ~ismatrix(rows) || size(rows,2)~=4 || ...
        isempty(rows) || size(rows,1)>12 || any(~isfinite(rows(:))) || ...
        any(rows(:)~=fix(rows(:))) || any(rows(:)<0 | rows(:)>100000) || ...
        any(rows(:,1)<1 | rows(:,4)<1) || ~isnumeric(demand) || ~isscalar(demand) || ...
        ~isreal(demand) || ~isfinite(demand) || demand~=fix(demand) || demand<0 || demand>1200000
    error('activation_quadratic:input','Invalid matrix or demand in the chosen units');
end
a=double(rows); d=double(demand); n=size(a,1);
out=struct('status','INFEASIBLE','mask',[],'flows',[],'cost',[],'lower',[],'gap',[],'subsets',0);
if d==0
    out.status='FEASIBLE'; out.mask=0; out.flows=zeros(n,1); out.cost=0;
    out.lower=0; out.gap=0; return
end
best=Inf; lower=Inf;
for mask=1:(2^n-1)
    ix=find(mod(floor(mask./(2.^(0:n-1))),2)==1);
    u=a(ix,1); c=a(ix,3); h=a(ix,4);
    if sum(u)<d
        continue
    end
    fixed=sum(a(ix,2)); p=unique([c;c+2*h.*u]); lo=0; x=zeros(size(c));
    for k=1:numel(p)
        hi=p(k); y=min(u,max(0,(hi-c)./(2*h)));
        if sum(y)>=d
            break
        end
        lo=hi; x=y;
    end
    step=sum(y)-sum(x);
    if step<=0
        error('activation_quadratic:scale','Cannot resolve the price interval');
    end
    t=(d-sum(x))/step; z=x+t*(y-x); price=lo+t*(hi-lo);
    val=fixed+sum((c+h.*z).*z); q=min(u,max(0,(price-c)./(2*h)));
    dual=fixed+price*d+sum((c-price+h.*q).*q);
    if ~isfinite(val) || abs(sum(z)-d)>1e-8 || abs(val-dual)>1e-7*max(1,val)
        error('activation_quadratic:precision','Recheck units and numerical precision');
    end
    out.subsets=out.subsets+1; lower=min(lower,dual);
    if val<best
        best=val; out.mask=mask; out.flows=zeros(n,1); out.flows(ix)=z;
    end
end
if isfinite(best)
    out.status='FEASIBLE'; out.cost=best; out.lower=lower; out.gap=max(0,best-lower);
end
end
