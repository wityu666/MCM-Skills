function test_decision_checks()
    s = [3 NaN;2 1;2 NaN;2 0;1 1];
    a = decision_checks('review',s,2);
    assert(a.strictly_above==1 && a.tied==3 && a.take_from_tie==1);
    assert(max(abs(a.expected_yield_bounds-[1/3 5/3]))<1e-12);
    assert(isequal(a.extreme_yield_bounds,[0 2]) && a.random_known_hits==0.8);
    z = decision_checks('review',s,0);
    assert(isnan(z.threshold) && all(isnan(z.precision_bounds)));
    c = decision_checks('paired',[2 0 400 100;2 1 5 1;1 0 1 1;1 1 200 100],1);
    assert(c.raw_change<0 && c.fixed_change==1 && c.unit_change==1);
    d = decision_checks('paired',[1 0 20 4;2 0 6 3;3 0 1 1;1 1 12 3;2 1 9 3;4 1 15 3],1);
    assert(d.common==2 && d.entered==1 && d.exited==1 && abs(d.fixed_change+1/7)<1e-12);
    assert(d.unit_change==0 && d.raw_change==4-27/8);
    e = decision_checks('paired',[1 1 3 1],1);
    assert(isnan(e.raw_change) && isnan(e.fixed_change));
    neg = {@() decision_checks('review',[1 2],1), @() decision_checks('review',s,6), ...
        @() decision_checks('review',s,0.1), @() decision_checks('review',[Inf 1],1), ...
        @() decision_checks('paired',[1 0 1 3;1 0 1 3],1), @() decision_checks('paired',[1 0 0 0],1)};
    for j=1:numel(neg)
        caught = false;
        try
            neg{j}();
        catch err
            caught = strncmp(err.identifier,'decision:',9);
        end
        assert(caught);
    end
    disp('decision_checks passed');
end
