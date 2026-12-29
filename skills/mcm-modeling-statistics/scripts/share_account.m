function out=share_account(before,after,disjoint)
%SHARE_ACCOUNT Exact change in aggregated share. Inputs [id part whole].
% Decomposition columns: id, shares 0/1, weights 0/1, within, composition.
    narginchk(3,3);
    assert(islogical(disjoint) && isscalar(disjoint) && disjoint);
    for x={before,after}
        v=x{1};
        validateattributes(v,{'double'},{'finite','real','nonempty','ncols',3});
        assert(all(v(:,1)==fix(v(:,1)) & v(:,1)>0 & v(:,1)<flintmax));
        assert(numel(unique(v(:,1)))==size(v,1));
        assert(all(v(:,2)>=0 & v(:,3)>0 & v(:,2)<=v(:,3)));
        assert(isfinite(sum(v(:,3))));
    end
    a=sortrows(before,1);b=sortrows(after,1);
    assert(isequal(a(:,1),b(:,1)),'Changed reporting units.');
    u=sum(a(:,2))/sum(a(:,3));v=sum(b(:,2))/sum(b(:,3));
    p0=a(:,2)./a(:,3);p1=b(:,2)./b(:,3);
    w0=a(:,3)/sum(a(:,3));w1=b(:,3)/sum(b(:,3));
    within=(p1-p0).*(w1+w0)/2;
    mix=(w1-w0).*(p1+p0)/2;
    assert(abs(sum(within)+sum(mix)-(v-u))<2e-12);
    out=struct('before',u,'after',v,'change',v-u,'within',sum(within),...
        'mix',sum(mix),'units',[a(:,1) p0 p1 w0 w1 within mix]);
end
