function test_fluid_wait
    z=fluid_wait([3 0 0 10;2 6 6 2;4 0 0 4],4);
    assert(z.peak==8 && z.last_clear==7 && z.area==16 && isequal(z.above,[4 6]));
    x=fluid_wait([1 3 3 1;1 0 0 1;1 3 3 1;4 0 0 1],1);
    assert(isequal(x.above,[.5 2;2 5]) && x.longest==3);
    a=fluid_wait([1 0 0 2]);assert(isnan(a.mean_wait));
    disp('PASS reflected fluid queue');
end
