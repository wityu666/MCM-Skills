function test_standard_bounds
    r=standard_bounds([9 10 0;1 2 0],[1 1 0;6 10 0],[.5 .5]);
    assert(abs(r.lower-.1)<1e-12 && r.lower==r.upper && strcmp(r.direction,'second'));
    r=standard_bounds([0 0 2;0 0 0],[1 2 0;3 3 0],[1 0]);
    assert(isnan(r.first.standardized) && r.lower==-.5 && r.upper==.5);
    disp('PASS standardized missing labels');
end
