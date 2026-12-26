function test_weight_regions()
    x=[1 0;0 1;.6 .3;.5 .5;.5 .5;0 .9;1 -2];
    q=weight_regions(x);
    assert(q.pareto(3) && all(isnan(q.interval(3,:))));
    assert(isequal(q.interval(4,:),[.5 .5]) && q.near_boundary(4));
    assert(~q.pareto(7) && isequal(q.interval(7,:),[1 1]));
    for p=0:0.05:1
        scores=x*[p;1-p];
        active=q.interval(:,1)<=p & q.interval(:,2)>=p;
        assert(isequal(active,scores==max(scores)));
    end
    r=minimax_regret([4 2 4 0;0 3 0 6],logical([1 1 1 0;1 1 1 1]));
    assert(r.choices==2 && isequal(r.scenario_best,[4;6]));
    assert(isequal(r.worst_regret(1:3),[6 3 6]) && isnan(r.worst_regret(4)));
    assert(r.binding_scenarios(2,2));
    s=minimax_regret([7 0;0 5],logical(eye(2)));
    assert(isempty(s.choices));
    failed=false;
    try
        minimax_regret([3 2;0 0],logical([1 1;0 0]));
    catch
        failed=true;
    end
    assert(failed);
    disp('weight_regions passed');
end
