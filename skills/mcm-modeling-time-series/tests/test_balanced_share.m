function test_balanced_share
    for n=[2 5 8 9 15 20 30 60]
        for c={mod(1:n,2)*80+2,ones(1,n)*9,1:n,mod((1:n)*29,100)}
            x=c{1};
            for f={@prefix_guard,@balanced_share}
                g=f{1}; a=g(x,41); b=g(x',5);
                assert(max(abs(a.path(1:5)-b.path))<1e-10);
                d=g(x/100,41,[0,1]);
                assert(max(abs(a.path-100*d.path))<1e-8);
                assert(a.origin==n-1 && all(a.path>=0 & a.path<=100));
            end
            p=prefix_guard(x,41);
            assert(all(cumsum(abs(p.path-x(end)))<=(1:41)'*p.prefix_limit+1e-9));
            b=balanced_share(x,41,[0,100],.5);assert(b.point_bound<=.5+1e-11);
            q=prefix_guard(x,41,[0,100],6,.02,.5);assert(q.point_bound<=.5+1e-11);
        end
    end
    p=prefix_guard(0:19,41,[0,100],0);assert(all(p.path==19));
    b=balanced_share(3,41);assert(all(b.path==3));
    bad={@() balanced_share([1 NaN],4),@() balanced_share([1;2],2,[0,100],-1), ...
        @() balanced_share([1;2],0),@() prefix_guard(1,4),@() prefix_guard([0 2],3,[0 1])};
    for i=1:numel(bad)
        caught=false;
        try
            bad{i}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
