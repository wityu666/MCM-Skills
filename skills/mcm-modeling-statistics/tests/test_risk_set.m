function test_risk_set
    s=risk_set([1 1 2 3],[true false true false],2);
    assert(s.survival==.375 && s.initially_at_risk==2 && s.through_time==1);
    u=risk_set([1 3],[true false],4);
    assert(isnan(u.survival));
    r=empirical_summary([8 6 42],[.25 .5 .75],[1 2 6]);
    assert(isequal(r.quantiles,[5;7;7.5]));
    a=empirical_summary([]);
    assert(all(isnan(a.quantiles)));
    fprintf('PASS censoring and empirical denominators\n');
end
