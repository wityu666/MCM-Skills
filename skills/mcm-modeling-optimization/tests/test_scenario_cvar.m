function test_scenario_cvar
out = scenario_cvar([0 10 100 1e8; 9 9 9 9],[.75 .2 .05 0],.9);
assert(max(abs(out(1,:)-[7 10 55])) < 1e-11);
assert(max(abs(out(2,:)-9)) < 1e-11);
curve = scenario_cvar([1 2 3],[.1 .7 .2],.8);
assert(curve(2)==2 && abs(curve(3)-3)<1e-12);
curve = scenario_cvar([0 1],[1-1e-12 1e-12],1-5e-13);
assert(curve(2)==1 && abs(curve(3)-1)<1e-12);
curve = scenario_cvar([0 1],[.9999 .0001],.9999);
assert(curve(2)==0 && abs(curve(3)-1)<1e-12);
a = .7; L = [5 -2 1 9 9]; p = [.3 .15 .2 .05 .3]';
r = scenario_cvar(L,p,a);
oracle = min(arrayfun(@(q) q + max(L-q,0)*p/(1-a),L));
assert(abs(r(3)-oracle) < 1e-11);
failed = false;
try
    scenario_cvar([1 2],[.3 .6],.9);
catch err
    failed = strcmp(err.identifier,'scenario_cvar:probability');
end
assert(failed);
fprintf('SCENARIO_CVAR_CASES_OK\n');
end
