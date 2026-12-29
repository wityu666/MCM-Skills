function test_group_estimates
    a=group_estimates('share',[100 20 2;900 20 4]);
    assert(abs(a.estimate-.19)<1e-12 && abs(a.unweighted-.15)<1e-12);
    b=group_estimates('share',[4 1 1]);
    assert(isnan(b.variance));
    c=group_estimates('incidence',[1 1;1 2;2 1;3 0],2,2);
    assert(isequal(c.cumulative,[.5 .25]) && c.survival==.25);
    d=group_estimates('incidence',[1 2;2 0],3,2);
    assert(all(isnan(d.cumulative)));
    fprintf('PASS finite sampling and competing event risk sets\n');
end
