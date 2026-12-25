function test_conformal_box
z = zeros(4,2);
out = conformal_box([1 0;2 0;0 60;0 80],z,z,[3 2],[5 9],.4,[1 20]);
assert(out.rank == 3 && out.radius == 3);
assert(isequal(out.lower,[0 -58]) && isequal(out.upper,[8 69]));
q = conformal_box([1;2],[0;0],[0;0],0,0,.05);
assert(strcmp(q.status,'UNBOUNDED') && isempty(q.radius));
z = zeros(99,1);
q = conformal_box((1:99)',z,z,0,0,.29);
assert(q.rank == 71 && q.radius == 71);
covered = 0;
for i = 1:10
    y = (1:10)'; y(i) = [];
    q = conformal_box(y,zeros(9,1),zeros(9,1),0,0,.2);
    covered = covered+(i<=q.upper);
end
assert(covered==8);
failed = false;
try
    conformal_box([1;2],[3;0],[0;0],0,0,.5);
catch err
    failed = strcmp(err.identifier,'conformal_box:crossed');
end
assert(failed);
fprintf('CONFORMAL_BOX_CASES_OK\n');
end
