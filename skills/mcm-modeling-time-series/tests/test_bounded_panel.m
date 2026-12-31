function test_bounded_panel
    x=bsxfun(@plus,2*(0:19)',0:24);
    r=repmat(x(:,end),1,41);
    v=bounded_panel(x,r,[0 200],1);
    expected=bsxfun(@plus,r,min(2,30*(1-exp(-(2:42)/50))));
    assert(max(abs(expected(:)-v.path(:)))<1e-10 && all(v.capped(:,end)));
    assert(max(v.mae_penalty_bound)<=2 && all(v.terminal_penalty_bound==2));
    x(1,:)=3;
    w=bounded_panel(x,r,[0 200],1,50,0.6,2,0.4);
    assert(isequal(w.path(1,:),r(1,:)) && max(w.point_bound)<=0.4+1e-10);
    u=bounded_panel(10-3*x,10-3*r,[-590 10],1,50,0.6,2,1.2);
    assert(max(abs(u.path(:)-(10-3*w.path(:))))<1e-10);
    z=bounded_panel(x,r,[0 200],1,50,0);
    assert(isequal(z.path,r));
    bad={@()bounded_panel(x,r(1:10,:),[0 200]),...
        @()bounded_panel(x,r,[0 200],1,50,1.01),...
        @()bounded_panel(x,r,[0 200],1,50,0.2,-1),...
        @()bounded_panel(x,r+300,[0 200]),...
        @()bounded_panel(x,r,[0 200],1,50,0.2,1,nan)};
    for j=1:numel(bad)
        caught=false;
        try
            bad{j}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
