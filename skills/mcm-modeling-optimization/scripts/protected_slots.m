function out=protected_slots(values,groups,count,available)
%PROTECTED_SLOTS One lost group, equal price, additive nonnegative returns.
% selected uses zero-based unit positions so comparisons match Python.
    narginchk(3,4);
    if nargin<4, available=true(size(values)); end
    validateattributes(values,{'double'},{'real','finite','vector','nonnegative','nonempty'});
    validateattributes(groups,{'double'},{'real','finite','vector','integer','positive','<=',1e15,'numel',numel(values)});
    validateattributes(available,{'logical'},{'vector','numel',numel(values)});
    validateattributes(count,{'double'},{'real','finite','scalar','integer','nonnegative','<=',nnz(available)});
    x=values(:); assert(isfinite(sum(x)));
    [labels,~,g]=unique(groups(:));
    ix=find(available(:));
    [~,j]=sortrows([-x(ix),ix],[1 2]);
    order=ix(j);
    cost=zeros(size(x)); total=zeros(numel(labels),1);
    for k=1:numel(order)
        i=order(k);
        total(g(i))=total(g(i))+x(i);
        cost(i)=total(g(i));
    end
    caps=unique([0;cost(order)]);
    best=-1; gross=-1;
    for t=1:numel(caps)
        eligible=order(cost(order)<=caps(t));
        if numel(eligible)<count, continue; end
        pick=eligible(1:count);
        if count==0
            peak=0; v=0; s=0; who=[];
        else
            a=accumarray(g(pick),x(pick),[numel(labels) 1]);
            w=unique(g(pick)); y=sort(a(w));
            peak=y(end); v=sum(y); s=sum(y(1:end-1));
            who=labels(w(a(w)==peak));
        end
        if s>best || (s==best && v>gross)
            best=s; gross=v;
            out=struct('selected',pick-1,'nominal',v,'protected',s, ...
                'worst_loss',peak,'exposed_groups',who,'threshold',caps(t),'breakpoints',numel(caps));
        end
    end
end
