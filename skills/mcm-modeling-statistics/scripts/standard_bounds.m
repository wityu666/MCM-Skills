function r=standard_bounds(a,b,w)
%STANDARD_BOUNDS Common stratum order. Rows [observed successes,n,unresolved].
% Known disjoint cells. No linked missing labels. Second minus first.
    narginchk(3,3);
    validateattributes(w,{'double'},{'finite','vector','nonempty','real','nonnegative'});
    w=w(:);
    assert(abs(sum(w)-1)<=1e-10);
    w=w/sum(w);
    x=one(a,w);y=one(b,w);
    lo=y.lower-x.upper;hi=y.upper-x.lower;
    if lo>64*eps
        s='second';
    elseif hi< -64*eps
        s='first';
    else
        s='not_strict';
    end
    r=struct('first',x,'second',y,'lower',lo,'upper',hi,'direction',s,...
        'near_boundary',min(abs([lo hi]))<=64*eps);
end
function z=one(a,w)
    validateattributes(a,{'double'},{'integer','finite','nonnegative','real','size',[numel(w) 3]});
    assert(all(a(:,2)>=a(:,1)) && sum(a(:))<flintmax);
    observed=sum(a(:,2));unresolved=sum(a(:,3));raw=NaN;
    if observed>0,raw=sum(a(:,1))/observed;end
    use=w>0;
    a=a(use,:);w=w(use);
    full=a(:,2)+a(:,3);
    assert(all(full>0));
    low=a(:,1)./full;high=(a(:,1)+a(:,3))./full;
    point=a(:,1)./a(:,2);
    z=struct('raw',raw,'observed',observed,'unresolved',unresolved,...
        'standardized',sum(point.*w),'lower',sum(low.*w),'upper',sum(high.*w),...
        'groups',[low high point]);
end
