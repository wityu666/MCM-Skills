function test_share_guard
% The path guarantee is not a guarantee for the endpoint.
    x=0:2:14;
    r=share_guard(x,41);
    assert(abs(r.mae_penalty_bound-6)<1e-11 && r.path(end)-x(end)>6);
    assert(r.weight==.5 && r.uniform_limit==6);
    v=share_guard(x/100,41,[0 1]);
    assert(max(abs(r.path-v.path*100))<1e-11);
    z=share_guard(100-x,41);
    assert(max(abs(z.path+r.path-100))<1e-11);
    short=share_guard(1:7,20);
    assert(strcmp(short.status,'SHORT_HISTORY') && all(short.path==7));
    for step=[0 .25 2 4 10]
        y=(0:8)*step;
        q=share_guard(y,15);
        assert(abs(q.weight-1/(1+(step/2)^2))<1e-12);
        assert(q.mae_penalty_bound<=q.mae_penalty_limit+1e-11 && q.mae_penalty_limit<=6);
        a=share_guard(y,3,[0 100],0);
        assert(all(a.path==y(end)));
    end
    q=share_guard(x,41,[0 100],6,.02,2);
    assert(q.point_bound==2 && q.uniform_limit==2 && max(abs(q.path-x(end)))<=2);
    bad={@()share_guard(x,2,[0 100],6,.02,-1), ...
         @()share_guard(1,3),@()share_guard(1:9,3,[]),@()share_guard(1:9,3,[0 100],[]), ...
        @()share_guard(1:9,3,[0 100],6,0),@()share_guard(1:9,3,[0 100],6,1.1), ...
        @()share_guard(1:9,3,[0 100],6,NaN),@()share_guard(1:9,3,[0 1])};
    for i=1:numel(bad)
        refused=false;
        try
            bad{i}();
        catch
            refused=true;
        end
        assert(refused);
    end
end
