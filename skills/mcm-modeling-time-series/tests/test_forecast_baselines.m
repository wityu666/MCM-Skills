function test_forecast_baselines
r = forecast_baselines(10:10:80,2:9,[4,5],2,3);
assert(isequal(r(:,7),[30;10;40;20]));
assert(isequal(r(:,5),[60;70;70;80]));
assert(isequal(r(:,6),[30;30;40;40]));
t = forecast_baselines([1 2 1 2 1 2],0:5,[1 3],2,2);
assert(isequal(t(:,5),t(:,7)));
failed = false;
try
    forecast_baselines(1:5,[0 4 2 3 4],2,1,2);
catch err
    failed = strcmp(err.identifier,'forecast_baselines:time');
end
assert(failed);
fprintf('FORECAST_BASELINE_CASES_OK\n');
end
