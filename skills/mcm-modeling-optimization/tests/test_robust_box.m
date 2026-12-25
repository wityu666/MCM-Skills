function test_robust_box
x = [1 -2 0;2 0 1;2 0 1;0 0 0];
out = robust_box(x,[0 -1 -5],[1 2 -3]);
assert(isequal(out.worst,[3;-1;-1;0]));
assert(isequal(out.minimax_rows,[2;3]));
assert(isequal(out.worst_corner(1,:),[1 -1 -3]));
q = conformal_box([1 0;2 0;0 .3;0 .4],zeros(4,2),zeros(4,2),[5 6],[5 6],.4,[1 .1]);
out = robust_box(eye(2),q.lower,q.upper);
assert(norm(out.worst-[8;6.3],inf)<1e-10 && out.minimax_rows==2);
fprintf('ROBUST_BOX_CASES_OK\n');
end
