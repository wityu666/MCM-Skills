function test_route_work
    a=route_work([80 0 9 9 1 0],.4,.2,.002,1,.004);
    assert(abs(a.joules-80*(.4*9.81*.004-.1))<1e-10);
    b=route_work([10 0 7 5 0 1;5 0 5 7 0 1],.4,.2,.002,1,.004,9.81,25,-.5,128);
    assert(sum(b.segments(:,3))==0 && strcmp(b.better_if,'ABOVE'));
    c=route_work([10 0 7 5 0 1;5 0 5 7 0 1],.4,.2,b.critical_area,1,.004,9.81,25,-.5,128);
    assert(abs(c.joules)<1e-11);
    bad=false;
    try
        route_work([80 0 9 9 -10 0],.4,.2,.002,1,.004);
    catch
        bad=true;
    end
    assert(bad);
    fprintf('PASS work, continuity, yaw and critical area\n');
end
