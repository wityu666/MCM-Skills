function test_maturity_profile
    t=[1 3 4 8 14 28]'; z=[.7 5 10 28 35 79 370]';
    for q=[.25 .5 1 1.5]
        y=42*exp(.37*(1-(28./t).^q));
        p=maturity_profile(t,y,z,28,q,[.01 1.7],[0 100],.5);
        assert(max(abs(p.parameters-[42;.37]))<1e-6 && p.rank==2 && p.dof==4);
        assert(all(p.lower<=p.predictions) && all(p.upper>=p.predictions));
        assert(all(p.predictions<p.limiting_response));
        assert(isequal(p.outside,logical([1;0;0;0;1;1;1])));
        assert(strcmp(p.status,'LIMITED'));
        a=maturity_profile(t/7,y,z/7,4,q,[.01 1.7],[0 100],.5);
        assert(max(abs(a.predictions-p.predictions))<1e-5);
    end
    v=maturity_profile([7 7 14 5 28 5],[11 19 22 8 25 12],[28 50],28,.5,[.01 1.7],[0 100],1);
    assert(isequal(v.means,[10;15;22;25]) && isequal(v.replicates,[2;2;1;1]));
    assert(all(v.last_observed==25) && abs(v.predictions(1)-v.parameters(1))<1e-8);
    a=maturity_profile([2 8],[2 4],3,28,.5,[.01 1.7],[0 100],0);
    assert(any(strcmp(a.flags,'NO_RESIDUAL_DF')));
    a=maturity_profile([2 4 8],[0 0 0],2,28,.5,[.01 1.7],[0 100],0);
    assert(any(strcmp(a.flags,'RANK_DEFICIENT')));
    for t0={[1 1 1],[0 1 2],[1 2 NaN],[-1 1 3],[.000001 1 2]}
        caught=false;
        try
            maturity_profile(t0{1},[1 2 3],2,28,.5,[.01 1.7],[0 100],1);
        catch
            caught=true;
        end
        assert(caught);
    end
end
