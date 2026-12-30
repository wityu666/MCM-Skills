function test_anchored_share
    for n=[1,2,4,5,6,8,9,13,16,29,60]
        for y={ones(n,1)*50,(1:n)',(95:-1:(96-n))',mod((1:n)'*17,101)}
            x=y{1}; a=anchored_share(x,41); b=anchored_share(x',5);
            c=anchored_share(x/100,41,[0,1]); d=anchored_share(x,41,[0,100],1.75);
            assert(max(abs(a.path(1:5)-b.path))<1e-11);
            assert(max(abs(a.path-100*c.path))<1e-8);
            assert(d.point_bound<=1.75+1e-10 && a.point_bound<=a.uniform_limit+1e-10);
            assert(a.origin==n-1 && a.endpoint_penalty_bound<=a.point_bound);
            assert(all(a.path>=0 & a.path<=100));
            if n<5, assert(all(a.path==x(end))); end
            if n<=8, assert(a.local_weight==0 && a.persistence_weight==0); end
            z=anchored_share(x,41,[0,100],0); assert(all(z.path==x(end)));
        end
    end
    a=anchored_share([0 0 0 0 10],5);
    assert(abs(a.path(5)-10-4*expm1(-1))<1e-11);
    b=anchored_share(0:19,100); assert(abs(b.point_bound-12)<1e-10);
    fail={@() anchored_share([2 NaN],5),@() anchored_share(1:10,1,[0 1]), ...
        @() anchored_share([1;2],0),@() anchored_share(2,2,[-1e308 1e308]), ...
        @() anchored_share([1 2],1,[]),@() anchored_share(1:10,6,[0 100],-1)};
    for i=1:numel(fail)
        bad=false;
        try
            fail{i}();
        catch
            bad=true;
        end
        assert(bad);
    end
end
