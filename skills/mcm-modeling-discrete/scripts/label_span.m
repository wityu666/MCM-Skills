function result=label_span(gaps,budget)
%LABEL_SPAN Small finite symmetric minimum separation problem.
% Positive integer slots. Zeros permit reuse. Partial search returns bounds.
if nargin<2, budget=100000; end
validateattributes(gaps,{'numeric'},{'real','nonnegative','integer','finite','nonempty','2d','square'});
validateattributes(budget,{'numeric'},{'real','positive','scalar','integer','finite','<=',1e7});
n=size(gaps,1); g=double(gaps); cap=double(budget);
if n>64 || any(diag(g)) || ~isequal(g,g') || n*max(g(:))>=2^50
    error('label_span:gaps','Check symmetry, diagonal, size and numeric scale.');
end
available=true(1,n);available(1)=false;cost=g(1,:);tree=0;
for p=2:n
    idx=find(available); [v,m]=min(cost(idx)); k=idx(m);
    tree=tree+v;available(k)=false;cost=min(cost,g(k,:));
end
root=1+max(max(g(:)),tree);
[~,order]=sortrows([-sum(g,2),(1:n)'],[1 2]);
order=order'; best=ones(n,1);
for pos=2:n
    prev=order(1:pos-1); best(order(pos))=max(best(prev)+g(prev,order(pos)));
end
high=max(best);nodes=0;cut=false;prefix=zeros(n,1);
extend(order,ones(n,1),1);
slack=abs(bsxfun(@minus,best,best'))-g;
smallest=min(slack(triu(true(n),1)));
if min(best)~=1 || any(slack(:)<0) || root>high
    error('label_span:audit','Failed witness check.');
end
lower=high; status='OPTIMAL';
if cut, lower=root; status='BOUNDED'; end
result=struct('status',status,'lower',lower,'upper',high,'labels',best,'visited',nodes,...
    'budget',cap,'initial_lower',root,'used',numel(unique(best)),'pairs',n*(n-1)/2,'min_slack',smallest);
    function extend(todo,need,last)
        if high==root || cut, return; end
        if nodes==cap, cut=true; return; end
        nodes=nodes+1;
        if isempty(todo)
            if last<high, best=prefix; high=last; end
            return;
        end
        if max(need(todo))>=high, return; end
        for id=todo
            val=max(last,need(id));
            if val>=high, continue; end
            tail=todo(todo~=id);other=need;
            other(tail)=max(need(tail),val+g(tail,id));
            prefix(id)=val;
            extend(tail,other,val);
            if cut || high==root, return; end
        end
    end
end
