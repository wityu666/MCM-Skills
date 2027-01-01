function out=group_deadline(travel,groups,step,service,deadline,together,tolerance)
%GROUP_DEADLINE Any-subset capacity before a single shared server.
% Rows define priority within positive integer groups. Columns are
% alternative scenarios, not pooled route capacities. Times use one unit.
% Early release j*step, or size*step for together=true. One-based witnesses.
    narginchk(5,7);
    if nargin<6,together=false;end
    if nargin<7,tolerance=0;end
    validateattributes(travel,{'numeric'},{'2d','finite','real','nonempty','nonnegative'});
    n=size(travel,1);
    validateattributes(groups,{'numeric'},{'vector','numel',n,'real','finite','positive','integer'});
    validateattributes(step,{'double'},{'real','nonnegative','finite','scalar'});
    validateattributes(service,{'double'},{'real','positive','finite','scalar'});
    validateattributes(deadline,{'double'},{'real','nonnegative','finite','scalar'});
    validateattributes(tolerance,{'double'},{'real','nonnegative','finite','scalar'});
    validateattributes(together,{'logical'},{'scalar'});
    travel=double(travel); groups=groups(:);keys=unique(groups);
    g=cell(numel(keys),1);
    for j=1:numel(keys),g{j}=find(groups==keys(j));end
    finishBy=deadline+tolerance;
    assert(isfinite(finishBy) && isfinite(max(travel(:))+n*(step+service)));
    results=cell(1,size(travel,2)); cap=n;
    for i=1:size(travel,2)
        v=single_case(travel(:,i),g,step,service,finishBy,together);
        cap=min(cap,v.limit);results{i}=v;
    end
    out=struct('status','CONDITIONAL','limit',cap,'deadline',deadline,...
        'tolerance',tolerance,'together',together,'scenarios',{results});
end

function r=single_case(x,g,step,service,T,together)
    n=numel(x);ranks=(1:n)';limits=T-service*ranks;
    z=zeros(n,1);trace=cell(1,numel(g));
    for j=1:numel(g)
        ids=g{j};m=numel(ids);d=-Inf(n,m+1);
        d(:,1)=0;
        if together
            for k=1:m
                d(:,k+1)=min(k,sum(bsxfun(@gt,x(ids)'+k*step,limits),2));
            end
        else
            for t=1:m
                late=bsxfun(@gt,x(ids(t))+step*(1:t),limits);
                d(:,2:t+1)=max(d(:,2:t+1),d(:,1:t)+late);
            end
        end
        w=size(z,2);v=-Inf(n,w+m);back=zeros(n,w+m);
        for k=0:m
            hit=bsxfun(@plus,z,d(:,k+1));
            idx=k+(1:w);prev=v(:,idx);
            update=hit>prev;
            v(:,idx)=max(prev,hit);
            chosen=back(:,idx);chosen(update)=k;back(:,idx)=chosen;
        end
        trace{j}=back;z=v;
    end
    bad=bsxfun(@ge,z,ranks);
    first=find(any(bad,1),1);
    if isempty(first)
        r=struct('limit',n,'critical_rank',[],'failure',[],'finish',[]);
        return
    end
    assert(first>1 && all(any(bad(:,first:end),1)));
    need=first-1;j=find(bad(:,first),1);sizeLeft=need;
    who=zeros(need,1);times=zeros(need,1);
    for b=numel(g):-1:1
        k=trace{b}(j,sizeLeft+1);
        if k==0,continue;end
        ids=g{b};
        if together
            [~,order]=sortrows([-x(ids),ids],[1 2]);
            positions=sort(ids(order(1:k)));delay=step*k*ones(k,1);
        else
            positions=recover(x,ids,k,step,limits(j));delay=step*(1:k)';
        end
        take=sizeLeft-k+(1:k);
        who(take)=positions;
        times(take)=x(positions)+delay;
        sizeLeft=sizeLeft-k;
    end
    finish=max(sort(times,'descend')+service*(1:need)');
    assert(sizeLeft==0 && numel(unique(who))==need);
    assert(sum(times>limits(j))>=j && finish>T,'Unresolved boundary. Rescale time ticks.');
    r=struct('limit',need-1,'failure',sort(who),'critical_rank',j,'finish',finish);
end

function chosen=recover(x,ids,k,step,limit)
    n=numel(ids); val=-inf(n+1,k+1);val(:,1)=0;
    keep=false(n,k);
    for i=1:n
        for t=1:min(i,k)
            skip=val(i,t+1);
            use=val(i,t)+(x(ids(i))+step*t>limit);
            keep(i,t)=use>skip;val(i+1,t+1)=max(skip,use);
        end
    end
    chosen=zeros(k,1);left=k;
    for i=n:-1:1
        if left && keep(i,left)
            chosen(left)=ids(i);left=left-1;
        end
    end
    assert(left==0);
end
