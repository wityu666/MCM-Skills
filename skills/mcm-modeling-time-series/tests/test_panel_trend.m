function test_panel_trend()
    x=bsxfun(@plus,(0:17)'*100,(0:24)*2);
    r=repmat(x(:,end),1,41);
    q=panel_trend(x,r,[0,3000],2);
    t=3:43; z=.45*min(1,t/18).*t*2;
    assert(all(q.steps==t) && all(abs(q.slope-2)<1e-11));
    assert(all(q.line_support==1) && all(q.level_support==0));
    assert(all(q.point_bound<=16) && all(abs(q.terminal_penalty_bound-16)<1e-10));
    expected=bsxfun(@plus,r,z*(16/z(end)));
    assert(max(abs(q.path(:)-expected(:)))<1e-9);
    x=[repmat([8 4],1,10);ones(1,20)*5;repmat([3 2],1,10)];
    r=repmat(x(:,end),1,7);
    q=panel_trend(x,r,[0 10]);
    expected=r+.35*bsxfun(@minus,mean(x,2),r).*repmat((1:7)/18,3,1);
    assert(all(q.level_support==1) && all(q.line_support==0));
    assert(q.fraction(2)==0 && q.budget(2)==0);
    assert(max(abs(q.path(:)-expected(:)))<1e-12);
    z=panel_trend(x,r,[0 10],0,0);
    assert(isequal(z.path,r));
    bad={@() panel_trend(x,r,[0 10],-1),@() panel_trend(x,r(1,:),[0 10]), ...
        @() panel_trend(x,r,[1 2]),@() panel_trend(x,r,[0 10],1,Inf), ...
        @() panel_trend(x(1,:),r(1,:),[0 10]),@() panel_trend(x(:,1:6),r,[0 10])};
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
