function out=cyclic_menu(permitted,cost,links)
%CYCLIC_MENU Minimum nonnegative additive integer cost on a closed choice chain.
% links(i,j,k) permits j in i followed by k in mod(i,n)+1.
% Output indices are one-based. NaN by_start means no cycle for that start.
    narginchk(3,3);
    validateattributes(permitted,{'logical'},{'nonempty','2d'});
    [n,m]=size(permitted);
    assert(n>=2);
    validateattributes(cost,{'numeric'},{'finite','integer','real','nonnegative','size',[n m]});
    assert(islogical(links) && ndims(links)<=3 && size(links,1)==n ...
        && size(links,2)==m && size(links,3)==m);
    cost=double(cost);
    assert(sum(max(cost,[],2))<2^53);
    out=struct('status','INFEASIBLE','cost',[],'choice',[],'by_start',nan(1,m));
    best=Inf;
    for first=find(permitted(1,:))
        d=inf(1,m);d(first)=cost(1,first);
        next=zeros(n-1,m);
        for i=2:n
            arc=reshape(links(i-1,:,:),m,m);
            incoming=repmat(d(:),1,m);
            incoming(~arc)=Inf;
            [d,next(i-1,:)]=min(incoming,[],1);
            d=d+cost(i,:);
            d(~permitted(i,:))=Inf;
        end
        d(~reshape(links(n,:,first),1,m))=Inf;
        [total,last]=min(d);
        if ~isfinite(total),continue;end
        out.by_start(first)=total;
        if total<best
            best=total;
            choice=zeros(n,1); choice(n)=last;
            for i=n-1:-1:1
                choice(i)=next(i,choice(i+1));
            end
            out.cost=total; out.choice=choice; out.status='OPTIMAL';
        end
    end
    if ~isempty(out.choice)
        x=out.choice;
        idx=sub2ind([n m],(1:n)',x);
        pair=sub2ind([n m m],(1:n)',x,x([2:n 1]));
        assert(all(permitted(idx)) && all(links(pair)) && sum(cost(idx))==out.cost);
    end
end
