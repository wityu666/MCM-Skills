function test_battery_cutoff
out=battery_cutoff([300 4000],[0 1],.5,2,3,1,.1,.2,500,0);
assert(strcmp(out.event,'empty') && abs(out.time_to_empty_s-3900)<1e-8);
out=battery_cutoff([140 20],[0 2],.5,2,3,1,.1,.2,500,3.4);
assert(strcmp(out.event,'voltage') && out.time_to_empty_s==140 && out.trace(end,3)==.5);
out=battery_cutoff(500,1,.5,2,3,0,.1,.2,500,2.8);
assert(abs(out.time_to_empty_s-100*log(2))<1e-8);
out=battery_cutoff([60 90 100],[2 .5 0],.5,2,3,1,.1,.2,500,0);
assert(strcmp(out.event,'right_censored') && isempty(out.time_to_empty_s));
assert(abs(out.trace(end,3)-(.5-165/7200))<1e-10);
assert(abs(out.trace(end,4)-out.trace(2,4)/exp(1))<1e-10);
fprintf('BATTERY_CUTOFF_CASES_OK\n');
end
