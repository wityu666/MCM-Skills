function test_trend_check()
    x=bsxfun(@plus,(0:19)'*10,0:24);b=[-100 500];
    ref=repmat(x(:,end),1,41);
    s=trend_check(x,ref,b,1);
    assert(isequal(s.steps,2:42) && all(s.trend_support==1) && all(s.level_support==0));
    assert(s.agreement==1 && s.increments==1 && s.persistence==1);
    assert(all(s.bound(:)<=s.allowance(:)) && all(abs(s.bound(:,1)-7)<1e-10));
    q=annual_path(x(1,:),42,b);t=(2:42)';
    expected=.35*min(1,t/18).*(.5*t+.5*(q.path(2:end)-x(1,end)));
    assert(max(abs(expected-(s.proposal(1,:)-ref(1,:))'))<1e-12);
    a=trend_check(x,ref,b,0,[3 1 .7 .4]);
    u=trend_check(x*3+500,ref*3+500,[200 2000],0,[3 1 .7 .4]);
    assert(max(abs(u.path(:)-(a.path(:)*3+500)))<1e-9);
    for h=[1 3 5 9 16 41]
        v=trend_check(x,ref(:,1:h),b,0,[7 2 1 .25]);
        assert(all(v.bound(:)<=v.allowance(:)));
        z=trend_check(flipud(x),flipud(ref(:,1:h)),b,0,[7 2 1 .25]);
        assert(isequal(flipud(z.path),v.path));
        assert(all(abs(v.path(:,end)-ref(:,h))<=.25));
    end
    p=trend_check(repmat(.056,5,25),ones(5,7)*.5,[0 1]);
    assert(all(p.path(:)==.5) && all(p.fraction==0));
    bad={@()trend_check(x(1,:),ref(1,:),b),@()trend_check(x,ref,b,-1), ...
        @()trend_check(x,ref,b,1,[7 7 -1 1]),@()trend_check(x(:,2:end),ref,b), ...
        @()trend_check(x,ref,b,1,[7 7 1]),@()trend_check(x,ref,[0 5]), ...
        @()trend_check(x,ref,b,1,[7 7 NaN 3]),@()trend_check(x+NaN,ref,b)};
    for j=1:numel(bad)
        failed=false;
        try
            bad{j}();
        catch
            failed=true;
        end
        assert(failed);
    end
end
