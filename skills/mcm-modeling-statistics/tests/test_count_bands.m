function test_count_bands()
    z=count_bands([3 5 9 15 200],3*ones(1,5),[0 3 8 15 100],[2 7],[8 21],.2,'sqrt',20);
    assert(isequal(z.n,[4;1]) && isequal(z.rank,[4;2]));
    assert(z.lower(1)==0 && z.upper(1)==11 && isnan(z.upper(2)));
    u=count_bands(0:98,zeros(99,1),zeros(1,99),1,8,.29);
    assert(u.rank==71 && u.threshold==70 && u.upper==211);
    v=count_bands([],[],[],1,2);
    assert(isnan(v.upper) && isnan(v.lower));
    q=score_bands([1 9 4 NaN 0 NaN],[2 3;1 7;4 4;1 3;NaN NaN;NaN NaN],[1 1 2 3 3 3],.2);
    r=q.overall;
    assert(r.n==6 && r.scored==3 && r.below==1 && r.above==1 && r.covered==1);
    assert(abs(r.score-37/3)<1e-11 && r.missing_outcome==2 && r.missing_interval==2);
    assert(q.groups{1}.coverage==0 && q.groups{2}.coverage==1 && isnan(q.groups{3}.coverage));
    for f={@()count_bands(3,1,1,1,-1),@()count_bands(3,1,0,1,0,.2,'bad'), ...
           @()count_bands(3,1,1,1,3,1),@()score_bands(1,[NaN 2],1), ...
           @()score_bands(1,[2 1],1),@()score_bands(1,[0 1],NaN)}
        failed=false;
        try
            f{1}();
        catch
            failed=true;
        end
        assert(failed);
    end
end
