function test_domain_transfer
    p=[.6 .9 1.1;1.4 2.4 3.5];
    a=[1 1 2;3 3 5]; b=[.55 1.2 1.2;1.5 4 6];
    v=domain_transfer({'u','v'},p,{a,b});
    assert(v.primary.within_limit && ~v.strongest.within_limit);
    assert(strcmp(v.strongest.status,'EXCESS') && sum(v.strongest.exceeds(:))==1);
    assert(abs(v.strongest.worst_observed-.6/.55)<1e-12);
    assert(isequal(v.best_observed,[.55 1 1.2;1.5 3 5]));
    v=domain_transfer({'u'},[3 2 3],{[2 3 4],[3 4 5]},.5);
    assert(v.primary.within_limit && v.primary.worse(1));
    blank=NaN(1,3);
    v=domain_transfer({'x','y'},[blank;1 1 2],{[blank;1 2 3],[blank;2 3 4]});
    assert(strcmp(v.primary.status,'INCOMPLETE') && v.scored==1 && v.planned==2);
    assert(~v.primary.within_limit && v.strongest.ratio_domains==1);
    v=domain_transfer({'x'},blank,{blank,blank});
    assert(strcmp(v.primary.status,'NO_DATA') && isempty(v.primary.worst_observed));
    v=domain_transfer({'x'},[0 0 1],{[0 1 1],[1 1 1]});
    assert(strcmp(v.strongest.status,'ZERO_TIE') && v.strongest.zero_tie(1));
    v=domain_transfer({'x'},[1 0 1],{[0 1 1],[1 1 1]});
    assert(strcmp(v.strongest.status,'ZERO_REFERENCE_LOSS') && v.strongest.exceeds(1));
    for item={zeros(2,2),[-1 1 1;2 3 4],[1 NaN 1;2 3 4],[blank;1 1 1],ones(1,3),Inf(2,3)}
        caught=false;
        try
            domain_transfer({'x','y'},item{1},{a,b});
        catch
            caught=true;
        end
        assert(caught);
    end
end
