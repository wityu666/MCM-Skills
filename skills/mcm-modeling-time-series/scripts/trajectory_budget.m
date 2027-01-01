function out=trajectory_budget(incumbent,proposal,references,budgets,bounds)
%TRAJECTORY_BUDGET Largest common change satisfying all declared loss caps.
% References are m-by-h. Budgets are m-by-4, columns path MAE, last min(5,h)
% MAE, endpoint and maximum displacement. A NaN marks a metric with no
% constraint. At least one constraint is needed per reference. Include the
% incumbent as a row. The absolute error budgets are in observation units.
    narginchk(5,5);
    validateattributes(incumbent,{'double'},{'nonempty','real','finite','vector'});
    h=numel(incumbent);
    validateattributes(proposal,{'double'},{'real','finite','vector','numel',h});
    validateattributes(references,{'double'},{'nonempty','real','finite','2d','ncols',h});
    m=size(references,1);
    validateattributes(budgets,{'double'},{'nonempty','real','size',[m 4]});
    validateattributes(bounds,{'double'},{'real','finite','vector','numel',2});
    assert(bounds(1)<bounds(2) && isfinite(bounds(2)-bounds(1)));
    active=~isnan(budgets);
    assert(all(any(active,2)) && all(isfinite(budgets(active))) && all(budgets(active)>=0));
    a=incumbent(:)'; b=proposal(:)';
    assert(any(all(bsxfun(@eq,references,a),2)));
    allPaths=[a;b;references];
    assert(all(allPaths(:)>=bounds(1) & allPaths(:)<=bounds(2)));
    lo=0;hi=1;bad=false(m,4); intervals=nan(m,4,2);
    for j=1:m
        for k=1:4
            if ~active(j,k), continue; end
            [left,right,ok]=single_limit(a,b,references(j,:),k,budgets(j,k));
            if ~ok
                bad(j,k)=true;
                continue
            end
            intervals(j,k,1)=left; intervals(j,k,2)=right;
            lo=max(lo,left);hi=min(hi,right);
        end
    end
    out=struct('status','INCOMPATIBLE','fraction',[],'path',[],'penalties',[], ...
        'horizon',h,'lower',lo,'upper',hi,'constraints',intervals,'individually_impossible',bad);
    if any(bad(:)) || lo-hi>8*eps,return;end
    if lo>hi,out.status='NUMERIC_BOUNDARY';return;end
    [ok,p,c]=check_path(a,b,hi,references,budgets,active);
    best=hi;
    if ~ok
        best=lo+(hi-lo)*.5;
        [ok,p,c]=check_path(a,b,best,references,budgets,active);
        if ~ok
            best=lo;
            [ok,p,c]=check_path(a,b,best,references,budgets,active);
        end
        if ~ok
            out.status='NUMERIC_BOUNDARY';return
        end
        upper=hi;
        for trial=1:80
            t=best+(upper-best)/2;
            if t==best || t==upper,break;end
            [ok,v,loss]=check_path(a,b,t,references,budgets,active);
            if ok
                best=t;p=v;c=loss;
            else
                upper=t;
            end
        end
    end
    out.status='SCENARIO';out.path=p(:);out.fraction=best;out.penalties=c;
end

function [ok,p,c]=check_path(a,b,t,refs,caps,active)
    p=mix_path(a,b,t); d=abs(bsxfun(@minus,refs,p));
    c=[stable_mean(d),stable_mean(d(:,max(1,end-4):end)),d(:,end),max(d,[],2)];
    ok=all(c(active)<=caps(active));
end

function p=mix_path(a,b,t)
    if t==0
        p=a;
    elseif t==1
        p=b;
    elseif t<=.5
        p=a+t*(b-a);
    else
        p=b+(1-t)*(a-b);
    end
    p=min(max(a,b),max(min(a,b),p));
end

function v=stable_mean(x)
    largest=max(x,[],2); unit=largest; unit(unit==0)=1;
    v=largest.*mean(bsxfun(@rdivide,x,unit),2);
end

function [left,right,ok]=single_limit(a,b,z,k,cap)
    if k==2
        s=max(1,numel(z)-4):numel(z);
        a=a(s);b=b(s);z=z(s);
    elseif k==3
        a=a(end);b=b(end);z=z(end);
    end
    left=0;right=1;ok=true;
    if k==3 || k==4
        for j=1:numel(z)
            change=b(j)-a(j);
            d=z(j)-a(j);
            if change==0
                if abs(d)>cap,ok=false;return;end
                continue
            end
            first=abs(d)>cap;last=abs(b(j)-z(j))>cap;
            if first && last && ((a(j)>z(j))==(b(j)>z(j)))
                ok=false;return
            end
            if first,left=max(left,(abs(d)-cap)/abs(change));end
            if last
                right=min(right,(cap+sign(change)*d)/abs(change));
            end
        end
        ok=(left<=right+8*eps);return
    end
    if isequal(a,z)
        span=stable_mean(abs(b-z));
        if span>cap,right=cap/span;end
        return
    end
    w=abs(b-a);idx=(w>0);
    if ~any(idx),ok=(stable_mean(abs(a-z))<=cap);return;end
    v=min(max(a,b),max(min(a,b),z));
    knots=(v(idx)-a(idx))./(b(idx)-a(idx));
    weights=w(idx)/max(w);
    [knots,order]=sort(knots);weights=weights(order);
    pivot=knots(find(cumsum(weights)>=sum(weights)/2,1));
    if stable_mean(abs(mix_path(a,b,pivot)-z))>cap
        ok=false;return
    end
    left=boundary(a,b,z,cap,pivot,0);
    right=boundary(a,b,z,cap,pivot,1);
end

function answer=boundary(a,b,z,cap,good,bad)
    if stable_mean(abs(mix_path(a,b,bad)-z))<=cap
        answer=bad;return
    end
    for i=1:64
        t=.5*(good+bad);
        if t==good || t==bad,break;end
        if stable_mean(abs(mix_path(a,b,t)-z))<=cap
            good=t;
        else
            bad=t;
        end
    end
    answer=good;
end
