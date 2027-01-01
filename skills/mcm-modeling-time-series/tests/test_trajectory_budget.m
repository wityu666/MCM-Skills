function test_trajectory_budget
    b=[10,12,14];
    z=trajectory_budget(b,[16,9,17],b,[2 NaN NaN NaN],[0 30]);
    assert(strcmp(z.status,'SCENARIO') && z.fraction==.5);
    assert(isequal(z.path,[13;10.5;15.5]));
    assert(isequal(z.penalties,[2 2 1.5 3]));
    a=zeros(1,3);x=8*ones(1,3);q=[a;x];
    c=[3 NaN NaN NaN;NaN 6 NaN NaN];
    z=trajectory_budget(a,x,q,c,[0 8]);
    assert(abs(z.lower-.25)<1e-12 && abs(z.fraction-.375)<1e-12);
    c(2,2)=5;z=trajectory_budget(a,x,q,c,[0 8]);
    assert(z.fraction==.375 && all(z.path==3));
    c(2,2)=4;z=trajectory_budget(a,x,q,c,[0 8]);
    assert(strcmp(z.status,'INCOMPATIBLE') && isempty(z.path));
    assert(z.lower>z.upper && ~any(z.individually_impossible(:)));
    for i=1:4
        caps=nan(2,4);caps(1,1)=1;caps(2,i)=0;
        z=trajectory_budget(3,5,[3;4],caps,[0 10]);
        assert(z.fraction==.5 && z.path==4);
    end
    z=trajectory_budget(0,1,0,[NaN NaN 1e-24 NaN],[0 1]);
    assert(z.fraction==1e-24 && z.path==1e-24);
    z=trajectory_budget(0,1,[0;1],[NaN NaN .3 NaN;NaN NaN .7 NaN],[0 1]);
    assert(strcmp(z.status,'NUMERIC_BOUNDARY') && isempty(z.path));
    a=ones(1,41)*1e10;cap=.00009181;
    z=trajectory_budget(a,a+1,a,[cap NaN cap NaN],[0 2e10]);
    assert(max(abs(z.path-1e10))<=cap && abs(z.fraction-cap)<2*eps(1e10));
    for f={@()trajectory_budget(4,3,[3;2],c,[0 8]), ...
            @()trajectory_budget(0,3,[0;2],nan(2,4),[0 8]), ...
            @()trajectory_budget(0,3,[0;2],-ones(2,4),[0 8]), ...
            @()trajectory_budget([0 1],3,[0;2],c,[0 8]), ...
            @()trajectory_budget(0,3,[0;NaN],c,[0 8])}
        caught=false;
        try
            f{1}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
