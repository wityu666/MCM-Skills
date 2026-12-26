function test_event_alerts
r = [2 2 .9 4 6 0;1 2 .9 4 6 0;1 1 .9 4 5 0];
x = event_alerts(r,4,.5,1,3);
assert(x.hits==2 && x.eligible_events==2 && x.duplicate_alerts==1);
assert(x.issued==3 && x.false_alarms==1 && x.precision==2/3);
assert(isequal(x.lead_times,[3;2]));
y = event_alerts([1 1 .9 NaN 3 0;1 2 .9 3 3 0],4,.5,1,1);
assert(y.censored_origins==1 && y.unscored_alerts==1 && y.scored_alerts==0);
assert(isnan(y.precision) && y.recall==0 && abs(y.macro_brier-.01)<1e-12);
z = event_alerts([1 1 .9 NaN 3 1],4,.5,1,1);
assert(z.false_alarms==1 && isnan(z.recall));
x = event_alerts([1 1 .9 NaN 3 0],4,.5,1,0);
assert(isnan(x.f1) && isnan(x.macro_brier));
assert_fails([r;r]);
assert_fails([1 1 .5 1 5 0]);
assert_fails([1 1 .5 4 3 0]);
assert_fails([1 1 2 NaN 3 0]);
assert_fails([1 1 .2 NaN 2 1;1 2 .9 NaN 4 0]);
fprintf('ALERT_CASES_OK\n');
end
function assert_fails(r)
failed = false;
try
    event_alerts(r,4,.5,2,2);
catch
    failed = true;
end
assert(failed);
end
