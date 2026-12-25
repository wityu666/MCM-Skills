function test_share_bounds
out = share_bounds([.25 .25 .25 .25],2);
assert(max(abs(out.upper-[1;.25;1;1])) < 1e-10);
assert(max(abs(out.lower)) < 1e-10);
assert(max(abs(sum(out.upper_witness,2)-1)) < 1e-10);
out = share_bounds([.6;.4],1,.1);
assert(max(abs(out.lower-[0;.65])) < 1e-10);
assert(max(abs(out.upper-[.35;1])) < 1e-10);
out = share_bounds([.9 .05 .05],1);
assert(strcmp(out.status,'INFEASIBLE') && isempty(out.lower));
fprintf('SHARE_BOUND_CASES_OK\n');
end
