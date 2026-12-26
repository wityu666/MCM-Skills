function test_forecast_scores
a = forecast_scores('composition',[1 0;.5 .5],[0 1;.75 .25]);
assert(a.n==2 && a.mean_tv==.625 && isequal(a.category_mae,[.625 .625]));
b = forecast_scores('intervals',(0:3)',[ones(4,1),2*ones(4,1)],.1);
assert(b.hits==2 && b.width==1 && b.interval_score==11);
c = forecast_scores('classes',[1;1;2],[1;2;1],3);
assert(c.hits==1 && isequal(c.confusion,[1 1 0;1 0 0;0 0 0]));
assert(isnan(c.balanced_all) && c.balanced_observed==.25);
d = forecast_scores('composition',zeros(0,2),zeros(0,2));
assert(isnan(d.mean_tv));
d = forecast_scores('classes',zeros(0,1),zeros(0,1),3);
assert(isnan(d.accuracy) && isnan(d.balanced_observed));
d = forecast_scores('intervals',zeros(0,1),zeros(0,2),.1);
assert(isnan(d.coverage) && isnan(d.interval_score));
rejected = false;
try
    forecast_scores('intervals',0,[2 1],.1);
catch
    rejected = true;
end
assert(rejected);
fprintf('FORECAST_SCORE_CASES_OK\n');
end
