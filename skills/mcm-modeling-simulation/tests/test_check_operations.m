function test_check_operations
h = [0 2 2;1 2 6;2 4 4;4 4 7;6 NaN NaN];
r = check_operations(h,2,6);
assert(r.arrivals==2 && r.exits==2 && r.stock_start==2 && r.stock_end==2);
assert(r.growth==0 && r.peak_unreleased==1 && r.unreleased_end==0);
r = check_operations([0 1 NaN;1 NaN NaN;2 NaN NaN],1,3);
assert(r.stock_end==3 && r.peak_unreleased==2);
r = check_operations(zeros(0,3),0,1);
assert(r.exits==0 && r.stock_end==0 && r.peak_unreleased==0);
bad = false;
try
    check_operations([0 NaN 4],1,3);
catch
    bad = true;
end
assert(bad);
fprintf('SERVICE_WINDOW_CASES_OK\n');
end
