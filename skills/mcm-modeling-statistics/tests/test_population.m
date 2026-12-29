function test_population
    q=distinct_bounds(4,ones(1,8)/8,true);
    a=prod(1-(0:3)/8);
    assert(abs(a-q.distinct_recursion)<1e-12);
    assert(q.distinct(1)<=a && q.distinct(2)>=a && abs(q.pair-.125)<1e-12);
    b=distinct_bounds(3,[2/3 1/6 1/6],true);
    assert(abs(b.distinct_recursion-1/9)<1e-12 && abs(b.pair-.5)<1e-12);
    c=distinct_bounds(3,[.5 .5]);
    assert(isequal(c.distinct,[0 0]));
    x=report_odds(.1,.75,.05,.9,.5,10);
    assert(abs(x.false_positive-.12)<1e-12 && isempty(x.independent_any));
    assert(abs(x.posterior_wrong_odds.value-.12/.9)<1e-12);
    y=report_odds(1e-21,1,0,.6,.02,1e7,true);
    assert(abs(y.independent_any/1e-14-1)<1e-12);
    z=report_odds(0,1,0,0,1);
    assert(strcmp(z.posterior_wrong_odds.state,'UNDEFINED') && isempty(z.wrong_given_positive));
    d=benefit_account([40 60],[.3 .7],[.15 -.05],[25000 75000]);
    assert(abs(d.per_assigned-.03)<1e-12 && abs(d.per_cost_unit-30)<1e-12 && ~d.causal_estimate);
    bad={@()distinct_bounds(2,[.2 .2]),@()distinct_bounds(1.5,1), ...
         @()report_odds(.25,.75,.1,0,.5,0), @()report_odds(2,1,0,0,.5), ...
         @()benefit_account(1,1,.5,3),@()benefit_account(1,.1,.1,0)};
    for i=1:numel(bad)
        refused=false;
        try
            bad{i}();
        catch
            refused=true;
        end
        assert(refused);
    end
end
