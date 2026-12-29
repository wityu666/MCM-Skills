function test_guard_path
    x=guard_path([10 20 10 20],2,4);
    assert(isequal(x.path,[10;20;10;20]) && x.weight==0 && isempty(x.folds));
    assert(strcmp(x.status,'INSUFFICIENT_PATHS') && all(isnan(x.candidates(:,2))));
    s=guard_path(1:28,1,2,5,3,0,1);
    assert(s.origin==28 && s.last_known==27 && s.weight==1);
    assert(abs(s.damped(1)-29.44)<1e-10 && abs(s.path(1)-28.72)<1e-10);
    assert(isequal(s.folds(:,1:4),[16 17 18 19;18 19 20 21;20 21 22 23;22 23 24 25;24 25 26 27]));
    z=guard_path(1:28,1,2,8,3,10);
    assert(strcmp(z.status,'KEEP_SEASONAL') && z.weight==0);
    v=guard_path(ones(8,1)*5,2,3);
    assert(isequal(v.damped,5*ones(3,1)));
    failed=false;
    try
        guard_path([1 NaN 2],1,5);
    catch
        failed=true;
    end
    assert(failed);
    fprintf('GUARD_PATH_OK\n');
end
