function test_stress_menu
r = stress_menu([1 2],[1 -1;-1 1]);
assert(~any(r.feasible) && isempty(r.min_cost_rows) && isnan(r.min_cost));
assert(isequal(r.scenario_bounds,[1;2]));
x = cat(3,[0 1 1 2;0 1 1 2],[2 4 4 5;3 4 4 5]);
r = stress_menu([1 2 2 3],x,[1 2],2);
assert(isequal(r.feasible,logical([1 1 1 0])) && isequal(r.passed,[2 2 2 0]));
assert(isequal(r.max_slack_rows,[2 3]) && isequal(r.min_cost_rows,1));
r = stress_menu(4,[0;-1]);
assert(~r.feasible && isnan(r.scenario_bounds(2)));
failed = false;
try
    stress_menu([1 2],[0 1],0);
catch
    failed = true;
end
assert(failed);
fprintf('STRESS_MENU_CASES_OK\n');
end
