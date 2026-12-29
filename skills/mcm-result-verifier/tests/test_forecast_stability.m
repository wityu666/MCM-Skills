function test_forecast_stability()
    data=[1 0 0 1 1 0 4 8 4; 1 1 1 2 2 0 2 4 2; 1 2 2 3 3 0 5 7 5; ...
          1 3 3 4 4 1 2 2 4;1 3 3 5 5 1 7 3 7];
    j=forecast_stability(data,3);
    assert(strcmp(j.status,'LOCKED_COMPARISON') && isequal(j.horizons,[1;2]));
    a=j.by_horizon{1};b=j.by_horizon{2};
    assert(a.weight==1 && b.weight==0 && a.test_selected.origin_gain==-2);
    assert(a.validation{5}.min_without==2 && isnan(b.test_selected.min_without));
    data(4,7)=100;
    q=forecast_stability(data,3);
    assert(isequal(q.by_horizon{1}.predictions,a.predictions));
    assert(strcmp(a.selected_test_support,'LIMITED_SUPPORT') && a.test_selected.worst_origin==3);
    assert(a.test_selected.members_worse==1 && a.test_selected.worst_target==4);
    grid=data(:,[1 2 4]);
    q=forecast_stability(data,3,[0 1],3,0,[],true,flipud(grid));
    assert(q.expected_grid_checked);
    failed=false;
    try
        forecast_stability(data,3,[0 1],3,0,[],true,grid(1:end-1,:));
    catch
        failed=true;
    end
    assert(failed);
    data(3,9)=10;
    r=forecast_stability(data,3,[0 1],3,0,[],true);
    assert(r.by_horizon{1}.weight==0 && strcmp(r.status,'DESCRIPTIVE_ONLY'));
    no=forecast_stability(zeros(0,9),1);
    assert(strcmp(no.status,'NO_TEST_ROWS') && isempty(no.by_horizon));
    tests={ [data;data(1,:)], [1 0 1 1 1 0 4 8 4], [1 0 0 1 4 0 1 1 1], ...
        [1 3 3 4 4 1 2 2 4;1 2 2 4 4 1 3 2 4], [1 1 0 2 2 1 3 4 5] };
    for i=1:numel(tests)
        thrown=false;
        try
            forecast_stability(tests{i},3);
        catch
            thrown=true;
        end
        assert(thrown);
    end
    disp('PASS forecast stability, horizon isolation, locked weights and withdrawal checks');
end
