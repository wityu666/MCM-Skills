function test_weekly_guard
    a=weekly_guard(repmat(1:168,1,4));
    assert(strcmp(a.chosen,'weekly') && isequal(a.selected,(1:48)') && size(a.folds,1)==10);
    y=ones(672,1)*4;y(504)=NaN;y(672)=NaN;
    a=weekly_guard(y);
    assert(a.missing==2 && all(a.selected==4) && numel(a.excluded)==2);
    a=bounded_path(1:25,1,8,0,.2);
    assert(abs(mean(abs(a.path-a.seasonal))-.2)<1e-10 && a.factor<1);
    a=bounded_path(repmat([5 1 2],1,5),3,7,1);
    assert(isequal(a.path,[1;2;5;1;2;5;1]) && a.scale==0);
    a=bounded_path(5:-1:-45,1,13,3,0);
    assert(all(a.path==-45));
    r=phase_reversion([0 NaN 20 10 4 24 -1 9 3],7,3,3,2,.8);
    assert(isequal(r.support,[3;2;3]) && isequal(r.centers,[0;6.5;20]));
    assert(abs(r.path(1)-3*exp(-.5))<1e-12 && abs(r.path(7)-3*exp(-3.5))<1e-12);
    rejected=false;
    try
        phase_reversion([ones(671,1);NaN]);
    catch
        rejected=true;
    end
    assert(rejected);
    fprintf('PASS released daily and weekly paths and displacement budget\n');
end
